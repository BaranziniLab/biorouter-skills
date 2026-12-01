"""Disclosure floors of the exploratory-data-analysis tabular summaries.

Every table is invented. The checks cover the profile (through its three entry
points, CSV and TSV) and the distribution screen: no observed extrema, no mean,
spread or quantile for a column too small or too uniform to summarize without
revealing a value, quantiles that are means of ten neighbouring values, no
pair of nested subset means that differ by only a few values, and value tokens
that nobody can test a guessed value against.
"""

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_SCRIPTS = (
    Path(__file__).resolve().parents[2] / "exploratory-data-analysis" / "scripts"
)
ORDER = [17, 3, 29, 11, 24, 6, 30, 14, 1, 21, 9, 27, 5, 19, 12, 26, 8, 2, 23, 15, 28, 10, 4, 20, 13, 25, 7, 18, 22, 16]

VALUE_TOKEN = re.compile(r"\b(value|group|split|entity)_[0-9a-f]{16}\b")


def without_value_tokens(text):
    """Run-keyed tokens differ between runs; everything else must not."""
    return VALUE_TOKEN.sub(r"\1_<run-token>", text)


def unkeyed_tokens(kind, candidates):
    """Tokens a reader could compute from guessed values without a key."""
    tokens = set()
    for candidate in candidates:
        for framing in (f"eda-v1.1\0{kind}\0{candidate}", f"{kind}\0{candidate}", candidate):
            digest = hashlib.blake2s(framing.encode("utf-8"), digest_size=8).hexdigest()
            tokens.add(f"{kind}_{digest}")
    return tokens


def profile_fixture():
    header = ["distinct", "singleton", "constant", "near_constant", "twelve", "ties", "missing", "mixed"]
    ties = [1] * 12 + list(range(2, 20))
    rows = []
    for index in range(30):
        rows.append([
            str(ORDER[index]),
            "7" if index == 0 else "",
            "4",
            str(index - 24) if index >= 25 else "0",
            str(100 + 3 * index) if index < 12 else "",
            str(ties[ORDER[index] - 1]),
            "",
            "label" if index == 3 else str(index),
        ])
    return header, rows


def write_table(root, name, header, rows, delimiter=","):
    path = root / name
    path.write_bytes("".join(delimiter.join(r) + "\n" for r in [header, *rows]).encode("ascii"))
    return path


def run(script, *args, cwd=None):
    result = subprocess.run(
        [sys.executable, "-B", str(SKILL_SCRIPTS / script), *args],
        capture_output=True, text=True, cwd=cwd,
    )
    if result.returncode != 0:
        raise AssertionError(f"{script} failed: {result.stderr}")
    return result.stdout


class EdaValueSummaryFloorTest(unittest.TestCase):
    def assert_profile(self, profile):
        self.assertEqual(profile["rows_scanned"], 30)
        limitations = " ".join(profile["limitations"])
        self.assertIn("exact observed numeric extrema are suppressed", limitations)
        self.assertIn("Means, spreads and quantiles are withheld", limitations)
        self.assertIn("Each quantile is the mean of the 10 sampled values", limitations)
        self.assertIn("before generating output", limitations)
        columns = profile["columns"]
        self.assertEqual(
            [c["inferred_kind"] for c in columns],
            ["integer", "integer", "integer", "integer", "integer", "integer",
             "all_missing_in_scanned_rows", "mixed"],
        )
        self.assertNotIn("numeric_aggregates", columns[6])
        for column in columns:
            aggregates = column.get("numeric_aggregates")
            if aggregates:
                self.assertIsNone(aggregates["minimum"])
                self.assertIsNone(aggregates["maximum"])

        distinct = columns[0]["numeric_aggregates"]
        self.assertFalse(distinct["value_summaries_withheld"])
        self.assertAlmostEqual(distinct["mean"], 15.5)
        self.assertAlmostEqual(distinct["sample_standard_deviation"], 77.5 ** 0.5)
        # Means of sorted values 4..13, 11..20 and 18..27.
        self.assertAlmostEqual(distinct["q1"], 8.5)
        self.assertAlmostEqual(distinct["median"], 15.5)
        self.assertAlmostEqual(distinct["q3"], 22.5)

        withheld = {
            1: "fewer_than_10_numeric_values",
            2: "single_repeated_value",
            3: "fewer_than_10_values_outside_common_values",
        }
        for index, reason in withheld.items():
            with self.subTest(column=index):
                aggregates = columns[index]["numeric_aggregates"]
                self.assertTrue(aggregates["value_summaries_withheld"])
                self.assertEqual(aggregates["withheld_reason"], reason)
                for key in ("mean", "sample_standard_deviation", "q1", "median", "q3"):
                    self.assertIsNone(aggregates[key])

        twelve = columns[4]["numeric_aggregates"]
        self.assertFalse(twelve["value_summaries_withheld"])
        self.assertAlmostEqual(twelve["mean"], 116.5)
        self.assertEqual([twelve["q1"], twelve["median"], twelve["q3"]], [None, None, None])

        ties = columns[5]["numeric_aggregates"]
        self.assertFalse(ties["value_summaries_withheld"])
        # Windows that mix the repeated value 1 with other values are null.
        self.assertIsNone(ties["q1"])
        self.assertIsNone(ties["median"])
        self.assertAlmostEqual(ties["q3"], 11.5)

        mixed = columns[7]["numeric_aggregates"]
        self.assertEqual(mixed["count"], 29)
        self.assertFalse(mixed["value_summaries_withheld"])
        self.assertEqual(columns[7]["text_parse_count"], 1)

    def test_profile_entry_points_apply_the_floor(self):
        header, rows = profile_fixture()
        for suffix, delimiter in [("csv", ","), ("tsv", "\t")]:
            with self.subTest(suffix=suffix), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                source = write_table(root, f"table.{suffix}", header, rows, delimiter)
                fixture = source.read_bytes()
                for script, output_name, format_args in [
                    ("tabular_profile.py", "profile.json", []),
                    ("eda_analyzer.py", "report.json", []),
                    ("eda_analyzer.py", "report.md", ["--format", "markdown"]),
                ]:
                    with self.subTest(output=output_name):
                        args = [source.name, "--root", str(root), *format_args]
                        stdout = run(script, *args)
                        run(script, *args, "--output", output_name)
                        self.assertEqual(
                            without_value_tokens((root / output_name).read_text()),
                            without_value_tokens(stdout),
                        )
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

    def test_value_tracking_overflow_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            # 1024 values shared by 10 rows each fill the tracker; three later
            # values cannot be shown to be rare or common.
            common = [str(v) for v in range(1024) for _ in range(10)]
            rows = [[v, str(i)] for i, v in enumerate(common + ["5001", "5002", "5003"])]
            write_table(root, "wide.csv", ["unverified", "distinct"], rows)
            report = json.loads(run("tabular_profile.py", "wide.csv", "--root", str(root), "--max-rows", "20000"))
            first, second = (c["numeric_aggregates"] for c in report["analysis"]["columns"])
            self.assertEqual(first["withheld_reason"], "rare_values_not_verified")
            self.assertIsNone(first["mean"])
            self.assertFalse(second["value_summaries_withheld"])
            self.assertIsNotNone(second["mean"])

    def test_distribution_screen_applies_the_floor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            header, base = profile_fixture()
            rows = []
            for index in range(60):
                source = base[index % 30]
                long_value = str(1000 + index - 55) if index >= 55 else str(index + 1)
                rows.append([source[0] if index < 30 else "", source[2], long_value])
            write_table(root, "dist.csv", ["short", "constant", "long"], rows)
            report = json.loads(run("distribution_sensitivity.py", "dist.csv", "--root", str(root)))
            analysis = report["analysis"]
            self.assertIn("winsorized mean is always null", " ".join(analysis["interpretation"]))
            short, constant, long = analysis["columns"]

            self.assertEqual(constant["status"], "value_summaries_withheld")
            self.assertEqual(constant["withheld_reason"], "single_repeated_value")
            self.assertNotIn("location_and_scale", constant)

            # Thirty values: three trimmed from each tail is too few to report.
            self.assertAlmostEqual(short["location_and_scale"]["median"], 15.5)
            self.assertIsNone(short["outlier_sensitivity"]["ten_percent_trimmed_mean"])
            self.assertIsNone(short["outlier_sensitivity"]["ten_percent_winsorized_mean"])
            self.assertEqual(short["outlier_sensitivity"]["outside_iqr_fence_count_in_sample"], 0)
            self.assertAlmostEqual(short["outlier_sensitivity"]["mean_without_iqr_fence_values"], 15.5)

            # Five values outside the fences: their mean would reveal their sum.
            outliers = long["outlier_sensitivity"]
            self.assertEqual(outliers["outside_iqr_fence_count_in_sample"], 5)
            self.assertIsNone(outliers["mean_without_iqr_fence_values"])
            self.assertAlmostEqual(outliers["ten_percent_trimmed_mean"], sum(range(7, 55)) / 48)
            self.assertIsNone(outliers["ten_percent_winsorized_mean"])
            # The MAD is the mean of the ten deviations nearest the middle.
            self.assertAlmostEqual(short["location_and_scale"]["median_absolute_deviation"], 7.5)
            self.assertAlmostEqual(long["location_and_scale"]["median_absolute_deviation"], 15.0)
            self.assertAlmostEqual(long["location_and_scale"]["median"], 30.5)

    def test_distribution_sample_missing_a_few_values_is_withheld(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            write_table(root, "big.csv", ["value"], [[str(i * 7 % 4103)] for i in range(4100)])
            report = json.loads(run("distribution_sensitivity.py", "big.csv", "--root", str(root)))
            column = report["analysis"]["columns"][0]
            self.assertEqual(column["numeric_count"], 4100)
            self.assertEqual(column["withheld_reason"], "sample_omits_fewer_than_10_values")


    def test_value_tokens_cannot_be_tested_against_guesses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            rows = [["5", str(ORDER[i]), "A" if i % 2 else "B", "train" if i < 20 else "test"]
                    for i in range(30)]
            write_table(root, "tokens.csv", ["constant", "distinct", "site", "split"], rows)
            guesses = [str(v) for v in range(-100, 1001)] + ["5.0", " 5", "A", "B", "train", "test"]
            reports = [
                json.loads(run("tabular_profile.py", "tokens.csv", "--root", str(root)))
                for _ in range(2)
            ]
            first_tokens = []
            for report in reports:
                constant, distinct = report["analysis"]["columns"][:2]
                self.assertEqual(constant["numeric_aggregates"]["withheld_reason"], "single_repeated_value")
                # Within one run, equal values share a token, so counts still work.
                self.assertEqual(
                    [entry["count"] for entry in constant["most_frequent_value_tokens"]], [30]
                )
                distinct_tokens = [entry["value_token"] for entry in distinct["most_frequent_value_tokens"]]
                self.assertEqual(len(set(distinct_tokens)), 5)
                emitted = {constant["most_frequent_value_tokens"][0]["value_token"], *distinct_tokens}
                self.assertFalse(emitted & unkeyed_tokens("value", guesses))
                first_tokens.append(constant["most_frequent_value_tokens"][0]["value_token"])
            # A fresh key each run: the same value gets a different token.
            self.assertNotEqual(first_tokens[0], first_tokens[1])

            audits = [
                json.loads(run(
                    "missingness_leakage_audit.py", "tokens.csv", "--root", str(root),
                    "--group-column", "site", "--split-column", "split", "--entity-column", "distinct",
                ))["analysis"]
                for _ in range(2)
            ]
            group_tokens = []
            for audit in audits:
                groups = {entry["group_token"] for entry in audit["missingness_by_group"]}
                splits = {entry["split_token"] for entry in audit["missingness_by_split"]}
                self.assertEqual((len(groups), len(splits)), (2, 2))
                self.assertFalse(groups & unkeyed_tokens("group", guesses))
                self.assertFalse(splits & unkeyed_tokens("split", guesses))
                group_tokens.append(groups)
            self.assertFalse(group_tokens[0] & group_tokens[1])

if __name__ == "__main__":
    unittest.main()
