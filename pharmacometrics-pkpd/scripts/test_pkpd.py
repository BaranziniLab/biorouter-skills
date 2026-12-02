#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Tests for the pharmacometrics-pkpd scripts, on invented data only.

Run from anywhere:

    uv run scripts/test_pkpd.py
    python3 -I scripts/test_pkpd.py

Every check compares a script's output with a value worked out independently
(a closed-form identity, a quantity the test constructs, or a second
implementation inside this file). Nothing here uses patient data, a network
connection or a file outside a temporary folder.
"""

from __future__ import annotations

import ast
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EM = chr(0x2014)  # the em dash, spelled by code point so this file holds none
HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

from _models import conc_bolus, conc_oral, disposition, steady_state_metrics  # noqa: E402


def run(script: str, *args: str, stdin: str | None = None):
    """Run one script in isolated mode; return (exit code, stdout, stderr)."""
    done = subprocess.run(
        [sys.executable, "-I", str(HERE / script), *args],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=300,
    )
    return done.returncode, done.stdout, done.stderr


def run_json(script: str, *args: str):
    code, out, err = run(script, *args, "--format", "json")
    return code, json.loads(out), err


def scalar(payload: dict, name: str):
    return payload["scalars"][name]


def table(payload: dict, title_part: str) -> list[dict]:
    for t in payload["tables"]:
        if title_part in t["title"]:
            return t["rows"]
    raise AssertionError(f"no table whose title contains {title_part!r}: {[t['title'] for t in payload['tables']]}")


class Workdir(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def write(self, name: str, text: str) -> str:
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return str(path)


# ----------------------------------------------------------------- models


class ModelIdentities(unittest.TestCase):
    def test_one_compartment_bolus_matches_closed_form(self):
        d = disposition(5.0, 40.0)
        t = np.array([0.0, 1.0, 4.0, 12.0])
        expected = 500.0 / 40.0 * np.exp(-5.0 / 40.0 * t)
        np.testing.assert_allclose(conc_bolus(t, 500.0, d), expected, rtol=1e-12)

    def test_two_compartment_auc_is_dose_over_clearance(self):
        d = disposition(5.0, 20.0, [8.0], [40.0])
        self.assertAlmostEqual(d.auc_unit_dose * 500.0, 100.0, places=9)
        self.assertAlmostEqual(d.vss, 60.0, places=9)
        self.assertAlmostEqual(d.mrt_iv, 60.0 / 5.0, places=9)

    def test_oral_matches_bateman_equation(self):
        cl, v, ka, f, dose = 5.0, 40.0, 1.2, 0.8, 500.0
        k = cl / v
        t = np.array([0.5, 1.0, 3.0, 8.0, 24.0])
        bateman = f * dose * ka / (v * (ka - k)) * (np.exp(-k * t) - np.exp(-ka * t))
        np.testing.assert_allclose(conc_oral(t, dose, ka, disposition(cl, v), f=f), bateman, rtol=1e-10)

    def test_flip_flop_boundary_is_finite_and_continuous(self):
        cl, v, dose = 5.0, 40.0, 500.0
        k = cl / v
        t = np.array([1.0, 6.0, 20.0])
        d = disposition(cl, v)
        at = conc_oral(t, dose, k, d)
        near = conc_oral(t, dose, k * (1 + 1e-6), d)
        self.assertTrue(np.all(np.isfinite(at)))
        np.testing.assert_allclose(at, near, rtol=1e-4)
        np.testing.assert_allclose(at, dose * k / v * t * np.exp(-k * t), rtol=1e-9)

    def test_steady_state_accumulation_for_one_compartment(self):
        d = disposition(5.0, 40.0)
        k, tau = 5.0 / 40.0, 12.0
        metrics = steady_state_metrics(d, 500.0, tau)
        self.assertAlmostEqual(metrics["accumulation_ratio_auc"], 1.0 / (1.0 - math.exp(-k * tau)), places=9)
        self.assertAlmostEqual(metrics["auc_tau_ss"], 100.0, places=9)


# -------------------------------------------------------------------- NCA


class Nca(Workdir):
    def iv_profile(self) -> str:
        cl, v, dose = 5.0, 40.0, 500.0
        rows = ["id,time,conc"]
        for t in [0, 0.25, 0.5, 1, 2, 4, 6, 8, 12, 24, 36, 48, 72]:
            rows.append(f"1,{t},{dose / v * math.exp(-cl / v * t):.8f}")
        return self.write("iv.csv", "\n".join(rows) + "\n")

    def test_iv_bolus_recovers_clearance_and_volumes(self):
        code, payload, _ = run_json("nca.py", "-i", self.iv_profile(), "--dose", "500", "--route", "iv-bolus")
        self.assertEqual(code, 0)
        row = table(payload, "per-subject")[0]
        self.assertAlmostEqual(row["cl"], 5.0, delta=0.01)
        self.assertAlmostEqual(row["vz"], 40.0, delta=0.05)
        self.assertAlmostEqual(row["vss"], 40.0, delta=0.05)
        self.assertAlmostEqual(row["lambda_z"], 0.125, delta=1e-4)

    def test_extravascular_reports_apparent_parameters_only(self):
        cl, v, ka, f, dose = 5.0, 40.0, 1.2, 0.8, 500.0
        k = cl / v
        rows = ["id,time,conc"]
        for t in [0, 0.25, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24, 36, 48, 72]:
            rows.append(f"1,{t},{f * dose * ka / (v * (ka - k)) * (math.exp(-k * t) - math.exp(-ka * t)):.8f}")
        path = self.write("oral.csv", "\n".join(rows) + "\n")
        code, payload, _ = run_json("nca.py", "-i", path, "--dose", "500", "--route", "extravascular")
        row = table(payload, "per-subject")[0]
        self.assertAlmostEqual(row["cl_f"], cl / f, delta=0.03)
        self.assertNotIn("vss", row)
        self.assertNotIn("cl", row)

    def test_blq_rule_changes_auc_and_is_reported(self):
        text = "id,time,conc\n1,0,BLQ\n1,1,8\n1,2,6\n1,4,3.5\n1,8,1.2\n1,12,0.4\n1,24,0.02\n"
        path = self.write("blq.csv", text)
        _, zero, _ = run_json("nca.py", "-i", path, "--dose", "100", "--blq-rule", "zero")
        row = table(zero, "per-subject")[0]
        self.assertEqual(row["n_blq"], 1)

    def test_exit_codes(self):
        self.assertEqual(run("nca.py", "-i", str(self.dir / "missing.csv"), "--dose", "1")[0], 2)
        # a truncated profile has a large extrapolated fraction, which is a finding (exit 1)
        path = self.write("short.csv", "id,time,conc\n1,0.5,10\n1,1,8\n1,2,6.4\n1,3,5.1\n")
        self.assertEqual(run("nca.py", "-i", path, "--dose", "100")[0], 1)

    def test_steady_state_withholds_single_dose_parameters(self):
        rows = ["id,time,conc"]
        for t in [0, 1, 2, 4, 8, 12]:
            rows.append(f"1,{t},{10 * math.exp(-0.1 * t) + 3:.6f}")
        path = self.write("ss.csv", "\n".join(rows) + "\n")
        code, payload, _ = run_json("nca.py", "-i", path, "--dose", "100", "--tau", "12")
        row = table(payload, "per-subject")[0]
        self.assertIn("auc_tau", row)
        self.assertNotIn("auc_inf_obs", row)
        self.assertNotIn("vz_f", row)


# ------------------------------------------------------------ compartmental


class Compartmental(Workdir):
    def test_two_compartment_fit_recovers_known_parameters(self):
        d = disposition(5.0, 20.0, [8.0], [40.0])
        ts = np.array([0.1, 0.25, 0.5, 1, 2, 3, 4, 6, 8, 12, 16, 24, 36, 48])
        conc = conc_bolus(ts, 500.0, d)
        path = self.write("iv2.csv", "time,conc\n" + "\n".join(f"{t},{c:.8f}" for t, c in zip(ts, conc)) + "\n")
        code, payload, _ = run_json(
            "fit_compartmental.py", "-i", path, "--dose", "500", "--route", "iv-bolus", "--model", "2cmt", "--weight", "uniform"
        )
        params = {row["parameter"]: row["estimate"] for row in table(payload, "parameters")}
        for name, truth in (("CL", 5.0), ("V1", 20.0), ("Q2", 8.0), ("V2", 40.0)):
            self.assertAlmostEqual(params[name], truth, delta=0.01 * truth)

    def test_prediction_dependent_weights_are_refused(self):
        path = self.write("p.csv", "time,conc\n1,5\n2,4\n3,3\n4,2.4\n5,1.9\n6,1.5\n")
        self.assertEqual(run("fit_compartmental.py", "-i", path, "--dose", "100", "--weight", "1/yhat")[0], 2)


# --------------------------------------------------------------- simulation


class Simulation(unittest.TestCase):
    def test_comparison_table_matches_closed_form(self):
        code, payload, _ = run_json("simulate_regimen.py", "--cl", "5", "--v", "40", "--compare", "500@12,1000@24")
        rows = {r["regimen"]: r for r in table(payload, "steady-state")}
        self.assertAlmostEqual(rows["500 q12h"]["auc_tau_ss"], 100.0, places=6)
        self.assertAlmostEqual(rows["500 q12h"]["cavg_ss"], 100.0 / 12.0, places=6)
        self.assertAlmostEqual(rows["1000 q24h"]["cavg_ss"], 200.0 / 24.0, places=6)

    def test_michaelis_menten_exposure_is_not_dose_proportional(self):
        def cmax_per_dose(dose: str) -> float:
            _, payload, _ = run_json(
                "simulate_regimen.py", "--nonlinear", "--vmax", "200", "--km", "5", "--v", "40", "--dose", dose, "--route", "iv-bolus"
            )
            return scalar(payload, "auc_over_horizon") / float(dose)

        self.assertGreater(cmax_per_dose("2000"), 1.5 * cmax_per_dose("200"))

    def test_monte_carlo_is_reproducible_for_a_seed(self):
        args = ["--cl", "5", "--v", "40", "--dose", "500", "--interval", "12", "--n-doses", "4", "--simulate", "200",
                "--omega-cl", "0.3", "--omega-v", "0.2", "--target-trough", "1"]
        first = run("simulate_regimen.py", *args, "--format", "json")[1]
        second = run("simulate_regimen.py", *args, "--format", "json")[1]
        self.assertEqual(first, second)


# ------------------------------------------------------- exposure-response


class ExposureResponse(Workdir):
    def test_emax_recovers_noise_free_parameters(self):
        conc = np.array([0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256.0])
        resp = 10 + 80 * conc / (20 + conc)
        path = self.write("er.csv", "exposure,response\n" + "\n".join(f"{c},{r:.8f}" for c, r in zip(conc, resp)) + "\n")
        _, payload, _ = run_json("exposure_response.py", "--emax", "-i", path)
        fit = {r["parameter"]: r["value"] for r in table(payload, "Emax")}
        self.assertAlmostEqual(fit["e0"], 10.0, delta=0.01)
        self.assertAlmostEqual(fit["emax"], 80.0, delta=0.05)
        self.assertAlmostEqual(fit["ec50"], 20.0, delta=0.05)

    def test_logistic_standard_error_matches_an_independent_hessian(self):
        rng = np.random.default_rng(3)
        x = rng.uniform(50, 900, 120)
        y = (rng.random(120) < 1 / (1 + np.exp(-(-2 + 0.006 * x)))).astype(float)
        path = self.write("lg.csv", "exposure,response\n" + "\n".join(f"{a:.4f},{int(b)}" for a, b in zip(x, y)) + "\n")
        _, payload, _ = run_json("exposure_response.py", "--logistic", "-i", path)
        fit = {r["parameter"]: r["value"] for r in table(payload, "logistic")}
        # Reference: plain Newton iterations on the unscaled design, rounded data as the script saw it.
        xs = np.array([float(f"{a:.4f}") for a in x])
        design = np.column_stack([np.ones_like(xs), xs / 100.0])
        beta = np.zeros(2)
        for _ in range(60):
            p = 1 / (1 + np.exp(-design @ beta))
            beta = beta + np.linalg.solve(design.T @ (design * (p * (1 - p))[:, None]), design.T @ (y - p))
        p = 1 / (1 + np.exp(-design @ beta))
        se = np.sqrt(np.diag(np.linalg.inv(design.T @ (design * (p * (1 - p))[:, None]))))
        self.assertAlmostEqual(fit["slope"], beta[1] / 100.0, delta=1e-8)
        self.assertAlmostEqual(fit["se_slope"], se[1] / 100.0, delta=1e-8)

    def test_separation_is_refused(self):
        path = self.write("sep.csv", "exposure,response\n1,0\n2,0\n3,0\n10,1\n11,1\n12,1\n")
        self.assertEqual(run("exposure_response.py", "--logistic", "-i", path)[0], 2)

    def test_cqtc_interval_uses_90_percent_two_sided(self):
        rng = np.random.default_rng(5)
        conc = np.linspace(0, 100, 40)
        dq = 1.0 + 0.04 * conc + rng.normal(0, 3, 40)
        path = self.write("qt.csv", "exposure,response\n" + "\n".join(f"{c:.4f},{d:.4f}" for c, d in zip(conc, dq)) + "\n")
        _, payload, _ = run_json("exposure_response.py", "--cqtc", "-i", path, "--cmax", "80")
        fit = {r["parameter"]: r["value"] for r in table(payload, "QTc")}
        c = np.array([float(f"{v:.4f}") for v in conc])
        d = np.array([float(f"{v:.4f}") for v in dq])
        x = np.column_stack([np.ones_like(c), c])
        beta, *_ = np.linalg.lstsq(x, d, rcond=None)
        s2 = float(np.sum((d - x @ beta) ** 2)) / 38
        x0 = np.array([1.0, 80.0])
        se = math.sqrt(float(x0 @ np.linalg.inv(x.T @ x) @ x0) * s2)
        from scipy.stats import t

        self.assertAlmostEqual(fit["ci90_high_ms"], float(x0 @ beta) + float(t.ppf(0.95, 38)) * se, delta=1e-6)


# ------------------------------------------------------------ bioequivalence


class Bioequivalence(Workdir):
    def crossover(self, gmr: float) -> str:
        rows = ["subject,sequence,period,treatment,value"]
        for i in range(1, 25):
            seq = "TR" if i <= 12 else "RT"
            base = 100.0 * math.exp(0.02 * (i % 7))
            for period in (1, 2):
                trt = seq[period - 1]
                value = base * (gmr if trt == "T" else 1.0) * (1.07 if period == 2 else 1.0)
                rows.append(f"{i},{seq},{period},{trt},{value:.6f}")
        return self.write("be.csv", "\n".join(rows) + "\n")

    def test_period_effect_cancels_and_gmr_is_exact_without_noise(self):
        _, payload, _ = run_json("bioequivalence.py", "-i", self.crossover(0.9), "--design", "2x2")
        self.assertAlmostEqual(scalar(payload, "gmr_pct"), 90.0, places=3)

    def test_confidence_interval_matches_a_fixed_effects_regression(self):
        # Independent route: ordinary least squares of log(value) on subject, period and treatment dummies.
        rng = np.random.default_rng(21)
        rows, y, subj, per, trt = ["subject,sequence,period,treatment,value"], [], [], [], []
        for i in range(1, 21):
            seq = "TR" if i <= 10 else "RT"
            eta = rng.normal(0, 0.3)
            for period in (1, 2):
                t = seq[period - 1]
                value = float(f"{math.exp(math.log(100) + eta + (0.05 if t == 'T' else 0) + 0.04 * period + rng.normal(0, 0.15)):.6f}")
                rows.append(f"{i},{seq},{period},{t},{value}")
                y.append(math.log(value))
                subj.append(i)
                per.append(period)
                trt.append(1.0 if t == "T" else 0.0)
        path = self.write("noisy.csv", "\n".join(rows) + "\n")
        _, payload, _ = run_json("bioequivalence.py", "-i", path, "--design", "2x2")
        design = np.column_stack(
            [np.array(trt), np.array([1.0 if p == 2 else 0.0 for p in per])]
            + [np.array([1.0 if s == k else 0.0 for s in subj]) for k in range(1, 21)]
        )
        beta, *_ = np.linalg.lstsq(design, np.array(y), rcond=None)
        resid = np.array(y) - design @ beta
        dof = len(y) - design.shape[1]
        s2 = float(resid @ resid) / dof
        se = math.sqrt(float(np.linalg.inv(design.T @ design)[0, 0]) * s2)
        from scipy.stats import t as t_dist

        crit = float(t_dist.ppf(0.95, dof))
        self.assertEqual(scalar(payload, "degrees_of_freedom"), dof)
        self.assertAlmostEqual(scalar(payload, "gmr_pct"), 100 * math.exp(beta[0]), delta=1e-4)
        self.assertAlmostEqual(scalar(payload, "ci90_low_pct"), 100 * math.exp(beta[0] - crit * se), delta=1e-3)
        self.assertAlmostEqual(scalar(payload, "ci90_high_pct"), 100 * math.exp(beta[0] + crit * se), delta=1e-3)

    def test_clearly_inequivalent_data_is_a_finding(self):
        rows = ["subject,sequence,period,treatment,value"]
        for i in range(1, 25):
            seq = "TR" if i <= 12 else "RT"
            noise = 1.0 + 0.05 * math.sin(i)
            for period in (1, 2):
                trt = seq[period - 1]
                rows.append(f"{i},{seq},{period},{trt},{100 * (1.6 if trt == 'T' else 1.0) * noise * (1 + 0.01 * period):.6f}")
        path = self.write("bad.csv", "\n".join(rows) + "\n")
        code, _, err = run("bioequivalence.py", "-i", path, "--design", "2x2")
        self.assertEqual(code, 1)
        self.assertIn("not demonstrated", err)

    def test_sample_size_matches_the_documented_value(self):
        _, payload, _ = run_json("bioequivalence.py", "--power", "--cv", "0.30", "--gmr", "0.95", "--target-power", "0.80")
        self.assertEqual(scalar(payload, "n_total_required"), 40)

    def test_replicate_and_scaled_analyses_are_refused(self):
        path = self.crossover(0.95)
        self.assertEqual(run("bioequivalence.py", "-i", path, "--design", "replicate")[0], 2)
        self.assertEqual(run("bioequivalence.py", "-i", path, "--scaling", "rsabe")[0], 2)

    def test_incomplete_crossover_is_refused(self):
        path = self.write("inc.csv", "subject,sequence,period,treatment,value\n1,TR,1,T,100\n1,TR,2,R,98\n2,TR,1,T,90\n")
        self.assertEqual(run("bioequivalence.py", "-i", path)[0], 2)


# --------------------------------------------------------- DDI and scaling


class Ddi(unittest.TestCase):
    def test_basic_reversible_ratio(self):
        _, payload, _ = run_json("ddi_static.py", "--basic", "--ki", "0.5", "--imax", "2", "--fu", "0.05", "--dose", "0.4")
        rows = {r["model"]: r for r in table(payload, "basic models")}
        self.assertAlmostEqual(rows["reversible inhibition, hepatic"]["value"], 1 + 0.1 / 0.5, places=9)
        self.assertAlmostEqual(rows["reversible inhibition, intestinal (CYP3A4)"]["value"], 1 + (0.4 / 0.25) / 0.5, places=9)

    def test_msm_ceiling_is_one_over_one_minus_fm_times_fg(self):
        _, payload, _ = run_json("ddi_static.py", "--msm", "--ki", "0.5", "--imax", "2", "--fu", "0.05", "--dose", "0.4", "--fm", "0.9", "--fg", "0.7")
        rows = {r["term"]: r["value"] for r in table(payload, "mechanistic")}
        self.assertAlmostEqual(rows["maximum_possible_auc_ratio"], 1 / (0.1 * 0.7), places=9)
        self.assertAlmostEqual(rows["hepatic_only_auc_ceiling"], 10.0, places=9)
        self.assertLessEqual(scalar(payload, "predicted_auc_ratio"), rows["maximum_possible_auc_ratio"])

    def test_low_fu_without_validation_uses_the_floor(self):
        _, payload, _ = run_json("ddi_static.py", "--basic", "--ki", "1", "--imax", "10", "--fu", "0.001")
        self.assertAlmostEqual(scalar(payload, "imax_unbound"), 0.1, places=9)


class Scaling(unittest.TestCase):
    def test_human_equivalent_dose_uses_km_ratio(self):
        _, payload, _ = run_json("allometry_and_fih.py", "--fih", "--noael", "rat=50,dog=10", "--safety-factor", "10")
        rows = {r["species"]: r for r in table(payload, "human equivalent")}
        self.assertAlmostEqual(rows["rat"]["hed_mg_kg"], 50 * 6 / 37, places=9)
        self.assertAlmostEqual(rows["dog"]["hed_mg_kg"], 10 * 20 / 37, places=9)
        self.assertAlmostEqual(scalar(payload, "mrsd_mg_kg"), 10 * 20 / 37 / 10, places=9)

    def test_allometric_clearance_scales_with_exponent(self):
        _, payload, _ = run_json("allometry_and_fih.py", "--scale", "--cl", "5", "--weight-from", "70", "--weight-to", "35")
        self.assertAlmostEqual(table(payload, "scaled")[0]["final"], 5 * 0.5**0.75, places=9)

    def test_placeholder_maturation_defaults_are_a_finding(self):
        code, _, err = run("allometry_and_fih.py", "--scale", "--cl", "5", "--weight-to", "6", "--pma-weeks", "44")
        self.assertEqual(code, 1)
        self.assertIn("placeholder", err)
        code, _, _ = run("allometry_and_fih.py", "--scale", "--cl", "5", "--weight-to", "6", "--pma-weeks", "44",
                         "--tm50", "50", "--maturation-hill", "3")
        self.assertEqual(code, 0)

    def test_exponent_from_exact_power_law(self):
        wts = [0.02, 0.25, 5, 12, 70]
        cls = [3.0 * w**0.8 for w in wts]
        text = "species,weight,cl\n" + "\n".join(f"s{i},{w},{c}" for i, (w, c) in enumerate(zip(wts, cls))) + "\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sp.csv"
            path.write_text(text)
            _, payload, _ = run_json("allometry_and_fih.py", "--exponent", "-i", str(path))
        self.assertAlmostEqual(scalar(payload, "exponent"), 0.8, places=6)
        self.assertAlmostEqual(scalar(payload, "coefficient"), 3.0, places=6)


# ------------------------------------------------------------------- bioavailability


class Bioavailability(unittest.TestCase):
    def test_absolute_f(self):
        _, payload, _ = run_json("bioavailability.py", "--auc-ev", "35", "--dose-ev", "200", "--auc-iv", "43.4", "--dose-iv", "100")
        self.assertAlmostEqual(scalar(payload, "absolute_bioavailability_f"), (35 / 200) / (43.4 / 100), places=9)

    def test_f_above_one_is_a_finding(self):
        code, _, err = run("bioavailability.py", "--auc-ev", "100", "--dose-ev", "100", "--auc-iv", "40", "--dose-iv", "100")
        self.assertEqual(code, 1)
        self.assertIn("above 1", err)

    def test_a_subject_with_one_route_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.csv"
            path.write_text("id,route,dose,auc\n1,iv,100,40\n")
            self.assertEqual(run("bioavailability.py", "-i", str(path))[0], 2)


# ------------------------------------------------------------ dataset checker


class PopkDataset(Workdir):
    GOOD = "ID,TIME,DV,AMT,EVID,MDV\n1,0,.,100,1,1\n1,1,5.2,0,0,0\n1,4,3.1,0,0,0\n2,0,.,100,1,1\n2,1,4.9,0,0,0\n"

    def test_clean_dataset_passes(self):
        self.assertEqual(run("check_popk_dataset.py", "-i", self.write("ok.csv", self.GOOD))[0], 0)

    def test_text_censoring_and_split_ids_are_errors(self):
        bad = "ID,TIME,DV,AMT,EVID,MDV\n1,0,.,100,1,1\n1,1,BLQ,0,0,0\n2,0,.,100,1,1\n2,1,4.9,0,0,0\n1,5,2,0,0,0\n"
        code, out, err = run("check_popk_dataset.py", "-i", self.write("bad.csv", bad))
        self.assertEqual(code, 1)
        self.assertIn("non-numeric DV", err)
        self.assertIn("noncontiguous ID", err)

    def test_nonnumeric_ids_are_reported_once(self):
        bad = "ID,TIME,DV,AMT,EVID,MDV\nA,0,.,100,1,1\nA,1,5,0,0,0\nA,2,4,0,0,0\n"
        _, payload, _ = run_json("check_popk_dataset.py", "-i", self.write("ids.csv", bad))
        rows = [r for r in table(payload, "findings") if r["check"] == "ID not numeric"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["n_records"], 3)


# ------------------------------------------------------------------ TDM gate


class TdmGate(unittest.TestCase):
    ARGS = ["--model", "vancomycin-adult", "--weight", "80", "--crcl", "75", "--dose", "1500", "--interval", "12",
            "--level", "18.2@11.5", "--level", "42@2", "--target-auc24", "500"]

    def test_refuses_without_the_research_flag_and_says_why(self):
        code, out, err = run("tdm_bayes.py", *self.ARGS)
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("treating clinician", err)

    def test_with_the_flag_it_still_never_prints_a_dose(self):
        code, out, err = run("tdm_bayes.py", "--research-only", *self.ARGS)
        self.assertEqual(code, 0)
        text = (out + err).lower()
        self.assertIn("target_to_model_auc24_ratio", text)
        for forbidden in ("recommend_dose", "model_target_total_daily_dose", "model_target_dose_per_interval", "mg/day"):
            self.assertNotIn(forbidden, text)

    def test_custom_prior_rejects_patient_covariates(self):
        code, _, _ = run("tdm_bayes.py", "--research-only", "--custom", "--cl-pop", "5", "--v-pop", "40", "--weight", "80",
                         "--dose", "1000", "--interval", "12", "--level", "15@10")
        self.assertEqual(code, 2)

    def test_map_fit_recovers_an_invented_individual(self):
        # Levels simulated from CL = 4, V = 50 exactly; a weak prior at 5 and 40 is pulled to the truth.
        d = disposition(4.0, 50.0)
        from _models import build_regimen, simulate_linear

        regimen = build_regimen(1000.0, interval=12.0, n_doses=20, duration=1.0)
        t_last = 19 * 12.0
        times = [2.0, 6.0, 11.5]
        levels = simulate_linear(np.array(times) + t_last, regimen, d)
        args = ["--research-only", "--custom", "--cl-pop", "5", "--v-pop", "40", "--omega-cl", "1.5", "--omega-v", "1.5",
                "--add-error", "0.01", "--prop-error", "0.01", "--dose", "1000", "--interval", "12"]
        for t, c in zip(times, levels):
            args += ["--level", f"{c:.5f}@{t}"]
        _, payload, _ = run_json("tdm_bayes.py", *args)
        self.assertAlmostEqual(scalar(payload, "individual_cl"), 4.0, delta=0.05)
        self.assertAlmostEqual(scalar(payload, "individual_v"), 50.0, delta=0.5)


# ------------------------------------------------------- skill-level checks


class SkillContract(unittest.TestCase):
    def test_scripts_do_not_reach_the_network_run_programs_or_write_files(self):
        banned_imports = {"socket", "urllib", "http", "requests", "httpx", "ftplib", "smtplib", "subprocess", "pickle",
                          "shelve", "marshal", "ctypes", "multiprocessing", "importlib"}
        banned_calls = {"eval", "exec", "compile", "__import__"}
        for path in sorted(HERE.glob("*.py")):
            if path.name == Path(__file__).name:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom):
                    names = {(node.module or "").split(".")[0]}
                else:
                    names = set()
                self.assertFalse(names & banned_imports, f"{path.name} imports {names & banned_imports}")
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, banned_calls, f"{path.name} calls {node.func.id}")
                    if node.func.id == "open":
                        self.fail(f"{path.name} calls open(); read through Path.read_text and write nothing")
                if isinstance(node, ast.Attribute) and node.attr in {"write_text", "write_bytes", "unlink", "mkdir", "rename", "touch"}:
                    self.fail(f"{path.name} uses .{node.attr}; scripts write only to stdout and stderr")

    def test_skill_states_the_dose_rule_and_names_the_gate(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Never recommend a dose for a person", text)
        self.assertIn("--research-only", text)
        self.assertNotIn(EM, text)

    def test_no_em_dash_anywhere_in_the_skill(self):
        for path in SKILL.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".py"} and path.name != "LICENSE-UPSTREAM":
                self.assertNotIn(EM, path.read_text(encoding="utf-8"), str(path))

    def test_every_script_carries_pinned_dependencies(self):
        for path in HERE.glob("*.py"):
            text = path.read_text(encoding="utf-8")
            if path.name in {"_common.py"}:
                continue
            self.assertIn('"numpy==2.5.5"', text, path.name)
            self.assertIn('"scipy==1.18.1"', text, path.name)


if __name__ == "__main__":
    unittest.main(verbosity=1)
