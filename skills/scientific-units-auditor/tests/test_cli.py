"""End-to-end tests. Each case runs the standalone CLI outside its folder."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "audit.py"
EXAMPLE = ROOT / "examples" / "synthetic.json"


class Cli(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)
        self.path = self.cwd / "输入 data.json"
        self.data = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def call(self, code=0, *args, raw=None):
        before = raw if raw is not None else json.dumps(self.data, ensure_ascii=False)
        self.path.write_text(before, encoding="utf-8")
        p = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(self.path), *args],
            text=True,
            encoding="utf-8",
            capture_output=True,
            cwd=self.cwd,
            timeout=60,
        )
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)
        self.assertNotIn("Traceback", p.stderr)
        self.assertEqual(p.returncode, code, (p.stderr, p.stdout[:1200]))
        if code == 2:
            self.assertTrue(p.stderr.strip())
            self.assertIn(ROOT.name + ":", p.stderr)
            return p.stderr
        if "--out" in args:
            folder = self.cwd / args[args.index("--out") + 1]
            self.assertIn(ROOT.name, (folder / "report.md").read_text(encoding="utf-8"))
            out = json.loads((folder / "report.json").read_text(encoding="utf-8"))
        else:
            out = json.loads(p.stdout)
        self.assertEqual(out["tool"], ROOT.name)
        self.assertEqual(out["status"], "review" if code else "pass")
        self.assertEqual(len(out["sha256"]), 64)
        if code:
            self.assertGreater(len(out["issues"]), 0)
            for x in out["issues"]:
                self.assertTrue(
                    set(("where", "actual", "expected", "action", "code", "severity")) <= x.keys()
                )
        return out

    def check(self, code):
        r = self.call(1)
        self.assertIn(code, [i["code"] for i in r["issues"]])
        return r

    def test_report_collision(self):
        r = self.call(0, "--out", "new folder")
        self.assertFalse(r["issues"])
        old = self.cwd / "new folder" / "report.json"
        before = old.read_bytes()
        self.call(2, "--out", "new folder")
        self.assertEqual(old.read_bytes(), before)

    def test_json_duplicate_key(self):
        self.assertIn("duplicate", self.call(2, raw='{"v":1,"v":2}'))

    def test_malformed(self):
        self.call(2, raw='{"n":')

    def test_invalid_nonfinite(self):
        self.call(2, raw='{"input":NaN}')

    def one(self, **updates):
        self.data["checks"] = [{"id": "case", "value": 1, "unit": "kWh", "to": "MJ", **updates}]

    def test_hand_checks(self):
        r = self.call()["results"]
        for row, n in zip(r, [1000, 0.6, 298.15, 5], strict=True):
            self.assertAlmostEqual(row["converted"], n)

    def test_power_energy(self):
        self.one(unit="kW", to="kWh")
        self.check("dimension_mismatch")

    def test_products(self):
        self.one(unit="kg*m^2/s^2", to="J")
        self.assertEqual(self.call()["results"][0]["converted"], 1)

    def test_wrong_scale(self):
        self.one(unit="mg", to="kg", reported=0.001)
        self.check("reported_mismatch")

    def test_unsafe(self):
        self.one(unit="2**5")
        self.check("unit_syntax")

    def test_below_zero(self):
        self.one(unit="degC", value=-274, to="K")
        self.check("absolute_zero")

    def test_affine(self):
        self.one(unit="degC", to="degF", value=0)
        self.assertAlmostEqual(self.call()["results"][0]["converted"], 32)

    def test_difference(self):
        self.one(unit="delta_degF", value=9, to="delta_K")
        self.assertAlmostEqual(self.call()["results"][0]["converted"], 5)

    def test_temp_product(self):
        self.one(unit="degC", multiply=[{"value": 3, "unit": "s"}])
        self.check("absolute_product")

    def test_temperature_mismatch(self):
        self.one(unit="K", to="delta_K")
        self.check("dimension_mismatch")

    def test_percent(self):
        self.one(unit="%", value=93, to="1")
        self.assertAlmostEqual(self.call()["results"][0]["converted"], 0.93)

    def test_zero_divisor(self):
        self.one(divide=[{"value": 0, "unit": "h"}])
        self.check("division_zero")

    def test_bad_item_continues(self):
        self.data["checks"][0]["multiply"] = [0]
        self.assertEqual(len(self.check("invalid_field")["results"]), 3)

    def test_uncertainty(self):
        self.one(
            value=2, unit="kW", u=0.1, multiply=[{"unit": "h", "value": 3, "u": 0.2}], to="kWh"
        )
        self.assertAlmostEqual(self.call()["results"][0]["standard_uncertainty"], 0.5)

    def test_zero_uncertainty_gradient(self):
        self.one(
            value=0, unit="kW", u=0.1, multiply=[{"unit": "h", "value": 3, "u": 0.2}], to="kWh"
        )
        self.assertAlmostEqual(self.call()["results"][0]["standard_uncertainty"], 0.3)

    def test_review_fixture(self):
        self.data = json.loads((ROOT / "examples" / "review.json").read_text(encoding="utf-8"))
        r = self.call(1, "--out", "review folder")
        self.assertIn("reported_mismatch", [issue["code"] for issue in r["issues"]])

    def test_wrong_document(self):
        self.call(2, raw="[]")

    def test_density_reference(self):
        self.one(value=600, unit="kg/m^3", to="g/cm^3")
        rho = self.call()["results"][0]["converted"]
        self.assertEqual(round(0.0673 * (rho * 30**2 * 25) ** 0.976), 723)

    def test_temperature_uncertainty(self):
        self.one(value=68, unit="degF", to="degC", u=1.8)
        result = self.call()["results"][0]
        self.assertAlmostEqual(result["standard_uncertainty"], 1)
        self.assertAlmostEqual(result["converted"], 20)
