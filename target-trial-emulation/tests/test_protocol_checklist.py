"""Tests for protocol_checklist.py and for the rules the skill's text must keep. All data here are invented."""
import copy
import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import protocol_checklist as pc  # noqa: E402


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = pc.main(argv)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 2
    return code, out.getvalue(), err.getvalue()


def good():
    """An invented table that passes every check."""
    doc = pc.template()
    doc["question"] = "Does starting drug A rather than drug B lower the risk of event E within 2 years in adults with condition C?"
    for name in pc.ELEMENTS:
        doc["elements"][name] = {"target": "as in the written protocol for " + name, "emulation": "from the OMOP tables", "fit": "exact", "imperfection": ""}
    doc["design"].update({
        "protocol_written_before_data": True, "time_zero_aligned": True, "new_user": True, "comparator": "active",
        "strategy_type": "initiation", "grace_period_days": 0, "causal_contrast": "itt_analogue",
    })
    doc["confounding"].update({"baseline_confounders": ["age band", "sex", "baseline comorbidity count"],
                               "all_measured_at_or_before_time_zero": True, "overlap_planned": True, "balance_planned": True})
    doc["controls"].update({"negative_control_exposure": True, "negative_control_outcome": True, "bias_analysis_planned": True})
    doc["data"].update({"source": "omop", "code_lists_recorded": True, "code_list_vocabulary_and_version": "RxNorm and SNOMED, release recorded in the project folder"})
    doc["governance"].update({"irb_status": "approved", "data_use_agreement": "in_place", "minimum_necessary": True,
                              "record_level_data_in_chat": False, "small_cell_threshold": 11,
                              "exports_leave_private_chat": False})
    doc["reporting"]["guidelines"] = ["TARGET", "RECORD-PE"]
    return doc


def status(doc, cid):
    rec = pc.evaluate(doc)
    return next(r["status"] for r in rec["checks"] if r["check"] == cid)


class TableShapeTests(unittest.TestCase):
    def test_good_table_is_valid_and_passes(self):
        self.assertEqual(pc.validate_table(good()), [])
        rec = pc.evaluate(good())
        self.assertEqual(rec["verdict"], "pass", rec["fail"] + rec["caveat"])
        self.assertEqual([r["check"] for r in rec["checks"]], pc.CHECK_IDS)

    def test_blank_template_is_valid_but_fails_closed(self):
        t = pc.template()
        self.assertEqual(pc.validate_table(t), [])
        rec = pc.evaluate(t)
        self.assertEqual(rec["verdict"], "fail")
        self.assertGreaterEqual(len(rec["fail"]), 20)

    def test_every_check_has_one_row_and_text(self):
        self.assertEqual(len(pc.CHECK_IDS), len(set(pc.CHECK_IDS)))
        rec = pc.evaluate(good())
        self.assertEqual(sorted(r["check"] for r in rec["checks"]), sorted(pc.CHECK_IDS))
        for text in pc.CHECK_TEXT.values():
            self.assertTrue(text.endswith("."))

    def test_unknown_keys_and_types_refused(self):
        d = good(); d["run"] = "rm -rf /"
        self.assertTrue(pc.validate_table(d))
        d = good(); d["design"]["command"] = "x"
        self.assertTrue(pc.validate_table(d))
        d = good(); d["elements"]["magic"] = {}
        self.assertTrue(pc.validate_table(d))
        d = good(); d["elements"]["outcome"]["fit"] = "perfect"
        self.assertTrue(pc.validate_table(d))
        d = good(); d["design"]["new_user"] = "yes"
        self.assertTrue(pc.validate_table(d))
        d = good(); d["design"]["comparator"] = "placebo"
        self.assertTrue(pc.validate_table(d))
        d = good(); d["governance"]["small_cell_threshold"] = True
        self.assertTrue(pc.validate_table(d))
        d = good(); d["governance"]["small_cell_threshold"] = -1
        self.assertTrue(pc.validate_table(d))
        d = good(); d["elements"]["outcome"]["target"] = "x" * 401
        self.assertTrue(pc.validate_table(d))
        d = good(); d["schemaVersion"] = 2
        self.assertTrue(pc.validate_table(d))
        self.assertTrue(pc.validate_table([]))
        d = good(); d["confounding"] = []
        self.assertTrue(pc.validate_table(d))


class CheckRuleTests(unittest.TestCase):
    def mutate(self, fn):
        d = good()
        fn(d)
        self.assertEqual(pc.validate_table(d), [])
        return d

    def test_protocol_before_data(self):
        self.assertEqual(status(self.mutate(lambda d: d["design"].update(protocol_written_before_data=False)), "protocol_before_data"), "caveat")
        self.assertEqual(status(self.mutate(lambda d: d["design"].update(protocol_written_before_data=None)), "protocol_before_data"), "fail")

    def test_identifier_screen(self):
        for text in ("contact jane@example.org", "call 415-555-0123", "ssn 123-45-6789", "record 12345678"):
            d = self.mutate(lambda d, t=text: d["elements"]["outcome"].update(emulation=t))
            self.assertEqual(status(d, "no_identifiers"), "fail", text)
            self.assertEqual(pc.evaluate(d)["verdict"], "fail")
        d = self.mutate(lambda d: d["confounding"].update(baseline_confounders=["mrn 99887766"]))
        self.assertEqual(status(d, "no_identifiers"), "fail")
        d = self.mutate(lambda d: d["elements"]["follow_up"].update(emulation="2015 to 2020, cohort of 5000"))
        self.assertEqual(status(d, "no_identifiers"), "pass")

    def test_full_dates_are_a_caveat(self):
        d = self.mutate(lambda d: d["elements"]["follow_up"].update(emulation="ends 2020-12-31"))
        self.assertEqual(status(d, "dates_are_not_individual"), "caveat")
        self.assertEqual(pc.evaluate(d)["verdict"], "caveated pass")

    def test_target_written_before_emulation(self):
        d = self.mutate(lambda d: d["elements"]["outcome"].update(target=""))
        self.assertEqual(status(d, "target_written"), "fail")

    def test_emulation_fit_rules(self):
        d = self.mutate(lambda d: d["elements"]["time_zero"].update(fit="approximate", imperfection="grace period of 30 days"))
        self.assertEqual(status(d, "emulation_time_zero"), "caveat")
        d = self.mutate(lambda d: d["elements"]["time_zero"].update(fit="approximate", imperfection=""))
        self.assertEqual(status(d, "emulation_time_zero"), "fail")
        d = self.mutate(lambda d: d["elements"]["assignment"].update(fit="not_emulable", imperfection="no randomisation"))
        self.assertEqual(status(d, "emulation_assignment"), "fail")
        d = self.mutate(lambda d: d["elements"]["outcome"].update(emulation=""))
        self.assertEqual(status(d, "emulation_outcome"), "fail")
        d = self.mutate(lambda d: d["elements"]["outcome"].update(fit=""))
        self.assertEqual(status(d, "emulation_outcome"), "fail")

    def test_assignment_cannot_be_exact_claimed_silently(self):
        # the table cannot make a failed element pass by adding words: not_emulable always fails
        d = self.mutate(lambda d: d["elements"]["eligibility"].update(fit="not_emulable", emulation="fine", imperfection="fine"))
        self.assertEqual(pc.evaluate(d)["verdict"], "fail")

    def test_time_zero_alignment(self):
        self.assertEqual(status(self.mutate(lambda d: d["design"].update(time_zero_aligned=False)), "time_zero_aligned"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["design"].update(time_zero_aligned=None)), "time_zero_aligned"), "fail")

    def test_confounders(self):
        self.assertEqual(status(self.mutate(lambda d: d["confounding"].update(all_measured_at_or_before_time_zero=False)), "confounders_before_time_zero"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["confounding"].update(baseline_confounders=[])), "confounders_before_time_zero"), "fail")

    def test_user_and_comparator(self):
        d = self.mutate(lambda d: d["design"].update(new_user=False))
        self.assertEqual(status(d, "user_definition"), "fail")
        d = self.mutate(lambda d: d["design"].update(new_user=False, prevalent_user_reason="no washout data before 2018"))
        self.assertEqual(status(d, "user_definition"), "caveat")
        d = self.mutate(lambda d: d["design"].update(comparator="nonuser"))
        self.assertEqual(status(d, "comparator"), "fail")
        d = self.mutate(lambda d: d["design"].update(comparator="nonuser", comparator_reason="no second drug is used for condition C"))
        self.assertEqual(status(d, "comparator"), "caveat")
        d = self.mutate(lambda d: d["design"].update(comparator="none"))
        self.assertEqual(status(d, "comparator"), "fail")

    def test_strategy_and_grace_period(self):
        self.assertEqual(status(self.mutate(lambda d: d["design"].update(grace_period_days=None)), "strategy_and_grace_period"), "fail")
        d = self.mutate(lambda d: d["design"].update(grace_period_days=30))
        self.assertEqual(status(d, "strategy_and_grace_period"), "caveat")
        d = self.mutate(lambda d: d["design"].update(grace_period_days=30, grace_period_handling="clone each person into both arms, censor at deviation, weight"))
        self.assertEqual(status(d, "strategy_and_grace_period"), "pass")
        d = self.mutate(lambda d: d["design"].update(strategy_type="sustained"))
        self.assertEqual(status(d, "strategy_and_grace_period"), "fail")
        d = self.mutate(lambda d: d["design"].update(strategy_type="sustained", sustained_method="clone_censor_weight"))
        self.assertEqual(status(d, "strategy_and_grace_period"), "pass")

    def test_contrast(self):
        self.assertEqual(status(self.mutate(lambda d: d["design"].update(causal_contrast="pp_analogue")), "contrast_analogue"), "fail")
        d = self.mutate(lambda d: d["design"].update(causal_contrast="pp_analogue", adherence_adjustment=True))
        self.assertEqual(status(d, "contrast_analogue"), "pass")
        self.assertEqual(status(self.mutate(lambda d: d["design"].update(causal_contrast="")), "contrast_analogue"), "fail")

    def test_diagnostics_and_controls(self):
        self.assertEqual(status(self.mutate(lambda d: d["confounding"].update(balance_planned=False)), "overlap_and_balance"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["controls"].update(negative_control_outcome=False)), "negative_controls"), "caveat")
        d = self.mutate(lambda d: d["controls"].update(negative_control_outcome=None, negative_control_exposure=None))
        self.assertEqual(status(d, "negative_controls"), "fail")
        d = self.mutate(lambda d: d["controls"].update(negative_control_outcome=None, negative_control_exposure=None, negative_controls_reason="no credible negative control exists for this pair"))
        self.assertEqual(status(d, "negative_controls"), "caveat")
        self.assertEqual(status(self.mutate(lambda d: d["controls"].update(bias_analysis_planned=False)), "bias_analysis_handoff"), "caveat")

    def test_data_access_rules(self):
        self.assertEqual(status(self.mutate(lambda d: d["data"].update(code_lists_recorded=False)), "code_lists_recorded"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["data"].update(code_list_vocabulary_and_version="")), "code_lists_recorded"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["data"].update(source="cdw")), "data_source_order"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["data"].update(source="cdw", cdw_reason="needs note-derived severity the OMOP copy lacks")), "data_source_order"), "caveat")
        self.assertEqual(status(self.mutate(lambda d: d["data"].update(source="")), "data_source_order"), "fail")

    def test_governance_rules(self):
        for v in ("pending", "unknown", ""):
            self.assertEqual(status(self.mutate(lambda d, v=v: d["governance"].update(irb_status=v)), "irb_status"), "fail")
            self.assertEqual(status(self.mutate(lambda d, v=v: d["governance"].update(data_use_agreement=v)), "data_use_agreement"), "fail")
        for v in ("exempt", "not_human_subjects"):
            self.assertEqual(status(self.mutate(lambda d, v=v: d["governance"].update(irb_status=v)), "irb_status"), "pass")
        self.assertEqual(status(self.mutate(lambda d: d["governance"].update(data_use_agreement="not_needed")), "data_use_agreement"), "pass")
        self.assertEqual(status(self.mutate(lambda d: d["governance"].update(minimum_necessary=None)), "minimum_necessary"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["governance"].update(record_level_data_in_chat=True)), "no_record_level_data_in_chat"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["governance"].update(record_level_data_in_chat=None)), "no_record_level_data_in_chat"), "fail")

    def test_small_cell_threshold(self):
        self.assertEqual(status(self.mutate(lambda d: d["governance"].update(small_cell_threshold=None)), "small_cell_suppression"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["governance"].update(small_cell_threshold=0)), "small_cell_suppression"), "fail")
        self.assertEqual(status(self.mutate(lambda d: d["governance"].update(small_cell_threshold=5)), "small_cell_suppression"), "caveat")
        self.assertEqual(status(self.mutate(lambda d: d["governance"].update(small_cell_threshold=20)), "small_cell_suppression"), "pass")

    def test_export_needs_deidentification(self):
        d = self.mutate(lambda d: d["governance"].update(exports_leave_private_chat=True))
        self.assertEqual(status(d, "export_deidentified"), "fail")
        d = self.mutate(lambda d: d["governance"].update(exports_leave_private_chat=True, deidentification_applied=True))
        self.assertEqual(status(d, "export_deidentified"), "pass")
        d = self.mutate(lambda d: d["governance"].update(exports_leave_private_chat=None))
        self.assertEqual(status(d, "export_deidentified"), "fail")

    def test_reporting(self):
        self.assertEqual(status(self.mutate(lambda d: d["reporting"].update(guidelines=["target", "record"])), "reporting_guidelines"), "pass")
        self.assertEqual(status(self.mutate(lambda d: d["reporting"].update(guidelines=["TARGET"])), "reporting_guidelines"), "caveat")
        self.assertEqual(status(self.mutate(lambda d: d["reporting"].update(guidelines=["STROBE"])), "reporting_guidelines"), "fail")

    def test_one_fail_dominates(self):
        d = self.mutate(lambda d: d["design"].update(time_zero_aligned=False))
        rec = pc.evaluate(d)
        self.assertEqual(rec["verdict"], "fail")
        self.assertEqual(rec["fail"], ["time_zero_aligned"])


class CliTests(unittest.TestCase):
    def test_template_round_trip(self):
        code, out, _ = run(["template"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), pc.template())

    def test_checks_listing(self):
        code, out, _ = run(["checks"])
        self.assertEqual(code, 0)
        self.assertEqual([l.split()[0] for l in out.splitlines()], pc.CHECK_IDS)

    def test_exit_codes_and_out_file(self):
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "protocol.json")
            rec_path = os.path.join(t, "record.json")
            with open(f, "w") as fh:
                json.dump(good(), fh)
            code, out, _ = run(["check", f, "--out", rec_path])
            self.assertEqual(code, 0)
            self.assertIn("verdict: pass", out)
            with open(rec_path) as fh:
                self.assertEqual(json.load(fh)["verdict"], "pass")
            code, _, err = run(["check", f, "--out", rec_path])  # never overwrites
            self.assertEqual(code, 2)
            self.assertIn("never overwrites", err)
            self.assertEqual(sorted(os.listdir(t)), ["protocol.json", "record.json"])  # no temp file left behind
            bad = good(); bad["design"]["time_zero_aligned"] = False
            with open(f, "w") as fh:
                json.dump(bad, fh)
            code, out, _ = run(["check", f, "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out)["verdict"], "fail")

    def test_unreadable_inputs_exit_two(self):
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "p.json")
            with open(f, "w") as fh:
                fh.write("not json")
            self.assertEqual(run(["check", f])[0], 2)
            self.assertEqual(run(["check", os.path.join(t, "missing.json")])[0], 2)
            self.assertEqual(run(["check", os.path.join(t, "p.txt")])[0], 2)
            with open(f, "w") as fh:
                fh.write(" " * (pc.MAX_FILE_BYTES + 1))
            self.assertEqual(run(["check", f])[0], 2)
            with open(f, "w") as fh:
                json.dump({"schemaVersion": 1, "surprise": 1}, fh)
            self.assertEqual(run(["check", f])[0], 2)

    def test_input_file_is_not_modified(self):
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "protocol.json")
            with open(f, "w") as fh:
                json.dump(good(), fh)
            with open(f) as fh:
                before = fh.read()
            run(["check", f])
            with open(f) as fh:
                self.assertEqual(fh.read(), before)


class ScriptSafetyTests(unittest.TestCase):
    def test_script_has_no_way_to_run_code_or_reach_the_network(self):
        with open(os.path.join(SKILL, "scripts", "protocol_checklist.py")) as fh:
            code = fh.read()
        body = code.split('"""', 2)[2]
        for word in ("subprocess", "socket", "urllib", "requests", "http", "eval(", "exec(", "os.system", "importlib", "__import__", "pickle", "shutil"):
            self.assertNotIn(word, body, word)


class SkillTextTests(unittest.TestCase):
    def read_all(self):
        texts = {}
        for root, _, files in os.walk(SKILL):
            if "tests" in root.split(os.sep) or "__pycache__" in root:
                continue
            for name in files:
                if name.endswith((".md", ".py")):
                    path = os.path.join(root, name)
                    with open(path, encoding="utf-8") as fh:
                        texts[os.path.relpath(path, SKILL)] = fh.read()
        return texts

    def test_no_em_dashes(self):
        for name, text in self.read_all().items():
            self.assertNotIn(chr(0x2014), text, name)

    def test_vendor_eval_json_is_not_shipped(self):
        for root, _, files in os.walk(SKILL):
            for name in files:
                self.assertFalse(name.startswith("eval_report"), name)
                self.assertFalse(name.endswith("_result.json"), name)

    def test_vendor_text_that_must_not_return(self):
        for name, text in self.read_all().items():
            low = text.lower()
            self.assertNotIn("production ready", low, name)
            self.assertNotIn("you are an expert", low, name)
            self.assertNotIn("this skill is designed to build", low, name)

    def test_required_method_words_are_in_the_skill(self):
        skill = self.read_all()["SKILL.md"]
        for word in ("Hernan", "TARGET", "RECORD", "STROBE", "time zero", "new-user", "active-comparator", "grace period",
                     "clone", "negative control", "robustness-and-sensitivity-analysis", "UCSF OMOP", "phi-deidentification",
                     "counts only", "IRB", "data use agreement", "minimum necessary", "small-cell", "causal-identification-gates",
                     "causal-heterogeneity-policy-learning", "clinical-biostatistics", "clinical-ai-modeling"):
            self.assertIn(word, skill, word)
        rule = " ".join(skill[skill.index("No data query without approval"):].split())
        self.assertLess(rule.index("UCSF OMOP"), rule.index("UCSF Clinical Data Warehouse"))

    def test_references_exist_and_are_linked(self):
        skill = self.read_all()["SKILL.md"]
        for ref in os.listdir(os.path.join(SKILL, "references")):
            self.assertIn("references/" + ref, skill, ref)

    def test_bias_table_names_every_required_bias_with_a_fix(self):
        text = self.read_all()[os.path.join("references", "biases.md")].lower()
        for bias in ("immortal time", "prevalent user", "confounding by indication", "collider", "index-event",
                     "post-treatment", "informative censoring"):
            self.assertIn(bias, text, bias)
        self.assertIn("design fix", text)

    def test_no_dose_or_clinical_threshold_numbers(self):
        # research only, fail closed: no doses, no drug names with amounts, no treatment thresholds
        for name, text in self.read_all().items():
            self.assertIsNone(re.search(r"\b\d+(\.\d+)?\s?(mg|mcg|ug|iu|ml|mmhg|mmol)\b", text, re.I), name)


if __name__ == "__main__":
    unittest.main()
