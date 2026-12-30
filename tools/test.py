"""Run each distribution's test suite in a separate interpreter."""

import subprocess
import sys
from pathlib import Path

from build import NAMES

root = Path(__file__).resolve().parents[1]
failed = []
for name in NAMES:
    print(name, flush=True)
    if not list((root / "skills" / name / "tests").glob("test_*.py")):
        sys.exit(f"Missing tests for {name}")
    code = subprocess.call(
        [sys.executable, "-B", "-m", "unittest", "discover", "-v", "-s", "tests"],
        cwd=root / "skills" / name,
    )
    if code:
        failed.append(name)
if failed:
    sys.exit("Failed: " + ", ".join(failed))
