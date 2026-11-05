#!/usr/bin/env python3
"""Checks for check_history.py: python3 test_check_history.py"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
CHECK = HERE / "check_history.py"


def run(text):
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "SKILL.md"
        f.write_text(text)
        p = subprocess.run([sys.executable, str(CHECK), str(f)], capture_output=True, text=True)
        return p.returncode, p.stdout


class TestCheckHistory(unittest.TestCase):
    def test_clean_file_passes(self):
        code, out = run("* AAA-B01: State the rule and nothing about how it came to be.\n")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_date_is_found(self):
        code, out = run("* AAA-B01: The user asked for this on 2026-10-20.\n")
        self.assertEqual(code, 1)
        self.assertIn("date: 2026-10-20", out)

    def test_month_name_date_is_found(self):
        code, out = run("* AAA-B01: Dropped in October 2026 after one run.\n")
        self.assertEqual(code, 1)
        self.assertIn("date", out)

    def test_decision_id_is_found(self):
        code, out = run("* AAA-B01: Remove a version only with evidence (D-12, D-41).\n")
        self.assertEqual(code, 1)
        self.assertIn("decision id: D-12", out)
        self.assertIn("decision id: D-41", out)

    def test_attribution_is_found(self):
        code, out = run("* AAA-B01: Name no agent on the chart (the user, 2026-10-19).\n")
        self.assertEqual(code, 1)
        self.assertIn("attribution", out)

    def test_past_practice_is_found(self):
        code, out = run("* AAA-B01: The copy that used to sit in this rule went stale.\n")
        self.assertEqual(code, 1)
        self.assertIn("past practice", out)

    def test_backticked_example_is_content(self):
        code, out = run("* AAA-B01: Name the digest `2026-10-13_989a1b8e.md` and cite `D-204.`\n")
        self.assertEqual(code, 0, out)

    def test_fenced_block_is_skipped(self):
        code, out = run("Run it:\n\n```bash\ngit log --since 2026-10-01\n```\n")
        self.assertEqual(code, 0, out)

    def test_line_numbers_are_reported(self):
        code, out = run("* AAA-B01: fine.\n* AAA-B02: added 2026-10-01.\n")
        self.assertIn(":2:", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
