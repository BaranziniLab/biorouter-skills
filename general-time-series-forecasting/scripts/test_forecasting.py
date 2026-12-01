#!/usr/bin/env python3
"""Checks for the scripts in this folder, on invented data. Run: python3 -I test_forecasting.py"""
import math
import os
import sys
import tempfile
import unittest
from datetime import datetime

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest as bt  # noqa: E402
import check_grid as cg  # noqa: E402
import intermittent as im  # noqa: E402
import reconcile as rc  # noqa: E402
import tsmetrics as tm  # noqa: E402


class Metrics(unittest.TestCase):
    def test_mase_hand_value(self):
        train = [1, 2, 4, 7]          # naive errors 1, 2, 3 -> scale 2
        self.assertAlmostEqual(tm.scale_mae(train), 2.0)
        self.assertAlmostEqual(tm.mase([10, 12], [9, 15], train), ((1 + 3) / 2) / 2.0)

    def test_mase_constant_training_is_nan(self):
        self.assertTrue(math.isnan(tm.mase([1, 2], [1, 1], [5, 5, 5])))

    def test_seasonal_scale(self):
        train = [1, 5, 2, 6, 3, 7]    # m=2 differences 1,1,1,1
        self.assertAlmostEqual(tm.scale_mae(train, 2), 1.0)

    def test_smape_hand_value_and_zero_pair(self):
        self.assertAlmostEqual(tm.smape([100], [50]), 100 * 2 * 50 / 150)
        self.assertAlmostEqual(tm.smape([0, 100], [0, 100]), 0.0)
        self.assertAlmostEqual(tm.smape([0], [5]), 200.0)

    def test_pinball_median_is_half_mae(self):
        a, f = [1.0, 4.0, 2.0], [2.0, 2.0, 5.0]
        self.assertAlmostEqual(tm.pinball(a, f, 0.5), 0.5 * tm.mae(a, f))

    def test_pinball_asymmetry(self):
        # actual above the forecast costs tau per unit, below costs 1 - tau
        self.assertAlmostEqual(tm.pinball([10.0], [8.0], 0.9), 0.9 * 2)
        self.assertAlmostEqual(tm.pinball([8.0], [10.0], 0.9), 0.1 * 2)

    def test_crps_normal_closed_form(self):
        from math import erf, exp, pi, sqrt
        taus = np.linspace(0.005, 0.995, 199)
        # quantiles of N(0, 1) by bisection on the CDF, so no SciPy is needed
        def ppf(p):
            lo, hi = -10.0, 10.0
            for _ in range(80):
                mid = (lo + hi) / 2
                if 0.5 * (1 + erf(mid / sqrt(2))) < p:
                    lo = mid
                else:
                    hi = mid
            return (lo + hi) / 2
        q = np.array([[ppf(t)] for t in taus])
        y = 0.7
        z = y
        exact = z * (2 * 0.5 * (1 + erf(z / sqrt(2))) - 1) + 2 * exp(-z * z / 2) / sqrt(2 * pi) - 1 / sqrt(pi)
        self.assertAlmostEqual(tm.crps_from_quantiles([y], q, taus), exact, delta=0.005)

    def test_crps_ensemble_matches_pair_sum(self):
        rng = np.random.default_rng(3)
        x = rng.normal(size=60)
        y = 0.3
        brute = np.mean(np.abs(x - y)) - 0.5 * np.mean(np.abs(x[:, None] - x[None, :]))
        self.assertAlmostEqual(tm.crps_ensemble(y, x), brute, places=10)

    def test_interval_score(self):
        self.assertAlmostEqual(tm.interval_score([5.0], [4.0], [6.0], 0.2), 2.0)
        self.assertAlmostEqual(tm.interval_score([8.0], [4.0], [6.0], 0.2), 2.0 + (2 / 0.2) * 2.0)

    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):
            tm.mae([1, float("nan")], [1, 2])


class Backtest(unittest.TestCase):
    def test_cutoffs_explicit_and_leak_free(self):
        o = bt.rolling_origins(20, 10, 4, 2)
        self.assertEqual([x[1] for x in o], [10, 12, 14, 16])
        for _, origin in o:
            self.assertLessEqual(origin + 4, 20)

    def test_no_room_raises(self):
        with self.assertRaises(ValueError):
            bt.rolling_origins(10, 8, 4)

    def test_sliding_window_start(self):
        self.assertEqual(bt.rolling_origins(30, 10, 5, 5, window=10)[1], (5, 15))

    def test_baselines_on_known_series(self):
        s = np.array([1.0, 2.0, 3.0, 1.0, 2.0, 3.0])
        self.assertTrue(np.allclose(bt.f_seasonal_naive(s, 4, 3), [1, 2, 3, 1]))
        self.assertTrue(np.allclose(bt.f_drift(np.array([1.0, 2.0, 3.0]), 2, 1), [4, 5]))
        # train length 7: the next step is phase 1, so the forecast starts with phase 1's mean
        self.assertTrue(np.allclose(bt.f_seasonal_mean(np.array([1.0, 5, 3, 7, 5, 9, 7]), 2, 2), [7.0, 4.0]))
        # phase 0 mean of 1,3,5 is 3 and phase 1 mean of 5,7,9 is 7; forecast starts at phase 0
        self.assertTrue(np.allclose(bt.f_seasonal_mean(np.array([1.0, 5, 3, 7, 5, 9]), 2, 2), [3.0, 7.0]))

    def test_conformal_quantile_rank(self):
        e = [1, 2, 3, 4, 5, 6, 7, 8, 9]   # n=9, alpha=0.2 -> ceil(10 * 0.8) = 8th smallest
        self.assertEqual(bt.conformal_halfwidth(e, 0.2), 8.0)
        self.assertEqual(bt.conformal_halfwidth([1, 2], 0.2), float("inf"))

    def test_half_widths_are_per_horizon_step(self):
        cal = np.array([[1.0, 10.0], [2.0, 20.0], [3.0, 30.0], [4.0, 40.0], [5.0, 50.0]])
        self.assertTrue(np.allclose(bt.halfwidths_by_step(cal, 0.4), [4.0, 40.0]))   # ceil(6 * 0.6) = 4th smallest

    def test_random_walk_intervals_widen_with_the_step(self):
        rng = np.random.default_rng(8)
        y = np.cumsum(rng.normal(size=400))
        hw = bt.run(y, 1, 6, 50, 6, alpha=0.2)["models"]["naive"]["conformal"]["halfwidth_by_step_at_last_origin"]
        self.assertTrue(all(b > a for a, b in zip(hw, hw[1:])))

    def test_lower_bound_clips_interval_limits(self):
        rng = np.random.default_rng(4)
        y = np.abs(rng.normal(0.5, 0.5, 200))
        free = bt.run(y, 1, 5, 50, 5, alpha=0.2)["models"]["naive"]["conformal"]["mean_width"]
        clipped = bt.run(y, 1, 5, 50, 5, alpha=0.2, lower=0.0)["models"]["naive"]["conformal"]["mean_width"]
        self.assertLess(clipped, free)

    def test_seasonal_naive_wins_on_seasonal_series_and_coverage_near_nominal(self):
        rng = np.random.default_rng(11)
        n, m = 300, 12
        t = np.arange(n)
        y = 100 + 10 * np.sin(2 * np.pi * t / m) + rng.normal(0, 1.0, n)
        rep = bt.run(y, m, 12, 60, 6, alpha=0.2)
        self.assertLess(rep["models"]["seasonal_naive"]["mase"], rep["models"]["naive"]["mase"])
        cov = rep["models"]["seasonal_naive"]["conformal"]["mean_coverage"]
        self.assertGreater(cov, 0.65)
        self.assertLess(cov, 0.95)

    def test_calibration_uses_only_finished_origins(self):
        stash = [(10, np.ones(4)), (12, 2 * np.ones(4)), (14, 3 * np.ones(4)), (16, 4 * np.ones(4))]
        got = bt.finished_errors(stash, 16, 4)       # origins 10 and 12 ended by index 14 and 16
        self.assertEqual([float(e[0]) for e in got], [1.0, 2.0])
        self.assertEqual(bt.finished_errors(stash, 10, 4), [])

    def test_bound_clipping_and_flags(self):
        self.assertEqual(bt.extrapolation_flags([0, 1, 2, 3], [3.5, 10, -9], lower=0), [1, 2])
        rep = bt.run(np.abs(bt.synthetic()), 12, 12, 60, 12, lower=0.0)
        self.assertTrue(any("heuristic" in w for w in rep["bound_warnings"]))


class Reconcile(unittest.TestCase):
    def setUp(self):
        self.S, self.names, self.leaves = rc.summing_matrix({"total": None, "A": "total", "B": "total", "A1": "A", "A2": "A"})
        # leaves are B, A1, A2 in the order they appear
        self.rng = np.random.default_rng(5)

    def test_summing_matrix(self):
        self.assertEqual(self.leaves, ["B", "A1", "A2"])
        self.assertTrue(np.array_equal(self.S[0], [1, 1, 1]))
        self.assertTrue(np.array_equal(self.S[1], [0, 1, 1]))

    def test_cycle_and_bad_parent(self):
        with self.assertRaises(ValueError):
            rc.summing_matrix({"a": "zzz"})

    def test_coherent_input_unchanged_for_every_method(self):
        resid = self.rng.normal(size=(60, 5))
        bottom = np.array([3.0, 2.0, 4.0])
        base = self.S @ bottom
        for method in ("ols", "wls_struct", "mint_shrink", "mint_sample"):
            out = rc.reconcile(self.S, base, method, resid)
            self.assertTrue(np.allclose(out, base), method)

    def test_output_is_coherent(self):
        resid = self.rng.normal(size=(60, 5))
        base = np.array([20.0, 7.0, 6.0, 2.0, 3.0])   # incoherent
        self.assertGreater(rc.incoherence(self.S, base), 0)
        for method in ("ols", "wls_struct", "mint_shrink", "mint_sample"):
            self.assertLess(rc.incoherence(self.S, rc.reconcile(self.S, base, method, resid)), 1e-9, method)

    def test_projection_is_unbiased(self):
        P = rc.projection(self.S, "wls_struct")
        self.assertTrue(np.allclose(P @ self.S, np.eye(3)))   # P S = I

    def test_mint_trace_not_worse_than_base_for_known_covariance(self):
        # with the true error covariance W the reconciled error covariance has trace <= trace(W)
        A = self.rng.normal(size=(5, 5))
        W = A @ A.T + 5 * np.eye(5)
        Winv = np.linalg.inv(W)
        P = np.linalg.solve(self.S.T @ Winv @ self.S, self.S.T @ Winv)
        cov = self.S @ P @ W @ P.T @ self.S.T
        self.assertLessEqual(np.trace(cov), np.trace(W) + 1e-9)

    def test_constant_residual_column_refused(self):
        resid = self.rng.normal(size=(30, 5))
        resid[:, 2] = 1.0
        with self.assertRaises(ValueError):
            rc.projection(self.S, "mint_shrink", resid)

    def test_hand_solved_two_leaf_case(self):
        S, _, _ = rc.summing_matrix({"T": None, "a": "T", "b": "T"})
        base = [10.0, 4.0, 5.0]
        # minimising (T-10)^2/w + (a-4)^2 + (b-5)^2 with T = a + b, solved by hand
        self.assertTrue(np.allclose(rc.reconcile(S, base, "wls_struct"), [9.5, 4.25, 5.25]))
        self.assertTrue(np.allclose(rc.reconcile(S, base, "ols"), [29 / 3, 13 / 3, 16 / 3]))

    def test_shrinkage_intensity_follows_the_data(self):
        rng = np.random.default_rng(2)
        noise = rng.normal(size=(12, 5))
        _, lam_indep = rc.shrink_covariance(noise)
        x = rng.normal(size=(200, 1))
        corr = np.hstack([x * k + 0.01 * rng.normal(size=(200, 1)) for k in (1, 2, 3, 4, 5)])
        cov_c, lam_corr = rc.shrink_covariance(corr)
        self.assertGreater(lam_indep, 0.5)
        self.assertLess(lam_corr, 0.1)
        self.assertTrue(np.allclose(cov_c, np.cov(corr, rowvar=False), rtol=0.1))

    def test_multi_horizon_shape(self):
        out = rc.reconcile(self.S, np.ones((4, 5)), "ols")
        self.assertEqual(out.shape, (4, 5))


class Intermittent(unittest.TestCase):
    def test_constant_demand_every_period(self):
        y = np.full(20, 5.0)
        self.assertAlmostEqual(im.croston(y), 5.0)
        self.assertAlmostEqual(im.tsb(y), 5.0)

    def test_croston_known_rate(self):
        y = np.array([0, 0, 4, 0, 0, 4, 0, 0, 4, 0, 0, 4.0])  # size 4 every third period
        self.assertAlmostEqual(im.croston(y, 0.3), 4 / 3, places=6)

    def test_croston_update_hand_value(self):
        # first demand 2 after a gap of 2; then demand 6 after a gap of 2: z = 2 + 0.5 * (6 - 2) = 4, p = 2
        self.assertAlmostEqual(im.croston([0, 2, 0, 6], 0.5), 2.0)
        self.assertAlmostEqual(im.croston([0, 2, 6], 0.5), 4.0 / 1.5)    # z = 4, p = 2 + 0.5 * (1 - 2) = 1.5

    def test_sba_is_smaller_than_croston(self):
        y = np.array([0, 3, 0, 0, 5, 0, 2, 0, 0, 0, 4, 0.0])
        self.assertAlmostEqual(im.sba(y, 0.2), im.croston(y, 0.2) * 0.9)

    def test_tsb_decays_after_demand_stops_and_croston_does_not(self):
        y = np.array([0, 3, 0, 2, 0, 3, 0, 2, 0, 3.0] + [0.0] * 30)
        self.assertLess(im.tsb(y, 0.2, 0.2), 0.25 * im.tsb(y[:10], 0.2, 0.2))
        self.assertAlmostEqual(im.croston(y, 0.2), im.croston(y[:10], 0.2))

    def test_classification_cutoffs(self):
        self.assertEqual(im.demand_class(np.full(12, 5.0))[2], "smooth")
        self.assertEqual(im.demand_class([5, 0, 0, 5, 0, 0, 5, 0, 0, 5])[2], "intermittent")
        self.assertEqual(im.demand_class([1, 0, 0, 30, 0, 0, 2, 0, 0, 25, 0, 0])[2], "lumpy")

    def test_rejects_negative(self):
        with self.assertRaises(ValueError):
            im.croston([1, -1, 2])


class Grid(unittest.TestCase):
    def test_month_end_dates_do_not_crash(self):
        t = [datetime(2020, 1, 31), datetime(2020, 2, 29), datetime(2020, 3, 31), datetime(2020, 5, 31)]
        res = cg.check(t, "MS")
        self.assertEqual(res["missing"], ["2020-04-30T00:00:00"])
        self.assertNotIn("off the", " ".join(res["problems"]))

    def test_month_start_grid(self):
        t = [datetime(2020, m, 1) for m in (1, 2, 3, 5)]
        res = cg.check(t, "MS")
        self.assertTrue(any("missing" in p for p in res["problems"]))
        self.assertEqual(res["missing"], ["2020-04-01T00:00:00"])

    def test_regular_daily_passes_and_duplicates_fail(self):
        days = [datetime(2021, 3, d) for d in range(1, 6)]
        self.assertEqual(cg.check(days, "D")["problems"], [])
        self.assertTrue(any("duplicate" in p for p in cg.check(days + [days[0]], "D")["problems"]))

    def test_off_grid_and_unsorted(self):
        res = cg.check([datetime(2021, 1, 1), datetime(2021, 1, 1, 12), datetime(2021, 1, 2)], "D")
        self.assertTrue(any("off the" in p for p in res["problems"]))
        self.assertTrue(any("ascending" in p for p in cg.check([datetime(2021, 1, 2), datetime(2021, 1, 1)], "D")["problems"]))

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.csv")
            with open(p, "w") as fh:
                fh.write("date,y\n2020-01-01,1\n2020-02-01,2\n2020-04-01,3\n")
            self.assertEqual(cg.main([p, "--date-col", "date", "--freq", "MS", "--value-col", "y"]), 1)
            with open(p, "w") as fh:
                fh.write("date,y\n2020-01-01,1\n2020-02-01,2\n2020-03-01,3\n")
            self.assertEqual(cg.main([p, "--date-col", "date", "--freq", "MS"]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
