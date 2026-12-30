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

    def test_warmup_and_width(self):
        r = self.call()
        s = r["groups"][0]
        self.assertEqual(s["scored"], 2)
        self.assertEqual(s["provided"]["coverage"], 1)
        self.assertEqual(s["provided"]["mean_width"], 6)
        self.assertEqual(s["rolling"]["coverage"], 1)
        self.assertEqual(r["rows"][4]["radius"], 3)
        self.assertIsNone(r["rows"][3]["radius"])

    def test_impossible_rank(self):
        self.data["coverage"] = 0.95
        r = self.check("insufficient_window")
        self.assertEqual(r["groups"][0]["scored"], 0)
        self.assertIsNone(r["groups"][0]["rolling"]["coverage"])

    def test_target_beyond_issue(self):
        self.data["forecasts"][0]["target"] = "2026-03-01T00:00Z"
        self.check("time_order")

    def test_delay_no_leakage(self):
        self.data["forecasts"][0].update(available="2026-03-01T05:00Z", actual=110)
        r = self.call()
        self.assertIsNone(r["rows"][4]["radius"])
        self.assertEqual(r["rows"][5]["radius"], 100)

    def test_cross_series(self):
        self.data["forecasts"][-1]["series"] = "1"
        r = self.check("no_calibration")
        self.assertEqual(len(r["groups"]), 2)

    def test_different_leads(self):
        self.data["forecasts"][-1].update(target="2026-03-01T07:00Z", available="2026-03-01T07:00Z")
        self.assertEqual(len(self.check("no_calibration")["groups"]), 2)

    def test_clock(self):
        self.data["forecasts"][0]["issued"] = "2026-03-01T00:00"
        self.check("invalid_field")

    def test_reversal(self):
        self.data["forecasts"][2]["lower"] = 15
        self.check("interval_order")

    def test_duplicate_same_instant(self):
        row = copy.deepcopy(self.data["forecasts"][0])
        row["issued"] = "2026-03-01T01:00+01:00"
        self.data["forecasts"].append(row)
        r = self.check("duplicate")
        self.assertEqual(r["excluded"], 2)

    def test_bad_order(self):
        self.data["forecasts"].reverse()
        self.check("issue_order")

    def test_external_misses(self):
        for row in self.data["forecasts"]:
            row.update(lower=8, upper=9)
        self.check("below_target")

    def test_no_intervals(self):
        for row in self.data["forecasts"]:
            del row["lower"], row["upper"]
        self.assertIsNone(self.call()["groups"][0]["provided"]["coverage"])

    def test_equal_ranks(self):
        self.data["coverage"] = 0.7
        for k in range(6, 11):
            row = copy.deepcopy(self.data["forecasts"][0])
            row.update(
                issued=f"2026-03-01T{k:02}:00Z",
                target=f"2026-03-01T{k + 1:02}:00Z",
                available=f"2026-03-01T{k + 1:02}:00Z",
            )
            self.data["forecasts"].append(row)
        self.assertEqual(self.call()["rows"][9]["rank"], 7)

    def test_review_fixture(self):
        self.data = json.loads((ROOT / "examples" / "review.json").read_text(encoding="utf-8"))
        r = self.call(1, "--out", "review folder")
        self.assertIn("insufficient_window", [issue["code"] for issue in r["issues"]])

    def test_wrong_document(self):
        self.call(2, raw="[]")

    def test_unreleased_actual(self):
        self.data["forecasts"][0]["available"] = "2026-03-01T00:30Z"
        self.check("time_order")

    def test_rolling_expiry(self):
        self.data["window"] = 4
        self.data["forecasts"][0]["actual"] = 40
        r = self.call()
        self.assertEqual([r["rows"][i]["radius"] for i in (4, 5)], [30, 3])
