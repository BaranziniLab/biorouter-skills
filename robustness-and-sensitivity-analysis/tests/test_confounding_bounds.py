"""Known-answer tests for confounding_bounds.py."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import confounding_bounds as cb  # noqa: E402


class OsterTests(unittest.TestCase):
    def test_rmax_default_is_1_3_not_2_2(self):
        self.assertAlmostEqual(cb.oster_rmax_default(0.4), 0.52, places=12)
        self.assertEqual(cb.oster_rmax_default(0.9), 1.0)
        self.assertNotAlmostEqual(cb.oster_rmax_default(0.4), 0.88, places=2)

    def test_hand_worked(self):
        # short: b=1.0, R2=0.1; controlled: b=0.6, R2=0.4; Rmax=0.52
        self.assertAlmostEqual(cb.oster_beta_star(1.0, 0.1, 0.6, 0.4, delta=1.0), 0.44, places=12)
        self.assertAlmostEqual(cb.oster_delta_zero(1.0, 0.1, 0.6, 0.4), 3.75, places=12)

    def test_delta_zero_solves_beta_star_zero(self):
        d = cb.oster_delta_zero(1.0, 0.1, 0.6, 0.4)
        self.assertAlmostEqual(cb.oster_beta_star(1.0, 0.1, 0.6, 0.4, delta=d), 0.0, places=12)

    def test_no_movement_means_no_delta(self):
        self.assertIsNone(cb.oster_delta_zero(0.6, 0.1, 0.6, 0.4))

    def test_bad_r2(self):
        with self.assertRaises(ValueError):
            cb.oster_beta_star(1.0, 0.5, 0.6, 0.4)
        with self.assertRaises(ValueError):
            cb.oster_beta_star(1.0, 0.1, 0.6, 1.0, r2max=1.0)


class CinelliHazlettTests(unittest.TestCase):
    def test_published_robustness_value(self):
        # sensemakr's Darfur example: estimate 0.0973, se 0.0233, 783 df, RV about 13.9 percent.
        self.assertAlmostEqual(cb.robustness_value(0.0973, 0.0233, 783), 0.1386, places=3)

    def test_rv_makes_bias_equal_estimate(self):
        est, se, dof = 0.0973, 0.0233, 783
        rv = cb.robustness_value(est, se, dof)
        self.assertAlmostEqual(cb.omitted_variable_bias(se, dof, rv, rv), est, places=10)
        self.assertAlmostEqual(cb.adjusted_estimate(est, se, dof, rv, rv), 0.0, places=10)

    def test_sign_flip_and_sign_symmetry(self):
        self.assertLess(cb.adjusted_estimate(0.1, 0.05, 100, 0.5, 0.5), 0)
        self.assertAlmostEqual(cb.adjusted_estimate(-0.1, 0.05, 100, 0.5, 0.5),
                               -cb.adjusted_estimate(0.1, 0.05, 100, 0.5, 0.5), places=12)

    def test_q_scales(self):
        self.assertLess(cb.robustness_value(0.3, 0.1, 200, q=0.5), cb.robustness_value(0.3, 0.1, 200, q=1.0))

    def test_zero_confounder_zero_bias(self):
        self.assertEqual(cb.omitted_variable_bias(0.05, 100, 0.0, 0.3), 0.0)


class RosenbaumTests(unittest.TestCase):
    def test_gamma_one_is_exact_sign_test(self):
        self.assertAlmostEqual(cb.rosenbaum_upper_p(10, 9, 1.0), 11 / 1024, places=12)

    def test_gamma_two_hand_worked(self):
        p = 2 / 3
        expected = 10 * p ** 9 * (1 - p) + p ** 10
        self.assertAlmostEqual(cb.rosenbaum_upper_p(10, 9, 2.0), expected, places=12)

    def test_bound_rises_with_gamma(self):
        ps = [cb.rosenbaum_upper_p(30, 24, g) for g in (1, 1.5, 2, 3)]
        self.assertEqual(ps, sorted(ps))

    def test_gamma_at_crossing(self):
        g = cb.rosenbaum_gamma_at(30, 24, 0.05)
        self.assertIsNotNone(g)
        self.assertLessEqual(cb.rosenbaum_upper_p(30, 24, g * 0.999), 0.05 + 1e-9)
        self.assertGreater(cb.rosenbaum_upper_p(30, 24, g * 1.001), 0.05 - 1e-9)

    def test_already_insignificant(self):
        self.assertEqual(cb.rosenbaum_gamma_at(10, 6, 0.05), 1.0)


class MdeTests(unittest.TestCase):
    def test_factor_is_5_6_not_2_8(self):
        n = 400
        mde = cb.mde_two_arm(n)
        self.assertAlmostEqual(mde * math.sqrt(n), 5.6032, places=3)
        self.assertGreater(mde, 2.8 / math.sqrt(n) * 1.99)

    def test_matches_direct_calculation(self):
        # 200 per arm, sd 1: se of a difference = sqrt(2/200) = 0.1; MDE = 2.8016 * 0.1
        self.assertAlmostEqual(cb.mde_two_arm(400), 0.28016, places=4)


if __name__ == "__main__":
    unittest.main()
