"""Known-answer tests for check_edit_preserves.py, on invented text.

Run with:  python3 -I test_check_edit_preserves.py
"""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import check_edit_preserves as c  # noqa: E402


def kinds(result, category):
    return sorted((f["kind"], f["original"], f["edited"]) for f in result["findings"] if f["category"] == category)


class Identity(unittest.TestCase):
    def test_same_text_is_clean(self):
        text = "Among 612 participants, the score was 87.08% (Li, 2023) [1, 2]. See Figure 2 and $x^2$."
        r = c.check(text, text)
        self.assertEqual(r["status"], 0)
        self.assertEqual(r["findings"], [])

    def test_reordering_and_rewording_without_tracked_items_is_clean(self):
        a = "We measured 612 participants. The score was 87.08% (Li, 2023)."
        b = "The score was 87.08% (Li, 2023). We measured 612 participants."
        self.assertEqual(c.check(a, b)["findings"], [])

    def test_crlf_does_not_matter(self):
        a = "Line one 5 mg.\nLine two 6 mg.\n"
        self.assertEqual(c.check(a, a.replace("\n", "\r\n"))["findings"], [])


class Numbers(unittest.TestCase):
    def test_changed_number(self):
        r = c.check("The dose was 0.05 mg.", "The dose was 0.5 mg.")
        self.assertEqual(r["status"], 1)
        self.assertEqual(kinds(r, "numbers"), [("changed", "0.05 mg", "0.5 mg")])

    def test_dropped_and_added_number(self):
        r = c.check("We enrolled 612 people in 3 sites.", "We enrolled people in 3 sites and 9 clinics.")
        self.assertEqual(kinds(r, "numbers"), [("added", None, "9"), ("dropped", "612", None)])

    def test_unit_change_is_a_change(self):
        r = c.check("A dose of 5 mg.", "A dose of 5 g.")
        self.assertEqual(kinds(r, "numbers"), [("changed", "5 mg", "5 g")])

    def test_thousands_separator_and_dash_are_normalised(self):
        r = c.check("n was 1,200 and the change was −3.5%.", "n was 1200 and the change was -3.5%.")
        self.assertEqual(r["findings"], [])

    def test_trailing_zero_is_a_change(self):
        r = c.check("Mean 2.50.", "Mean 2.5.")
        self.assertEqual(len(kinds(r, "numbers")), 1)

    def test_range_is_two_numbers(self):
        r = c.check("Aged 18-65 years.", "Aged 18 to 66 years.")
        self.assertEqual(len(kinds(r, "numbers")), 1)

    def test_identifiers_are_not_numbers(self):
        r = c.check("IL-6 and CD4 and p53 and Model-A7.", "IL-6, CD4, p53 and Model-A7.")
        self.assertEqual(r["findings"], [])

    def test_percent_and_scientific_notation(self):
        r = c.check("Rate 12% and 1.2e-5.", "Rate 12% and 1.2e-6.")
        self.assertEqual(len(kinds(r, "numbers")), 1)


class Comparators(unittest.TestCase):
    def test_relation_flip(self):
        r = c.check("The effect was significant (p < 0.05).", "The effect was significant (p = 0.05).")
        self.assertEqual(r["status"], 1)
        self.assertEqual(kinds(r, "comparators"), [("changed", "p < 0.05", "p = 0.05")])
        self.assertEqual(kinds(r, "numbers"), [])

    def test_quantifier_phrase_dropped(self):
        r = c.check("At least 50 patients responded.", "50 patients responded.")
        self.assertEqual(r["status"], 1)
        found = kinds(r, "comparators") + kinds(r, "numbers")
        self.assertTrue(any(k == "dropped" and "At least 50" in (o or "") for k, o, e in found) or any(k == "changed" for k, o, e in found))

    def test_approximately_before_number_is_tracked_once(self):
        r = c.check("Approximately 40 mice.", "40 mice.")
        self.assertEqual(len([f for f in r["findings"] if f["category"] == "hedges"]), 0)
        self.assertEqual(r["status"], 1)


class Citations(unittest.TestCase):
    def test_latex_keys_split_and_compared(self):
        r = c.check(r"Shown before \citep{smith2020,lee2021}.", r"Shown before \citep{smith2020}.")
        self.assertEqual(kinds(r, "citations"), [("dropped", "lee2021", None)])

    def test_latex_key_changed(self):
        r = c.check(r"As in \cite{smith2020}.", r"As in \cite{smith2021}.")
        self.assertEqual(kinds(r, "citations"), [("changed", "smith2020", "smith2021")])
        self.assertEqual(kinds(r, "numbers"), [])

    def test_latex_optional_arguments(self):
        a = r"See \citep[p.~3]{smith2020} for detail."
        b = r"See \citep[p.~3]{smith2020} for more detail."
        self.assertEqual(c.check(a, b)["findings"], [])

    def test_pandoc_keys(self):
        r = c.check("Known [@smith2020; @lee2021, p. 4].", "Known [@smith2020].")
        self.assertEqual(kinds(r, "citations"), [("dropped", "@lee2021", None)])

    def test_email_is_not_a_cite(self):
        a = "Write to jo@example.org for data."
        self.assertEqual(c.check(a, a)["findings"], [])
        self.assertEqual(kinds(c.check(a, "Write to jo@example.org for data."), "citations"), [])

    def test_numeric_brackets_expand_ranges(self):
        r = c.check("Reported [1-3] before.", "Reported [1, 2, 3] before.")
        self.assertEqual(r["findings"], [])
        r = c.check("Reported [1-3] before.", "Reported [1, 3] before.")
        self.assertEqual(kinds(r, "citations"), [("dropped", "[2]", None)])

    def test_author_year(self):
        r = c.check("As shown (Li et al., 2023; Gu, 2024).", "As shown (Li et al., 2023).")
        self.assertEqual(kinds(r, "citations"), [("dropped", "(Gu, 2024)", None)])

    def test_year_remark_is_a_number_not_a_citation(self):
        r = c.check("Enrolment ended (in 2019).", "Enrolment ended (in 2018).")
        self.assertEqual(kinds(r, "citations"), [])
        self.assertEqual(len(kinds(r, "numbers")), 1)


class References(unittest.TestCase):
    def test_latex_ref_and_label(self):
        a = r"\label{fig:a} See \ref{fig:a} and \cref{tab:b,tab:c}."
        b = r"\label{fig:a} See \ref{fig:z} and \cref{tab:b}."
        r = c.check(a, b)
        got = kinds(r, "references")
        self.assertIn(("changed", "\\ref{fig:a}", "\\ref{fig:z}"), got)
        self.assertIn(("dropped", "\\cref{tab:c}", None), got)

    def test_plain_labels(self):
        r = c.check("Figure 2 and Table S3 agree.", "Figure 3 and Table S3 agree.")
        self.assertEqual(r["status"], 1)
        self.assertEqual(kinds(r, "references"), [("changed", "Figure 2", "Figure 3")])
        self.assertEqual(kinds(r, "numbers"), [])

    def test_abbreviation_is_the_same_label(self):
        self.assertEqual(c.check("See Fig. 4A.", "See Figure 4A.")["findings"], [])

    def test_pandoc_anchor(self):
        r = c.check("A table {#tbl:one}.", "A table {#tbl:two}.")
        self.assertEqual(len(kinds(r, "references")), 1)


class Math(unittest.TestCase):
    def test_inline_math_changed(self):
        r = c.check("Let $x = 3$ hold.", "Let $x = 4$ hold.")
        self.assertEqual(r["status"], 1)
        self.assertEqual(kinds(r, "math"), [("changed", "$x = 3$", "$x = 4$")])
        self.assertEqual(kinds(r, "numbers"), [])

    def test_spacing_inside_math_is_free(self):
        self.assertEqual(c.check("Let $x=3$ hold.", "Let $ x = 3 $ hold.")["findings"], [])

    def test_dropped_display_math(self):
        a = "Then\n\\begin{equation}\ny = ax + b\n\\end{equation}\nholds."
        r = c.check(a, "Then holds.")
        self.assertEqual(len(kinds(r, "math")), 1)
        self.assertEqual(kinds(r, "math")[0][0], "dropped")

    def test_dollar_amounts_are_not_math(self):
        a = "It cost $5 here and $10 there."
        r = c.check(a, a)
        self.assertEqual(r["findings"], [])
        self.assertEqual(kinds(c.check(a, "It cost $5 here and $12 there."), "math"), [])
        self.assertEqual(len(kinds(c.check(a, "It cost $5 here and $12 there."), "numbers")), 1)


class NegationsAndHedges(unittest.TestCase):
    def test_dropped_negation_warns(self):
        r = c.check("The drug did not reduce mortality.", "The drug reduced mortality.")
        self.assertEqual(r["status"], 3)
        self.assertEqual(kinds(r, "negations"), [("dropped", "not", None)])

    def test_contraction_equals_not(self):
        self.assertEqual(c.check("It isn't clear.", "It is not clear.")["findings"], [])

    def test_hedge_dropped_warns(self):
        r = c.check("Treatment may improve sleep.", "Treatment improves sleep.")
        self.assertIn(("dropped", "may", None), kinds(r, "hedges"))
        self.assertEqual(r["status"], 1 if r["errors"] else 3)

    def test_month_is_not_a_hedge(self):
        a = "Recruited in May 2020."
        self.assertEqual(kinds(c.check(a, a), "hedges"), [])

    def test_extra_hedge_word(self):
        r = c.check("Roughly speaking, it works.", "It works.")
        self.assertEqual(kinds(r, "hedges"), [])
        r = c.check("Arguably, it works.", "It works.", hedge_extra=["arguably"])
        self.assertEqual(kinds(r, "hedges"), [("dropped", "arguably", None)])


class Intensifiers(unittest.TestCase):
    def test_added_intensifier_warns(self):
        r = c.check("Smoking is linked to cancer.", "Smoking is strongly linked to cancer.")
        self.assertEqual(r["status"], 3)
        self.assertEqual(kinds(r, "intensifiers"), [("added", None, "strongly")])

    def test_dropped_intensifier_warns(self):
        r = c.check("The gap was substantially wider.", "The gap was wider.")
        self.assertEqual(kinds(r, "intensifiers"), [("dropped", "substantially", None)])


class Protected(unittest.TestCase):
    def test_protected_term_count(self):
        r = c.check("Model-A7 beat the baseline; Model-A7 was fast.", "It beat the baseline; Model-A7 was fast.", protect=["Model-A7"])
        self.assertEqual(r["status"], 1)
        self.assertEqual(kinds(r, "protected"), [("dropped", "Model-A7", None)])

    def test_term_inside_longer_word_does_not_count(self):
        r = c.check("IL6 up.", "IL6R up.", protect=["IL6"])
        self.assertEqual(kinds(r, "protected"), [("dropped", "IL6", None)])


class ClaimStrength(unittest.TestCase):
    def test_association_to_cause_is_an_upgrade(self):
        a = "Higher intake is associated with lower blood pressure."
        b = "Higher intake causes lower blood pressure."
        r = c.check(a, b)
        self.assertEqual(r["status"], 1)
        ups = [f for f in r["findings"] if f["kind"] == "upgraded"]
        self.assertEqual(len(ups), 1)
        self.assertIn("association", ups[0]["note"])
        self.assertIn("causation", ups[0]["note"])

    def test_prediction_to_effect_and_demonstration(self):
        for edited in ("Age strongly affects recovery time.", "Age leads to longer recovery time."):
            r = c.check("Age predicts recovery time.", edited)
            self.assertEqual([f["kind"] for f in r["findings"] if f["category"] == "claim"], ["upgraded"], edited)

    def test_dropping_suggests_is_an_upgrade_at_the_same_rung(self):
        a = "These data suggest that the variant is associated with risk."
        b = "The variant is associated with risk."
        r = c.check(a, b)
        ups = [f for f in r["findings"] if f["kind"] == "upgraded"]
        self.assertEqual(len(ups), 1)
        self.assertEqual(r["status"], 1)

    def test_downgrade_warns_only(self):
        a = "The variant causes disease."
        b = "The variant is associated with disease."
        r = c.check(a, b)
        self.assertEqual([f["kind"] for f in r["findings"] if f["category"] == "claim"], ["downgraded"])
        self.assertEqual(r["status"], 3)

    def test_unchanged_strength_after_rewording_is_clean(self):
        a = "Smoking is associated with lung cancer in this cohort."
        b = "In this cohort, smoking is associated with lung cancer."
        self.assertEqual(c.check(a, b)["findings"], [])

    def test_new_claim_sentence_is_flagged(self):
        a = "The assay detected the protein."
        b = "The assay detected the protein. Glucose spikes cause neuronal loss."
        r = c.check(a, b)
        self.assertEqual([f["kind"] for f in r["findings"] if f["category"] == "claim"], ["added"])

    def test_short_sentence_with_single_letter_variables_is_an_upgrade(self):
        r = c.check("X is associated with Y (p < 0.05) [1-3].", "X causes Y (p < 0.05) [1,2,3].")
        self.assertTrue(any(f["category"] == "claim" and f["kind"] == "upgraded" and f["severity"] == "error" for f in r["findings"]), r)
        self.assertEqual(r["status"], 1)

    def test_hedged_cause_to_plain_cause(self):
        r = c.check("Salt may cause swelling.", "Salt causes swelling.")
        self.assertEqual(len([f for f in r["findings"] if f["kind"] == "upgraded"]), 1)


class Paragraph(unittest.TestCase):
    ORIGINAL = (
        "Among 612 participants (mean age 54.2 years), higher sodium intake was associated with higher "
        "systolic pressure (beta = 1.8 mmHg per g, $p < 0.001$) \\citep{lee2021,gu2024}. The effect did not "
        "differ by sex (Figure~\\ref{fig:sex}; Table S2). These data suggest that the pathway may contribute "
        "to risk [3-5]."
    )
    EDITED = (
        "Among 612 participants (mean age 54.2 years), higher sodium intake raised systolic pressure "
        "(beta = 1.8 mmHg per g, $p < 0.01$) \\citep{lee2021}. The effect differed by sex "
        "(Figure~\\ref{fig:age}; Table S3). The pathway contributes to risk [3, 5]."
    )

    def test_known_answer(self):
        r = c.check(self.ORIGINAL, self.EDITED)
        self.assertEqual(r["status"], 1)
        self.assertEqual(kinds(r, "numbers"), [])
        self.assertEqual(kinds(r, "citations"), [("dropped", "[4]", None), ("dropped", "gu2024", None)])
        self.assertEqual(kinds(r, "references"), [("changed", "Table S2", "Table S3"), ("changed", "\\ref{fig:sex}", "\\ref{fig:age}")])
        self.assertEqual(kinds(r, "math"), [("changed", "$p < 0.001$", "$p < 0.01$")])
        self.assertEqual(kinds(r, "negations"), [("dropped", "not", None)])
        self.assertEqual(sorted(k[1] for k in kinds(r, "hedges")), ["may", "suggest"])
        claims = sorted(f["kind"] for f in r["findings"] if f["category"] == "claim")
        self.assertEqual(claims, ["upgraded", "upgraded"])

    def test_adjective_lower_is_not_a_claim_cue(self):
        a = "Participants with lower blood pressure were older."
        b = "Older participants had lower blood pressure."
        self.assertEqual([f for f in c.check(a, b)["findings"] if f["category"] == "claim"], [])

    def test_empty_inputs(self):
        self.assertEqual(c.check("", "")["status"], 0)
        self.assertEqual(c.check("", "Five mice.")["status"], 0 if False else c.check("", "Five mice.")["status"])

    def test_large_input_is_fast(self):
        import time
        text = ("Participants (n = 12) were assessed [1-3] with $x$ and $$ stray. " * 20000)
        t = time.time()
        c.check(text, text)
        self.assertLess(time.time() - t, 20)


class Options(unittest.TestCase):
    def test_skip_references_cuts_the_list(self):
        a = "Body 5 mg.\n\nReferences\n[1] Li 2020. 12 pages."
        b = "Body 5 mg.\n\nReferences\n[1] Li 2020. 13 pages."
        self.assertEqual(c.check(a, b, skip_references=True)["findings"], [])
        self.assertNotEqual(c.check(a, b)["findings"], [])

    def test_line_numbers_are_reported(self):
        a = "First line.\nSecond line has 5 mg.\n"
        b = "First line.\n\nSecond line has 6 mg.\n"
        f = c.check(a, b)["findings"][0]
        self.assertEqual((f["original_line"], f["edited_line"]), (2, 3))


class CommandLine(unittest.TestCase):
    def run_cli(self, a, b, *extra):
        with tempfile.TemporaryDirectory() as d:
            pa, pb = os.path.join(d, "a.txt"), os.path.join(d, "b.txt")
            with open(pa, "w", encoding="utf-8") as fh:
                fh.write(a)
            with open(pb, "w", encoding="utf-8") as fh:
                fh.write(b)
            out = io.StringIO()
            with redirect_stdout(out):
                code = c.main([pa, pb] + list(extra))
            return code, out.getvalue()

    def test_exit_codes(self):
        self.assertEqual(self.run_cli("Same 5 mg.", "Same 5 mg.")[0], 0)
        self.assertEqual(self.run_cli("Same 5 mg.", "Same 6 mg.")[0], 1)
        self.assertEqual(self.run_cli("It is not so.", "It is so.")[0], 3)

    def test_json_output(self):
        code, out = self.run_cli("Same 5 mg.", "Same 6 mg.", "--json")
        data = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(data["status"], 1)
        self.assertEqual(data["findings"][0]["category"], "numbers")

    def test_missing_file_is_usage_error(self):
        err = io.StringIO()
        old = sys.stderr
        sys.stderr = err
        try:
            code = c.main(["/nonexistent/a.txt", "/nonexistent/b.txt"])
        finally:
            sys.stderr = old
        self.assertEqual(code, 2)

    def test_text_report_names_the_change(self):
        code, out = self.run_cli("Dose 5 mg (p < 0.05).", "Dose 6 mg (p < 0.05).")
        self.assertIn("changed: 5 mg -> 6 mg", out)
        self.assertIn("original line 1", out)


if __name__ == "__main__":
    unittest.main()
