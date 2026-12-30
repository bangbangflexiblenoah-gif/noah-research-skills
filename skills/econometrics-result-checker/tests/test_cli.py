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

    def test_inference(self):
        r = self.call()
        a, b = r["results"]
        self.assertAlmostEqual(a["p_value"], 0.002766709, places=7)
        self.assertAlmostEqual(b["ci"][1], 0.4 + 0.2 * 4.302653, places=5)

    def test_zero_printed(self):
        self.data["estimates"][0].update(coefficient="0.001", se="0.000")
        r = self.check("rounded_zero")
        self.assertIsNone(r["results"][0]["p_value"])

    def test_confirmed_zero(self):
        self.data["estimates"][0].update(se="0.000", precision="exact")
        self.check("invalid_se")

    def test_wrong_stars(self):
        self.data["estimates"][1]["stars"] = "***"
        self.check("stars_mismatch")

    def test_near_border(self):
        self.data["estimates"][1].update(
            coefficient="1.96", se="1.00", df=1000, stars="**", p="0.05"
        )
        self.check("rounding_border")

    def test_wrong_p(self):
        self.data["estimates"][0]["p"] = "0.5"
        self.check("p_mismatch")

    def test_invalid_df(self):
        self.data["estimates"][0]["df"] = 0
        self.assertEqual(len(self.check("invalid_field")["results"]), 1)

    def test_non_text(self):
        self.data["estimates"][0]["se"] = 0.001
        self.check("invalid_field")

    def test_duplicate(self):
        self.data["estimates"][1]["id"] = "treatment"
        self.check("duplicate")

    def test_sign_symmetry(self):
        self.data["estimates"][0]["coefficient"] = "-0.0012"
        self.assertAlmostEqual(self.call()["results"][0]["t"], -3)

    def test_negative_se(self):
        self.data["estimates"][0]["se"] = "-0.2"
        self.check("invalid_se")

    def test_thresholds(self):
        self.data["estimates"][0].update(
            coefficient="0", se="1", stars="", p="1.0", precision="exact"
        )
        self.assertEqual(self.call()["results"][0]["p_value"], 1)

    def test_review_fixture(self):
        self.data = json.loads((ROOT / "examples" / "review.json").read_text(encoding="utf-8"))
        r = self.call(1, "--out", "review folder")
        self.assertIn("rounded_zero", [issue["code"] for issue in r["issues"]])

    def test_wrong_document(self):
        self.call(2, raw="[]")

    def test_rounding_model(self):
        self.data["estimates"][0].update(coefficient="0.040", se="0.020", p="0.046", stars="**")
        r = self.call()
        self.assertEqual(r["results"][0]["joint_stars"], ["**"])
        self.assertEqual(r["results"][0]["possible_stars"], ["**", "*"])
