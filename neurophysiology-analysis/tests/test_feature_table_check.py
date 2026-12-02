"""Tests for scripts/feature_table_check.py, on invented tables. Run: python3 -I tests/test_feature_table_check.py"""
import importlib.util
import io
import contextlib
import json
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "ftc", Path(__file__).resolve().parent.parent / "scripts" / "feature_table_check.py")
ftc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ftc)


def run(text, *extra):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.csv"
        p.write_text(text, encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = ftc.main([str(p), *extra])
        return rc, out.getvalue(), err.getvalue()


class FeatureTableCheck(unittest.TestCase):
    def flags(self, out):
        return {(f["flag"], f["column"]) for f in json.loads(out)["findings"]}

    def test_clean_table_passes(self):
        rc, out, _ = run("participant,study_day,f0_mean\nP-001,12,121.5\nP-002,15,130.2\n", "--id-column", "participant")
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["flagged"], 0)

    def test_fine_dates_are_flagged_in_named_and_unnamed_columns(self):
        rc, out, _ = run("participant,session_date,x\nP-001,2025-03-14,10:30\n")
        self.assertEqual(rc, 1)
        self.assertIn(("date_column", "session_date"), self.flags(out))
        self.assertIn(("date_value", "x"), self.flags(out))

    def test_day_first_and_month_year_dates_are_flagged(self):
        for cell in ["14 Mar 2025", "14 March 2025", "14th of March 2025", "Mar 14, 2025",
                     "March 2025", "Mar. 2025", "14 Mar", "Sept 2025", "3/14/2025"]:
            rc, out, _ = run(f"participant,x\nP-001,{cell}\n")
            self.assertEqual(rc, 1, cell)
            self.assertIn(("date_value", "x"), self.flags(out), cell)

    def test_ordinary_words_and_numbers_are_not_dates(self):
        for cell in ["market 2025", "may", "120", "Marching 5", "decode 12"]:
            rc, _, _ = run(f"participant,x\nP-001,{cell}\n")
            self.assertEqual(rc, 0, cell)

    def test_year_only_is_not_a_date(self):
        rc, _, _ = run("participant,year,f0\nP-001,2025,120\n")
        self.assertEqual(rc, 0)

    def test_names_text_and_paths(self):
        text = 'patient_name,notes,wav_file\nJo,"' + "x" * 80 + '",jo_0314.wav\n'
        rc, out, _ = run(text)
        self.assertEqual(rc, 1)
        self.assertEqual(self.flags(out), {("identifier", "patient_name"), ("free_text", "notes"), ("path_with_name", "wav_file")})

    def test_uncoded_ids(self):
        rc, out, _ = run("participant,f0\nJohn Smith,120\nP-2,121\n", "--id-column", "participant")
        self.assertEqual(rc, 1)
        self.assertIn(("id_not_coded", "participant"), self.flags(out))

    def test_usage_errors_exit_2(self):
        self.assertEqual(run("a,b\n1,2\n", "--id-column", "missing")[0], 2)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ftc.main(["/no/such/file.csv"]), 2)


if __name__ == "__main__":
    unittest.main()
