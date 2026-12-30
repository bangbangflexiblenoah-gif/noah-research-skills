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

    def test_recovery(self):
        r = self.call()
        self.assertEqual(r["rank"], 4)
        self.assertAlmostEqual(r["parameters"]["r0_ohm"], 0.035, places=5)
        self.assertAlmostEqual(r["parameters"]["r1_ohm"], 0.05, places=5)
        self.assertAlmostEqual(r["parameters"]["tau_s"], 15, places=3)
        self.assertLess(r["holdout_rmse_v"], 1e-6)

    def test_rest(self):
        for x in self.data["samples"]:
            x.update(current_a=0, voltage_v=3.84)
        r = self.check("rank_deficient")
        self.assertIsNone(r["parameters"])
        self.assertEqual(r["rank"], 1)

    def test_constant_current(self):
        for x in self.data["samples"]:
            x.update(current_a=0.3)
        self.check("no_excitation")

    def test_duplicate_time(self):
        self.data["samples"][3]["time_s"] = 10
        self.check("time_order")

    def test_holdout_independent(self):
        self.data["samples"][-1]["voltage_v"] += 0.1
        r = self.check("holdout_error")
        self.assertLess(r["train_rmse_v"], 1e-6)
        self.assertAlmostEqual(r["holdout_rmse_v"], 0.1 / (5**0.5), places=6)

    def test_capacity(self):
        self.data["capacity_ah"] = False
        self.call(2)

    def test_soc_outside(self):
        self.data["capacity_ah"] = 0.001
        self.check("soc_out_of_range")

    def test_insufficient_train(self):
        self.data["holdout"] = 22
        self.call(2)

    def test_ocv_order(self):
        self.data["ocv_curve"][1][0] = 0
        self.call(2)

    def test_bad_samples(self):
        self.data["samples"][1]["current_a"] = True
        self.assertIsNone(self.check("invalid_field")["parameters"])

    def test_train_only(self):
        self.data["holdout"] = 0
        r = self.check("no_holdout")
        self.assertIsNone(r["holdout_rmse_v"])

    def test_initial_polarization(self):
        r = self.call()
        self.assertAlmostEqual(r["parameters"]["initial_polarization_v"], 0.012, places=5)

    def test_review_fixture(self):
        self.data = json.loads((ROOT / "examples" / "review.json").read_text(encoding="utf-8"))
        r = self.call(1, "--out", "review folder")
        self.assertIn("rank_deficient", [issue["code"] for issue in r["issues"]])

    def test_wrong_document(self):
        self.call(2, raw="[]")

    def test_jacobian_matches_finite_difference(self):
        import importlib.util

        import numpy as np

        sys.path.insert(0, str(SCRIPT.parent))
        self.addCleanup(sys.path.pop, 0)
        spec = importlib.util.spec_from_file_location("circuit", SCRIPT)
        circuit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(circuit)
        p = np.r_[np.log([0.035, 0.05, 15.0]), 0.12]
        args = (
            np.array([0.0, 0.3, 3.0, 7.0, 9.0]),
            np.array([1.0, 0.0, -0.6, 2.0, 0.0]),
            np.full(5, 3.8),
            np,
        )
        _, jac = circuit.response(p, *args)
        for j, d in enumerate(np.eye(4) * 1e-5):
            plus, _ = circuit.response(p + d, *args)
            minus, _ = circuit.response(p - d, *args)
            np.testing.assert_allclose(jac[:, j], (plus - minus) / 2e-5, rtol=1e-5, atol=1e-9)
