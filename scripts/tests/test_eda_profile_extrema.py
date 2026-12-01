"""Exercise extrema suppression through the tabular profile report entry points."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_SCRIPTS = (
    Path(__file__).resolve().parents[2] / "exploratory-data-analysis" / "scripts"
)


class EdaProfileExtremaTest(unittest.TestCase):
    def assert_profile(self, profile):
        self.assertEqual(profile["rows_scanned"], 3)
        self.assertTrue(profile["row_limit_reached"])
        limitations = " ".join(profile["limitations"])
        self.assertIn("exact observed numeric extrema are suppressed", limitations)
        self.assertIn("Aggregates can equal or reveal input values", limitations)
        self.assertIn("before generating output", limitations)
        columns = profile["columns"]
        self.assertEqual(
            [column["inferred_kind"] for column in columns],
            [
                "integer", "numeric", "integer", "integer",
                "all_missing_in_scanned_rows", "mixed",
            ],
        )
        self.assertNotIn("numeric_aggregates", columns[4])
        self.assertEqual(columns[4]["missing_count"], 3)

        expected = [
            (0, 3, 43.0, 16.0),
            (1, 3, 1.5, 1.5),
            (2, 1, 7.0, 7.0),
            (3, 3, 4.0, 4.0),
            (5, 2, 6.0, 6.0),
        ]
        for index, count, mean, median in expected:
            with self.subTest(column=index):
                aggregates = columns[index]["numeric_aggregates"]
                self.assertIsNone(aggregates["minimum"])
                self.assertIsNone(aggregates["maximum"])
                self.assertEqual(aggregates["count"], count)
                self.assertAlmostEqual(aggregates["mean"], mean)
                self.assertAlmostEqual(aggregates["median"], median)
        self.assertEqual(columns[1]["numeric_aggregates"]["sample_standard_deviation"], 0.5)
        self.assertEqual(columns[5]["text_parse_count"], 1)

    def test_extrema_fields_are_null_in_json_and_markdown(self):
        rows = [
            ["batch_code", "measurement", "singleton", "constant", "missing", "mixed"],
            ["10", "1.0", "7", "4", "", "3"],
            ["16", "1.5", "", "4", "", "label"],
            ["103", "2.0", "", "4", "", "9"],
            ["18", "2.5", "", "6", "1", "5"],
        ]
        for suffix, delimiter in [("csv", ","), ("tsv", "\t")]:
            with self.subTest(suffix=suffix), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                source = root / f"table.{suffix}"
                fixture = "".join(delimiter.join(row) + "\n" for row in rows).encode("ascii")
                source.write_bytes(fixture)

                for script, output_name, format_args in [
                    ("tabular_profile.py", "profile.json", []),
                    ("eda_analyzer.py", "report.json", []),
                    ("eda_analyzer.py", "report.md", ["--format", "markdown"]),
                ]:
                    with self.subTest(output=output_name):
                        command = [
                            sys.executable, "-B", str(SKILL_SCRIPTS / script),
                            source.name, "--root", str(root), "--max-rows", "3",
                            *format_args,
                        ]
                        stdout = subprocess.run(
                            command, check=True, capture_output=True, text=True,
                        ).stdout
                        subprocess.run(
                            [*command, "--output", output_name],
                            check=True, capture_output=True,
                        )
                        self.assertEqual((root / output_name).read_text(), stdout)
                        if output_name.endswith(".md"):
                            self.assertIn("before generating output", stdout)
                            payload = stdout.split("```json\n", 1)[1].split("\n```", 1)[0]
                            profile = json.loads(payload)
                        else:
                            report = json.loads(stdout)
                            self.assertEqual(report["schema_version"], "1.1")
                            profile = report["analysis"]
                        self.assert_profile(profile)
                        self.assertEqual(source.read_bytes(), fixture)


if __name__ == "__main__":
    unittest.main()
