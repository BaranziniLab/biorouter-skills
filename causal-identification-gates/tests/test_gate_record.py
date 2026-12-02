"""Tests for gate_record.py and for the method rules the skill's text must keep."""
import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import gate_record as g  # noqa: E402


def run(argv):
    out = io.StringIO()
    with redirect_stdout(out):
        try:
            code = g.main(argv)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else str(e.code)
    return code, out.getvalue()


def fill(doc, status="pass", skip=()):
    for i in g.items_for(doc["designs"]):
        if i not in skip:
            doc["answers"][i] = {"status": status, "note": "checked"}
    return doc


class SummaryTests(unittest.TestCase):
    def base(self, designs=("iv",)):
        return {"schemaVersion": 1, "designs": list(designs), "answers": {}}

    def test_empty_is_incomplete(self):
        s = g.summarize(self.base())
        self.assertEqual(s["verdict"], "incomplete")
        self.assertEqual(len(s["open"]), len(g.items_for(["iv"])))

    def test_all_pass(self):
        self.assertEqual(g.summarize(fill(self.base()))["verdict"], "pass")

    def test_one_caveat_is_caveated_pass(self):
        d = fill(self.base())
        d["answers"]["iv_monotonicity"]["status"] = "caveat"
        s = g.summarize(d)
        self.assertEqual(s["verdict"], "caveated pass")
        self.assertEqual(s["caveat"], ["iv_monotonicity"])

    def test_fail_dominates_open_items(self):
        d = self.base()
        d["answers"]["iv_exclusion"] = {"status": "fail", "note": "rainfall affects yield directly"}
        self.assertEqual(g.summarize(d)["verdict"], "fail")

    def test_early_stop_skips_phase_three(self):
        d = fill(self.base())
        d["answers"]["iv_exclusion"]["status"] = "fail"
        s = g.summarize(d)
        phase3 = [r for r in s["items"] if r["phase"] == 3]
        self.assertTrue(phase3)
        self.assertTrue(all(r["status"] == "not evaluated" for r in phase3))
        self.assertEqual(s["fail"], ["iv_exclusion"])

    def test_phase_three_fail_does_not_hide_other_phase_three(self):
        d = fill(self.base())
        d["answers"]["iv_relevance"]["status"] = "fail"
        s = g.summarize(d)
        self.assertEqual(s["verdict"], "fail")
        self.assertFalse(any(r["status"] == "not evaluated" for r in s["items"]))

    def test_two_designs_union_of_items(self):
        ids = g.items_for(["iv", "observational"])
        self.assertIn("iv_exclusion", ids)
        self.assertIn("obs_confounders", ids)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual([g.ITEM_TABLE[i][0] for i in ids], sorted(g.ITEM_TABLE[i][0] for i in ids))

    def test_allowed_language_by_verdict(self):
        d = self.base()
        d["answers"]["iv_exclusion"] = {"status": "fail", "note": "x"}
        self.assertIn("associational", g.summarize(d)["allowedLanguage"])
        self.assertTrue(g.summarize(self.base())["allowedLanguage"].startswith("none yet"))


class ValidationTests(unittest.TestCase):
    def test_table_is_sound(self):
        for design, rows in g.DESIGN_ITEMS.items():
            self.assertTrue(any(p == 2 for _, p, _ in rows), design + " needs a core-assumption item")
            for i, p, text in rows:
                self.assertIn(p, (2, 3))
                self.assertTrue(text.endswith("."))
        for i, p, _ in g.UNIVERSAL:
            self.assertEqual(p, 1)
        self.assertEqual(len(g.ITEM_TABLE), len(g.UNIVERSAL) + sum(len(r) for r in g.DESIGN_ITEMS.values()))

    def test_unknown_design_and_item_refused(self):
        bad = g.validate_record({"schemaVersion": 1, "designs": ["magic"], "answers": {}})
        self.assertTrue(any("allowlist" in b for b in bad))
        bad = g.validate_record({"schemaVersion": 1, "designs": ["iv"], "answers": {"rdd_local": {"status": "pass", "note": "x"}}})
        self.assertTrue(any("not allowed" in b for b in bad))
        bad = g.validate_record({"schemaVersion": 1, "designs": ["iv"], "answers": {"__import__": {"status": "pass", "note": "x"}}})
        self.assertTrue(bad)

    def test_status_and_note_rules(self):
        base = {"schemaVersion": 1, "designs": ["iv"], "answers": {}}
        for ans in ({"status": "maybe", "note": "x"}, {"status": "pass", "note": ""}, {"status": "pass", "note": "x" * 301},
                    {"status": "pass", "note": "x", "extra": 1}, {"status": "pass"}):
            d = json.loads(json.dumps(base))
            d["answers"]["iv_exclusion"] = ans
            self.assertTrue(g.validate_record(d), ans)

    def test_extra_keys_and_bad_version(self):
        self.assertTrue(g.validate_record({"schemaVersion": 2, "designs": ["iv"], "answers": {}}))
        self.assertTrue(g.validate_record({"schemaVersion": 1, "designs": ["iv"], "answers": {}, "run": "rm -rf"}))
        self.assertTrue(g.validate_record([]))


class CliTests(unittest.TestCase):
    def test_round_trip_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "gate.json")
            self.assertEqual(run(["init", f, "--design", "did"])[0], 0)
            self.assertNotEqual(run(["init", f, "--design", "did"])[0], 0)  # never overwrites
            self.assertEqual(run(["record", f, "did_parallel", "caveat", "--note", "no control for the shock"])[0], 0)
            code, out = run(["summary", f])
            self.assertEqual(code, 1)
            self.assertIn("incomplete", out)
            for i in g.items_for(["did"]):
                if i != "did_parallel":
                    run(["record", f, i, "pass", "--note", "ok"])
            code, out = run(["summary", f, "--json"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["verdict"], "caveated pass")
            self.assertEqual(os.listdir(t), ["gate.json"])  # no temp file left behind

    def test_record_refuses_item_outside_allowlist(self):
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "gate.json")
            run(["init", f, "--design", "iv"])
            code, _ = run(["record", f, "rdd_local", "pass", "--note", "x"])
            self.assertNotEqual(code, 0)
            code, _ = run(["record", f, "iv_exclusion", "pass", "--note", "   "])
            self.assertNotEqual(code, 0)
            with open(f) as fh:
                self.assertEqual(json.load(fh)["answers"], {})

    def test_hand_edited_record_is_rejected_on_read(self):
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "gate.json")
            with open(f, "w") as fh:
                json.dump({"schemaVersion": 1, "designs": ["iv"], "answers": {"iv_exclusion": {"status": "great", "note": "x"}}}, fh)
            self.assertNotEqual(run(["summary", f])[0], 0)
            with open(f, "w") as fh:
                fh.write("not json")
            self.assertNotEqual(run(["summary", f])[0], 0)
            self.assertNotEqual(run(["summary", os.path.join(t, "gate.txt")])[0], 0)

    def test_listing(self):
        code, out = run(["designs"])
        self.assertEqual(out.split(), list(g.DESIGNS))
        code, out = run(["items", "rdd"])
        self.assertIn("rdd_no_sorting", out)
        self.assertNotIn("iv_exclusion", out)


class PinnedAllowlistTests(unittest.TestCase):
    def test_script_has_no_way_to_run_code_or_reach_the_network(self):
        with open(os.path.join(SKILL, "scripts", "gate_record.py")) as fh:
            code = fh.read()
        body = code.split('"""', 2)[2]
        for word in ("subprocess", "socket", "urllib", "requests", "http", "eval(", "exec(", "os.system", "importlib", "__import__", "pickle"):
            self.assertNotIn(word, body, word)

    def test_no_self_modifying_lessons_mechanism(self):
        for root, _, files in os.walk(SKILL):
            if "tests" in root.split(os.sep):
                continue
            for name in files:
                if name.endswith((".md", ".py", ".json")):
                    with open(os.path.join(root, name)) as fh:
                        text = fh.read().lower()
                    self.assertNotIn("lessons.md", text, name)
                    self.assertNotIn("self-correction", text, name)


class MethodRuleTests(unittest.TestCase):
    """The method errors this skill replaced must not come back."""

    def texts(self):
        out = {}
        for root, _, files in os.walk(SKILL):
            if "tests" in root.split(os.sep) or "scripts" in root.split(os.sep):
                continue
            for name in files:
                if name.endswith(".md") and name not in ("PROVENANCE.md",):
                    with open(os.path.join(root, name)) as fh:
                        out[os.path.normpath(os.path.join(os.path.relpath(root, SKILL), name))] = fh.read()
        return out

    def test_f_above_ten_is_never_the_rule(self):
        pat = re.compile(r"F\s*(>|above|greater than|exceeds)\s*10|F\s*<\s*10", re.I)
        for name, text in self.texts().items():
            for line in text.splitlines():
                if pat.search(line):
                    self.assertTrue(re.search(r"never|not |no longer|obsolete|rule of thumb", line, re.I), name + ": " + line)

    def test_104_7_is_attributed(self):
        text = self.texts()["references/design-checklists.md"]
        self.assertIn("104.7", text)
        line = [l for l in text.splitlines() if "104.7" in l][0]
        for name in ("Lee", "McCrary", "Moreira", "Porter", "2022"):
            self.assertIn(name, line)

    def test_pretrend_pretest_does_not_establish_parallel_trends(self):
        text = self.texts()["references/design-checklists.md"] + self.texts()["references/assumptions.md"]
        self.assertRegex(text, r"(?i)non-significant (pre-trend|pretest|pre-test)[^.]*(does|do) not (establish|show|prove)")
        self.assertIn("Roth", text)

    def test_staggered_did_names_already_treated_controls(self):
        text = self.texts()["references/design-checklists.md"]
        self.assertRegex(text, r"(?i)already[- ]treated")

    def test_routes_are_named(self):
        skill = self.texts()["SKILL.md"]
        for target in ("target-trial-emulation", "causal-genomics", "econometrics-toolkit", "robustness-and-sensitivity-analysis"):
            self.assertIn(target, skill)

    def test_required_references_exist(self):
        for name in ("design-checklists.md", "biases.md", "assumptions.md", "dag-in-code.md"):
            self.assertTrue(os.path.exists(os.path.join(SKILL, "references", name)), name)

    def test_every_script_item_is_described_in_the_checklists(self):
        text = self.texts()["references/design-checklists.md"]
        for design in g.DESIGNS:
            self.assertIn("`" + design + "`", text, design)


if __name__ == "__main__":
    unittest.main()
