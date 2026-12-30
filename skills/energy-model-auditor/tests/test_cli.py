"""Exercise the installed CLI from outside its directory. All data are synthetic."""

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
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

    def test_storage_only(self):
        data = "\n".join(
            ",".join([x[0], *x[3:]]) for x in (s.split(",") for s in DATA.splitlines())
        )
        r = self.call(data, 0, DEFAULT + ["--storage-only"])
        self.assertEqual(r["checks_performed"], {"soc_mwh": 2, "balance_mw": 0})
        self.assertIsNone(r["max_abs_residual"]["balance_mw"])
        self.call(data, 2)

    def test_annual_gap_same_count(self):
        s = annual(2025, 8760).replace("2025-12-31T23:00", "2026-01-01T00:00")
        self.assertEqual(self.codes(s, 1, YEAR), {"gap"})

    def test_negative(self):
        self.assertIn("negative_soc_mwh", self.codes(DATA.replace(",1.4", ",-0.2")))

    def test_half_hour(self):
        r = self.call(DATA, 0)
        self.assertEqual(r["checks_performed"]["soc_mwh"], 2)
        self.assertLess(r["max_abs_residual"]["soc_mwh"], 1e-12)

    def test_efficiency_direction(self):
        r = self.call(DATA.replace(",1.4", ",1.58"))
        self.assertAlmostEqual(r["max_abs_residual"]["soc_mwh"], 0.18)
        self.assertEqual(r["first_violation"]["record"], 2)

    def test_power(self):
        r = self.call(DATA.replace(",5,", ",6,"))
        self.assertEqual(r["max_abs_residual"]["balance_mw"], 1)
        self.assertEqual(r["earliest_utc"], "2025-02-01T00:00:00+00:00")

    def test_duplicate_in_year(self):
        s = annual(2025, 8760).replace("01-02T00:00", "01-01T23:00")
        self.assertIn("duplicate", self.codes(s, 1, YEAR))

    def test_swapped(self):
        s = annual(2025, 8760).splitlines()
        s[20], s[21] = s[21], s[20]
        self.assertIn("order", self.codes("\n".join(s), 1, YEAR))

    def test_gap_and_no_transition_across_it(self):
        r = self.call(DATA.replace("00:30Z", "01:00Z"))
        self.assertEqual(r["issues"][0]["code"], "gap")
        self.assertEqual(r["checks_performed"]["soc_mwh"], 1)

        self.assertEqual(r["skipped_intervals"]["soc_mwh"], 1)
        self.assertTrue(r["unchecked"])
        repeated = self.call(DATA.replace("00:30Z", "00:00Z"))
        self.assertEqual(repeated["skipped_intervals"], {"balance_mw": 0, "soc_mwh": 1})

    def test_calendar(self):
        self.call(annual(2025, 8760), 0, YEAR)

    def test_leap(self):
        self.call(annual(2024, 8784), 0, YEAR[:-1] + ["2024"])

    def test_short(self):
        self.assertIn("year_length", self.codes(DATA, 1, YEAR))

    def test_missing_efficiency(self):
        r = self.call(DATA, 1, DEFAULT[:-2])
        self.assertIsNone(r["max_abs_residual"]["soc_mwh"])
        self.assertTrue(r["unchecked"])

    def test_nonfinite_and_limits(self):
        codes = self.codes(DATA.replace(",5,", ",inf,").replace(",1.9", ",3"))
        self.assertTrue({"invalid_generation_mw", "soc_upper"}.issubset(codes))

    def test_synchronous(self):
        r = self.call(DATA.replace(",2,0,1.9", ",2,1,1.9"))
        self.assertIn("warning", [x["severity"] for x in r["issues"]])

    def test_tolerance(self):
        self.call(DATA.replace(",5,", ",5.0000012,"), 0)
        self.assertIn(
            "balance_mw",
            self.codes(DATA.replace(",5,", ",5.0000012,"), 1, DEFAULT + ["--rtol", "0"]),
        )

    def test_zero_efficiency(self):
        self.call(DATA, 2, DEFAULT[:-1] + ["0"])

    def test_time_zone_required(self):
        self.assertIn("timestamp", self.codes(DATA.replace("Z", "")))


def annual(y, n):
    t = datetime(y, 1, 1, tzinfo=UTC)
    return (
        DATA.splitlines()[0]
        + "\n"
        + "\n".join(f"{(t + timedelta(hours=i)).isoformat()},3,3,0,0,1" for i in range(n))
    )


SAMPLE = ROOT / "examples/synthetic.csv"
DATA = SAMPLE.read_text(encoding="utf8")
DEFAULT = "--minutes 30 --initial 1 --capacity 2 --eta-charge 0.9 --eta-discharge 0.8".split()
YEAR = ["--minutes", "60", *DEFAULT[2:], "--year", "2025"]
