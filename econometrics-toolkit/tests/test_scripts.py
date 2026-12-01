"""Tests for the three demonstration scripts. Standard library and NumPy only.

Run from the skill folder:  python3 -I -m unittest discover -s tests
"""

import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, SCRIPTS)

import decompositions  # noqa: E402
import twfe_already_treated_demo as twfe_demo  # noqa: E402


def run(script, *args):
    out = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class TwfeDemo(unittest.TestCase):
    def test_no_never_treated_twfe_is_far_from_the_truth(self):
        r = run("twfe_already_treated_demo.py")
        self.assertAlmostEqual(r["true_average_effect_on_treated_cells"], 3.4545, places=3)
        self.assertLess(abs(r["twfe"] - 3.4545), 4.0)
        self.assertGreater(abs(r["twfe"] - r["true_average_effect_on_treated_cells"]), 2.0)
        self.assertGreater(r["share_of_treated_cells_with_negative_twfe_weight"], 0.0)
        self.assertAlmostEqual(r["impute"], r["true_effect_on_the_cells_impute_averages"], places=6)
        self.assertAlmostEqual(r["clean_early_vs_not_yet_treated"],
                               r["true_effect_for_that_clean_comparison"], places=6)

    def test_with_never_treated_imputation_recovers_the_average(self):
        r = run("twfe_already_treated_demo.py", "--never-treated", "40")
        self.assertAlmostEqual(r["impute"], r["true_average_effect_on_treated_cells"], places=6)
        self.assertGreater(abs(r["twfe"] - r["true_average_effect_on_treated_cells"]), 0.5)

    def test_weights_sum_to_one(self):
        panel = twfe_demo.build_panel()
        _, w = twfe_demo.twfe(panel)
        self.assertAlmostEqual(float(w.sum()), 1.0, places=9)


class Decompositions(unittest.TestCase):
    def test_selftest_all_true(self):
        self.assertTrue(all(decompositions.selftest().values()))

    def test_kitagawa_known_numbers(self):
        k = decompositions.kitagawa([0.2, 0.4], [0.5, 0.5], [0.1, 0.3], [0.5, 0.5])
        self.assertAlmostEqual(k["composition"], 0.0, places=12)
        self.assertAlmostEqual(k["rate"], 0.1, places=12)
        self.assertAlmostEqual(k["gap"], 0.1, places=12)


class ScaleDemo(unittest.TestCase):
    def test_log1p_depends_on_unit_and_poisson_does_not(self):
        r = run("scale_dependence_demo.py")
        self.assertGreater(abs(r["log1p_coef_unit_x1000"] - r["log1p_coef_unit_x1"]), 0.1)
        self.assertAlmostEqual(r["poisson_coef_unit_x1000"], r["poisson_coef_unit_x1"], places=6)
        self.assertAlmostEqual(r["poisson_coef_unit_x1"],
                               r["true_proportional_effect_log_points"], delta=0.04)


if __name__ == "__main__":
    unittest.main()
