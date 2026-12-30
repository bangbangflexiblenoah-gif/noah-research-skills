"""Reconcile a factor ledger without adding alternative purchased-energy bases."""

from decimal import Decimal

from audit_io import Invalid, cli, finding, label, mapping, number, records, table

NAME = "carbon-inventory-auditor"

# Physical conversion only. No emission factors or implied calorific values.
UNITS = {
    "Wh": ("energy", Decimal(".001")),
    "kWh": ("energy", 1),
    "MWh": ("energy", 1000),
    "GWh": ("energy", 1000000),
    "MJ": ("energy", Decimal("1") / Decimal("3.6")),
    "GJ": ("energy", Decimal("1000") / Decimal("3.6")),
    "kg": ("mass", 1),
    "t": ("mass", 1000),
    "g": ("mass", Decimal(".001")),
    "L": ("volume", 1),
    "m^3": ("volume", 1000),
    "km": ("distance", 1),
    "t*km": ("freight", 1),
    "kg*km": ("freight", Decimal(".001")),
    "passenger*km": ("travel", 1),
    "item": ("count", 1),
}
BASES = {1: {"direct"}, 2: {"market", "location"}, 3: {"value_chain"}}


def factor_table(doc, year, issues):
    factors = {}
    for i, item in enumerate(records(doc, "factors")):
        path = f"factors[{i}]."
        try:
            mapping(item, path, "id scope basis year source per kg_co2e")
            key = label(item, "id", path)
            scope = number(item, "scope", path, lo=1, hi=3, integer=True)
            basis = label(item, "basis", path)
            per = label(item, "per", path)
            if basis not in BASES[scope]:
                raise Invalid(path + "basis", sorted(BASES[scope]), basis)
            if per not in UNITS:
                raise Invalid(path + "per", "listed activity denominator", per)
            factor_year = number(item, "year", path, lo=1900, hi=2200, integer=True)
            label(item, "source", path, maxlen=500)
            number(item, "kg_co2e", path, lo=0)
            if key in factors:
                finding(
                    issues,
                    path + "id",
                    "duplicate",
                    "unique factor ID",
                    key,
                    "Resolve factor versions and IDs.",
                )
                continue
            if factor_year != year:
                finding(
                    issues,
                    path + "year",
                    "factor_year",
                    year,
                    factor_year,
                    "Document why the factor vintage applies to the reporting year.",
                    "warning",
                )
            factors[key] = item
        except Invalid as exc:
            finding(issues, *exc.details)
    return factors


def audit(doc):
    mapping(doc, "root", "year entity scope2 functional_unit factors activities reported_kg_co2e")
    year = number(doc, "year", lo=1900, hi=2200, integer=True)
    entity = label(doc, "entity")
    mode = label(doc, "scope2")
    if mode not in ("location", "market", "both"):
        raise Invalid("scope2", "location, market or both", mode)
    bases = ["location", "market"] if mode == "both" else [mode]
    fu = doc.get("functional_unit")
    if "functional_unit" in doc:
        mapping(fu, "functional_unit", "quantity unit")
        label(fu, "unit", "functional_unit.")
        number(fu, "quantity", "functional_unit.", lo=1e-15)
    declared = doc.get("reported_kg_co2e", {})
    mapping(declared, "reported_kg_co2e", " ".join(bases))
    issues = []
    factors = factor_table(doc, year, issues)
    seen = set()
    subtotal = {k: Decimal(0) for k in ("direct", "value_chain", *bases)}
    lines = []
    for i, row in enumerate(records(doc, "activities", 100000)):
        path = f"activities[{i}]."
        try:
            mapping(row, path, "id quantity unit factors")
            ident = label(row, "id", path)
            if ident in seen:
                finding(
                    issues,
                    path + "id",
                    "duplicate",
                    "one entry per activity",
                    ident,
                    "Resolve the duplicate before aggregating.",
                )
                continue
            seen.add(ident)
            quantity = Decimal(str(number(row, "quantity", path, lo=0)))
            unit = label(row, "unit", path)
            ids = row.get("factors")
            if (
                not isinstance(ids, list)
                or not 1 <= len(ids) <= 2
                or any(not isinstance(x, str) for x in ids)
            ):
                raise Invalid(path + "factors", "one or two factor IDs", ids)
            if not all(x in factors for x in ids):
                finding(
                    issues,
                    path + "factors",
                    "unknown_factor",
                    "valid factor references",
                    ids,
                    "Check the factor table.",
                )
                continue
            selected = [factors[x] for x in ids]
            scopes = {f["scope"] for f in selected}
            if scopes == {2}:
                if sorted(f["basis"] for f in selected) != sorted(bases):
                    finding(
                        issues,
                        path + "factors",
                        "scope2_basis",
                        bases,
                        [f["basis"] for f in selected],
                        "Pair the same activity with exactly one factor per requested basis.",
                    )
                    continue
            elif len(ids) != 1:
                finding(
                    issues,
                    path + "factors",
                    "factor_mix",
                    "single direct or value-chain factor",
                    ids,
                    "Separate distinct processes and avoid duplicate emissions.",
                )
                continue
            for f in selected:
                dim, denom = UNITS[f["per"]]
                if unit not in UNITS or UNITS[unit][0] != dim:
                    finding(
                        issues,
                        path + "unit",
                        "unit_mismatch",
                        "compatible with " + f["per"],
                        unit,
                        "Check the factor denominator. Supply documented energy conversions separately.",
                    )
                    continue
                converted = quantity * UNITS[unit][1] / denom
                emissions = converted * Decimal(str(f["kg_co2e"]))
                subtotal[f["basis"]] += emissions
                lines.append(
                    dict(
                        activity=ident,
                        factor=f["id"],
                        scope=f["scope"],
                        basis=f["basis"],
                        quantity=float(converted),
                        unit=f["per"],
                        kg_co2e=float(emissions),
                        source=f["source"],
                        factor_year=f["year"],
                    )
                )
        except Invalid as exc:
            finding(issues, *exc.details)
    result = dict(
        entity=entity,
        year=year,
        issues=issues,
        lines=lines,
        totals_kg_co2e=None,
        by_basis_kg_co2e=None,
        intensity=None,
        functional_unit=fu,
    )
    if any(item["severity"] == "error" for item in issues):
        return result, [
            "Aggregation withheld. Resolve the ledger findings. Individual lines are diagnostic only."
        ]
    common = subtotal["direct"] + subtotal["value_chain"]
    totals = {basis: common + subtotal[basis] for basis in bases}
    result.update(
        totals_kg_co2e={k: float(v) for k, v in totals.items()},
        by_basis_kg_co2e={k: float(v) for k, v in subtotal.items()},
    )
    if fu:
        result["intensity"] = {
            k: float(v / Decimal(str(fu["quantity"]))) for k, v in totals.items()
        }
    for key, amount in totals.items():
        if key in declared:
            claimed = number(declared, key, "reported_kg_co2e.", lo=0, hi=1e40)
            if abs(amount - Decimal(str(claimed))) > Decimal(".01"):
                finding(
                    issues,
                    "reported_kg_co2e." + key,
                    "total_mismatch",
                    float(amount),
                    claimed,
                    "Compare unrounded activity lines and avoid adding alternative Scope 2 bases.",
                )
    return result, [
        f"Year {year}. Totals include only submitted activities.",
        "",
        *[f"- {k.title()} basis · {v:,.4f} kg CO2e" for k, v in totals.items()],
        "",
        "Do not add alternative totals. Verify factor provenance and coverage manually.",
        "",
        *table(
            ["Activity", "Scope", "Basis", "Factor", "kg CO2e"],
            [
                (x["activity"], x["scope"], x["basis"], x["factor"], x["kg_co2e"])
                for x in lines[:20]
            ],
        ),
    ]


if __name__ == "__main__":
    raise SystemExit(cli(NAME, audit))
