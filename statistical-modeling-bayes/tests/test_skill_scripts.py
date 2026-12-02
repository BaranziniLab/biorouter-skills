"""Known-answer tests for the scripts in this skill. Run from the skill folder:

    python3 -I -m unittest discover -s tests

Every dataset is invented. The R tests are skipped when Rscript or a needed package is missing.
"""

import contextlib
import io
import math
import pathlib
import shutil
import subprocess
import sys
import unittest

import numpy as np

SKILL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(SKILL / "scripts" / "n_of_1"))

import ademp_simulation as ademp  # noqa: E402
import check_shrinkage_priors as shrink  # noqa: E402
import lint_experiment as lint  # noqa: E402
import missing_data_tools as mdt  # noqa: E402
import perm_stats as perm  # noqa: E402


class Ademp(unittest.TestCase):
    def test_replications_needed_matches_the_mcse_formula(self):
        self.assertEqual(ademp.reps_needed(0.95, 0.005), 1900)
        self.assertEqual(ademp.reps_needed(0.95, 0.01), 475)
        # the old table claimed about 1.4% at 1000 replications; the true figure is 0.69%
        self.assertAlmostEqual(math.sqrt(0.95 * 0.05 / 1000), 0.0069, places=4)

    def test_summary_formulas_on_a_known_sample(self):
        # five estimates of a slope whose truth is 0.5
        est = [0.4, 0.5, 0.6, 0.5, 0.5]
        vals = [(e, 0.1, True, False) for e in est]
        s = ademp.summarize(vals, 5)
        self.assertAlmostEqual(s["bias"], 0.0)
        self.assertAlmostEqual(s["emp_se"], math.sqrt(0.02 / 4))
        self.assertAlmostEqual(s["bias_mcse"], s["emp_se"] / math.sqrt(5))
        self.assertAlmostEqual(s["emp_se_mcse"], s["emp_se"] / math.sqrt(2 * 4))
        self.assertAlmostEqual(s["mse"], 0.02 / 5)
        self.assertAlmostEqual(s["coverage_mcse"], 0.0)  # all five covered

    def test_failures_are_counted_not_dropped(self):
        vals = [(0.5, 0.1, True, False)] * 8 + [None, None]
        s = ademp.summarize(vals, 10)
        self.assertEqual(s["failures"], 2)

    def test_table_does_not_depend_on_the_number_of_workers(self):
        a = ademp.run_study(7, 60, [20], ["skewed"], workers=1, chunk=25)
        b = ademp.run_study(7, 60, [20], ["skewed"], workers=2, chunk=25)
        self.assertEqual(a, b)

    def test_changing_the_master_seed_changes_the_table(self):
        a = ademp.run_study(7, 60, [20], ["normal"])
        b = ademp.run_study(8, 60, [20], ["normal"])
        self.assertNotEqual(a["results"][0]["bias"], b["results"][0]["bias"])

    def test_reported_coverage_mcse_matches_the_spread_over_master_seeds(self):
        covers = [ademp.run_study(1000 + s, 300, [40], ["normal"])["results"][0]["coverage"] for s in range(40)]
        observed_sd = float(np.std(covers, ddof=1))
        claimed = math.sqrt(0.95 * 0.05 / 300)
        self.assertLess(abs(observed_sd - claimed) / claimed, 0.35)

    def test_robust_se_repairs_coverage_under_heteroskedasticity(self):
        r = ademp.run_study(11, 600, [100], ["heteroskedastic"])["results"]
        by = {x["method"]: x for x in r}
        self.assertLess(by["ols_classical"]["coverage"], 0.88)
        self.assertGreater(by["ols_hc3"]["coverage"], 0.92)


class Shrinkage(unittest.TestCase):
    def test_both_checks_hold(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(shrink.main(["--seed", "3"]), 0)


class MissingData(unittest.TestCase):
    def test_rubin_pooling_by_hand(self):
        r = mdt.rubin_pool([1.0, 2.0, 3.0], [0.5, 0.5, 0.5])
        self.assertAlmostEqual(r["estimate"], 2.0)
        self.assertAlmostEqual(r["within_var"], 0.25)
        self.assertAlmostEqual(r["between_var"], 1.0)
        self.assertAlmostEqual(r["se"] ** 2, 0.25 + (1 + 1 / 3) * 1.0)
        self.assertAlmostEqual(r["df"], 2 * (1 + 0.25 / ((4 / 3) * 1.0)) ** 2)

    def test_identical_imputations_have_no_between_variance(self):
        r = mdt.rubin_pool([1.0, 1.0, 1.0], [0.2, 0.2, 0.2])
        self.assertEqual(r["between_var"], 0.0)
        self.assertAlmostEqual(r["se"], 0.2)

    def test_pattern_report_flags_dependence_on_an_observed_column(self):
        cols = mdt.read_numeric_csv(SKILL / "examples" / "invented_missing.csv")
        text = mdt.pattern_report(cols)
        self.assertIn("y missing vs observed, on z", text)
        self.assertIn("complete-case analysis is not safe", text)

    def test_multiple_imputation_removes_the_complete_case_bias_in_a_marginal_mean(self):
        # missingness depends on z; the marginal mean of y is biased in complete cases, not after imputation
        rng = np.random.default_rng(5)
        n = 4000
        z = rng.standard_normal(n)
        y = z + rng.standard_normal(n)
        miss = rng.random(n) < 1 / (1 + np.exp(-(-0.5 + 1.5 * z)))
        y_obs = np.where(miss, np.nan, y)
        X = np.column_stack([np.ones(n), z])
        means = [np.mean(mdt.impute_normal_linear(y_obs, X, rng)) for _ in range(30)]
        self.assertGreater(abs(np.nanmean(y_obs)), 0.3)       # complete-case mean is well off the truth of 0
        self.assertLess(abs(np.mean(means)), 0.1)             # imputed mean is close to it

    def test_delta_pushes_the_estimate_the_stated_way_and_a_tipping_point_exists(self):
        rng = np.random.default_rng(9)
        z, arm, _, y_obs = mdt.make_trial(rng, n=400, effect=0.5)
        base = mdt.mi_effect(y_obs, arm, z, 30, np.random.default_rng(1))
        worse = mdt.mi_effect(y_obs, arm, z, 30, np.random.default_rng(1), delta=-0.5)
        self.assertLess(worse["estimate"], base["estimate"])
        tip, rows = mdt.tipping_point(y_obs, arm, z, 30, 1, [-round(0.2 * k, 1) for k in range(0, 31)])
        self.assertIsNotNone(tip)
        self.assertGreater(rows[0][1]["lower"], 0)  # significant under MAR, so the tipping point is informative

    def test_csv_reader_treats_blank_and_na_as_missing(self):
        path = SKILL / "examples" / "imputed_estimates.csv"
        cols = mdt.read_numeric_csv(path)
        self.assertEqual(len(cols["estimate"]), 5)
        self.assertFalse(np.isnan(cols["se"]).any())


class NofOne(unittest.TestCase):
    def test_exact_p_cannot_be_smaller_than_one_over_the_number_of_shifts(self):
        rng = np.random.default_rng(2)
        x = [float(v) for v in rng.standard_normal(40)]
        r, p, n = perm.exact_circ_p(x, x)  # perfectly correlated at shift 0
        self.assertAlmostEqual(r, 1.0)
        self.assertAlmostEqual(p, 1 / 40)

    def test_short_series_is_unpowered_not_sampled(self):
        x = [float(v) for v in np.arange(10)]
        self.assertIsNone(perm.exact_circ_p(x, x)[1])

    def test_indicator_with_gaps_is_refused(self):
        with self.assertRaises(ValueError):
            perm.exact_event_diff([0, 1, None, 0], [1.0, 2.0, 3.0, 4.0])

    def test_bh_values_and_the_declared_family(self):
        t = [{"p": 0.01}, {"p": 0.04}, {"p": 0.03}, {"p": None}]
        perm.bh(t, m=4)
        # ranks 1, 2, 3 give 0.04, 0.06 and 0.0533; the step-up rule then lowers the second to 0.0533
        self.assertAlmostEqual(t[0]["q"], 0.04, places=12)
        self.assertAlmostEqual(t[2]["q"], 0.04 * 4 / 3, places=12)
        self.assertAlmostEqual(t[1]["q"], 0.04 * 4 / 3, places=12)
        self.assertNotIn("q", t[3])
        with self.assertRaises(ValueError):
            perm.bh([{"p": 0.1}, {"p": 0.2}], m=1)

    def test_yekutieli_is_more_conservative(self):
        a = [{"p": 0.001}, {"p": 0.01}]
        b = [{"p": 0.001}, {"p": 0.01}]
        perm.bh(a, m=4)
        perm.bh(b, m=4, dependent=True)
        self.assertGreater(b[0]["q"], a[0]["q"])
        self.assertAlmostEqual(b[0]["q"] / a[0]["q"], 1 + 1 / 2 + 1 / 3 + 1 / 4)

    def test_break_diff_finds_a_step_and_never_wraps(self):
        rng = np.random.default_rng(4)
        v = np.concatenate([rng.standard_normal(100), rng.standard_normal(100) + 1.5])
        d, p, cuts = perm.break_diff(list(v), 100, min_side=30)
        self.assertGreater(d, 1.0)
        self.assertLess(p, 0.05)
        self.assertEqual(cuts, 200 - 60 + 1)

    def test_prewhitening_removes_a_shared_trend(self):
        rng = np.random.default_rng(6)
        t = np.arange(300) / 300
        x = list(5 * t + 0.2 * rng.standard_normal(300))
        y = list(5 * t + 0.2 * rng.standard_normal(300))
        raw, _ = perm.masked_r(perm.to_arr(x), perm.to_arr(y))
        white, _ = perm.prewhitened_r(x, y)
        self.assertGreater(raw, 0.9)
        self.assertLess(abs(white), 0.3)

    def test_linter_cases(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(lint.self_test(), 0)

    def test_linter_flags_a_computed_family_size_and_a_mismatched_literal(self):
        tmp = pathlib.Path(__file__).resolve().parent / "_tmp_bad.py"
        tmp.write_text('"""Pre-registered. m = 3."""\nfrom perm_stats import bh, exact_circ_p\nbh(tests, 5)\n', encoding="utf-8")
        try:
            codes = [c for c, m in lint.lint_script(str(tmp))]
            self.assertIn("L2", codes)
        finally:
            tmp.unlink()

    def _lint_text(self, text):
        tmp = pathlib.Path(__file__).resolve().parent / "_tmp_probe.py"
        tmp.write_text(text, encoding="utf-8")
        try:
            return [c for c, m in lint.lint_script(str(tmp))]
        finally:
            tmp.unlink()

    def test_linter_accepts_the_wording_the_reference_recommends(self):
        codes = self._lint_text('"""Pre-registration block: m = 4\n"""\nfrom perm_stats import exact_circ_p\nexact_circ_p(a, b)\n')
        self.assertNotIn("L1", codes)
        self.assertNotIn("L3b", codes)

    def test_linter_l3b_needs_a_real_shift_loop(self):
        head = '"""Pre-registered. m = 1."""\nimport numpy as np\n'
        self.assertIn("L3b", self._lint_text(head + "for i in range(len(rows)):\n    pass\n"))
        self.assertNotIn("L3b", self._lint_text(head + "for k in range(len(y)):\n    z = np.roll(y, k)\n"))


@unittest.skipUnless(shutil.which("Rscript"), "Rscript not installed")
class RScripts(unittest.TestCase):
    def run_r(self, name, packages):
        have = subprocess.run(
            ["Rscript", "-e", "q(status = !all(sapply(c(%s), requireNamespace, quietly = TRUE)))" % ",".join(f'"{p}"' for p in packages)],
            capture_output=True,
        ).returncode
        if have != 0:
            self.skipTest("a needed R package is missing: " + ", ".join(packages))
        out = subprocess.run(["Rscript", str(SKILL / "scripts" / name)], capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("OK", out.stdout)

    def test_mixed_models_demo(self):
        self.run_r("r_models_demo.R", ["lme4", "lmerTest", "emmeans", "mgcv", "DHARMa"])

    def test_mrp_demo_moves_toward_the_truth(self):
        self.run_r("mrp_demo.R", ["lme4"])

    def test_parallel_seeding_does_not_depend_on_the_core_count(self):
        self.run_r("seeding_demo.R", ["parallel"])


if __name__ == "__main__":
    unittest.main()
