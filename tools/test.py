"""Run each distribution's test suite in a separate interpreter."""

import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
failed = []
for name in ["energy-model-auditor", "uk-meter-audit", "research-evidence-checker"]:
    print(name, flush=True)
    code = subprocess.call(
        [sys.executable, "-B", "-m", "unittest", "discover", "-v", "-s", "tests"],
        cwd=root / "skills" / name,
    )
    if code:
        failed.append(name)
if failed:
    sys.exit("Failed: " + ", ".join(failed))
