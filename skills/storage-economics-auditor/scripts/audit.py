"""Reconcile AC throughput and end-of-year project cash before discounting."""

import math
import re
from decimal import Decimal, localcontext

from audit_io import Invalid, cli, finding, label, mapping, number, records, table

NAME = "storage-economics-auditor"


def evaluate(coeff, x):
    """Polynomial in discount factor x, in increasing order of year."""
    total = Decimal(0)
    for cash in reversed(coeff):
        total = total * x + cash
    return total


def factors(coeff, left, right):
    """Partition the bounded domain at stationary points to retain tangent roots."""
    if len(coeff) < 2:
        return []
    if len(coeff) == 2:
        x = -coeff[0] / coeff[1]
        return [x] if left <= x <= right else []
    derivative = [i * c for i, c in enumerate(coeff) if i]
    edges = [left, *factors(derivative, left, right), right]
    values = []
    roots = []
    for x in edges:
        value = evaluate(coeff, x)
        scale = evaluate([abs(c) for c in coeff], x)
        if abs(value) <= Decimal("1e-32") * scale:
            roots.append(x)
            value = Decimal(0)
        values.append(value)
    for i in range(1, len(edges)):
        if values[i - 1] * values[i] >= 0:
            continue
        lo, hi = edges[i - 1], edges[i]
        for _ in range(135):
            mid = (lo + hi) / 2
            val = evaluate(coeff, mid)
            if val == 0:
                lo = hi = mid
                break
            if val * values[i - 1] > 0:
                lo = mid
            else:
                hi = mid
        roots.append((lo + hi) / 2)
    return sorted(set(roots))


def returns(flows):
    with localcontext() as ctx:
        ctx.prec = 50
        coeff = flows.copy()
        while len(coeff) > 1 and not coeff[-1]:
            coeff.pop()
        xs = factors(coeff, Decimal(1) / 11, Decimal(10))
        return sorted({float(1 / x - 1) for x in xs})


def close(a, b):
    return math.isclose(a, b, abs_tol=1e-6, rel_tol=1e-8)


def money(value):
    return Decimal(str(value))


def audit(doc):
    mapping(doc, "root", "currency capex discount_rate usable_mwh ac_power_mw round_trip years")
    currency = label(doc, "currency")
    if not re.fullmatch("[A-Z]{3}", currency):
        raise Invalid("currency", "three uppercase letters", currency)
    rate = number(doc, "discount_rate", lo=-0.9, hi=10)
    capex = money(number(doc, "capex", lo=0.01))
    capacity = number(doc, "usable_mwh", lo=1e-6, hi=1e9)
    power = number(doc, "ac_power_mw", lo=1e-6, hi=1e9)
    rte = number(doc, "round_trip", lo=1e-6, hi=1)
    issues = []
    annual = []
    flows = [-capex]
    result = dict(
        issues=issues,
        annual=annual,
        currency=currency,
        net_flows=None,
        npv=None,
        irr_candidates=None,
        irr_search_rates=[-0.9, 10],
        discount_rate=rate,
    )
    for idx, row in enumerate(records(doc, "years", 50)):
        path = f"years[{idx}]"
        try:
            mapping(
                row,
                path,
                "year cycles retention charge_mwh discharge_mwh buy_per_mwh sell_per_mwh opex other_cash net_cash",
            )

            def get(key, low=0, high=1e15, *, entry=row, prefix=path):
                return number(entry, key, prefix + ".", lo=low, hi=high)

            year = number(row, "year", path + ".", lo=1, hi=50, integer=True)
            if year != idx + 1:
                finding(
                    issues,
                    path + ".year",
                    "year_order",
                    idx + 1,
                    year,
                    "Supply each year once in chronological order.",
                )
            cycles = get("cycles", 0, 1e8)
            retention = get("retention", 1e-6, 1) if "retention" in row else 1
            charge = get("charge_mwh")
            discharge = get("discharge_mwh")
            expected = capacity * retention * cycles
            if not close(charge * rte, discharge) or (charge == 0) != (discharge == 0):
                finding(
                    issues,
                    path + ".discharge_mwh",
                    "energy_relation",
                    charge * rte,
                    discharge,
                    "Reconcile AC flows and round-trip efficiency. Check year-end state.",
                )
            if not close(expected, discharge) or (cycles == 0) != (discharge == 0):
                finding(
                    issues,
                    path + ".cycles",
                    "cycle_relation",
                    expected,
                    discharge,
                    "Reconcile discharged MWh with usable capacity, retention and equivalent cycles.",
                )
            hours = (charge + discharge) / power
            if hours > 8760 + 1e-6:
                finding(
                    issues,
                    path,
                    "hours_exceeded",
                    "at most 8760 non-overlapping hours",
                    hours,
                    "Check AC power rating and throughput in this normalized year.",
                )
            purchase = money(charge) * money(get("buy_per_mwh", -1e9, 1e9))
            income = money(discharge) * money(get("sell_per_mwh", -1e9, 1e9))
            other = money(get("other_cash", -1e15)) if "other_cash" in row else Decimal(0)
            cash = income - purchase - money(get("opex")) + other
            if "net_cash" in row:
                given = get("net_cash", -1e25, 1e25)
                if abs(cash - money(given)) > Decimal(".01"):
                    finding(
                        issues,
                        path + ".net_cash",
                        "cash_mismatch",
                        float(cash),
                        given,
                        "Check price units and costs. Discounting uses recomputed cash.",
                        "warning",
                    )
            flows.append(cash)
            annual.append(
                dict(
                    year=year,
                    operation="idle" if not charge and not discharge else "active",
                    retained_usable_mwh=capacity * retention,
                    minimum_ac_hours=hours,
                    measured_rte=discharge / charge if charge else None,
                    purchase=float(purchase),
                    sales=float(income),
                    net_cash=float(cash),
                )
            )
        except Invalid as exc:
            finding(issues, *exc.details)
    if any(x["severity"] == "error" for x in issues):
        return result, ["Valuation withheld. Check the annual energy and input findings first."]
    rates = returns(flows)
    npv = float(evaluate(flows, 1 / (1 + money(rate))))
    result.update(net_flows=[float(x) for x in flows], npv=npv, irr_candidates=rates)
    signs = [x > 0 for x in flows if x]
    changes = sum(a != b for a, b in zip(signs, signs[1:], strict=False))
    result["sign_changes"] = changes
    if changes > 1:
        finding(
            issues,
            "net_flows",
            "nonconventional",
            "one sign change for conventional flows",
            changes,
            "Inspect the NPV profile. Repeated or multiple rates are possible.",
            "warning",
        )
    if len(rates) != 1:
        finding(
            issues,
            "irr_candidates",
            "multiple_irr" if rates else "no_irr_in_range",
            "one distinct candidate in [-0.9, 10]",
            rates,
            "Do not select a return automatically. Review timing and NPV.",
            "warning",
        )
    return result, [
        f"NPV at {rate:.4%} · {currency} {npv:,.2f}",
        "",
        "Annual IRR candidates · " + (", ".join(f"{r:.6%}" for r in rates) or "none in range"),
        "",
        "Reconstructed annual cash flows. No tax, debt or dispatch model is inferred.",
        "",
        *table(
            ["Year", "State", "Minimum hours", "Purchases", "Sales", "Net"],
            [
                (
                    a["year"],
                    a["operation"],
                    a["minimum_ac_hours"],
                    a["purchase"],
                    a["sales"],
                    a["net_cash"],
                )
                for a in annual[:20]
            ],
        ),
    ]


if __name__ == "__main__":
    raise SystemExit(cli(NAME, audit))
