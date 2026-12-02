"""Run: python3 -I scripts/test_survey_checks.py (invented data)"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import survey_checks as sc


class T(unittest.TestCase):
    def test_rubin_by_hand(self):
        r = sc.pool_rubin([1.0, 2.0, 3.0], [0.5, 0.5, 0.5])
        # mean 2, within 0.5, between var 1.0, total 0.5 + (4/3)*1.0
        self.assertAlmostEqual(r["estimate"], 2.0)
        self.assertAlmostEqual(r["variance"], 0.5 + 4 / 3)
        self.assertAlmostEqual(r["between"], 1.0)

    def test_identical_estimates_have_no_between_variance(self):
        r = sc.pool_rubin([0.3, 0.3, 0.3], [0.01, 0.01, 0.01])
        self.assertAlmostEqual(r["variance"], 0.01)
        self.assertEqual(r["fmi"], 0.0)

    def test_rejects_bad_input(self):
        for args in (([1.0], [0.1]), ([1, 2], [0.1]), ([1, float("nan")], [0.1, 0.1]), ([1, 2], [-1, 1])):
            with self.assertRaises(ValueError):
                sc.pool_rubin(*args)

    def test_clustering_inflates_variance(self):
        se_d, se_r = sc.cmd_demo()
        self.assertGreater((se_d / se_r) ** 2, 2.0)

    def test_linearised_matches_independent_for_singleton_psus(self):
        rng = np.random.default_rng(1)
        y = rng.normal(size=60); w = np.ones(60)
        s = np.repeat([0, 1], 30); p = np.arange(60)
        _, a = sc.linearised_se_of_mean(y, w, s, p)
        _, b = sc.independent_rows_se_of_mean(y, w)
        # stratified with one row per PSU differs only by the within-stratum centring and n/(n-1) factors
        self.assertLess(abs(a / b - 1), 0.1)

    def test_lonely_psu_refused(self):
        with self.assertRaises(ValueError):
            sc.linearised_se_of_mean(np.array([1.0, 2.0, 3.0]), np.ones(3), np.array([0, 0, 1]), np.array([0, 1, 2]))


if __name__ == "__main__":
    unittest.main()
