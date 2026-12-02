"""Known-answer tests for evalue.py. Run: python3 -I -m unittest discover -s tests (from the skill folder)
or python3 -I tests/test_evalue.py. Every number below is derived by hand or taken from the paper cited."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import evalue as ev  # noqa: E402


class PointTests(unittest.TestCase):
    def test_null_is_one(self):
        self.assertEqual(ev.evalue_point(1.0), 1.0)

    def test_published_example(self):
        # VanderWeele and Ding 2017: RR 3.9 gives 7.26; the limit 1.8 gives 3.0.
        self.assertAlmostEqual(ev.evalue_point(3.9), 7.26, places=2)
        self.assertAlmostEqual(ev.evalue_point(1.8), 3.0, places=10)

    def test_two(self):
        self.assertAlmostEqual(ev.evalue_point(2.0), 2.0 + math.sqrt(2.0), places=12)

    def test_protective_is_inverted(self):
        self.assertAlmostEqual(ev.evalue_point(0.5), ev.evalue_point(2.0), places=12)
        self.assertAlmostEqual(ev.evalue_point(0.8), 1.25 + math.sqrt(1.25 * 0.25), places=12)

    def test_round_trip_through_bias_factor(self):
        for rr in (1.1, 1.5, 2.0, 3.9, 10.0):
            e = ev.evalue_point(rr)
            self.assertAlmostEqual(ev.bias_factor(e, e), rr, places=9)

    def test_bad_input(self):
        for bad in (0.0, -1.0, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                ev.evalue_point(bad)


class IntervalTests(unittest.TestCase):
    def test_harmful_uses_lower_limit(self):
        self.assertAlmostEqual(ev.evalue_interval(3.9, 1.8, 8.7), 3.0, places=10)

    def test_protective_uses_upper_limit(self):
        # Protective estimate 0.5 with interval (0.3, 0.8): the limit nearer 1 is 0.8.
        self.assertAlmostEqual(ev.evalue_interval(0.5, 0.3, 0.8), ev.evalue_point(0.8), places=12)
        # The old mistake: using the lower limit 0.3 gives a much larger, wrong value.
        self.assertGreater(ev.evalue_point(0.3), ev.evalue_interval(0.5, 0.3, 0.8))

    def test_crossing_interval_is_one(self):
        self.assertEqual(ev.evalue_interval(1.4, 0.9, 2.1), 1.0)
        self.assertEqual(ev.evalue_interval(0.7, 0.5, 1.2), 1.0)
        self.assertEqual(ev.evalue_interval(1.4, 1.0, 2.1), 1.0)

    def test_estimate_outside_interval_rejected(self):
        with self.assertRaises(ValueError):
            ev.evalue_interval(5.0, 1.8, 3.0)


class ConversionTests(unittest.TestCase):
    def test_or_rare_and_common(self):
        self.assertEqual(ev.or_to_rr(2.5, common=False), 2.5)
        self.assertAlmostEqual(ev.or_to_rr(4.0, common=True), 2.0, places=12)

    def test_hr_rare_is_identity(self):
        self.assertEqual(ev.hr_to_rr(1.7, common=False), 1.7)

    def test_hr_common_formula(self):
        # (1 - 0.5^sqrt(2)) / (1 - 0.5^sqrt(1/2)), = 0.624786 / 0.387453, worked by hand.
        self.assertAlmostEqual(ev.hr_to_rr(2.0, common=True), 0.624786 / 0.387453, places=4)
        self.assertAlmostEqual(ev.hr_to_rr(1.0, common=True), 1.0, places=12)
        # symmetric on the log scale: HR and 1/HR give reciprocal risk ratios
        self.assertAlmostEqual(ev.hr_to_rr(0.5, common=True) * ev.hr_to_rr(2.0, common=True), 1.0, places=9)
        # the common-outcome HR conversion is NOT the square root used for odds ratios
        self.assertNotAlmostEqual(ev.hr_to_rr(2.0, common=True), math.sqrt(2.0), places=2)

    def test_smd(self):
        self.assertAlmostEqual(ev.smd_to_rr(0.5), math.exp(0.455), places=12)
        self.assertAlmostEqual(ev.evalue_point(ev.smd_to_rr(0.5)), 2.5291, places=3)
        self.assertEqual(ev.smd_to_rr(0.0), 1.0)

    def test_rd_needs_p0(self):
        self.assertAlmostEqual(ev.rd_to_rr(0.10, 0.20), 1.5, places=12)
        with self.assertRaises(ValueError):
            ev.to_rr("rd", 0.1)
        with self.assertRaises(ValueError):
            ev.rd_to_rr(0.9, 0.5)


class AdjustTests(unittest.TestCase):
    def test_bias_factor_known(self):
        self.assertAlmostEqual(ev.bias_factor(3, 3), 9 / 5, places=12)
        self.assertEqual(ev.bias_factor(1, 5), 1.0)

    def test_adjust_directions(self):
        self.assertAlmostEqual(ev.adjust_rr(2.0, 3, 3), 2.0 / 1.8, places=12)
        self.assertAlmostEqual(ev.adjust_rr(0.5, 3, 3), 0.5 * 1.8, places=12)

    def test_ratio_factor_refused_for_additive_scale(self):
        # The CLI has no way to pass a risk difference or a mean difference to `adjust`.
        with self.assertRaises(SystemExit):
            ev.main(["adjust", "--rr", "2", "--rr-eu", "3", "--rr-uy", "3", "--rd", "0.1"])

    def test_confounder_below_one_rejected(self):
        with self.assertRaises(ValueError):
            ev.bias_factor(0.5, 3)


class CliTests(unittest.TestCase):
    def test_report_shape(self):
        out = ev.evalue_report("or", 0.70, 0.55, 0.89, common=True)
        self.assertAlmostEqual(out["rr_used"], math.sqrt(0.70), places=12)
        self.assertAlmostEqual(out["evalue_interval"], ev.evalue_point(math.sqrt(0.89)), places=12)
        self.assertTrue(out["notes"])

    def test_main_returns_two_on_bad_input(self):
        self.assertEqual(ev.main(["evalue", "--measure", "rr", "--est", "-1"]), 2)
        self.assertEqual(ev.main(["evalue", "--measure", "rr", "--est", "2", "--lo", "1"]), 2)


if __name__ == "__main__":
    unittest.main()
