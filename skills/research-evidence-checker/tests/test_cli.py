"""Exercise the installed CLI from outside its directory. All data are synthetic."""

import json
import subprocess
import sys
import tempfile
import unittest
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

    def test_repeated_json_key(self):
        self.call('[{"id":"first","id":"last"}]', 2)

    def record(self, code=1, **kw):
        return self.call(json.dumps([{**BASE, **kw}]), code)["records"][0]

    def test_host(self):
        self.assertFalse(self.record(source_url="https://:8000")["url_syntax"])

    def test_port(self):
        for port in ("abc", "99999", ""):
            self.assertFalse(self.record(source_url="https://x.invalid:" + port)["url_syntax"])

    def test_batch_ipv6(self):
        r = self.call(
            json.dumps([None, dict(BASE, id="2", doi=None, source_url="https://[::"), BASE])
        )
        self.assertEqual(r["records"][2]["quote_match"], "exact")
        self.assertIn("$[1].source_url", [x["where"] for x in r["issues"]])

    def test_ip(self):
        self.assertTrue(self.record(0, source_url="https://[::1]:443/a")["url_syntax"])

    def test_negation_is_human(self):
        rec = self.record(0)
        self.assertEqual(rec["record"], BASE)
        self.assertEqual(rec["quote_match"], "exact")
        self.assertEqual(rec["semantic_support"], "human_review_required")

    def test_doi(self):
        r = self.call(
            json.dumps([BASE, dict(BASE, id="b", doi=" https://doi.org/10.0000/SYNTHETIC.01 ")])
        )
        self.assertEqual(r["records"][1]["duplicate_of"], {"doi": 0})

    def test_whitespace(self):
        self.assertEqual(
            self.record(0, quote="did not\n reduce peak load")["quote_match"], "whitespace_only"
        )

    def test_empty(self):
        self.assertEqual(self.record(quote="\t")["quote_match"], "unavailable")

    def test_source_missing(self):
        self.assertIn("source_text", self.record(source_text=None)["invalid_fields"])

    def test_absent(self):
        self.assertEqual(self.record(quote="reduced peak load")["quote_match"], "absent")

    def test_invalid_optional(self):
        rec = self.record(year=True, authors="unknown", doi="10.x/bad")
        self.assertIsNone(rec["doi_normalized"])
        self.assertEqual(set(rec["invalid_fields"]), {"year", "authors"})

    def test_duplicate_id(self):
        self.assertIn("duplicate_id", self.codes(json.dumps([BASE, BASE])))


SAMPLE = ROOT / "examples/synthetic.json"
BASE = json.loads(SAMPLE.read_text(encoding="utf8"))[0]
DEFAULT = []
