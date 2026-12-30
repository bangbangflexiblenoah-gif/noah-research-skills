"""Shared v0.2.0 JSON contract, vendored so this folder runs on its own."""

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r} (keep one occurrence)")
        result[key] = value
    return result


def bad_constant(value):
    raise ValueError(f"{value} is not a finite JSON number")


def real(value):
    result = float(value)
    if not math.isfinite(result) or (
        result == 0 and re.search("[1-9]", value.lower().split("e")[0])
    ):
        bad_constant(value)
    return result


def finding(items, where, code, expected, actual, action, severity="error"):
    items.append(
        dict(
            where=where,
            code=code,
            expected=expected,
            actual=actual,
            action=action,
            severity=severity,
        )
    )


class Invalid(ValueError):
    def __init__(self, where, expected, actual):
        self.details = (
            where,
            "invalid_field",
            expected,
            actual,
            "Correct this field and rerun the audit.",
        )
        super().__init__(f"{where} expected {expected}, got {actual!r}. Correct this field.")


def mapping(value, path, allowed=None):
    if not isinstance(value, dict):
        raise Invalid(path, "JSON object", type(value).__name__)
    if allowed is not None:
        extra = set(value) - set(allowed.split())
        if extra:
            raise Invalid(path, "only these keys: " + allowed, sorted(extra))
    return value


def records(doc, key, limit=10000):
    values = doc.get(key)
    if not isinstance(values, list) or not 1 <= len(values) <= limit:
        raise Invalid(
            key,
            f"array of 1 to {limit} entries",
            len(values) if isinstance(values, list) else type(values).__name__,
        )
    return values


def label(row, key, path="", maxlen=160):
    v = row.get(key)
    if (
        not isinstance(v, str)
        or not v.strip()
        or v.strip() != v
        or len(v) > maxlen
        or not v.isprintable()
    ):
        raise Invalid(f"{path}{key}", f"trimmed nonempty text up to {maxlen} characters", v)
    return v


def number(row, key, path="", lo=-1e15, hi=1e15, *, positive=False, integer=False):
    x = row.get(key)
    if (
        type(x) not in (int, float)
        or (integer and type(x) is not int)
        or not lo <= x <= hi
        or (positive and x <= 0)
    ):
        rule = "integer" if integer else "number"
        raise Invalid(path + key, f"{rule} in [{lo}, {hi}]" + (" and > 0" if positive else ""), x)
    return x


def cell(x):
    """Keep each value in a single Markdown table cell, including literal markup."""
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:.8g}"
    raw = str(x) if isinstance(x, (int, str)) else json.dumps(x, ensure_ascii=True)
    # Numeric character references avoid injecting links, HTML or table syntax.
    return "".join(ch if ch.isalnum() or ch in " .,-+/" else f"&#{ord(ch)};" for ch in raw)


def table(headers, rows):
    def line(values):
        return "| " + " | ".join(cell(x) for x in values) + " |"

    return [line(headers), line(["---"] * len(headers)), *(line(row) for row in rows)]


def cli(name, audit):
    parser = argparse.ArgumentParser(description=name, allow_abbrev=False)
    parser.add_argument("input", type=Path, help="Local UTF-8 JSON document")
    parser.add_argument(
        "--out",
        type=Path,
        help="New directory for report.json and report.md. Default: JSON on stdout.",
    )
    args = parser.parse_args()
    try:
        raw = args.input.read_bytes()
        data = json.loads(
            raw.decode("utf-8-sig"),
            object_pairs_hook=unique,
            parse_constant=bad_constant,
            parse_float=real,
        )
        mapping(data, "root")
        result, summary = audit(data)
        issues = result["issues"]
        status = "review" if issues else "pass"
        digest = hashlib.sha256(raw).hexdigest()
        result.update(
            tool=name, version="0.2.0", sha256=digest, status=status, issue_count=len(issues)
        )
        payload = json.dumps(result, allow_nan=False, ensure_ascii=True, indent=2)
        if args.out is None:
            print(payload)
        else:
            lines = [
                f"# {name}",
                "",
                "**" + status.upper() + f"** · {len(issues)} finding(s)",
                "",
                *summary,
                "",
                f"Input SHA-256 · {digest}",
                "",
                "## Findings",
                "",
            ]
            if issues:
                lines.extend(
                    table(
                        ["Location", "Check", "Expected", "Observed", "Action"],
                        [
                            (x["where"], x["code"], x["expected"], x["actual"], x["action"])
                            for x in issues[:20]
                        ],
                    )
                )
            else:
                lines.append("No findings within the requested scope.")
            lines.extend(
                [
                    "",
                    "Tables show up to 20 records. See report.json for full precision and all findings.",
                ]
            )
            args.out.mkdir(parents=True, exist_ok=False)
            for ext, text in (("json", payload), ("md", "\n".join(lines))):
                with (args.out / f"report.{ext}").open(
                    "x", encoding="utf-8", newline="\n"
                ) as handle:
                    handle.write(text + "\n")
            print(f"{status} ({len(issues)} findings). Open report.md and report.json.")
        return int(bool(issues))
    except (OSError, ValueError, ArithmeticError, RecursionError) as exc:
        print(
            f"{name}: {exc}. Check the input, dependencies and output path. Use a new output directory.",
            file=sys.stderr,
        )
        return 2
