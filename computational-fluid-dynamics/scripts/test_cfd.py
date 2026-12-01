#!/usr/bin/env python3
"""Checks for the scripts in this folder, on invented numbers. Run: python3 -I test_cfd.py"""
import contextlib
import io
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gci  # noqa: E402
import verification as vv  # noqa: E402
import windkessel as wk  # noqa: E402
import yplus  # noqa: E402


class GCI(unittest.TestCase):
    def test_recovers_second_order_and_extrapolated_value(self):
        f = lambda h: 2.0 + 0.5 * h ** 2          # exact second-order law, phi(0) = 2
        r = gci.gci_three_grid(f(0.1), f(0.2), f(0.4), 0.1, 0.2, 0.4)
        self.assertEqual(r["status"], "ok")
        self.assertAlmostEqual(r["p"], 2.0, places=6)
        self.assertAlmostEqual(r["phi_ext21"], 2.0, places=8)
        self.assertAlmostEqual(r["phi_ext32"], 2.0, places=8)
        # hand value: e_a21 = 0.015/2.005, GCI = 1.25 * e_a21 / (2^2 - 1)
        self.assertAlmostEqual(r["gci_fine21"], 1.25 * (0.015 / 2.005) / 3.0, places=10)
        self.assertAlmostEqual(r["asymptotic_ratio"], 1.0, delta=0.01)   # relative errors use phi1 and phi2 as denominators

    def test_non_integer_ratio_and_order(self):
        h1 = 0.1
        hs = (h1, 1.3 * h1, 1.69 * h1)
        f = lambda h: 1.0 + 3.0 * h ** 1.5
        r = gci.gci_three_grid(*(f(h) for h in hs), *hs)
        self.assertAlmostEqual(r["p"], 1.5, places=6)
        self.assertAlmostEqual(r["phi_ext21"], 1.0, places=8)

    def test_unequal_ratios_use_the_q_term(self):
        hs = (0.1, 0.15, 0.3)            # r21 = 1.5, r32 = 2
        f = lambda h: 5.0 + 2.0 * h ** 2
        r = gci.gci_three_grid(*(f(h) for h in hs), *hs)
        self.assertAlmostEqual(r["p"], 2.0, places=6)
        self.assertAlmostEqual(r["phi_ext21"], 5.0, places=8)
        # hand value: e_a21 = 0.025/5.02, r21^p - 1 = 1.25, so GCI21 = Fs * e_a21 / 1.25 = e_a21
        self.assertAlmostEqual(r["gci_fine21"], 0.025 / 5.02, places=10)
        self.assertAlmostEqual(r["gci_coarse32"], 1.25 * (0.135 / 5.045) / 3.0, places=10)

    def test_oscillatory_order_uses_the_negative_sign_branch(self):
        hs = (0.1, 0.15, 0.3)
        r = gci.gci_three_grid(1.0, 1.1, 1.02, *hs)
        p, r21, r32 = r["p"], 1.5, 2.0
        resid = p - abs(math.log(abs(r["e32"] / r["e21"])) + math.log((r21 ** p + 1) / (r32 ** p + 1))) / math.log(r21)
        self.assertAlmostEqual(resid, 0.0, places=8)

    def test_oscillatory_convergence_is_flagged_not_trusted(self):
        r = gci.gci_three_grid(1.0, 1.1, 1.05, 0.1, 0.2, 0.4)
        self.assertEqual(r["convergence"], "oscillatory")
        self.assertEqual(r["status"], "oscillatory")
        self.assertTrue(any("oscillatory" in w for w in r["warnings"]))

    def test_barely_converging_order_warns(self):
        f = lambda h: 1.0 + h ** 0.3
        r = gci.gci_three_grid(f(0.1), f(0.2), f(0.4), 0.1, 0.2, 0.4)
        self.assertAlmostEqual(r["p"], 0.3, places=6)
        self.assertTrue(any("below 0.5" in w for w in r["warnings"]))

    def test_identical_solutions_are_undefined(self):
        r = gci.gci_three_grid(1.0, 1.0, 1.2, 0.1, 0.2, 0.4)
        self.assertEqual(r["status"], "undefined")

    def test_bad_grid_order_and_small_ratio(self):
        with self.assertRaises(ValueError):
            gci.gci_three_grid(1, 2, 3, 0.4, 0.2, 0.1)
        r = gci.gci_three_grid(1.0 + 0.5 * 0.1 ** 2, 1.0 + 0.5 * 0.11 ** 2, 1.0 + 0.5 * 0.121 ** 2, 0.1, 0.11, 0.121)
        self.assertTrue(any("below 1.3" in w for w in r["warnings"]))

    def test_outside_asymptotic_range_warns(self):
        r = gci.gci_three_grid(1.0, 1.5, 3.4, 0.1, 0.2, 0.4)
        self.assertTrue(any("asymptotic" in w for w in r["warnings"]))

    def test_representative_size(self):
        self.assertAlmostEqual(gci.representative_size(8.0, 1000, 3), 0.2)
        self.assertAlmostEqual(gci.representative_size(4.0, 100, 2), 0.2)

    def test_cli(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gci.main(["--phi", "2.005", "2.02", "2.08", "--h", "0.1", "0.2", "0.4"]), 0)
            self.assertEqual(gci.main(["--phi", "1", "1.1", "1.05", "--h", "0.1", "0.2", "0.4"]), 1)


class YPlus(unittest.TestCase):
    def test_hand_values(self):
        # Re = 1e6: Cf = 0.0037455 (Schlichting), 0.0036343 (1/7 power law), computed by hand
        self.assertAlmostEqual(yplus.skin_friction_plate(1e6), 0.0037455, delta=2e-6)
        self.assertAlmostEqual(yplus.skin_friction_plate(1e6, "power"), 0.0036343, delta=2e-6)
        self.assertAlmostEqual(yplus.skin_friction_pipe(2e4), 0.079 / 2e4 ** 0.25, places=12)

    def test_first_cell(self):
        r = yplus.first_cell(1.0, 1.0, 1e-6, 1.0)
        u_tau = math.sqrt(0.0037455 / 2)        # U = 1
        self.assertAlmostEqual(r["u_tau"], u_tau, delta=2e-5)
        self.assertAlmostEqual(r["first_cell_centre_distance"], 1e-6 / u_tau, delta=1e-8)
        self.assertAlmostEqual(r["first_cell_height"], 2 * r["first_cell_centre_distance"])

    def test_scales_linearly_with_target(self):
        a = yplus.first_cell(5.0, 2.0, 1.5e-5, 1.0)["first_cell_centre_distance"]
        b = yplus.first_cell(5.0, 2.0, 1.5e-5, 30.0)["first_cell_centre_distance"]
        self.assertAlmostEqual(b / a, 30.0)

    def test_out_of_range_refused(self):
        with self.assertRaises(ValueError):
            yplus.skin_friction_plate(1e3)
        with self.assertRaises(ValueError):
            yplus.skin_friction_pipe(500)
        with self.assertRaises(ValueError):
            yplus.first_cell(1.0, 1.0, 1e-6, 0.0)

    def test_buffer_layer_is_called_out(self):
        self.assertIn("buffer", yplus.wall_note(12.0))
        self.assertIn("buffer", yplus.wall_note(25.0))
        self.assertIn("log layer", yplus.wall_note(60.0))
        self.assertIn("viscous sublayer", yplus.wall_note(1.0))


class Verification(unittest.TestCase):
    def test_validation_comparison_hand_value(self):
        r = vv.validation_comparison(S=10.5, D=10.0, u_num=0.12, u_input=0.16, u_D=0.0, k=2.0)
        self.assertAlmostEqual(r["E"], 0.5)
        self.assertAlmostEqual(r["u_val"], 0.2)                    # sqrt(0.0144 + 0.0256)
        self.assertAlmostEqual(r["model_error_interval"][0], 0.1)
        self.assertAlmostEqual(r["model_error_interval"][1], 0.9)
        self.assertTrue(r["model_error_resolved"])
        self.assertEqual(r["dominant_term"], "u_input")

    def test_coverage_factor_matters(self):
        r = vv.validation_comparison(10.3, 10.0, 0.2, 0.0, 0.0, k=2.0)     # E = 0.3 < 2 * 0.2
        self.assertFalse(r["model_error_resolved"])
        self.assertTrue(vv.validation_comparison(10.3, 10.0, 0.2, 0.0, 0.0, k=1.0)["model_error_resolved"])

    def test_not_resolved_when_inside_noise(self):
        r = vv.validation_comparison(10.1, 10.0, 0.1, 0.1, 0.1)
        self.assertFalse(r["model_error_resolved"])
        self.assertIn("cannot separate", r["reading"])

    def test_gci_to_u_num(self):
        self.assertAlmostEqual(vv.u_num_from_gci(0.04), 0.02)
        with self.assertRaises(ValueError):
            vv.u_num_from_gci(-1)

    def test_compare_fields_identical_and_known_offset(self):
        rng = np.random.default_rng(1)
        ref = rng.normal(size=(20, 20))
        r = vv.compare_fields(ref, ref)
        self.assertAlmostEqual(r["rmse"], 0.0)
        self.assertAlmostEqual(r["pearson_r"], 1.0)
        r2 = vv.compare_fields(ref + 0.25, ref)
        self.assertAlmostEqual(r2["bias"], 0.25)
        self.assertAlmostEqual(r2["rmse"], 0.25)
        self.assertAlmostEqual(vv.compare_fields(ref - 0.25, ref)["bias"], -0.25)
        self.assertAlmostEqual(vv.compare_fields(2 * ref + 1, ref)["pearson_r"], 1.0)
        self.assertAlmostEqual(vv.compare_fields(-ref, ref)["pearson_r"], -1.0)

    def test_compare_fields_drops_nan_and_respects_mask(self):
        a = np.arange(16.0).reshape(4, 4)
        b = a.copy()
        b[0, 0] = np.nan
        mask = np.ones((4, 4), dtype=bool)
        mask[3, :] = False
        r = vv.compare_fields(a, b, mask)
        self.assertEqual(r["n_valid"], 11)
        with self.assertRaises(ValueError):
            vv.compare_fields(a, b[:3])

    def test_vorticity_of_solid_body_rotation(self):
        omega = 3.0
        x = np.linspace(-1, 1, 21)
        y = np.linspace(-1, 1, 21)
        X, Y = np.meshgrid(x, y)
        u, v = -omega * Y, omega * X
        w = vv.vorticity(u, v, x[1] - x[0], y[1] - y[0])
        self.assertTrue(np.allclose(w, 2 * omega))

    def test_window_average_preserves_linear_field_inside(self):
        X, Y = np.meshgrid(np.arange(9.0), np.arange(9.0))
        f = 2 * X + 3 * Y
        g = vv.window_average(f, 3)
        self.assertTrue(np.allclose(g[1:-1, 1:-1], f[1:-1, 1:-1]))
        self.assertTrue(np.allclose(vv.window_average(np.full((5, 5), 4.0), 5), 4.0))
        with self.assertRaises(ValueError):
            vv.window_average(f, 2)

    def test_window_average_smooths_a_spike(self):
        f = np.zeros((7, 7))
        f[3, 3] = 9.0
        self.assertAlmostEqual(vv.window_average(f, 3)[3, 3], 1.0)


class Windkessel(unittest.TestCase):
    def test_step_flow_matches_analytic_solution(self):
        zc, rd, c, q0, dt = 0.1, 1.0, 2.0, 5.0, 0.05
        n = 400
        p = wk.three_element(np.full(n, q0), dt, zc, rd, c)
        t = np.arange(n) * dt
        exact = zc * q0 + rd * q0 * (1 - np.exp(-t / (rd * c)))
        self.assertTrue(np.allclose(p, exact, atol=1e-10))

    def test_steady_state_is_total_resistance_times_flow(self):
        p = wk.three_element(np.full(4000, 2.0), 0.05, 0.2, 1.0, 0.5, pd=3.0)
        self.assertAlmostEqual(p[-1], 3.0 + (0.2 + 1.0) * 2.0, places=6)

    def test_initial_pressure_decays_with_no_flow(self):
        p = wk.three_element(np.zeros(100), 0.1, 0.1, 1.0, 1.0, pc0=10.0)
        self.assertAlmostEqual(p[10], 10.0 * math.exp(-1.0), places=9)

    def test_design_closes(self):
        d = wk.design(p_mean=100.0, q_mean=5.0, zc_fraction=0.1, tau=2.0, pd=0.0)
        self.assertAlmostEqual(d["Zc"], 2.0)
        self.assertAlmostEqual(d["Zc"] + d["Rd"], 20.0)
        self.assertAlmostEqual(d["Rd"] * d["C"], 2.0)

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            wk.three_element([1.0, float("nan")], 0.1, 0.1, 1.0, 1.0)
        with self.assertRaises(ValueError):
            wk.design(10.0, 0.0, 0.1, 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
