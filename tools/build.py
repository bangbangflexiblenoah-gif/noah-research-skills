"""Build from an explicit allow-list. No Git metadata or working files enter a ZIP."""

import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NEW = [
    "storage-economics-auditor",
    "forecast-uncertainty-auditor",
    "scientific-units-auditor",
    "battery-parameter-auditor",
    "econometrics-result-checker",
    "carbon-inventory-auditor",
]
NAMES = ["energy-model-auditor", "uk-meter-audit", "research-evidence-checker", *NEW]
BASE = [
    "README.md",
    "README.zh-CN.md",
    "SKILL.md",
    "agents/openai.yaml",
    "references/method.md",
    "scripts/audit.py",
    "scripts/audit_io.py",
    "tests/test_cli.py",
]


def build(out):
    out.mkdir(parents=True, exist_ok=False)
    lines = []
    for name in NAMES:
        dest = out / (name + ".zip")
        folder = ROOT / "skills" / name
        suffix = "csv" if name in ("energy-model-auditor", "uk-meter-audit") else "json"
        files = {item: folder / item for item in [*BASE, f"examples/synthetic.{suffix}"]}
        if name in NEW:
            files["examples/review.json"] = folder / "examples/review.json"
        if name in ("uk-meter-audit", "battery-parameter-auditor", "econometrics-result-checker"):
            files["requirements.txt"] = folder / "requirements.txt"
        for legal in ("LICENSE", "SOURCES.md"):
            files[legal] = folder / legal
        with ZipFile(dest, "x") as z:
            for rel, path in sorted(files.items()):
                if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
                    raise ValueError(f"Unexpected path {path}")
                info = ZipInfo(f"{name}/{rel}", (2026, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, path.read_bytes().replace(b"\r\n", b"\n"))
        lines.append(f"{sha256(dest.read_bytes()).hexdigest()}  {dest.name}")
    (out / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path, help="New output directory")
    build(p.parse_args().output)
