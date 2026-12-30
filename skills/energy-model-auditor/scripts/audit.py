"""Single-bus post-dispatch checks, using interval starts and AC-side flows."""

import math
from datetime import UTC, datetime, timedelta

from audit_io import cli, instant, issue, number, rows

FIELDS = "timestamp generation_mw load_mw charge_mw discharge_mw soc_mwh".split()


def setup(p):
    p.add_argument(
        "--minutes", type=int, choices=[15, 30, 60], required=True, help="Fixed elapsed interval"
    )
    p.add_argument(
        "--storage-only",
        action="store_true",
        help="Explicitly omit generation, load and nodal balance",
    )
    p.add_argument("--year", type=int, help="Require a complete UTC calendar year")
    for key in ("initial", "capacity", "eta-charge", "eta-discharge"):
        p.add_argument("--" + key, type=float, help="Energy in MWh or one-way efficiency in (0,1]")
    p.add_argument("--atol", type=float, default=1e-6, help="Absolute allowance in MW or MWh")
    p.add_argument("--rtol", type=float, default=1e-7, help="Dimensionless relative allowance")


def audit(text, a):
    errors = []
    skip = []
    for k in ("initial", "capacity", "eta_charge", "eta_discharge", "atol", "rtol"):
        x = getattr(a, k)
        if x is None:
            skip.append(k)
        elif (
            not math.isfinite(x)
            or x < 0
            or (k.startswith("eta") and not 0 < x <= 1)
            or (k == "rtol" and x >= 1)
        ):
            raise ValueError(
                f"{k}={x}: use finite nonnegative values, efficiency in (0,1], rtol below 1"
            )
    if a.initial is not None and a.capacity is not None and a.initial > a.capacity:
        raise ValueError("initial MWh exceeds capacity. Check the storage configuration")
    if skip:
        issue(
            errors,
            "options",
            "missing_parameters",
            "storage configuration",
            skip,
            "Supply missing flags. See unchecked checks.",
        )
    unchecked = ["nodal balance and supply/demand"] if a.storage_only else []
    if a.capacity is None:
        unchecked.append("SOC upper bound")
    if a.initial is None:
        unchecked.append("initial state and first transition")
    if a.eta_charge is None or a.eta_discharge is None:
        unchecked.append("all SOC transitions")
    step = timedelta(minutes=a.minutes)
    start = expected = None
    if a.year is not None:
        start = datetime(a.year, 1, 1, tzinfo=UTC)
        expected = (datetime(a.year + 1, 1, 1, tzinfo=UTC) - start) // step
    last = first = earliest = None
    stored = a.initial
    seen = set()
    peaks = {"balance_mw": None, "soc_mwh": None}
    checked = {k: 0 for k in peaks}

    def tol(x, y):
        return a.atol + a.rtol * max(abs(x), abs(y))

    def flag(code, target, got, tip, severity="error"):
        nonlocal first, earliest
        if first is None:
            first = {"record": i, "timestamp": r["timestamp"]}
        if t is not None and (earliest is None or t < earliest):
            earliest = t
        issue(errors, f"record {i} @ {r['timestamp']}", code, target, got, tip, severity)

    def compare(key, lhs, rhs, tip):
        residual = lhs - rhs
        if not math.isfinite(residual):
            raise ValueError(f"record {i}: arithmetic overflow in {key}. Rescale to MW / MWh")
        peaks[key] = max(peaks[key] or 0, abs(residual))
        checked[key] += 1
        if abs(residual) > tol(lhs, rhs):
            flag(key, rhs, lhs, tip)

    fields = [FIELDS[0], *FIELDS[3:]] if a.storage_only else FIELDS
    for i, r in rows(text, fields):
        t = None
        try:
            t = instant(r["timestamp"])
        except (ValueError, OverflowError) as exc:
            flag("timestamp", "ISO timestamp with offset", r["timestamp"], str(exc))
        adjacent = i == 1 or (last is not None and t == last + step)
        if t is not None:
            if t in seen:
                flag("duplicate", "unique instant", t.isoformat(), "Check repeated intervals.")
            elif last is not None and not adjacent:
                flag(
                    "order" if t < last else "gap",
                    (last + step).isoformat(),
                    t.isoformat(),
                    "Restore source order and missing intervals.",
                )
            elif start is not None and i == 1 and t != start:
                flag("year_start", start.isoformat(), t.isoformat(), "Use UTC year boundaries.")
            seen.add(t)
        values = {}
        for key in fields[1:]:
            try:
                x = number(r[key])
                values[key] = x
                if x < -tol(x, 0):
                    flag("negative_" + key, ">=0", x, "Check sign conventions and limits.")
            except ValueError:
                flag(
                    "invalid_" + key,
                    "finite number",
                    r[key],
                    "Check units and missing measurements.",
                )
        g, d, c, u, s = (values.get(key) for key in FIELDS[1:])
        if not a.storage_only and None not in (g, d, c, u):
            compare(
                "balance_mw",
                g + u,
                d + c,
                "Compare actual generation plus discharge against demand plus charge.",
            )
        if c is not None and u is not None and min(c, u) > a.atol:
            flag(
                "simultaneous",
                "one direction per interval",
                [c, u],
                "Explain aggregation or review storage constraints.",
                "warning",
            )
        if s is not None and a.capacity is not None and s - a.capacity > tol(s, a.capacity):
            flag("soc_upper", a.capacity, s, "Check capacity and SOC units.")
        if (
            t is not None
            and adjacent
            and None not in (s, stored, c, u, a.eta_charge, a.eta_discharge)
        ):
            target = stored + (c * a.eta_charge - u / a.eta_discharge) * (a.minutes / 60)
            compare(
                "soc_mwh",
                s,
                target,
                "Check end-of-step SOC, efficiency direction and elapsed hours.",
            )
        stored, last = s, t
    if expected is not None and i != expected:
        issue(
            errors,
            "file",
            "year_length",
            expected,
            i,
            "Export every interval of the requested UTC year.",
        )
    skipped = {key: i - n for key, n in checked.items()}
    for key, count in skipped.items():
        if count and (key != "balance_mw" or not a.storage_only):
            unchecked.append(f"{key}: {count} of {i} intervals omitted")
    return dict(
        skipped_intervals=skipped,
        issues=errors,
        records=i,
        first_violation=first,
        earliest_utc=earliest.isoformat() if earliest else None,
        unchecked=unchecked,
        checks_performed=checked,
        max_abs_residual=peaks,
    ), [
        f"{i} intervals of {a.minutes} min. First flagged record: {first['record'] if first else 'none'}.",
        f"Maximum absolute residuals: {peaks['balance_mw']} MW and {peaks['soc_mwh']} MWh. None means unchecked.",
        f"Balance {checked['balance_mw']}/{i}. SOC {checked['soc_mwh']}/{i}.",
        "Unchecked: "
        + (", ".join(unchecked) or "none within scope")
        + ". Single bus only. No optimality test.",
    ]


if __name__ == "__main__":
    raise SystemExit(cli("energy-model-auditor", audit, setup))
