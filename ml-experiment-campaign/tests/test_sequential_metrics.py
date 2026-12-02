import json
import os
import tempfile
import unittest

from helpers import EXAMPLES, load, run

sm = load("sequential_metrics")


class Sequential(unittest.TestCase):
    def test_hand_computed_matrix(self):
        spec = {"R": [[0.82, 0.31, 0.27], [0.74, 0.86, 0.36], [0.70, 0.81, 0.89]],
                "baseline": [0.25, 0.28, 0.26], "solo": [0.83, 0.87, 0.90]}
        m = sm.metrics(spec)
        self.assertAlmostEqual(m["final_average"], (0.70 + 0.81 + 0.89) / 3)
        # task 0: best earlier score 0.82 (stage 0) or 0.74 (stage 1) -> 0.82 - 0.70
        # task 1: best earlier score 0.86 (stage 1) -> 0.86 - 0.81
        self.assertAlmostEqual(m["forgetting_per_task"][0], 0.12)
        self.assertAlmostEqual(m["forgetting_per_task"][1], 0.05)
        self.assertAlmostEqual(m["average_forgetting"], 0.085)
        self.assertAlmostEqual(m["backward_transfer"], ((0.70 - 0.82) + (0.81 - 0.86)) / 2)
        self.assertAlmostEqual(m["forward_transfer"], ((0.31 - 0.28) + (0.36 - 0.26)) / 2)
        self.assertAlmostEqual(m["average_plasticity_gap"], -0.01)

    def test_a_task_that_improves_has_negative_forgetting_never_reported_as_zero(self):
        spec = {"R": [[0.5, 0.1], [0.7, 0.6]]}
        m = sm.metrics(spec)
        self.assertAlmostEqual(m["backward_transfer"], 0.2)
        # best score for task 0 from stage 0 up to stage T-2 is 0.5; final is 0.7 -> -0.2
        self.assertAlmostEqual(m["forgetting_per_task"][0], -0.2)

    def test_no_forgetting_when_nothing_changes(self):
        m = sm.metrics({"R": [[0.9, 0.0], [0.9, 0.9]]})
        self.assertEqual(m["average_forgetting"], 0.0)
        self.assertNotIn("forward_transfer", m)

    def test_bad_matrices(self):
        for bad in ({"R": [[1.0]]}, {"R": [[1, 2], [3]]}, {"R": [[1, 2], [3, "x"]]},
                    {"R": [[1, 2], [3, float("nan")]]}, {"R": [[1, 2], [3, 4]], "baseline": [1]},
                    {"R": [[1, 2], [3, 4]], "solo": "x"}, [], {}):
            with self.assertRaises(sm.Invalid, msg=str(bad)):
                sm.metrics(bad)

    def test_cli(self):
        r = run("sequential_metrics.py", os.path.join(EXAMPLES, "accuracy-matrix.json"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertAlmostEqual(json.loads(r.stdout)["average_forgetting"], 0.085)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.json")
            with open(p, "w") as fh:
                fh.write("[1]")
            self.assertEqual(run("sequential_metrics.py", p).returncode, 2)


if __name__ == "__main__":
    unittest.main()
