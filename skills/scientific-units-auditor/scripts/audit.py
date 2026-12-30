"""Strict conversions and products, with optional independent standard uncertainties."""

import math
import re

from audit_io import Invalid, cli, finding, label, mapping, number, records, table

NAME = "scientific-units-auditor"

# Each tuple is (scale, mass, length, time, temperature difference, current).
TABLE = {}


def family(dims, **scales):
    for symbol, scale in scales.items():
        TABLE[symbol] = (scale, *dims)


family((0, 0, 0, 0, 0), **{"1": 1, "%": 0.01, "ppm": 1e-6})
family((1, 0, 0, 0, 0), kg=1, g=0.001, mg=1e-6, ug=1e-9, t=1000, Mg=1000)
family((0, 1, 0, 0, 0), m=1, mm=0.001, cm=0.01, km=1000)
family((0, 2, 0, 0, 0), ha=1e4)
family((0, 3, 0, 0, 0), L=0.001, mL=1e-6)
family((0, 0, 1, 0, 0), s=1, ms=0.001, min=60, h=3600, d=86400)
family((0, 0, 0, 1, 0), delta_K=1, delta_degC=1, delta_degF=5 / 9)
family((0, 0, 0, 0, 1), A=1, mA=0.001)
family((1, 1, -2, 0, 0), N=1)
family((1, -1, -2, 0, 0), Pa=1, kPa=1000, MPa=1e6, bar=1e5)
family((1, 2, -2, 0, 0), J=1, kJ=1e3, MJ=1e6, GJ=1e9, Wh=3600, kWh=3.6e6, MWh=3.6e9, GWh=3.6e12)
family((1, 2, -3, 0, 0), W=1, kW=1e3, MW=1e6, GW=1e9)
family((1, 2, -3, 0, -1), V=1, mV=0.001)
family((1, 2, -3, 0, -2), ohm=1, mohm=0.001)
family((0, 0, 1, 0, 1), C=1, Ah=3600, mAh=3.6)
ABSOLUTE = {"K": (1, 0), "degC": (1, 273.15), "degF": (5 / 9, 459.67)}
ATOM = re.compile(r"(1|%|[a-zA-Z_]+)(?:\^(-?[1-6]))?")


def unit(text):
    scale = 1.0
    dims = [0] * 5
    terms = re.split("([*/])", text)
    if len(terms) > 15:
        raise ValueError
    for i in range(0, len(terms), 2):
        m = ATOM.fullmatch(terms[i])
        if not m or m[1] not in TABLE:
            raise ValueError
        exponent = int(m[2] or "1") * (-1 if i and terms[i - 1] == "/" else 1)
        factor, *base = TABLE[m[1]]
        scale *= factor**exponent
        for j, power in enumerate(base):
            dims[j] += power * exponent
    if not 1e-50 <= scale <= 1e50:
        raise ValueError
    return scale, dims


def convert(row, path, issues):
    identity = label(row, "id", path)
    target = label(row, "to", path)
    terms = [(row, 1, path)]
    for key, sign in (("multiply", 1), ("divide", -1)):
        if key not in row:
            continue
        if not isinstance(row[key], list) or not 1 <= len(row[key]) <= 8:
            raise Invalid(path + key, "array of 1 to 8 operands", type(row[key]).__name__)
        for i, x in enumerate(row[key]):
            p = f"{path}{key}[{i}]"
            terms.append((mapping(x, p, "value unit u"), sign, p + "."))
    if any("u" in x for x, _, _ in terms) and not all("u" in x for x, _, _ in terms):
        raise Invalid(
            path + "u",
            "supply standard uncertainties on every operand, using 0 for exact inputs",
            "incomplete",
        )

    def fail(code, expected, actual, position=path):
        finding(
            issues,
            position,
            code,
            expected,
            actual,
            "Verify units, measurement model and scale before conversion.",
        )

    dims = [0] * 5
    value = 1.0
    sigma = 0.0
    for item, sign, p in terms:
        symbol = label(item, "unit", p)
        v = number(item, "value", p)
        u = number(item, "u", p, lo=0) if "u" in item else 0
        if symbol in ABSOLUTE or target in ABSOLUTE:
            if len(terms) > 1:
                return fail("absolute_product", "standalone temperature conversion only", symbol)
            if symbol not in ABSOLUTE or target not in ABSOLUTE:
                return fail(
                    "dimension_mismatch", "absolute temperature on both sides", [symbol, target]
                )
            a, b = ABSOLUTE[symbol]
            c, d = ABSOLUTE[target]
            kelvin = (v + b) * a
            if kelvin < 0:
                return fail("absolute_zero", "temperature >= 0 K", kelvin)
            value = kelvin / c - d
            sigma = u * a / c
            break
        try:
            scale, d = unit(symbol)
        except ValueError:
            return fail("unit_syntax", "supported unit expression", symbol, p + "unit")
        dims = [a + sign * b for a, b in zip(dims, d, strict=True)]
        if sign < 0 and v == 0:
            return fail("division_zero", "nonzero divisor", 0, p + "value")
        if sign < 0 and u > 0 and u >= abs(v) / 3:
            finding(
                issues,
                p + "u",
                "unstable_ratio",
                "divisor well separated from zero",
                u,
                "Use a distribution-aware uncertainty model before relying on the linear estimate.",
                "warning",
            )
        x = v * scale
        uncertainty = u * scale
        if sign < 0:
            x = 1 / x
            uncertainty = abs(x) * u / abs(v)
        # Chain rule in absolute terms also handles a zero numerator.
        sigma = math.hypot(x * sigma, value * uncertainty)
        previous = value
        value *= x
        if (
            not math.isfinite(value)
            or (value == 0 and previous != 0 and v != 0)
            or not math.isfinite(sigma)
        ):
            raise ArithmeticError
    else:
        try:
            scale, d = unit(target)
        except ValueError:
            return fail("unit_syntax", "supported unit expression", target, path + "to")
        if d != dims:
            return fail("dimension_mismatch", dims, d, path + "to")
        if value and value / scale == 0:
            raise ArithmeticError
        value /= scale
        sigma /= scale
    if not math.isfinite(value) or not math.isfinite(sigma):
        raise ArithmeticError
    if "reported" in row:
        stated = number(row, "reported", path, lo=-1e100, hi=1e100)
        absolute = number(row, "atol", path, lo=0) if "atol" in row else 0
        if not math.isclose(value, stated, rel_tol=1e-9, abs_tol=absolute):
            fail("reported_mismatch", value, stated, path + "reported")
    return dict(
        id=identity,
        converted=value,
        unit=target,
        standard_uncertainty=sigma if "u" in row else None,
    )


def audit(doc):
    mapping(doc, "root", "checks")
    results = []
    issues = []
    seen = set()
    for i, row in enumerate(records(doc, "checks")):
        path = f"checks[{i}]."
        try:
            mapping(row, path, "id value unit u multiply divide to reported atol")
            key = label(row, "id", path)
            if key in seen:
                finding(
                    issues,
                    path + "id",
                    "duplicate",
                    "distinct id",
                    key,
                    "Choose a distinct identifier.",
                )
                continue
            seen.add(key)
            result = convert(row, path, issues)
            if result is not None:
                results.append(result)
        except Invalid as exc:
            finding(issues, *exc.details)
        except ArithmeticError:
            finding(
                issues,
                path,
                "numeric_range",
                "representable finite result",
                "out of range",
                "Rescale inputs.",
            )
    summary = [
        f"{len(results)} of {len(doc['checks'])} conversions computed.",
        "Standard uncertainties, where supplied, assume independent inputs and first-order propagation.",
        "",
    ]
    summary.extend(
        table(
            ["ID", "Converted value", "Unit", "Standard uncertainty"],
            [(v["id"], v["converted"], v["unit"], v["standard_uncertainty"]) for v in results[:20]],
        )
    )
    return dict(results=results, issues=issues), summary


if __name__ == "__main__":
    raise SystemExit(cli(NAME, audit))
