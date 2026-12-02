"""Tests for arbor_tree.py, on invented data. Run: python3 -I test_arbor_tree.py"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("arbor_tree.py")
C1 = "a" * 40
C2 = "b" * 40
C3 = "c" * 40


class Run:
    def __init__(self, test):
        self.dir = Path(tempfile.mkdtemp(prefix="arbor-run-"))
        self.run_dir = self.dir / "run"
        self.material = self.dir / "material"
        (self.material / "eval").mkdir(parents=True)
        (self.material / "eval" / "score.py").write_text("print(1)\n")
        (self.material / "data.csv").write_text("x,y\n1,2\n")
        self.test = test

    def call(self, *argv, data=None, expect=0):
        cmd = [sys.executable, "-I", str(SCRIPT), "--run-dir", str(self.run_dir), *argv]
        if data is not None:
            cmd += ["--from-file", "-"]
        proc = subprocess.run(cmd, input=json.dumps(data) if data is not None else None,
                              capture_output=True, text=True)
        self.test.assertEqual(proc.returncode, expect, f"{argv}: {proc.stdout}{proc.stderr}")
        return proc.stdout + proc.stderr

    def spec(self, **over):
        spec = {
            "objective": "raise the score", "metric_direction": "max", "material": str(self.material),
            "dev_eval": {"command": "python3 eval/score.py --split dev", "label": "dev"},
            "test_eval": {"command": "python3 eval/score.py --split test", "label": "held-out"},
            "protected_paths": ["eval", "data.csv"], "branching": 2, "max_depth": 2,
            "limits": {"max_cycles": 4, "max_wall_hours": 24, "max_spend": 10, "spend_unit": "USD"},
            "check_in_every": 2, "min_gain": 0.5,
        }
        spec.update(over)
        return spec

    def ready(self):
        self.call("init", data=self.spec())
        self.call("approve", data={
            "approved_by_person": True, "outbound_calls_reviewed": [],
            "dev_command": "python3 eval/score.py --split dev", "test_command": "python3 eval/score.py --split test"})
        self.call("noise", data={"evaluator": "held_out", "scores": [10.0, 10.2, 9.8, 10.1], "ceiling": 20.0, "smallest_worthwhile_gain": 1.0})
        self.call("baseline", data={"gate_score": 10.0, "commit": C1})

    def candidate(self, hypothesis="add a filter", dev=12.0, commit=C2):
        self.call("add-node", "--parent", "n0", data={"hypothesis": hypothesis})
        self.call("set-evidence", "--node", "n1", data={"dev_score": dev, "result": "ok", "commit": commit, "insight": "x"})
        self.call("check-changes", data={"commit": commit, "base_commit": C1, "changed_paths": ["src/model.py"]})


class ArborTreeTests(unittest.TestCase):
    def test_init_refuses_a_run_folder_inside_a_git_tree(self):
        r = Run(self)
        (r.dir / ".git").mkdir()
        r.call("init", data=r.spec(), expect=1)

    def test_init_needs_a_spend_reason_when_there_is_no_limit(self):
        r = Run(self)
        spec = r.spec()
        spec["limits"] = {"max_cycles": 3, "max_wall_hours": 2, "max_spend": None}
        r.call("init", data=spec, expect=1)
        spec["limits"]["no_spend_reason"] = "local runs only"
        r.call("init", data=spec)

    def test_evaluator_text_is_stored_verbatim_and_never_expanded(self):
        r = Run(self)
        r.ready()
        evil = "run $(touch PWNED) `touch PWNED2` ; rm -rf x"
        r.call("add-node", "--parent", "n0", data={"hypothesis": evil})
        run = json.loads((r.run_dir / "tree.json").read_text())
        self.assertEqual(run["nodes"]["n1"]["hypothesis"], evil)
        self.assertFalse(Path("PWNED").exists())

    def test_node_ids_and_commits_are_validated(self):
        r = Run(self)
        r.ready()
        r.call("add-node", "--parent", "n0; id", data={"hypothesis": "h"}, expect=1)
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"})
        r.call("set-evidence", "--node", "n1", data={"dev_score": 1, "commit": "main"}, expect=1)
        r.call("set-evidence", "--node", "n1", data={"dev_score": 1, "commit": "--upload-pack=x"}, expect=1)
        r.call("set-evidence", "--node", "n1", data={"dev_score": float("nan"), "commit": C2}, expect=1)

    def test_a_changed_evaluator_file_stops_the_run(self):
        r = Run(self)
        r.ready()
        r.call("check-evaluator")
        (r.material / "eval" / "score.py").write_text("print(99)\n")
        out = r.call("check-evaluator", expect=4)
        self.assertIn("protected path 'eval' changed", out)

    def test_a_changed_evaluator_command_stops_the_run(self):
        r = Run(self)
        r.ready()
        run = json.loads((r.run_dir / "run.json").read_text())
        run["dev_eval"]["command"] = "python3 evil.py"
        (r.run_dir / "run.json").write_text(json.dumps(run))
        r.call("check-evaluator", expect=4)
        r.call("cycle", expect=4)
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"}, expect=4)
        r.call("merge", "--node", "n1", data={"test_score": 99, "commit": C2}, expect=4)

    def test_approval_refuses_unconfirmed_or_mismatched_commands(self):
        r = Run(self)
        r.call("init", data=r.spec())
        r.call("approve", data={"approved_by_person": False, "outbound_calls_reviewed": [], "dev_command": "x"}, expect=1)
        r.call("approve", data={"approved_by_person": True, "outbound_calls_reviewed": [],
                                "dev_command": "other", "test_command": "python3 eval/score.py --split test"}, expect=1)
        r.call("approve", data={"approved_by_person": True, "dev_command": "python3 eval/score.py --split dev",
                                "test_command": "python3 eval/score.py --split test"}, expect=1)

    def test_candidates_that_touch_protected_paths_are_refused(self):
        r = Run(self)
        r.ready()
        r.call("check-changes", data={"commit": C2, "changed_paths": ["src/model.py"]})
        out = r.call("check-changes", data={"commit": C2, "changed_paths": ["src/model.py", "eval/score.py"]}, expect=4)
        self.assertIn("eval/score.py", out)
        out = r.call("check-changes", data={"commit": C3, "changed_paths": ["pyproject.toml", ".github/workflows/x.yml"]})
        self.assertIn("pyproject.toml", out)

    def test_the_noise_floor_is_needed_and_sets_the_margin(self):
        r = Run(self)
        r.call("init", data=r.spec())
        r.call("approve", data={"approved_by_person": True, "outbound_calls_reviewed": [],
                                "dev_command": "python3 eval/score.py --split dev", "test_command": "python3 eval/score.py --split test"})
        r.call("baseline", data={"gate_score": 10.0, "commit": C1}, expect=2)
        r.call("noise", data={"evaluator": "held_out", "scores": [1.0, 2.0]}, expect=1)
        out = r.call("noise", data={"evaluator": "held_out", "scores": [10.0, 10.2, 9.8, 10.1], "ceiling": 10.5, "smallest_worthwhile_gain": 0.1})
        self.assertIn("WARNING", out)

    def test_the_gate_uses_a_margin_and_the_recorded_commit(self):
        r = Run(self)
        r.ready()
        r.candidate()
        r.call("merge", "--node", "n1", data={"test_score": 12.0, "commit": C3}, expect=2)
        out = r.call("merge", "--node", "n1", data={"test_score": 10.3, "commit": C2})
        self.assertIn("REJECTED", out)
        r.call("add-node", "--parent", "n0", data={"hypothesis": "second"})
        r.call("set-evidence", "--node", "n2", data={"dev_score": 13, "commit": C3})
        r.call("check-changes", data={"commit": C3, "changed_paths": ["src/b.py"]})
        out = r.call("merge", "--node", "n2", data={"test_score": 13.0, "commit": C3})
        self.assertIn("PASSED", out)
        self.assertIn("beats the best", out)

    def test_observe_hides_gate_scores_and_the_executor_sees_no_held_out_detail(self):
        r = Run(self)
        r.ready()
        r.candidate()
        r.call("merge", "--node", "n1", data={"test_score": 12.5, "commit": C2})
        out = r.call("observe")
        self.assertIn("gate=PASS", out)
        self.assertNotIn("12.5", out)
        self.assertIn("12.5", r.call("observe", "--show-gate-scores"))
        view = r.call("executor-view", "--node", "n1")
        self.assertNotIn("split test", view)
        self.assertNotIn("12.5", view)
        self.assertIn("split dev", view)

    def test_limits_and_check_ins_block_work_until_the_person_replies(self):
        r = Run(self)
        r.ready()
        r.call("cycle")
        out = r.call("cycle", expect=3)
        self.assertIn("CHECK-IN REQUIRED", out)
        r.call("cycle", expect=3)
        r.call("resolve", data={"decision": "continue", "person_reply": "keep going"})
        r.call("cycle")
        r.call("cycle")
        out = r.call("cycle", expect=2)
        self.assertIn("cycle limit", out)

    def test_a_persons_stop_at_a_checkpoint_blocks_further_work(self):
        r = Run(self)
        r.ready()
        r.call("cycle")
        r.call("cycle", expect=3)
        r.call("resolve", data={"decision": "stop", "person_reply": "stop now"})
        r.call("cycle", expect=2)
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"}, expect=2)
        r.call("checkpoint", "--kind", "budget_change", data={"summary": "carry on?"})
        r.call("resolve", data={"decision": "continue", "person_reply": "carry on"})
        r.call("cycle")

    def test_the_setup_gate_is_enforced_before_any_search_work(self):
        r = Run(self)
        r.call("init", data=r.spec())
        r.call("cycle", expect=2)
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"}, expect=2)
        r.call("approve", data={
            "approved_by_person": True, "outbound_calls_reviewed": [],
            "dev_command": "python3 eval/score.py --split dev", "test_command": "python3 eval/score.py --split test"})
        r.call("cycle", expect=2)
        r.call("noise", data={"evaluator": "held_out", "scores": [10.0, 10.2, 9.8, 10.1], "ceiling": 20.0, "smallest_worthwhile_gain": 1.0})
        r.call("cycle", expect=2)
        r.call("baseline", data={"gate_score": 10.0, "commit": C1})
        r.call("cycle")

    def test_spend_over_the_limit_stops_further_cycles(self):
        r = Run(self)
        r.ready()
        r.call("spend", data={"amount": 4})
        r.call("spend", data={"amount": 7}, expect=2)
        r.call("cycle", expect=2)

    def test_a_budget_change_applies_only_through_a_resolved_checkpoint(self):
        r = Run(self)
        r.ready()
        r.call("checkpoint", "--kind", "budget_change", data={"summary": "need more cycles"})
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"}, expect=3)
        r.call("resolve", data={"decision": "change", "person_reply": "ten more", "limits": {"max_cycles": 14}})
        self.assertEqual(json.loads((r.run_dir / "run.json").read_text())["limits"]["max_cycles"], 14)

    def test_branching_is_a_hard_limit(self):
        r = Run(self)
        r.ready()
        r.call("add-node", "--parent", "n0", data={"hypothesis": "a"})
        r.call("add-node", "--parent", "n0", data={"hypothesis": "b"})
        r.call("add-node", "--parent", "n0", data={"hypothesis": "c"}, expect=2)

    def test_conclude_needs_an_independent_review_of_the_best_commit(self):
        r = Run(self)
        r.ready()
        r.candidate()
        r.call("merge", "--node", "n1", data={"test_score": 12.0, "commit": C2})
        r.call("checkpoint", "--kind", "conclude", data={"summary": "done"})
        r.call("resolve", data={"decision": "stop", "person_reply": "yes stop"})
        r.call("conclude", expect=2)  # no final assessment
        r.call("final-assess", data={"score": 12.1, "commit": C2, "untouched": True})
        r.call("final-assess", data={"score": 12.1, "commit": C2}, expect=2)  # once only
        r.call("conclude", expect=2)  # no review
        r.call("review", "--node", "n1", data={"reviewer": "model", "model_family": "same", "same_family_as_producer": True,
                                               "verdict": "no_material_defect", "commit": C2})
        r.call("conclude", expect=2)  # same family is provisional
        r.call("review", "--node", "n1", data={"reviewer": "model", "model_family": "other", "same_family_as_producer": False,
                                               "verdict": "no_material_defect", "commit": C2, "residual_risks": ["small set"]})
        out = r.call("conclude")
        self.assertIn("independent review on record", out)
        r.call("add-node", "--parent", "n0", data={"hypothesis": "late"}, expect=2)

    def test_a_same_family_review_ends_the_search_only_with_the_persons_agreement(self):
        r = Run(self)
        r.ready()
        r.candidate()
        r.call("merge", "--node", "n1", data={"test_score": 12.0, "commit": C2})
        r.call("review", "--node", "n1", data={"reviewer": "subagent", "model_family": "same", "same_family_as_producer": True,
                                               "verdict": "no_material_defect", "commit": C2})
        r.call("final-assess", data={"declared_unavailable": True, "reason": "no spare cases"})
        r.call("checkpoint", "--kind", "conclude", data={"summary": "done"})
        r.call("resolve", data={"decision": "stop", "person_reply": "fine, provisional ok", "provisional_review_accepted": True})
        out = r.call("conclude")
        self.assertIn("accepted by the person", out)

    def test_review_of_the_wrong_commit_is_refused(self):
        r = Run(self)
        r.ready()
        r.candidate()
        r.call("review", "--node", "n1", data={"reviewer": "person", "verdict": "defects", "commit": C3}, expect=1)

    def test_verify_promotion_matches_the_best_commit_only(self):
        r = Run(self)
        r.ready()
        r.candidate()
        r.call("merge", "--node", "n1", data={"test_score": 12.0, "commit": C2})
        r.call("verify-promotion", data={"commit": C2})
        r.call("verify-promotion", data={"commit": C3}, expect=2)

    def test_validate_finds_a_parent_cycle_and_a_bad_score(self):
        r = Run(self)
        r.ready()
        r.call("add-node", "--parent", "n0", data={"hypothesis": "a"})
        r.call("add-node", "--parent", "n1", data={"hypothesis": "b"})
        r.call("validate")
        path = r.run_dir / "tree.json"
        tree = json.loads(path.read_text())
        tree["nodes"]["n1"]["parent"] = "n2"
        path.write_text(json.dumps(tree))
        out = r.call("validate", expect=1)
        self.assertIn("loops", out)
        tree["nodes"]["n1"]["parent"] = "n0"
        tree["nodes"]["n2"]["metadata"]["dev_score"] = "high"
        path.write_text(json.dumps(tree))
        self.assertIn("not a finite number", r.call("validate", expect=1))

    def test_a_run_without_a_held_out_set_cannot_merge(self):
        r = Run(self)
        r.call("init", data=r.spec(test_eval=None))
        r.call("approve", data={"approved_by_person": True, "outbound_calls_reviewed": [],
                                "dev_command": "python3 eval/score.py --split dev"})
        r.call("noise", data={"evaluator": "dev", "scores": [1.0, 1.1, 0.9]})
        r.call("baseline", data={"gate_score": 1.0, "commit": C1})
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"})
        r.call("set-evidence", "--node", "n1", data={"dev_score": 5, "commit": C2})
        r.call("check-changes", data={"commit": C2, "changed_paths": ["src/a.py"]})
        r.call("merge", "--node", "n1", data={"test_score": 5, "commit": C2}, expect=2)

    def test_conclude_refuses_a_final_assessment_of_a_commit_that_is_not_the_best(self):
        r = Run(self)
        r.ready()
        r.candidate()
        r.call("merge", "--node", "n1", data={"test_score": 12.0, "commit": C2})
        r.call("final-assess", data={"score": 12.1, "commit": C2, "untouched": True})
        # a later gate cannot replace the best once the assessment exists
        r.call("add-node", "--parent", "n0", data={"hypothesis": "second"})
        r.call("set-evidence", "--node", "n2", data={"dev_score": 20, "commit": C3})
        r.call("check-changes", data={"commit": C3, "changed_paths": ["src/b.py"]})
        out = r.call("merge", "--node", "n2", data={"test_score": 20.0, "commit": C3}, expect=2)
        self.assertIn("final assessment is already recorded", out)
        # and a state edited to the stale case is still refused at conclude
        path = r.run_dir / "run.json"
        run = json.loads(path.read_text())
        run["best_commit"], run["best_node"] = C3, "n2"
        path.write_text(json.dumps(run))
        tpath = r.run_dir / "tree.json"
        tree = json.loads(tpath.read_text())
        tree["nodes"]["n2"]["status"] = "merged"
        tpath.write_text(json.dumps(tree))
        r.call("checkpoint", "--kind", "conclude", data={"summary": "done"})
        r.call("resolve", data={"decision": "stop", "person_reply": "stop"})
        out = r.call("conclude", expect=2)
        self.assertIn("other than the current best", out)

    def test_a_declared_unavailable_assessment_still_blocks_a_later_merge(self):
        r = Run(self)
        r.ready()
        r.candidate()
        r.call("final-assess", data={"declared_unavailable": True, "reason": "no spare cases"})
        r.call("merge", "--node", "n1", data={"test_score": 12.0, "commit": C2}, expect=2)

    def test_a_zero_margin_is_refused(self):
        r = Run(self)
        r.call("init", data=r.spec(min_gain=0), expect=1)
        r.call("init", data=r.spec(min_gain=None), expect=1)
        spec = r.spec()
        del spec["min_gain"]
        r.call("init", data=spec, expect=1)
        r.call("init", data=r.spec(min_gain=0.05))
        r.call("approve", data={"approved_by_person": True, "outbound_calls_reviewed": [],
                                "dev_command": "python3 eval/score.py --split dev", "test_command": "python3 eval/score.py --split test"})
        out = r.call("noise", data={"evaluator": "held_out", "scores": [5.0, 5.0, 5.0]})
        self.assertIn("no spread", out)
        r.call("baseline", data={"gate_score": 5.0, "commit": C1})
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"})
        r.call("set-evidence", "--node", "n1", data={"dev_score": 5, "commit": C2})
        r.call("check-changes", data={"commit": C2, "changed_paths": ["src/a.py"]})
        out = r.call("merge", "--node", "n1", data={"test_score": 5.0001, "commit": C2})
        self.assertIn("REJECTED", out)
        # a state with a zero margin (edited by hand) is refused outright
        path = r.run_dir / "run.json"
        run = json.loads(path.read_text())
        run["min_gain"] = 0.0
        path.write_text(json.dumps(run))
        r.call("merge", "--node", "n1", data={"test_score": 5.0001, "commit": C2}, expect=2)

    def test_noise_must_name_its_evaluator_and_scale_dev_repeats(self):
        r = Run(self)
        r.call("init", data=r.spec())
        r.call("noise", data={"scores": [1.0, 1.1, 0.9]}, expect=1)
        r.call("noise", data={"evaluator": "dev", "scores": [1.0, 1.1, 0.9]}, expect=1)
        r.call("noise", data={"evaluator": "dev", "gate_scale": 0.5, "scores": [1.0, 1.1, 0.9]}, expect=1)
        r.call("noise", data={"evaluator": "dev", "gate_scale": 2.0, "scores": [1.0, 1.1, 0.9]})
        scaled = json.loads((r.run_dir / "run.json").read_text())["noise_floor"]
        r.call("noise", data={"evaluator": "held_out", "scores": [1.0, 1.1, 0.9]})
        plain = json.loads((r.run_dir / "run.json").read_text())["noise_floor"]
        self.assertAlmostEqual(scaled, 2 * plain, places=4)
        r2 = Run(self)
        r2.call("init", data=r2.spec(test_eval=None))
        r2.call("noise", data={"evaluator": "held_out", "scores": [1.0, 1.1, 0.9]}, expect=1)

    def test_merge_needs_a_passing_check_changes_for_the_exact_commit(self):
        r = Run(self)
        r.ready()
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"})
        r.call("set-evidence", "--node", "n1", data={"dev_score": 12, "commit": C2})
        out = r.call("merge", "--node", "n1", data={"test_score": 15.0, "commit": C2}, expect=2)
        self.assertIn("check-changes", out)
        r.call("check-changes", data={"commit": C2, "changed_paths": ["eval/score.py"]}, expect=4)
        r.call("merge", "--node", "n1", data={"test_score": 15.0, "commit": C2}, expect=4)
        # a later clean list for the same failed commit is not believed
        r.call("check-changes", data={"commit": C2, "changed_paths": ["src/a.py"]}, expect=4)
        r.call("merge", "--node", "n1", data={"test_score": 15.0, "commit": C2}, expect=4)

    def test_a_rejected_node_cannot_be_gated_again_with_a_new_score(self):
        r = Run(self)
        r.ready()
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"})
        r.call("set-evidence", "--node", "n1", data={"dev_score": 12, "commit": C2})
        r.call("check-changes", data={"commit": C2, "changed_paths": ["src/a.py"]})
        out = r.call("merge", "--node", "n1", data={"test_score": 10.0, "commit": C2})
        self.assertIn("REJECTED", out)
        out = r.call("merge", "--node", "n1", data={"test_score": 99.0, "commit": C2}, expect=2)
        self.assertIn("already gated", out)

    def test_a_gated_commit_cannot_be_regated_through_another_node(self):
        r = Run(self)
        r.ready()
        r.call("add-node", "--parent", "n0", data={"hypothesis": "h"})
        r.call("set-evidence", "--node", "n1", data={"dev_score": 12, "commit": C2})
        r.call("check-changes", data={"commit": C2, "changed_paths": ["src/a.py"]})
        self.assertIn("REJECTED", r.call("merge", "--node", "n1", data={"test_score": 10.0, "commit": C2}))
        # a fresh node cannot take the same commit and be scored again
        r.call("add-node", "--parent", "n0", data={"hypothesis": "same code again"})
        out = r.call("set-evidence", "--node", "n2", data={"dev_score": 12, "commit": C2}, expect=2)
        self.assertIn("already scored", out)
        # the gated node's own evidence cannot be rewritten to a new commit
        out = r.call("set-evidence", "--node", "n1", data={"dev_score": 12, "commit": C3}, expect=2)
        self.assertIn("already gated", out)
        # the baseline commit counts as gated too
        out = r.call("set-evidence", "--node", "n2", data={"dev_score": 12, "commit": C1}, expect=2)
        self.assertIn("already scored", out)

    def test_merge_refuses_a_commit_gated_earlier_even_if_evidence_was_recorded_before(self):
        r = Run(self)
        r.ready()
        r.call("add-node", "--parent", "n0", data={"hypothesis": "a"})
        r.call("add-node", "--parent", "n0", data={"hypothesis": "b"})
        r.call("set-evidence", "--node", "n1", data={"dev_score": 12, "commit": C2})
        r.call("set-evidence", "--node", "n2", data={"dev_score": 12, "commit": C2})
        r.call("check-changes", data={"commit": C2, "changed_paths": ["src/a.py"]})
        self.assertIn("REJECTED", r.call("merge", "--node", "n1", data={"test_score": 10.0, "commit": C2}))
        out = r.call("merge", "--node", "n2", data={"test_score": 99.0, "commit": C2}, expect=2)
        self.assertIn("already scored", out)

    def test_state_files_are_private(self):
        r = Run(self)
        r.ready()
        for name in ("run.json", "tree.json", "log.jsonl"):
            self.assertEqual((r.run_dir / name).stat().st_mode & 0o077, 0, name)
        self.assertEqual(r.run_dir.stat().st_mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
