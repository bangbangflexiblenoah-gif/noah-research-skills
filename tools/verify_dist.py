"""Rebuild from the checkout, then exercise each archive's examples in isolation."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build import NAMES, NEW, build


def run(folder, example):
    expected = 1 if example == "review" else 0
    suffix = "csv" if folder.name in ("uk-meter-audit", "energy-model-auditor") else "json"
    command = [sys.executable, "-B", "scripts/audit.py", f"examples/{example}.{suffix}"]
    if folder.name == "energy-model-auditor":
        command.extend(
            [
                "--minutes",
                "30",
                "--initial",
                "1",
                "--capacity",
                "2",
                "--eta-charge",
                "0.9",
                "--eta-discharge",
                "0.8",
            ]
        )
    command.extend(["--out", example])
    proc = subprocess.run(
        command, cwd=folder, capture_output=True, text=True, timeout=90, check=False
    )
    if proc.returncode != expected:
        raise RuntimeError(f"{folder.name}/{example} returned {proc.returncode}. {proc.stderr}")
    report = json.loads((folder / example / "report.json").read_text(encoding="utf-8"))
    if report["tool"] != folder.name or bool(report["issues"]) != bool(expected):
        raise ValueError(f"{folder.name}/{example} inconsistent result")
    if not (folder / example / "report.md").stat().st_size:
        raise ValueError("Missing Markdown summary")


def verify(dist):
    with TemporaryDirectory() as workspace:
        rebuilt = Path(workspace) / "rebuilt"
        build(rebuilt)
        for expected in rebuilt.iterdir():
            if expected.read_bytes() != (dist / expected.name).read_bytes():
                raise ValueError(f"{expected.name} differs from this checkout")
        if set(dist.glob("*.zip")) != {dist / (n + ".zip") for n in NAMES}:
            raise ValueError("Unexpected archive set")
        for name in NAMES:
            with TemporaryDirectory(dir=workspace) as project:
                target = Path(project) / ".agents" / "skills"
                # Use only the byte-identical rebuild from the trusted checkout.
                with ZipFile(rebuilt / (name + ".zip")) as archive:
                    archive.extractall(target)
                run(target / name, "synthetic")
                if name in NEW:
                    run(target / name, "review")
                print(f"{name} OK", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    verify(parser.parse_args().dist)
