import json
import os
import tempfile
import unittest

from helpers import EXAMPLES, load, run

sr = load("stop_rules")


def spec(*rules, agreed=True):
    return {"agreed_by_person": agreed, "run": "T", "rules": list(rules)}


class StopRules(unittest.TestCase):
    def check(self, rule, rows):
        return sr.evaluate(rule, rows)["status"]

    def test_nonfinite(self):
        rule = {"id": "r", "type": "nonfinite", "field": "loss"}
        self.assertEqual(self.check(rule, [{"loss": 1.0}, {"loss": 0.9}]), "ok")
        self.assertEqual(self.check(rule, [{"loss": 1.0}, {"loss": float("nan")}]), "triggered")
        self.assertEqual(self.check(rule, [{"loss": float("inf")}]), "triggered")
        self.assertEqual(self.check(rule, [{"loss": "oops"}]), "triggered")
        self.assertEqual(self.check(rule, [{"other": 1}]), "no_data")

    def test_plateau_min(self):
        rule = {"id": "r", "type": "no_improvement", "field": "v", "direction": "min", "window": 3, "min_delta": 0.01}
        improving = [{"v": x} for x in (1.0, 0.9, 0.8, 0.7, 0.6)]
        stuck = [{"v": x} for x in (1.0, 0.5, 0.5, 0.499, 0.5)]
        self.assertEqual(self.check(rule, improving), "ok")
        self.assertEqual(self.check(rule, stuck), "triggered")

    def test_plateau_needs_more_values_than_the_window(self):
        rule = {"id": "r", "type": "no_improvement", "field": "v", "direction": "min", "window": 3}
        self.assertEqual(self.check(rule, [{"v": 1.0}, {"v": 1.0}, {"v": 1.0}]), "ok")

    def test_plateau_max(self):
        rule = {"id": "r", "type": "no_improvement", "field": "v", "direction": "max", "window": 2}
        self.assertEqual(self.check(rule, [{"v": 0.5}, {"v": 0.6}, {"v": 0.7}]), "ok")
        self.assertEqual(self.check(rule, [{"v": 0.9}, {"v": 0.6}, {"v": 0.7}]), "triggered")

    def test_limits(self):
        over = {"id": "r", "type": "max_value", "field": "g", "limit": 10}
        self.assertEqual(self.check(over, [{"g": 10}]), "ok")
        self.assertEqual(self.check(over, [{"g": 10.5}]), "triggered")
        time = {"id": "r", "type": "max_elapsed_hours", "field": "t", "limit": 2}
        self.assertEqual(self.check(time, [{"t": 2.1}]), "triggered")
        floor = {"id": "r", "type": "min_value", "field": "a", "limit": 0.5, "after_step": 100}
        self.assertEqual(self.check(floor, [{"step": 50, "a": 0.1}, {"step": 150, "a": 0.6}]), "ok")
        self.assertEqual(self.check(floor, [{"step": 150, "a": 0.4}]), "triggered")
        self.assertEqual(self.check(floor, [{"step": 50, "a": 0.1}]), "pending")
        self.assertEqual(self.check(floor, [{"step": 150, "b": 1}]), "no_data")

    def write(self, d, name, text):
        p = os.path.join(d, name)
        with open(p, "w") as fh:
            fh.write(text)
        return p

    def test_rules_must_be_agreed(self):
        with tempfile.TemporaryDirectory() as d:
            rules = self.write(d, "r.json", json.dumps(spec({"id": "a", "type": "nonfinite", "field": "x"}, agreed=False)))
            prog = self.write(d, "p.jsonl", '{"x": 1}\n')
            r = run("stop_rules.py", rules, prog)
            self.assertEqual(r.returncode, 2)
            self.assertIn("agreed_by_person", r.stderr)

    def test_bad_rules_are_refused(self):
        bad = [
            spec({"id": "a", "type": "kill", "field": "x"}),
            spec({"id": "a", "type": "max_value", "field": "x"}),
            spec({"id": "a", "type": "nonfinite", "field": "x"}, {"id": "a", "type": "nonfinite", "field": "y"}),
            spec({"id": "a", "type": "no_improvement", "field": "x", "direction": "up", "window": 3}),
            spec({"id": "a", "type": "no_improvement", "field": "x", "direction": "min", "window": 0}),
        ]
        with tempfile.TemporaryDirectory() as d:
            for i, s in enumerate(bad):
                p = self.write(d, f"r{i}.json", json.dumps(s))
                with self.assertRaises(sr.Invalid, msg=str(s)):
                    sr.load_rules(p)

    def test_cli_continue_and_stop(self):
        with tempfile.TemporaryDirectory() as d:
            rules = self.write(d, "r.json", json.dumps(spec({"id": "g", "type": "max_value", "field": "g", "limit": 5})))
            ok = self.write(d, "ok.jsonl", '{"g": 1}\n{"g": 2}\n')
            over = self.write(d, "over.jsonl", '{"g": 1}\n{"g": 9}\n')
            r = run("stop_rules.py", rules, ok)
            self.assertEqual(r.returncode, 0)
            self.assertEqual(json.loads(r.stdout)["action"], "continue")
            r = run("stop_rules.py", rules, over)
            self.assertEqual(r.returncode, 3)
            out = json.loads(r.stdout)
            self.assertEqual(out["action"], "stop_and_ask")
            self.assertEqual(out["triggered"], ["g"])
            self.assertIn("does not stop", out["note"])

    def test_nan_in_a_progress_log(self):
        with tempfile.TemporaryDirectory() as d:
            rules = self.write(d, "r.json", json.dumps(spec({"id": "f", "type": "nonfinite", "field": "loss"})))
            prog = self.write(d, "p.jsonl", '{"loss": 1.0}\n{"loss": NaN}\n')
            r = run("stop_rules.py", rules, prog)
            self.assertEqual(r.returncode, 3)

    def test_example_files(self):
        r = run("stop_rules.py", os.path.join(EXAMPLES, "stop-rules.json"), os.path.join(EXAMPLES, "progress.jsonl"))
        self.assertEqual(r.returncode, 3)
        self.assertEqual(json.loads(r.stdout)["triggered"], ["plateau"])

    def test_a_rule_with_no_data_is_unchecked_not_continue(self):
        with tempfile.TemporaryDirectory() as d:
            rules = self.write(d, "r.json", json.dumps(spec({"id": "b", "type": "max_value", "field": "gpu_hour_used", "limit": 1})))
            prog = self.write(d, "p.jsonl", '{"step": 1, "gpu_hours_used": 50}\n')
            r = run("stop_rules.py", rules, prog)
            self.assertEqual(r.returncode, 4)
            out = json.loads(r.stdout)
            self.assertEqual(out["action"], "unchecked")
            self.assertEqual(out["no_data"], ["b"])

    def test_trigger_wins_over_no_data(self):
        with tempfile.TemporaryDirectory() as d:
            rules = self.write(d, "r.json", json.dumps(spec(
                {"id": "b", "type": "max_value", "field": "typo", "limit": 1},
                {"id": "g", "type": "max_value", "field": "g", "limit": 1})))
            prog = self.write(d, "p.jsonl", '{"g": 5}\n')
            r = run("stop_rules.py", rules, prog)
            self.assertEqual(r.returncode, 3)
            self.assertEqual(json.loads(r.stdout)["action"], "stop_and_ask")

    def test_an_unreached_after_step_rule_is_pending_and_continues(self):
        with tempfile.TemporaryDirectory() as d:
            rules = self.write(d, "r.json", json.dumps(spec(
                {"id": "f", "type": "min_value", "field": "a", "limit": 0.5, "after_step": 1000})))
            prog = self.write(d, "p.jsonl", '{"step": 10, "a": 0.1}\n')
            r = run("stop_rules.py", rules, prog)
            self.assertEqual(r.returncode, 0)
            out = json.loads(r.stdout)
            self.assertEqual(out["action"], "continue")
            self.assertEqual(out["pending"], ["f"])

    def test_empty_progress_log(self):
        with tempfile.TemporaryDirectory() as d:
            rules = self.write(d, "r.json", json.dumps(spec({"id": "f", "type": "nonfinite", "field": "loss"})))
            prog = self.write(d, "p.jsonl", "\n")
            self.assertEqual(run("stop_rules.py", rules, prog).returncode, 2)


if __name__ == "__main__":
    unittest.main()
