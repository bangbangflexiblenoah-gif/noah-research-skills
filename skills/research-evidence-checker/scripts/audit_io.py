"""Offline report contract shared by the three standalone distributions."""

import argparse
import csv
import hashlib
import json
import sys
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
