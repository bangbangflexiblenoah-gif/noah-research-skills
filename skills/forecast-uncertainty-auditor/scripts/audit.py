"""Audit issued intervals and replay symmetric error intervals with delayed labels."""

import bisect
import math
import re
from collections import Counter, defaultdict, deque
from datetime import UTC, datetime
from fractions import Fraction

from audit_io import Invalid, cli, finding, label, mapping, number, records, table

NAME = "forecast-uncertainty-auditor"


def clock(row, key, path):
    v = label(row, key, path)
    try:
        if not re.fullmatch(
            r"[0-9]{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", v
        ):
            raise ValueError
        return datetime.fromisoformat(v).astimezone(UTC)
    except (ValueError, OverflowError):
        raise Invalid(
            path + key, "ISO date-time with offset and minute or second precision", v
        ) from None


def metrics(pairs):
    n = len(pairs)
    return dict(
        n=n,
        coverage=sum(hit for hit, _ in pairs) / n if n else None,
        mean_width=math.fsum(width for _, width in pairs) / n if n else None,
    )


def score(group, rows, prob, window, issues, details):
    """Use the last releases, with target time breaking ties within a lead."""
    series, lead = group
    path = f"series={series!r}, lead_seconds={lead}"
    if any(a["issued"] > b["issued"] for a, b in zip(rows, rows[1:], strict=False)):
        finding(
            issues,
            path,
            "issue_order",
            "ascending issue times",
            "out of order",
            "Inspect the export. Replay uses UTC issue order and retains original indices.",
        )
    releases = sorted(rows, key=lambda r: (r["available"], r["target"]))
    start = 0
    eligible = deque()
    sorted_errors = []
    supplied = []
    replay = []
    for r in sorted(rows, key=lambda r: r["issued"]):
        while start < len(releases) and releases[start]["available"] <= r["issued"]:
            value = releases[start]["error"]
            eligible.append(value)
            bisect.insort(sorted_errors, value)
            start += 1
            if len(eligible) > window:
                expired = eligible.popleft()
                sorted_errors.pop(bisect.bisect_left(sorted_errors, expired))
        n = len(eligible)
        k = math.ceil(prob * (n + 1))
        radius = sorted_errors[k - 1] if k <= n else None
        hit = None
        if radius is not None:
            hit = r["error"] <= radius
            replay.append((hit, 2 * radius))
        inside = None
        if r["lower"] is not None:
            inside = r["lower"] <= r["actual"] <= r["upper"]
            supplied.append((inside, r["upper"] - r["lower"]))
        details.append(
            dict(
                index=r["index"],
                series=series,
                lead_seconds=lead,
                issued_utc=r["issued"].isoformat(),
                calibration_count=n,
                rank=k,
                radius=radius,
                lower=r["point"] - radius if radius is not None else None,
                upper=r["point"] + radius if radius is not None else None,
                covered=hit,
                provided_hit=inside,
                absolute_error=r["error"],
            )
        )
    summary = dict(
        series=series,
        lead_seconds=lead,
        n=len(rows),
        scored=len(replay),
        abstained=len(rows) - len(replay),
        mae=math.fsum(r["error"] for r in rows) / len(rows),
        provided=metrics(supplied),
        rolling=metrics(replay),
    )
    if not replay:
        finding(
            issues,
            path,
            "no_calibration",
            "at least one evaluable rolling interval",
            0,
            "Supply more released errors at this lead. No maximum-rank shortcut.",
            "warning",
        )
    for kind in ("provided", "rolling"):
        part = summary[kind]
        if part["n"] and part["coverage"] < float(prob):
            finding(
                issues,
                path + "." + kind,
                "below_target",
                float(prob),
                part["coverage"],
                "Inspect misses, sample size and drift. This is a descriptive comparison.",
                "warning",
            )
    return summary


def audit(doc):
    mapping(doc, "root", "coverage window unit forecasts")
    prob = Fraction(str(number(doc, "coverage", lo=0.000001, hi=0.999999)))
    window = number(doc, "window", lo=1, hi=10000, integer=True)
    unit = label(doc, "unit")
    needed = math.ceil(prob / (1 - prob))
    issues = []
    if window < needed:
        finding(
            issues,
            "window",
            "insufficient_window",
            f"at least {needed}",
            window,
            "Choose a longer calibration window or disclose an unattainable finite rank.",
        )
    parsed = []
    counts = Counter()
    data = records(doc, "forecasts", 100000)
    for i, row in enumerate(data):
        path = f"forecasts[{i}]."
        try:
            mapping(row, path, "series issued target available point actual lower upper")
            series = label(row, "series", path)
            issued, target, available = (
                clock(row, k, path) for k in ("issued", "target", "available")
            )
            key = (series, issued, target)
            counts[key] += 1
            if not issued < target <= available:
                finding(
                    issues,
                    path + "available",
                    "time_order",
                    "issued < target <= available",
                    [row[k] for k in ("issued", "target", "available")],
                    "Check target meaning and label release time.",
                )
                continue
            point = number(row, "point", path)
            actual = number(row, "actual", path)
            lo = hi = None
            if "lower" in row or "upper" in row:
                lo = number(row, "lower", path)
                hi = number(row, "upper", path)
                if lo > hi:
                    finding(
                        issues,
                        path + "lower",
                        "interval_order",
                        "lower <= upper",
                        [lo, hi],
                        "Correct the supplied bounds before scoring.",
                    )
                    continue
            parsed.append(
                dict(
                    index=i,
                    key=key,
                    issued=issued,
                    target=target,
                    available=available,
                    point=point,
                    actual=actual,
                    error=abs(point - actual),
                    lower=lo,
                    upper=hi,
                )
            )
        except Invalid as exc:
            finding(issues, *exc.details)
    groups = defaultdict(list)
    for row in parsed:
        series, issued, target = row["key"]
        if counts[row["key"]] > 1:
            finding(
                issues,
                f"forecasts[{row['index']}]",
                "duplicate",
                "unique series, issue and target",
                counts[row["key"]],
                "Reconcile duplicates. Every occurrence of this key is excluded.",
            )
            continue
        groups[(series, int((target - issued).total_seconds()))].append(row)
    details = []
    summaries = [
        score(key, rows, prob, window, issues, details) for key, rows in sorted(groups.items())
    ]
    details.sort(key=lambda r: r["index"])
    result = dict(
        issues=issues,
        unit=unit,
        coverage=float(prob),
        minimum_calibration=needed,
        window=window,
        groups=summaries,
        rows=details,
        excluded=len(data) - len(details),
    )
    summary = [
        f"{len(details)} valid records in {len(groups)} groups. {result['excluded']} excluded.",
        f"Target {float(prob):.2%}. Minimum finite rank sample size {needed}.",
        "",
        "Coverage is empirical. A missing interval is an abstention.",
        "",
    ]
    summary.extend(
        table(
            [
                "Series",
                "Lead (s)",
                "MAE",
                "Issued coverage",
                "Replay hits / scored",
                "Abstained",
                "Replay mean width",
            ],
            [
                (
                    s["series"],
                    s["lead_seconds"],
                    s["mae"],
                    s["provided"]["coverage"],
                    f"{round((s['rolling']['coverage'] or 0) * s['scored'])} / {s['scored']}",
                    s["abstained"],
                    s["rolling"]["mean_width"],
                )
                for s in summaries[:20]
            ],
        )
    )
    return result, summary


if __name__ == "__main__":
    raise SystemExit(cli(NAME, audit))
