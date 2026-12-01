"""Synthetic checks of the cohort table generator's disclosure threshold.

Every fixture is invented. The checks cover the contract only: a table that
needs any suppression is withheld whole (no partial table, no file written,
a generic diagnostic), and a table that passes is rendered as before.
"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "clinical-decision-support-review"
    / "references"
    / "clinical-decision-support"
    / "scripts"
    / "cohort_table_generator.py"
)
TEMPLATE = SCRIPT.parents[1] / "assets" / "aggregate_cohort_table_template.json"


def passing_document():
    document = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    document["groups"] = [
        {"id": "arm-alpha", "label": "Invented Arm Alpha", "n": 40},
        {"id": "arm-beta", "label": "Invented Arm Beta", "n": 44},
    ]
    document["rows"] = [
        {"label": "Invented measure, units", "type": "continuous", "values": {
            "arm-alpha": {"n": 40, "missing": 0, "summary": "median 52; quartiles 44 to 61"},
            "arm-beta": {"n": 33, "missing": 11, "summary": "median 50; quartiles 42 to 60"},
        }},
        {"label": "Invented category", "level": "Level one", "type": "categorical", "values": {
            "arm-alpha": {"count": 11, "denominator": 40, "missing": 0},
            "arm-beta": {"count": 20, "denominator": 44, "missing": 0},
        }},
        {"label": "Invented category", "level": "Level two", "type": "categorical", "values": {
            "arm-alpha": {"count": 29, "denominator": 40, "missing": 0},
            "arm-beta": {"count": 24, "denominator": 44, "missing": 0},
        }},
    ]
    return document


class CohortTableThresholdTest(unittest.TestCase):
    def run_tool(self, document, *extra, workdir):
        source = Path(workdir) / "cohort.json"
        source.write_text(json.dumps(document), encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-B", "-E", "-s", str(SCRIPT), str(source), *extra],
            capture_output=True, text=True, cwd=workdir,
        )

    def assert_withheld(self, document, *, workdir, forbidden=()):
        result = self.run_tool(document, workdir=workdir)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr.strip(),
            "ERROR: Table withheld because the disclosure threshold requires suppression.",
        )
        for text in forbidden:
            self.assertNotIn(text, result.stderr)

        # An existing output file is left exactly as it was.
        for name in ("table.md", "table.csv"):
            target = Path(workdir) / name
            target.write_text("earlier content\n", encoding="utf-8")
            again = self.run_tool(document, "--output", str(target), workdir=workdir)
            self.assertEqual(again.returncode, 1)
            self.assertEqual(target.read_text(encoding="utf-8"), "earlier content\n")
            target.unlink()
            again = self.run_tool(document, "--output", str(target), workdir=workdir)
            self.assertEqual(again.returncode, 1)
            self.assertFalse(target.exists())

    def test_passing_table_is_rendered(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_tool(passing_document(), workdir=tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("| Characteristic | Invented Arm Alpha (n=40) | Invented Arm Beta (n=44) |", result.stdout)
            self.assertIn("| Invented measure, units | median 52; quartiles 44 to 61; n=40 | median 50; quartiles 42 to 60; n=33 |", result.stdout)
            self.assertIn("|   Level one | 11/40 (27.5%) | 20/44 (45.5%) |", result.stdout)
            self.assertIn("The table passed the configured minimum cell threshold of 11.", result.stdout)
            self.assertNotIn("SUPP", result.stdout)

            target = Path(tmp) / "table.csv"
            written = self.run_tool(passing_document(), "--output", str(target), workdir=tmp)
            self.assertEqual(written.returncode, 0, written.stderr)
            self.assertIn("Level one,11/40 (27.5%),20/44 (45.5%)", target.read_text(encoding="utf-8"))

    def test_one_small_cell_withholds_the_whole_table(self):
        # Under the old row-local complementary suppression, the other level's
        # cells and the group sizes let the small cell be recovered by
        # subtraction. The table is now withheld whole.
        document = passing_document()
        document["rows"][1]["values"]["arm-alpha"]["count"] = 3
        document["rows"][2]["values"]["arm-alpha"]["count"] = 37
        with tempfile.TemporaryDirectory() as tmp:
            self.assert_withheld(document, workdir=tmp, forbidden=("3/40", "37/40", "Alpha", "arm-alpha"))

    def test_small_complement_withholds_the_table(self):
        document = passing_document()
        document["rows"][1]["values"]["arm-beta"]["count"] = 40
        document["rows"][2]["values"]["arm-beta"]["count"] = 4
        with tempfile.TemporaryDirectory() as tmp:
            self.assert_withheld(document, workdir=tmp)

    def test_small_missing_count_withholds_the_table(self):
        document = passing_document()
        cell = document["rows"][1]["values"]["arm-beta"]
        cell["denominator"], cell["missing"] = 41, 3
        cell["count"] = 18
        with tempfile.TemporaryDirectory() as tmp:
            self.assert_withheld(document, workdir=tmp)

    def test_small_continuous_count_withholds_the_table(self):
        document = passing_document()
        document["rows"][0]["values"]["arm-alpha"].update({"n": 34, "missing": 6})
        with tempfile.TemporaryDirectory() as tmp:
            self.assert_withheld(document, workdir=tmp)

    def test_small_group_withholds_the_table(self):
        document = passing_document()
        document["groups"][1]["n"] = 10
        document["rows"][0]["values"]["arm-beta"].update({"n": 10, "missing": 0})
        for index, count in ((1, 5), (2, 5)):
            document["rows"][index]["values"]["arm-beta"].update({"count": count, "denominator": 10, "missing": 0})
        with tempfile.TemporaryDirectory() as tmp:
            self.assert_withheld(document, workdir=tmp, forbidden=("Beta", "n=10"))

    def test_shipped_template_is_withheld(self):
        # The template carries a rare synthetic category (count 7).
        document = json.loads(TEMPLATE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            self.assert_withheld(document, workdir=tmp)

    def test_threshold_is_configurable(self):
        document = passing_document()
        with tempfile.TemporaryDirectory() as tmp:
            stricter = self.run_tool(document, "--min-cell-size", "12", workdir=tmp)
            self.assertEqual(stricter.returncode, 1)
            self.assertEqual(stricter.stdout, "")

    def test_duplicate_group_id_is_not_echoed(self):
        document = passing_document()
        document["groups"][1]["id"] = "arm-alpha"
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_tool(copy.deepcopy(document), workdir=tmp)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("groups[1].id repeats an earlier group id", result.stderr)
        self.assertNotIn("arm-alpha", result.stderr)

    def test_cell_diagnostics_name_positions_not_group_ids(self):
        document = passing_document()
        document["rows"][1]["values"]["arm-beta"]["count"] = 45
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_tool(document, workdir=tmp)
        self.assertEqual(result.returncode, 2)
        self.assertIn("rows[1].values for groups[1] has inconsistent counts", result.stderr)
        self.assertNotIn("arm-beta", result.stderr)


if __name__ == "__main__":
    unittest.main()
