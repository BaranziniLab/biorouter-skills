"""Tests for the plain-language-science-communication commands, on invented text.

Run with:  python3 -I -m unittest discover -s plain-language-science-communication/tests
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import number_trace  # noqa: E402
import readability_check  # noqa: E402
import risk_formats  # noqa: E402

PLAIN = (
    "We asked 400 adults to walk each day for a year. "
    "Fewer of them fell than adults who did not walk. "
    "The study was small and ran in one town. "
    "It cannot tell us what is right for you."
)
DENSE = (
    "Notwithstanding methodological heterogeneity, multivariable-adjusted analyses demonstrated "
    "substantially attenuated associations between longitudinal physiological perturbations and "
    "cardiovascular morbidity among institutionalised populations, necessitating further investigation."
)


def run(module, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main(argv)
    return code, out.getvalue(), err.getvalue()


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name, text):
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path


class Readability(Files):
    def test_plain_text_is_under_grade_8(self):
        r = readability_check.analyse(PLAIN)
        self.assertEqual(r["sentences"], 4)
        self.assertLess(r["flesch_kincaid_grade"], 8)
        self.assertGreater(r["flesch_reading_ease"], 70)

    def test_dense_text_is_far_above_target(self):
        r = readability_check.analyse(DENSE)
        self.assertGreater(r["flesch_kincaid_grade"], 16)
        self.assertGreaterEqual(r["long_word_count"], 5)

    def test_strict_exit_codes(self):
        plain = self.write("plain.md", PLAIN)
        dense = self.write("dense.md", DENSE)
        self.assertEqual(run(readability_check, [plain, "--strict"])[0], 0)
        code, out, _ = run(readability_check, [dense, "--strict"])
        self.assertEqual(code, 1)
        self.assertIn("Above target", out)

    def test_markup_urls_and_code_are_not_counted(self):
        text = "# Title\n\nWe walked.\n\n```\nsomething_very_technical_and_long = 1\n```\n\nSee [the paper](https://example.org/a/b/c).\n"
        r = readability_check.analyse(text)
        self.assertEqual(r["sentences"], 3)  # title, "We walked.", "See the paper."
        self.assertLess(r["words"], 10)

    def test_list_items_are_sentences(self):
        r = readability_check.analyse("- One short item\n- Another short item\n- A third item\n")
        self.assertEqual(r["sentences"], 3)

    def test_empty_input_is_an_error(self):
        empty = self.write("empty.md", "```\ncode only\n```\n")
        self.assertEqual(run(readability_check, [empty])[0], 2)

    def test_syllables(self):
        self.assertEqual(readability_check.count_syllables("walk"), 1)
        self.assertEqual(readability_check.count_syllables("study"), 2)
        self.assertEqual(readability_check.count_syllables("cardiovascular"), 5)

    def test_json_output(self):
        code, out, _ = run(readability_check, [self.write("a.md", PLAIN), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["words"], readability_check.analyse(PLAIN)["words"])


class NumberTrace(Files):
    SOURCE = "Among 1,200 adults, 14.0% of the programme group and 21% of controls fell (range 12 to 18). Follow-up was 52 weeks."

    def trace(self, summary, *extra):
        s = self.write("source.txt", self.SOURCE)
        d = self.write("summary.md", summary)
        return run(number_trace, ["--source", s, "--summary", d, "--json", *extra])

    def test_numbers_in_source_pass_whatever_the_format(self):
        code, out, _ = self.trace("About 1200 adults took part. 14 percent fell, compared with 21%. The range was 12-18.")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["not_in_source"], [])

    def test_a_new_number_fails(self):
        code, out, _ = self.trace("Falls dropped by 50% and 14 people were helped.")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["not_in_source"], ["50"])

    def test_derived_and_ignored_numbers_are_declared(self):
        text = "7 fewer people in 100 fell. Written in 2026."
        self.assertEqual(self.trace(text)[0], 1)
        code, out, _ = self.trace(text, "--derived", "7,100", "--ignore", "2026")
        self.assertEqual(code, 0)
        report = json.loads(out)
        self.assertEqual(report["declared_derived"], ["7", "100"])
        self.assertEqual(report["declared_ignored"], ["2026"])

    def test_numbers_with_units_and_suffixes_are_checked(self):
        text = "Doses of 300mg, 45kg, the 90th percentile, 30s, 2x more and 1e5 cells."
        code, out, _ = self.trace(text)
        self.assertEqual(code, 1)
        self.assertEqual(
            json.loads(out)["not_in_source"], ["300", "45", "90", "30", "2", "100000"]
        )

    def test_unit_attached_numbers_in_the_source_pass(self):
        s = self.write("src2.txt", "Patients took 5mg for 12wk; 3x daily.")
        d = self.write("sum2.md", "They took 5 mg for 12 weeks, 3x a day.")
        code, out, _ = run(number_trace, ["--source", s, "--summary", d, "--json"])
        self.assertEqual(code, 0)

    def test_names_with_a_letter_before_the_digits_are_skipped(self):
        code, _, _ = self.trace("Vitamin B12 and H2O. 14% fell.")
        self.assertEqual(code, 0)

    def test_heading_marks_and_numbered_lists_are_not_numbers(self):
        code, _, _ = self.trace("1. 14% fell.\n2. 21% fell.\n")
        self.assertEqual(code, 0)

    def test_urls_and_code_are_skipped(self):
        code, _, _ = self.trace("See https://example.org/9999 and `x = 77`. 14% fell.")
        self.assertEqual(code, 0)

    def test_normalisation(self):
        self.assertEqual(number_trace.norm("1,200"), "1200")
        self.assertEqual(number_trace.norm("14.0"), "14")
        self.assertEqual(number_trace.norm("0.50"), "0.5")
        self.assertEqual(number_trace.norm("-3"), "3")


class RiskFormats(unittest.TestCase):
    def compute(self, *argv):
        code, out, err = run(risk_formats, [*argv, "--json"])
        return code, (json.loads(out) if out.strip() else None), err

    def test_counts(self):
        code, r, _ = self.compute("--events-treated", "12", "--n-treated", "100", "--events-control", "20", "--n-control", "100")
        self.assertEqual(code, 0)
        self.assertEqual(r["natural_frequency_exposed_or_treated"], "12 in 100")
        self.assertEqual(r["natural_frequency_comparison"], "20 in 100")
        self.assertEqual(r["absolute_difference_natural_frequency"], "8 in 100")
        self.assertEqual(r["number_needed_to_treat_or_harm"], 13)  # 1 / 0.08 = 12.5, rounded up
        self.assertEqual(r["relative_change_percent"], -40.0)
        self.assertIn("derived", r["labelled"])
        self.assertIn("lower", r["direction"])

    def test_number_needed_is_not_inflated_by_float_error(self):
        # 0.30 - 0.20 is 0.0999... in floating point; 1 / that must still round up to 10, not 11
        code, r, _ = self.compute("--events-treated", "20", "--n-treated", "100", "--events-control", "30", "--n-control", "100")
        self.assertEqual(code, 0)
        self.assertEqual(r["number_needed_to_treat_or_harm"], 10)

    def test_unequal_group_sizes(self):
        code, r, _ = self.compute("--events-treated", "6", "--n-treated", "50", "--events-control", "10", "--n-control", "200", "--group", "1000")
        self.assertEqual(code, 0)
        self.assertEqual(r["natural_frequency_exposed_or_treated"], "120 in 1,000")
        self.assertEqual(r["natural_frequency_comparison"], "50 in 1,000")
        self.assertIn("higher", r["direction"])

    def test_risk_ratio_with_baseline(self):
        code, r, _ = self.compute("--baseline-risk", "0.20", "--risk-ratio", "0.6")
        self.assertEqual(code, 0)
        self.assertEqual(r["natural_frequency_exposed_or_treated"], "12 in 100")

    def test_odds_ratio_is_converted_exactly_not_as_a_risk_ratio(self):
        code, r, _ = self.compute("--baseline-risk", "0.20", "--odds-ratio", "0.5")
        self.assertEqual(code, 0)
        # odds 0.25 * 0.5 = 0.125, risk 0.125 / 1.125 = 0.1111; a risk ratio of 0.5 would give 0.10
        self.assertAlmostEqual(r["risk_exposed_or_treated"], 0.1111, places=4)
        self.assertEqual(r["natural_frequency_exposed_or_treated"], "about 11 in 100")

    def test_hazard_ratio_is_refused(self):
        code, r, err = self.compute("--baseline-risk", "0.2", "--hazard-ratio", "0.7")
        self.assertEqual(code, 2)
        self.assertIn("hazard ratio", err)

    def test_bad_inputs_are_refused_with_a_reason(self):
        cases = [
            (["--events-treated", "5", "--n-treated", "10"], "all four counts"),
            (["--events-treated", "11", "--n-treated", "10", "--events-control", "1", "--n-control", "10"], "above the group size"),
            (["--baseline-risk", "20", "--risk-ratio", "0.5"], "between 0 and 1"),
            (["--baseline-risk", "0.2"], "exactly one"),
            (["--baseline-risk", "0.9", "--risk-ratio", "2"], "above 100 percent"),
            (["--baseline-risk", "0.2", "--risk-ratio", "0.5", "--odds-ratio", "0.5"], "exactly one"),
            ([], "Give four counts"),
            (["--events-treated", "1", "--n-treated", "10", "--events-control", "1", "--n-control", "10", "--baseline-risk", "0.1", "--risk-ratio", "1"], "not both"),
        ]
        for argv, text in cases:
            code, _, err = self.compute(*argv)
            self.assertEqual(code, 2, argv)
            self.assertIn(text, err, argv)

    def test_rare_event_is_never_shown_as_zero_in_a_group(self):
        code, r, _ = self.compute("--baseline-risk", "0.0004", "--risk-ratio", "0.5")
        self.assertEqual(code, 0)
        self.assertEqual(r["natural_frequency_exposed_or_treated"], "fewer than 1 in 100")
        self.assertEqual(r["natural_frequency_comparison"], "fewer than 1 in 100")
        self.assertEqual(r["absolute_difference_natural_frequency"], "fewer than 1 in 100")
        self.assertEqual(r["number_needed_to_treat_or_harm"], 5000)
        self.assertIn("--group 10,000", r["warnings"][0])

    def test_larger_group_clears_the_warning_and_true_zero_stays_zero(self):
        code, r, _ = self.compute("--baseline-risk", "0.0004", "--risk-ratio", "0.5", "--group", "10000")
        self.assertEqual(r["natural_frequency_comparison"], "4 in 10,000")
        self.assertNotIn("warnings", r)
        code, r, _ = self.compute("--events-treated", "0", "--n-treated", "100", "--events-control", "2", "--n-control", "100")
        self.assertEqual(r["natural_frequency_exposed_or_treated"], "0 in 100")

    def test_small_percentages_are_not_printed_as_zero(self):
        self.assertEqual(risk_formats.fmt_pct(0.0004), "0.04%")
        self.assertEqual(risk_formats.fmt_pct(0.0), "0%")
        code, out, _ = run(risk_formats, ["--baseline-risk", "0.0004", "--risk-ratio", "0.5"])
        self.assertNotIn("0 in 100 people", out)
        self.assertIn("Warning:", out)

    def test_zero_control_risk_has_no_ratio(self):
        code, r, _ = self.compute("--events-treated", "2", "--n-treated", "100", "--events-control", "0", "--n-control", "100")
        self.assertEqual(code, 0)
        self.assertIsNone(r["risk_ratio"])


if __name__ == "__main__":
    unittest.main()
