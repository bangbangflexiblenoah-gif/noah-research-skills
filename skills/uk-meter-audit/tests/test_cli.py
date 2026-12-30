"""Exercise the installed CLI from outside its directory. All data are synthetic."""

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit.py"


class Checks(unittest.TestCase):
    def call(self, content, code=1, options=None):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "试验 file"
            src.write_text(content, encoding="utf8")
            args = DEFAULT if options is None else options
            cmd = [sys.executable, "-B", str(SCRIPT), str(src), *args]
            proc = subprocess.run(
                cmd, cwd=tmp, text=True, capture_output=True, encoding="utf8", errors="replace"
            )
            self.assertEqual(proc.returncode, code, (proc.stderr, proc.stdout[:500]))
            self.assertEqual(src.read_text(encoding="utf8"), content)
            if code == 2:
                self.assertNotIn("Traceback", proc.stderr)
                self.assertTrue(proc.stderr)
                return
            return json.loads(proc.stdout)

    def test_reports_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report"
            cmd = [sys.executable, "-B", str(SCRIPT), str(SAMPLE), *DEFAULT, "--out", str(out)]
            result = subprocess.run(cmd, cwd=tmp, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = (out / "report.json").read_bytes()
            self.assertEqual(json.loads(data)["status"], "pass")
            self.assertIn("Findings:", (out / "report.md").read_text(encoding="utf8"))
            self.assertEqual(subprocess.run(cmd, cwd=tmp, capture_output=True).returncode, 2)
            self.assertEqual(data, (out / "report.json").read_bytes())

    def test_bad_input(self):
        self.call("wrong format", 2)

    def codes(self, *args):
        return {x["code"] for x in self.call(*args)["issues"]}

    def test_underflow_cannot_create_zero(self):
        m = meter(self.call(HEADER + grid(47) + grid(1, 47, value="1e-500")))
        self.assertEqual(m["longest_zero_days"], 0)
        self.assertEqual(m["valid"], 47)

    def test_repeated_wall_clock_explicit_offsets(self):
        s = HEADER + "A,2025-10-26T01:00+01:00,1\nA,2025-10-26T01:00+00:00,1\n"
        self.assertEqual(meter(self.call(s))["valid"], 2)

    def test_ids_and_independence(self):
        r = self.call(HEADER + grid(48) + grid(48, key="1", value="2"))
        self.assertEqual(
            [(m["meter_id"], m["longest_zero_days"]) for m in r["meters"]], [("001", 1), ("1", 0)]
        )

    def test_full_week(self):
        self.assertEqual(meter(self.call(HEADER + grid(336)))["longest_zero_days"], 7)

    def test_partial(self):
        self.assertEqual(meter(self.call(HEADER + grid(242, 47)))["longest_zero_days"], 5)

    def test_whole_missing_day(self):
        m = meter(self.call(HEADER + grid(48) + grid(48, 96)))
        self.assertEqual(m["longest_zero_days"], 1)
        self.assertEqual(m["days"][1]["missing_ratio"], 1)

    def test_duplicate_gap(self):
        m = meter(self.call(HEADER + grid(47) + grid(1)))
        self.assertEqual(m["valid"], 47)
        self.assertEqual(m["longest_zero_days"], 0)
        self.assertAlmostEqual(m["missing_ratio"], 1 / 48)

    def test_conflict(self):
        r = self.call(HEADER + grid(48) + grid(1, value="2"))
        self.assertIn("conflict", [x["code"] for x in r["issues"]])
        self.assertEqual(meter(r)["valid"], 47)

    def test_off_grid(self):
        self.assertIn("off_grid", self.codes(HEADER + grid(1).replace(":00:00+", ":15:00+")))

    def test_nonfinite_blank(self):
        m = meter(self.call(HEADER + grid(1, value="inf") + grid(1, 1, value="") + grid(46, 2)))
        self.assertEqual(m["valid"], 46)
        self.assertEqual(m["longest_zero_days"], 0)

    def test_spring(self):
        self.assertEqual(meter(self.call(SAMPLE.read_text(), 0))["expected"], 46)

    def test_autumn(self):
        m = meter(self.call(HEADER + grid(50, start="2025-10-25T23:00+00:00", value="1"), 0))
        self.assertEqual(m["valid"], 50)
        self.assertEqual(m["expected"], 50)

    def test_ordinary(self):
        self.assertEqual(meter(self.call(HEADER + grid(48, value="1"), 0))["expected"], 48)

    def test_naive(self):
        s = HEADER + grid(48, value="1").replace("+00:00", "")
        self.assertIn("timestamp", self.codes(s))
        self.call(s, 0, ["--naive-zone", "UTC"])

    def test_dst_folds(self):
        for day, detail in [("10-26", "ambiguous"), ("03-30", "nonexistent")]:
            r = self.call(HEADER + f"1,2025-{day}T01:30,1", 1, ["--naive-zone", "Europe/London"])
            self.assertIn(detail, r["issues"][0]["action"])


def meter(r):
    return r["meters"][0]


def grid(count, offset=0, key="001", value="0", start="2025-01-01T00:00+00:00"):
    t = datetime.fromisoformat(start)
    return "".join(
        f"{key},{(t + timedelta(minutes=i * 30)).isoformat()},{value}\n"
        for i in range(offset, offset + count)
    )


SAMPLE = ROOT / "examples/synthetic.csv"
DEFAULT = []
HEADER = "meter_id,timestamp,kwh\n"
