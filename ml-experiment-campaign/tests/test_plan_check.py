import copy
import json
import os
import tempfile
import unittest

from helpers import EXAMPLES, load, run

plan_check = load("plan_check")


def good():
    with open(os.path.join(EXAMPLES, "plan.json"), encoding="utf-8") as fh:
        return json.load(fh)


def errors(plan):
    return plan_check.check(plan)[0]


class PlanCheck(unittest.TestCase):
    def test_example_plan_is_complete(self):
        e, w, s = plan_check.check(good())
        self.assertEqual(e, [])
        self.assertEqual(w, [])
        self.assertEqual(s["must_run_gpu_hours"], 30)
        self.assertEqual(s["claim_ceiling_by_block"]["B1"], "full performance claims")

    def test_three_claims_are_refused(self):
        p = good()
        p["claims"].append(dict(p["claims"][0], id="C3"))
        self.assertTrue(any("ceiling is 2" in m for m in errors(p)))

    def test_anti_claim_is_required(self):
        p = good()
        p["anti_claim"] = "  "
        self.assertTrue(any("anti_claim" in m for m in errors(p)))

    def test_claim_needs_evidence_and_failure_reading(self):
        p = good()
        del p["claims"][0]["minimum_evidence"]
        p["claims"][1]["failure_reading"] = ""
        e = errors(p)
        self.assertTrue(any("minimum_evidence" in m for m in e))
        self.assertTrue(any("failure_reading" in m for m in e))

    def test_block_must_defend_a_known_claim(self):
        p = good()
        p["blocks"][0]["claim"] = "C9"
        e = errors(p)
        self.assertTrue(any("block B1: claim" in m for m in e))

    def test_claim_without_a_block(self):
        p = good()
        p["blocks"] = [b for b in p["blocks"] if b["claim"] != "C2"]
        p["milestones"][3]["blocks"] = ["B4"]
        self.assertTrue(any("claim C2: no block tests it" in m for m in errors(p)))

    def test_eval_type_and_ground_truth(self):
        p = good()
        p["blocks"][0]["eval_type"] = "gold"
        self.assertTrue(any("eval_type" in m for m in errors(p)))
        p = good()
        del p["blocks"][0]["ground_truth_source"]
        self.assertTrue(any("ground_truth_source" in m for m in errors(p)))

    def test_model_built_reference_is_warned(self):
        p = good()
        p["blocks"][0]["ground_truth_source"] = "labels predicted by the baseline model"
        e, w, _ = plan_check.check(p)
        self.assertEqual(e, [])
        self.assertTrue(any("proxy" in m for m in w))

    def test_necessity_check_needs_simpler_alternative(self):
        p = good()
        del p["blocks"][2]["simpler_alternative"]
        self.assertTrue(any("simpler alternative" in m for m in errors(p)))

    def test_milestones_in_order_with_tolerance(self):
        p = good()
        p["milestones"] = list(reversed(p["milestones"]))
        self.assertTrue(any("exactly" in m for m in errors(p)))
        p = good()
        del p["milestones"][1]["tolerance"]
        self.assertTrue(any("tolerance" in m for m in errors(p)))
        p = good()
        p["milestones"][2]["blocks"] = ["B99"]
        self.assertTrue(any("unknown block" in m for m in errors(p)))

    def test_budget(self):
        p = good()
        p["budget_gpu_hours"] = 20
        self.assertTrue(any("must-run blocks need 30" in m for m in errors(p)))
        p = good()
        p["budget_gpu_hours"] = 31
        e, w, _ = plan_check.check(p)
        self.assertEqual(e, [])
        self.assertTrue(any("Cut nice-to-have" in m for m in w))
        p = good()
        p["budget_gpu_hours"] = True
        self.assertTrue(any("budget_gpu_hours" in m for m in errors(p)))

    def test_few_seeds_warn_on_must_run(self):
        p = good()
        p["blocks"][0]["seeds"] = 1
        e, w, _ = plan_check.check(p)
        self.assertEqual(e, [])
        self.assertTrue(any("seed" in m for m in w))

    def test_odd_types_do_not_crash(self):
        for bad in (None, [], "x", {"claims": [[]], "blocks": [{"claim": [], "kind": [], "eval_type": []}],
                                    "milestones": [{"id": "M0", "blocks": 3}]}):
            e, _, _ = plan_check.check(copy.deepcopy(bad))
            self.assertTrue(e)

    def test_cli_exit_codes(self):
        self.assertEqual(run("plan_check.py", os.path.join(EXAMPLES, "plan.json")).returncode, 0)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "p.json")
            with open(path, "w") as fh:
                fh.write("{}")
            self.assertEqual(run("plan_check.py", path).returncode, 1)
            with open(path, "w") as fh:
                fh.write("not json")
            self.assertEqual(run("plan_check.py", path).returncode, 2)
        self.assertEqual(run("plan_check.py").returncode, 2)


if __name__ == "__main__":
    unittest.main()
