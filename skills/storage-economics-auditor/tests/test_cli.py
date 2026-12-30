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

    def test_annual_arithmetic(self):
        r = self.call()
        self.assertAlmostEqual(r["npv"], -100 + 60 / 1.1 + 60 / 1.21)
        self.assertAlmostEqual(r["irr_candidates"][0], 0.13066238629)
        self.assertEqual(r["net_flows"], [-100, 60, 60])

    def test_negative_cycles(self):
        self.data["years"][1]["cycles"] = -1
        self.assertIsNone(self.check("invalid_field")["npv"])

    def test_bad_second_year(self):
        self.data["years"][1]["discharge_mwh"] = 3
        r = self.check("energy_relation")
        self.assertIn("years[1]", r["issues"][0]["where"])
        self.assertIsNone(r["npv"])

    def test_idle_year(self):
        self.data["years"][1].update(cycles=0, charge_mwh=0, discharge_mwh=0, opex=0, net_cash=0)
        self.assertEqual(self.call()["annual"][1]["operation"], "idle")

    def test_malformed_year(self):
        self.data["years"][0] = True
        self.assertIsNone(self.check("invalid_field")["npv"])

    def test_efficiency_units(self):
        self.data["round_trip"] = 90
        self.call(2)

    def test_power_limit(self):
        self.data["ac_power_mw"] = 0.0001
        self.check("hours_exceeded")

    def test_skipped_year(self):
        self.data["years"][1]["year"] = 3
        self.check("year_order")

    def test_reconciliation(self):
        self.data["years"][0]["net_cash"] = 65
        self.assertEqual(self.check("cash_mismatch")["net_flows"][1], 60)

    def flows(self, first, last):
        for y, f in zip(self.data["years"], [first, last], strict=True):
            y.update(other_cash=f - 60, net_cash=f)

    def test_multiple(self):
        self.flows(230, -132)
        r = self.check("multiple_irr")
        self.assertEqual(len(r["irr_candidates"]), 2)
        for got, want in zip(r["irr_candidates"], [0.1, 0.2], strict=True):
            self.assertAlmostEqual(got, want)

    def test_tangent(self):
        self.flows(220, -121)
        self.assertAlmostEqual(self.check("nonconventional")["irr_candidates"][0], 0.1)

    def test_no_irr(self):
        self.flows(-1, -4)
        self.check("no_irr_in_range")

    def test_degradation(self):
        self.data["years"][1].update(retention=0.8, charge_mwh=2, discharge_mwh=1.6, net_cash=46)
        self.assertAlmostEqual(self.call()["net_flows"][2], 46)

    def test_idle_with_cost(self):
        self.data["years"][1].update(cycles=0, charge_mwh=0, discharge_mwh=0, net_cash=-10)
        r = self.check("nonconventional")
        self.assertEqual(r["annual"][1]["operation"], "idle")
        self.assertIsNotNone(r["npv"])

    def test_review_fixture(self):
        self.data = json.loads((ROOT / "examples" / "review.json").read_text(encoding="utf-8"))
        r = self.call(1, "--out", "review folder")
        self.assertIn("energy_relation", [issue["code"] for issue in r["issues"]])

    def test_wrong_document(self):
        self.call(2, raw="[]")

    def test_single_repeated_year_index(self):
        self.data["years"][1]["year"] = 1
        self.check("year_order")

    def test_irr_at_boundary(self):
        self.flows(1100, 0)
        self.assertEqual(self.call()["irr_candidates"], [10.0])
