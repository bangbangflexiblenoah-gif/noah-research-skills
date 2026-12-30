"""End-to-end tests. Each case runs the standalone CLI outside its folder."""

import copy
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

    def test_alternative_totals(self):
        r = self.call()
        self.assertEqual(r["totals_kg_co2e"], {"location": 720, "market": 470})
        self.assertAlmostEqual(r["intensity"]["location"], 7.2)

    def test_duplicate(self):
        self.data["activities"].append(copy.deepcopy(self.data["activities"][0]))
        self.assertIsNone(self.check("duplicate")["totals_kg_co2e"])

    def test_same_factors(self):
        self.data["activities"][1]["factors"] = ["grid", "grid"]
        self.check("scope2_basis")

    def test_no_double(self):
        self.data["activities"][0]["factors"].append("freight")
        self.check("factor_mix")

    def test_incomplete(self):
        self.data["activities"][1]["factors"] = ["grid"]
        self.check("scope2_basis")

    def test_unmatched(self):
        self.data["activities"][0]["factors"] = ["other"]
        self.check("unknown_factor")

    def test_bad_units(self):
        self.data["activities"][1]["unit"] = "kW"
        self.check("unit_mismatch")

    def test_zero_quantity(self):
        self.data["functional_unit"]["quantity"] = 0
        self.call(2)

    def test_negative_activity(self):
        self.data["activities"][0]["quantity"] = -1
        self.check("invalid_field")

    def test_provenance(self):
        self.data["factors"][1]["source"] = ""
        self.check("invalid_field")

    def test_factor_year(self):
        self.data["factors"][0]["year"] = 2023
        self.check("factor_year")

    def test_overclaim(self):
        self.data["reported_kg_co2e"]["location"] = 770
        self.check("total_mismatch")

    def test_duplicate_factor(self):
        self.data["factors"].append(copy.deepcopy(self.data["factors"][0]))
        self.check("duplicate")

    def test_single_basis(self):
        self.data["scope2"] = "location"
        self.data["activities"][1]["factors"] = ["grid"]
        self.data["reported_kg_co2e"] = {"location": 720}
        self.assertEqual(self.call()["totals_kg_co2e"], {"location": 720})

    def test_review_fixture(self):
        self.data = json.loads((ROOT / "examples" / "review.json").read_text(encoding="utf-8"))
        r = self.call(1, "--out", "review folder")
        self.assertIn("total_mismatch", [issue["code"] for issue in r["issues"]])

    def test_wrong_document(self):
        self.call(2, raw="[]")

    def test_megajoules(self):
        self.data["activities"][0].update(quantity=7200, unit="MJ")
        self.assertAlmostEqual(self.call()["totals_kg_co2e"]["market"], 470)

    def test_zero_emission_factor(self):
        self.data["factors"][2]["kg_co2e"] = 0
        self.data["reported_kg_co2e"]["market"] = 420
        self.assertEqual(self.call()["totals_kg_co2e"]["market"], 420)
