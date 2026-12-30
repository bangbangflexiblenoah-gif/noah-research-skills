"""Offline report contract shared by the three standalone distributions."""

import argparse
import csv
import hashlib
import io
import json
import math
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfoNotFoundError


def issue(items, where, code, expected, actual, action, severity="error"):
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


def rows(text, fields):
    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    names = reader.fieldnames or []
    missing = set(fields) - set(names)
    if missing or len(names) != len(set(names)) or "" in names:
        raise ValueError(f"CSV header: expected unique {fields}, got {names}. Fix names and units.")
    count = 0
    for count, row in enumerate(reader, 1):
        if None in row or None in row.values():
            raise ValueError(
                f"CSV record {count}: expected {len(names)} fields, got ragged row. Check delimiters."
            )
        yield count, row
    if not count:
        raise ValueError("CSV: expected at least one data row, got none. Check the export.")


def number(value):
    if "_" in value:
        raise ValueError("invalid number")
    n = float(value)
    if not math.isfinite(n) or (n == 0 and re.search("[1-9]", value.lower().split("e")[0])):
        raise ValueError("not finite")
    return n


def instant(value, zone=None):
    """Round-trip both folds to reject nonexistent or ambiguous wall times."""
    if not re.fullmatch(
        r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d{1,6})?)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?",
        value,
    ):
        raise ValueError("expected ISO date and time with minutes")
    dt = datetime.fromisoformat(value)
    if dt.tzinfo:
        return dt.astimezone(UTC)
    if zone is None:
        raise ValueError("naive timestamp needs an explicit zone")
    choices = {dt.replace(tzinfo=zone, fold=f).astimezone(UTC) for f in (0, 1)}
    choices = {t for t in choices if t.astimezone(zone).replace(tzinfo=None) == dt}
    if len(choices) != 1:
        raise ValueError("ambiguous wall time" if choices else "nonexistent wall time")
    return choices.pop()


def cli(name, audit, setup):
    p = argparse.ArgumentParser(description=name, allow_abbrev=False)
    p.add_argument("input", type=Path, help="UTF-8 input file")
    p.add_argument(
        "--out",
        type=Path,
        help="New directory for report.json and report.md (default: JSON on stdout)",
    )
    setup(p)
    a = p.parse_args()
    try:
        raw = a.input.read_bytes()
        result, summary = audit(raw.decode("utf-8-sig"), a)
        count = len(result["issues"])
        result.update(
            tool=name,
            version="0.1.0",
            sha256=hashlib.sha256(raw).hexdigest(),
            options={k: v for k, v in vars(a).items() if k not in ("out", "input")},
            issue_count=count,
            status="review" if count else "pass",
        )
        payload = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
        if a.out is None:
            print(payload)
        else:
            lines = [
                f"# {name}",
                "",
                *summary,
                "",
                f"Findings: {count}. First 20 below. Full detail in report.json.",
                "",
            ]
            for x in result["issues"][:20]:
                lines.append("    " + json.dumps(x, ensure_ascii=True))
            a.out.mkdir(parents=True, exist_ok=False)
            for ext, content in (("json", payload), ("md", "\n".join(lines))):
                with (a.out / f"report.{ext}").open("x", encoding="utf-8", newline="\n") as f:
                    f.write(content + "\n")
            print(
                f"{result['status']}: {count} finding(s). See report.json and report.md in the requested directory."
            )
        return int(bool(count))
    except (
        ValueError,
        OSError,
        csv.Error,
        OverflowError,
        RecursionError,
        ZoneInfoNotFoundError,
    ) as exc:
        print(
            f"{name}: {exc}. Check input format, time zone data and use a new output directory.",
            file=sys.stderr,
        )
        return 2
