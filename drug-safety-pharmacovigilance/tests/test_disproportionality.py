"""Tests for scripts/disproportionality.py, on invented counts only.

Run: python3 -I tests/test_disproportionality.py

Known-answer fixture, worked by hand (see the comments):
    a=20 b=80 c=200 d=9700   (n = 10000, drug total 100, event total 220)
    PRR = (20/100) / (200/9900) = 0.2 * 49.5 = 9.9
    ROR = (20 * 9700) / (80 * 200) = 194000 / 16000 = 12.125
    SE of ln ROR = sqrt(1/20 + 1/80 + 1/200 + 1/9700) = sqrt(0.067603) = 0.260006
    95% CI of ROR = exp(ln 12.125 -/+ 1.96 * 0.260006) = 7.2838 to 20.1838
    expected a = 100 * 220 / 10000 = 2.2
    IC = log2((20 + 0.5) / (2.2 + 0.5)) = log2(7.592593) = 2.9247
    Pearson chi-square = 10000 * (194000 - 16000)^2 / (100 * 9900 * 220 * 9780) = 148.745
"""
import json
import math
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "disproportionality.py")
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import disproportionality as dp  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, "-I", SCRIPT, *args], capture_output=True, text=True)


class KnownAnswer(unittest.TestCase):
    def setUp(self):
        self.r = dp.measures(20, 80, 200, 9700)

    def test_prr(self):
        self.assertAlmostEqual(self.r["prr"], 9.9, places=9)

    def test_ror_and_interval(self):
        self.assertAlmostEqual(self.r["ror"], 12.125, places=9)
        self.assertAlmostEqual(self.r["ror_ci"][0], 7.2838, delta=0.001)
        self.assertAlmostEqual(self.r["ror_ci"][1], 20.1838, delta=0.003)

    def test_prr_interval(self):
        self.assertAlmostEqual(self.r["prr_ci"][0], 6.5354, delta=0.001)
        self.assertAlmostEqual(self.r["prr_ci"][1], 14.9968, delta=0.002)

    def test_chi_square(self):
        self.assertAlmostEqual(self.r["chi2_pearson"], 148.745, delta=0.001)
        self.assertLess(self.r["chi2_yates"], self.r["chi2_pearson"])

    def test_ic(self):
        self.assertAlmostEqual(self.r["expected_a_if_independent"], 2.2, places=9)
        self.assertAlmostEqual(self.r["ic"], 2.9247, delta=0.0005)
        self.assertAlmostEqual(self.r["ic_lower"], 2.1742, delta=0.001)

    def test_conventions(self):
        self.assertTrue(all(self.r["conventions_met"].values()))

    def test_null_table_is_not_a_signal(self):
        # a/(a+b) equals c/(c+d): PRR = ROR = 1, and no convention is met
        r = dp.measures(10, 90, 100, 900)
        self.assertAlmostEqual(r["prr"], 1.0, places=9)
        self.assertAlmostEqual(r["ror"], 1.0, places=9)
        self.assertFalse(any(r["conventions_met"].values()))
        self.assertLess(r["ror_ci"][0], 1.0)
        self.assertGreater(r["ror_ci"][1], 1.0)


class Totals(unittest.TestCase):
    def test_cells_from_totals(self):
        self.assertEqual(dp.cells_from_totals(20, 100, 220, 10000), (20, 80, 200, 9700))

    def test_inconsistent_totals_refused(self):
        with self.assertRaises(dp.Refusal):
            dp.cells_from_totals(20, 9000, 9000, 10000)
        with self.assertRaises(dp.Refusal):
            dp.cells_from_totals(50, 40, 100, 1000)
        with self.assertRaises(dp.Refusal):
            dp.cells_from_totals(50, 100, 40, 1000)


class Refusals(unittest.TestCase):
    def test_negative_and_non_integer(self):
        for bad in (-1, 1.5, True, "3"):
            with self.assertRaises(dp.Refusal):
                dp.measures(bad, 1, 1, 1)

    def test_zero_a_refused(self):
        with self.assertRaises(dp.Refusal):
            dp.measures(0, 10, 10, 100)

    def test_zero_cell_needs_explicit_correction(self):
        with self.assertRaises(dp.Refusal):
            dp.measures(5, 0, 10, 100)
        r = dp.measures(5, 0, 10, 100, haldane=True)
        self.assertTrue(any("0.5" in n for n in r["notes"]))

    def test_small_a_is_flagged_and_not_a_signal(self):
        r = dp.measures(2, 98, 10, 9890)
        self.assertFalse(r["conventions_met"]["evans_2001_prr_ge_2_chi2_ge_4_a_ge_3"])
        self.assertTrue(any("below 3" in n for n in r["notes"]))

    def test_each_convention_needs_its_own_conditions(self):
        # a = 2: the ROR interval is far above 1, but the minimum of 3 reports is not met
        r = dp.measures(2, 8, 5, 9985)
        self.assertGreater(r["ror_ci"][0], 1)
        self.assertFalse(r["conventions_met"]["ror_lower_bound_gt_1_a_ge_3"])
        # a = 3, PRR = 3, but Pearson chi-square = 10 * 10^2 / 600 = 1.67, below 4
        r = dp.measures(3, 2, 1, 4)
        self.assertAlmostEqual(r["prr"], 3.0, places=9)
        self.assertAlmostEqual(r["chi2_pearson"], 1000 / 600, places=9)
        self.assertFalse(r["conventions_met"]["evans_2001_prr_ge_2_chi2_ge_4_a_ge_3"])

    def test_bad_level(self):
        with self.assertRaises(dp.Refusal):
            dp.measures(20, 80, 200, 9700, level=1.0)


class GammaFunctions(unittest.TestCase):
    def test_digamma_at_integers(self):
        g = dp.EULER_GAMMA
        self.assertAlmostEqual(dp.digamma(1.0), -g, places=10)
        self.assertAlmostEqual(dp.digamma(4.0), -g + 1 + 1 / 2 + 1 / 3, places=10)
        self.assertAlmostEqual(dp.digamma(5.0), -g + 1 + 1 / 2 + 1 / 3 + 1 / 4, places=10)

    def test_gamma_cdf_closed_forms(self):
        for x in (0.3, 1.0, 2.5, 7.0):
            self.assertAlmostEqual(dp.gamma_cdf(1.0, 1.0, x), 1 - math.exp(-x), places=12)
            self.assertAlmostEqual(dp.gamma_cdf(2.0, 1.0, x), 1 - math.exp(-x) * (1 + x), places=12)
            s = sum(x ** k / math.factorial(k) for k in range(5))
            self.assertAlmostEqual(dp.gamma_cdf(5.0, 2.0, x / 2), 1 - math.exp(-x) * s, places=12)


class Ebgm(unittest.TestCase):
    # Two identical components, so the mixture weight does not matter:
    # posterior is Gamma(alpha + n, beta + E) with alpha=2, beta=1, n=3, E=30*50/1000=1.5
    # EBGM = exp(digamma(5) - ln(2.5)) = exp(1.5061176684 - 0.9162907319) = 1.8037
    def test_single_component_closed_form(self):
        r = dp.ebgm(3, 30, 50, 1000, 2, 1, 2, 1, 0.5)
        self.assertAlmostEqual(r["expected"], 1.5, places=12)
        self.assertAlmostEqual(r["ebgm"], 1.8037, delta=0.0005)
        # EB05 is the 5th percentile of Gamma(5, rate 2.5); its closed-form CDF must read 0.05
        x = r["eb05"]
        cdf = 1 - math.exp(-2.5 * x) * sum((2.5 * x) ** k / math.factorial(k) for k in range(5))
        self.assertAlmostEqual(cdf, 0.05, places=9)
        x = r["eb95"]
        cdf = 1 - math.exp(-2.5 * x) * sum((2.5 * x) ** k / math.factorial(k) for k in range(5))
        self.assertAlmostEqual(cdf, 0.95, places=9)
        self.assertLess(r["eb05"], r["ebgm"])
        self.assertLess(r["ebgm"], r["eb95"])

    def test_more_reports_move_it_up_and_shrinkage_pulls_it_in(self):
        low = dp.ebgm(2, 30, 50, 1000, 0.2, 0.1, 2, 4, 0.1)
        high = dp.ebgm(20, 30, 50, 1000, 0.2, 0.1, 2, 4, 0.1)
        self.assertGreater(high["ebgm"], low["ebgm"])
        self.assertLess(low["ebgm"], low["observed_over_expected"])

    def test_mixture_weight_by_hand(self):
        # n = 0, E = 10 * 100 / 1000 = 1. f(0) = (beta / (beta + E)) ^ alpha:
        # f1 = 1/2 (alpha 1, beta 1), f2 = 3/4 (alpha 1, beta 3).
        # with P = 0.25: Q = 0.25 * 0.5 / (0.25 * 0.5 + 0.75 * 0.75) = 0.125 / 0.6875 = 2/11
        r = dp.ebgm(0, 10, 100, 1000, 1, 1, 1, 3, 0.25)
        self.assertAlmostEqual(r["expected"], 1.0, places=12)
        self.assertAlmostEqual(r["weight_of_component_1"], 2 / 11, places=12)

    def test_prior_is_required_to_be_sane(self):
        for bad in ((0, 1, 2, 1, 0.5), (2, -1, 2, 1, 0.5), (2, 1, 2, 1, 1.5), (float("nan"), 1, 2, 1, 0.5)):
            with self.assertRaises(dp.Refusal):
                dp.ebgm(3, 30, 50, 1000, *bad)

    def test_inconsistent_inputs_refused(self):
        with self.assertRaises(dp.Refusal):
            dp.ebgm(60, 30, 50, 1000, 2, 1, 2, 1, 0.5)
        with self.assertRaises(dp.Refusal):
            dp.ebgm(3, 3000, 50, 1000, 2, 1, 2, 1, 0.5)


class CommandLine(unittest.TestCase):
    def test_table_text(self):
        p = run("table", "--a", "20", "--b", "80", "--c", "200", "--d", "9700")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("ROR  12.1250", p.stdout)
        self.assertIn("not incidence, not risk, not causation", p.stdout)

    def test_totals_json(self):
        p = run("totals", "--a", "20", "--drug-total", "100", "--event-total", "220", "--total", "10000", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertAlmostEqual(json.loads(p.stdout)["prr"], 9.9, places=9)

    def test_refusal_exit_code(self):
        p = run("table", "--a", "5", "--b", "0", "--c", "10", "--d", "100")
        self.assertEqual(p.returncode, 2)
        self.assertIn("Refused", p.stderr)

    def test_ebgm_cli(self):
        p = run("ebgm", "--a", "3", "--drug-total", "30", "--event-total", "50", "--total", "1000",
                "--alpha1", "2", "--beta1", "1", "--alpha2", "2", "--beta2", "1", "--p", "0.5")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("EBGM 1.80", p.stdout)

    def test_selftest(self):
        self.assertEqual(run("selftest").returncode, 0)

    def test_script_makes_no_network_or_file_calls(self):
        with open(SCRIPT, encoding="utf-8") as fh:
            src = fh.read()
        for word in ("socket", "urllib", "http", "requests", "subprocess", "open(", "os.system"):
            self.assertNotIn(word, src)


if __name__ == "__main__":
    unittest.main()
