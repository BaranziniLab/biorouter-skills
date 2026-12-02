#!/usr/bin/env python3
"""Tests for score_constraints.py on invented data. Run: python3 -I scripts/test_score_constraints.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "score_constraints.py")


def step(name, ts=0, wait=0, starve=0, cap=0, annoy=0, **extra):
    item = {"name": name, "throughput_sensitivity": ts, "wait_before": wait,
            "downstream_starvation": starve, "capacity_gap": cap, "annoyance": annoy}
    item.update(extra)
    return item


def run(content):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "steps.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content if isinstance(content, str) else json.dumps(content))
        done = subprocess.run([sys.executable, "-I", SCRIPT, "--input", path], capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


class Score(unittest.TestCase):
    def test_a_clear_constraint_is_found(self):
        code, out, _ = run([step("Collect forms", 1, 1, 0, 1, 3), step("Ethics review", 3, 3, 3, 2, 1), step("Write summary", 1, 0, 0, 0, 0)])
        report = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(report["verdict"], "constraint_found")
        self.assertEqual(report["constraint"], "Ethics review")
        self.assertEqual(report["steps"][0]["score"], 9 + 6 + 6 + 2)

    def test_a_policy_gate_is_never_the_constraint(self):
        code, out, _ = run([step("Collect forms", 1, 1, 0, 1, 3), step("Ethics review", 3, 3, 3, 2, 1, policy_gate=True), step("Write summary", 1, 0, 0, 0, 0)])
        report = json.loads(out)
        self.assertEqual(code, 0)
        self.assertNotEqual(report["verdict"], "constraint_found")
        self.assertIsNone(report["constraint"])
        self.assertEqual(report["exempt"], ["Ethics review"])

    def test_the_next_step_is_chosen_when_the_top_one_is_a_gate(self):
        _, out, _ = run([step("Ethics review", 3, 3, 3, 3, policy_gate=True), step("Clean data", 3, 2, 2, 1), step("Write summary", 1, 0, 0, 0)])
        report = json.loads(out)
        self.assertEqual(report["verdict"], "constraint_found")
        self.assertEqual(report["constraint"], "Clean data")

    def test_a_necessary_condition_is_never_the_constraint(self):
        _, out, _ = run([step("Sign consent", 3, 3, 3, 3, necessary_condition=True), step("A", 1), step("B", 0)])
        self.assertIsNone(json.loads(out)["constraint"])

    def test_only_gates_is_insufficient(self):
        _, out, _ = run([step("A", 3, 3, 3, 3, policy_gate=True), step("B", 3, 3, 3, 3, necessary_condition=True), step("C", 2, policy_gate=True)])
        self.assertEqual(json.loads(out)["verdict"], "insufficient_data")

    def test_annoying_but_not_binding_is_flagged(self):
        _, out, _ = run([step("Collect forms", 1, 1, 0, 1, 3), step("Ethics review", 3, 3, 3, 2, 1), step("Write summary", 1, 0, 0, 0, 0)])
        self.assertEqual(json.loads(out)["watch_out"], ["Collect forms"])

    def test_close_scores_are_ambiguous(self):
        _, out, _ = run([step("A", 3, 2, 1, 1), step("B", 3, 2, 1, 0), step("C", 0, 0, 0, 0)])
        self.assertEqual(json.loads(out)["verdict"], "ambiguous")

    def test_top_step_that_would_not_raise_the_rate_is_ambiguous(self):
        _, out, _ = run([step("A", 1, 3, 3, 3), step("B", 0, 0, 0, 0), step("C", 0, 0, 0, 0)])
        report = json.loads(out)
        self.assertEqual(report["verdict"], "ambiguous")
        self.assertIsNone(report["constraint"])

    def test_too_few_steps_or_no_evidence(self):
        _, out, _ = run([step("A", 3, 3, 3, 3), step("B", 0, 0, 0, 0)])
        self.assertEqual(json.loads(out)["verdict"], "insufficient_data")
        _, out, _ = run([step("A"), step("B"), step("C")])
        self.assertEqual(json.loads(out)["verdict"], "insufficient_data")

    def test_bad_input_exits_2(self):
        bad = ["not json", "[]", "{}", json.dumps([step("A", ts=4)]), json.dumps([step("A", ts=True)]),
               json.dumps([{"throughput_sensitivity": 1}]), json.dumps([step("A", policy_gate="yes")]),
               json.dumps([step("A") for _ in range(51)]), json.dumps(["A"])]
        for content in bad:
            code, _, err = run(content)
            self.assertEqual(code, 2, content[:60])
            self.assertTrue(err.startswith("error:"), content[:60])

    def test_missing_file_exits_2(self):
        done = subprocess.run([sys.executable, "-I", SCRIPT, "--input", "/nonexistent-folder/steps.json"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)

    def test_ties_sort_by_name_so_output_is_stable(self):
        _, out, _ = run([step("B", 1), step("A", 1), step("C", 3, 3, 3, 3)])
        names = [s["name"] for s in json.loads(out)["steps"]]
        self.assertEqual(names, ["C", "A", "B"])


if __name__ == "__main__":
    unittest.main()
