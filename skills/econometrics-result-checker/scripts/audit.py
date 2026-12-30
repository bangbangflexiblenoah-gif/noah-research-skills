"""Check reported regression entries with explicit rounding envelopes."""

import re

from audit_io import Invalid, cli, finding, label, mapping, number, records, table

NAME = "econometrics-result-checker"
BANDS = (("***", 0.0, 0.01), ("**", 0.01, 0.05), ("*", 0.05, 0.1), ("", 0.1, 1.0))


def printed(row, key, path, exact=False):
    text = label(row, key, path, maxlen=32)
    if not re.fullmatch(r"[+-]?\d{1,15}(?:\.\d{1,14})?", text):
        raise Invalid(path + key, "decimal string, up to 15 whole and 14 fractional digits", text)
    digits = len(text.partition(".")[2])
    radius = 0.0 if exact else 0.5 * 10 ** (-digits)
    return float(text), radius


def stars_in(lo, hi):
    # Inclusive lower bounds, strict p cutoffs, and include p=1 for the empty label.
    return [s for s, a, b in BANDS if hi >= a and (lo < b or (s == "" and lo <= 1))]


def check(row, path, issues, critical, t):
    key = label(row, "id", path)
    df = number(row, "df", path, lo=1, hi=1e9)
    precision = row.get("precision", "printed")
    if precision not in ("printed", "exact"):
        raise Invalid(path + "precision", "printed or exact", precision)
    exact = precision == "exact"
    b, db = printed(row, "coefficient", path, exact)
    se, ds = printed(row, "se", path, exact)
    stars = row.get("stars")
    if "stars" in row and stars not in ("", "*", "**", "***"):
        raise Invalid(path + "stars", "one of '', '*', '**', '***'", stars)
    p_range = None
    if "p" in row:
        p, dp = printed(row, "p", path)
        if not 0 <= p <= 1:
            raise Invalid(path + "p", "probability in [0,1]", p)
        p_range = (max(0.0, p - dp), min(1.0, p + dp))
    base = dict(
        id=key, df=df, precision=precision, t=None, p_value=None, ci=None, possible_stars=None
    )
    if se <= 0:
        if se == 0 and not exact:
            finding(
                issues,
                path + "se",
                "rounded_zero",
                "unrounded positive SE",
                row["se"],
                "Obtain more digits. A displayed zero may mask a positive SE.",
                "warning",
            )
        else:
            finding(
                issues,
                path + "se",
                "invalid_se",
                "positive SE",
                row["se"],
                "Verify the raw standard error and sign.",
            )
        return base
    t0 = b / se
    smallest = max(abs(b) - db, 0) / (se + ds)
    largest = (abs(b) + db) / (se - ds)
    lower, point, upper = (2 * t.sf([largest, abs(t0), smallest], df)).tolist()
    half = critical(df) * se
    base.update(
        t=t0,
        p_value=point,
        rounding_p_range=[lower, upper],
        ci=[b - half, b + half],
        possible_stars=stars_in(lower, upper),
    )
    if p_range:
        if p_range[0] > upper or p_range[1] < lower:
            finding(
                issues,
                path + "p",
                "p_mismatch",
                [lower, upper],
                row["p"],
                "Recheck the null, tails, residual degrees of freedom and printed precision.",
            )
        else:
            lower = max(lower, p_range[0])
            upper = min(upper, p_range[1])
    if stars is not None:
        allowed = stars_in(lower, upper)
        base["joint_stars"] = allowed
        if stars not in allowed:
            finding(
                issues,
                path + "stars",
                "stars_mismatch",
                allowed,
                stars,
                "Verify the table legend and compare with unrounded model output.",
            )
        elif len(allowed) > 1:
            finding(
                issues,
                path + "stars",
                "rounding_border",
                allowed,
                stars,
                "More than one label is plausible. Request more digits before judging.",
                "warning",
            )
    return base


def audit(doc):
    mapping(doc, "root", "confidence estimates")
    level = number(doc, "confidence", lo=0.01, hi=0.9999)
    rows = records(doc, "estimates")
    try:
        from scipy.stats import t
    except ImportError as exc:
        raise ValueError("Install requirements.txt for the Student t distribution") from exc
    issues = []
    seen = set()
    results = []
    cache = {}

    def critical(df):
        if df not in cache:
            cache[df] = float(t.isf((1 - level) / 2, df))
        return cache[df]

    for i, row in enumerate(rows):
        path = f"estimates[{i}]."
        try:
            mapping(row, path, "id coefficient se df precision p stars")
            key = label(row, "id", path)
            if key in seen:
                finding(
                    issues,
                    path + "id",
                    "duplicate",
                    "unique model and term identifier",
                    key,
                    "Include both model and term in the label.",
                )
                continue
            seen.add(key)
            results.append(check(row, path, issues, critical, t))
        except Invalid as exc:
            finding(issues, *exc.details)
    evaluated = sum(r["t"] is not None for r in results)
    return dict(issues=issues, results=results, confidence=level, evaluated=evaluated), [
        f"{evaluated} of {len(rows)} estimates evaluated. Two-sided Student t, zero null, {level:.2%} intervals.",
        "",
        "Intervals use the displayed values. Ask for more digits at rounding boundaries.",
        "These checks do not verify model specification or causal identification.",
        "",
        *table(
            ["ID", "t", "Two-sided p", "CI low", "CI high"],
            [(r["id"], r["t"], r["p_value"], *(r["ci"] or [None, None])) for r in results[:20]],
        ),
    ]


if __name__ == "__main__":
    raise SystemExit(cli(NAME, audit))
