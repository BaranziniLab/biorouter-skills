# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Known-answer tests for the bench-assay-analysis scripts.

    python3 -I test_bench.py

Every expected value is either exact by construction (the example data are
generated from stated parameters) or computed here by a different route than
the script (closed form, numpy, or the figures R's nls and confint gave for the
shipped noisy file, recorded in references/known-answers.md). Nothing here
touches the network or writes outside a temporary folder.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

HERE = _Path(__file__).resolve().parent
_sys.path.insert(0, str(HERE))

import json
import math
import subprocess
import sys
import tempfile
import unittest

import numpy as np

DATA = HERE.parent / "assets" / "example-data"


def run(script, *args, expect=None):
    p = subprocess.run([sys.executable, "-I", str(HERE / script), *map(str, args)], capture_output=True, text=True, timeout=300)
    if expect is not None:
        assert p.returncode == expect, f"{script} exited {p.returncode}, wanted {expect}\n{p.stderr}"
    return p


def js(script, *args):
    p = run(script, *args, "--format", "json")
    assert p.returncode in (0, 1), p.stderr
    return json.loads(p.stdout)


def tmpfile(text):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
    f.write(text)
    f.close()
    return f.name


def hill(x, y0, yinf, c, h, f=1.0):
    return yinf + (y0 - yinf) / (1 + (x / c) ** h) ** f


class DoseResponse(unittest.TestCase):
    def one(self, path, *extra):
        r = js("dose_response.py", "--input", path, "--conc-unit", "uM", *extra)
        return list(list(r["groups"].values())[0]["experiments"].values())[0], r

    def test_exact_4pl_recovers_parameters(self):
        e, _ = self.one(DATA / "dose_response_exact.csv")
        self.assertAlmostEqual(e["relative_ec50"]["relative_ec50"], 2.5, places=5)
        self.assertAlmostEqual(e["hill_slope"]["value"], 1.2, places=5)
        self.assertAlmostEqual(e["y0_response_at_zero_concentration"]["value"], 100.0, places=4)
        self.assertAlmostEqual(e["yinf_response_at_infinite_concentration"]["value"], 0.0, places=4)

    def test_absolute_level_closed_form(self):
        for level in (30.0, 50.0, 80.0):
            e, _ = self.one(DATA / "dose_response_exact.csv", "--absolute-level", level)
            want = 2.5 * (100.0 / level - 1.0) ** (1 / 1.2)
            self.assertAlmostEqual(e["absolute_ec50"]["absolute_ec50"] / want, 1.0, places=5, msg=level)

    def test_noisy_matches_r_nls_and_profile_confint(self):
        # R 4.6.1: nls estimate and confint (profile) on dose_response_noisy.csv, recorded in known-answers.md
        e, _ = self.one(DATA / "dose_response_noisy.csv")
        self.assertAlmostEqual(e["relative_ec50"]["relative_ec50"], 0.791183, places=5)
        lo, hi = e["relative_ec50"]["ci95"]
        self.assertAlmostEqual(lo, 0.6956034, delta=2e-4)
        self.assertAlmostEqual(hi, 0.9013263, delta=2e-4)
        self.assertAlmostEqual(e["hill_slope"]["value"], 1.246479, places=4)
        self.assertAlmostEqual(e["hill_slope"]["se"], 0.073285, places=4)
        self.assertAlmostEqual(e["residual_standard_error"], math.sqrt(14.83016 / 6), places=4)

    def test_5pl_recovers_relative_ec50(self):
        x = [10 ** (k / 3) for k in range(-12, 13)]
        rows = "concentration,response\n" + "\n".join(f"{v},{hill(v, 100, 0, 3.0, 1.3, 2.0)}" for v in x) + "\n"
        e, _ = self.one(tmpfile(rows), "--model", "5pl")
        want = 3.0 * (2 ** (1 / 2.0) - 1) ** (1 / 1.3)
        self.assertAlmostEqual(e["relative_ec50"]["relative_ec50"] / want, 1.0, places=3)

    def test_potency_outside_tested_range_is_not_reported(self):
        x = [10 ** (k / 2) for k in range(-6, 1)]  # 0.001 to 1
        rows = "concentration,response\n" + "\n".join(f"{v},{hill(v, 100, 0, 300.0, 1.0)}" for v in x) + "\n"
        p = run("dose_response.py", "--input", tmpfile(rows), "--conc-unit", "uM", "--fix-y0", 100, "--fix-yinf", 0, "--format", "json")
        r = json.loads(p.stdout)
        e = list(r["groups"]["all"]["experiments"].values())[0]
        self.assertIsNone(e["relative_ec50"]["relative_ec50"])
        self.assertIsNone(e["relative_ec50"]["log10_relative_ec50"])
        self.assertIsNone(e["relative_ec50"]["se_log10"])
        self.assertIsNone(e["relative_ec50"]["ci95"])
        self.assertIn("unreliable", e["hill_slope"])
        self.assertEqual(p.returncode, 1)
        self.assertTrue(any("extrapolation" in f for f in r["findings"]))

    def test_absolute_level_outside_range_is_not_reported(self):
        e, r = self.one(DATA / "dose_response_exact.csv", "--absolute-level", 99.999)
        self.assertNotIn("absolute_ec50", e["absolute_ec50"])
        self.assertIn("not reported", e["absolute_ec50"]["status"])

    def test_parallel_relative_potency(self):
        r = js("dose_response.py", "--input", DATA / "dose_response_two_groups_noisy.csv", "--conc-unit", "uM", "--parallel", "--fix-y0", 100, "--fix-yinf", 0)
        rp = r["parallel"]["relative_potency_ec50_ratio"][0]
        self.assertEqual((rp["numerator"], rp["denominator"]), ("B", "A"))
        lo, hi = rp["ci95_wald_t"]
        self.assertTrue(lo < 4.0 < hi, rp)
        self.assertGreater(r["parallel"]["parallelism_p"], 0.05)

    def test_model_comparison_prefers_4pl_for_4pl_data(self):
        e, _ = self.one(DATA / "dose_response_noisy.csv", "--compare")
        self.assertEqual(e["model_comparison"]["preferred_by_aicc"], "4pl")

    def test_experiments_are_the_unit(self):
        rows = ["concentration,response,experiment"]
        rng = np.random.default_rng(3)
        for ex, c in (("e1", 0.9), ("e2", 1.1), ("e3", 1.0), ("e4", 1.2)):
            for k in range(-4, 6):
                v = 10 ** (k / 2)
                rows.append(f"{v},{hill(v, 100, 0, c, 1.0) + rng.normal(0, 0.5)},{ex}")
        r = js("dose_response.py", "--input", tmpfile("\n".join(rows) + "\n"), "--conc-unit", "uM")
        a = r["groups"]["all"]["across_experiments"]
        self.assertEqual(a["n_experiments"], 4)
        self.assertAlmostEqual(a["geometric_mean_relative_ec50"], (0.9 * 1.1 * 1.0 * 1.2) ** 0.25, delta=0.05)

    def test_zero_concentration_rows_are_listed_not_fitted(self):
        rows = "concentration,response\n0,100\n" + open(DATA / "dose_response_exact.csv").read().split("\n", 1)[1]
        r = js("dose_response.py", "--input", tmpfile(rows), "--conc-unit", "uM")
        self.assertTrue(any("concentration 0" in n for n in r["notes"]))


class Refusals(unittest.TestCase):
    def test_url_is_refused(self):
        p = run("dose_response.py", "--input", "https://example.org/x.csv", "--conc-unit", "uM", expect=2)
        self.assertIn("not a local file", p.stderr)

    def test_bad_cell_is_an_error_not_skipped(self):
        p = run("dose_response.py", "--input", tmpfile("concentration,response\n1,5\n2,abc\n3,4\n4,3\n5,2\n6,1\n"), "--conc-unit", "uM", expect=2)
        self.assertIn("line 3", p.stderr)

    def test_nonfinite_cell_is_an_error(self):
        run("dose_response.py", "--input", tmpfile("concentration,response\n1,5\n2,nan\n3,4\n4,3\n5,2\n6,1\n"), "--conc-unit", "uM", expect=2)

    def test_fewer_points_than_parameters(self):
        run("dose_response.py", "--input", tmpfile("concentration,response\n1,5\n2,4\n3,3\n4,2\n"), "--conc-unit", "uM", expect=2)

    def test_missing_required_flag(self):
        run("growth.py", "--input", DATA / "growth_gompertz_exact.csv", "--time-unit", "h", expect=2)
        run("qpcr.py", "ddct", "--input", DATA / "qpcr_cq_exact.csv", "--target", "IL6", "--reference", "ACTB", "--control-group", "vehicle", expect=2)
        run("synergy.py", "--input", DATA / "synergy_matrix.csv", expect=2)

    def test_percent_viability_read_as_fraction_is_caught(self):
        rows = open(DATA / "synergy_matrix.csv").read().replace("0.", "9.", 1)
        run("synergy.py", "--input", tmpfile("dose_a,dose_b,effect\n1,0,85\n2,0,70\n3,0,50\n4,0,30\n0,1,90\n0,2,80\n0,3,60\n0,4,40\n1,1,40\n"), "--scale", "fraction", expect=2)

    def test_no_file_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            before = set(_Path(d).iterdir())
            run("dose_response.py", "--input", DATA / "dose_response_exact.csv", "--conc-unit", "uM", expect=0)
            self.assertEqual(before, set(_Path(d).iterdir()))

    def test_formula_cell_is_neutralised(self):
        import _common as C
        self.assertEqual(C.safe_cell("=SUM(A1)"), "'=SUM(A1)")
        self.assertEqual(C.safe_cell("-12"), "-12")
        self.assertEqual(C.safe_cell("sample"), "sample")

    def test_extra_identifier_columns_are_not_carried(self):
        rows = "concentration,response,patient_name\n" + "\n".join(f"{10 ** (k / 2)},{hill(10 ** (k / 2), 100, 0, 2.5, 1.2)},Jane Doe" for k in range(-4, 6)) + "\n"
        p = run("dose_response.py", "--input", tmpfile(rows), "--conc-unit", "uM", expect=0)
        self.assertNotIn("Jane", p.stdout + p.stderr)


class Synergy(unittest.TestCase):
    def setUp(self):
        self.r = js("synergy.py", "--input", DATA / "synergy_matrix.csv", "--scale", "fraction")

    def test_single_agent_curves_recovered(self):
        a, b = self.r["single_agents"]["A"], self.r["single_agents"]["B"]
        self.assertAlmostEqual(a["emax"], 0.9, places=5)
        self.assertAlmostEqual(a["d50"], 1.0, places=5)
        self.assertAlmostEqual(a["slope"], 1.5, places=5)
        self.assertAlmostEqual(b["d50"], 2.0, places=5)

    def test_bliss_and_hsa_closed_form(self):
        ea = lambda d: 0.9 * d ** 1.5 / (1 + d ** 1.5)
        eb = lambda d: d / 2 / (1 + d / 2)
        for row in self.r["combinations"]:
            da, db = row["dose_a"], row["dose_b"]
            self.assertAlmostEqual(row["bliss_expected"], ea(da) + eb(db) - ea(da) * eb(db), places=5)
            self.assertAlmostEqual(row["hsa_expected"], max(ea(da), eb(db)), places=5)

    def test_excess_is_the_planted_ten_points(self):
        for row in self.r["combinations"]:
            if row["bliss_expected"] < 0.88:
                self.assertAlmostEqual(row["excess_bliss"], 0.10, places=5)
        self.assertEqual(self.r["summary"]["pairs"], 9)

    def test_loewe_expected_satisfies_the_loewe_identity(self):
        def dose(e, emax, c, h):
            return math.inf if e >= emax else c * (e / (emax - e)) ** (1 / h)
        for row in self.r["combinations"]:
            e = row["loewe_expected"]
            ia = row["dose_a"] / dose(e, 0.9, 1.0, 1.5)
            ib = row["dose_b"] / dose(e, 1.0, 2.0, 1.0)
            self.assertAlmostEqual(ia + ib, 1.0, places=6)

    def test_no_noise_estimate_means_no_call(self):
        text = open(DATA / "synergy_matrix.csv").read().splitlines()
        keep = [ln for ln in text if ln.count(",") == 2 and (ln.startswith("0,") or ln.split(",")[1] == "0" or ln == text[0])]
        combos = ["0.3,0.3,0.5", "1,1,0.8"]
        r = js("synergy.py", "--input", tmpfile("\n".join(keep + combos) + "\n"), "--scale", "fraction")
        self.assertTrue(all("not classified" in row["reading"] for row in r["combinations"]))
        self.assertTrue(any("noise estimate" in f for f in r["findings"]))


class Kinetics(unittest.TestCase):
    def test_michaelis_menten_exact(self):
        r = js("kinetics.py", "mm", "--input", DATA / "michaelis_menten_exact.csv", "--conc-unit", "uM", "--time-unit", "s", "--enzyme-conc", 0.5)
        self.assertAlmostEqual(r["vmax"]["value"], 120.0, places=4)
        self.assertAlmostEqual(r["km"]["value"], 10.0, places=4)
        self.assertAlmostEqual(r["kcat"]["value"], 240.0, places=3)
        self.assertAlmostEqual(r["kcat_over_km"]["value"], 24.0, places=3)
        self.assertEqual(r["kcat"]["unit"], "1/s")

    def test_kcat_needs_units_and_enzyme(self):
        run("kinetics.py", "mm", "--input", DATA / "michaelis_menten_exact.csv", "--enzyme-conc", 0.5, expect=2)

    def test_km_outside_range_flagged(self):
        rows = "substrate,velocity\n" + "\n".join(f"{s},{120 * s / (500 + s)}" for s in (0.5, 1, 2, 4, 8, 16, 32)) + "\n"
        p = run("kinetics.py", "mm", "--input", tmpfile(rows), "--format", "json")
        self.assertEqual(p.returncode, 1)
        self.assertTrue(any("outside the tested substrate range" in f for f in json.loads(p.stdout)["findings"]))

    def test_substrate_inhibition_detected(self):
        S = [0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256]
        rows = "substrate,velocity\n" + "\n".join(f"{s},{100 * s / (5 + s * (1 + s / 40))}" for s in S) + "\n"
        r = js("kinetics.py", "mm", "--input", tmpfile(rows))
        self.assertEqual(r["substrate_inhibition_check"]["preferred"], "substrate inhibition")

    def test_competitive_inhibition_is_recognised(self):
        r = js("kinetics.py", "inhibition", "--input", DATA / "inhibition_competitive_noisy.csv")
        self.assertEqual(r["best_by_aicc"], "competitive")
        best = r["models"][0]
        self.assertAlmostEqual(best["ki"] / 4.0, 1.0, delta=0.06)
        self.assertAlmostEqual(best["km"] / 10.0, 1.0, delta=0.05)
        by = {m["model"]: m["delta_aicc"] for m in r["models"]}
        self.assertGreater(by["noncompetitive"], 10)
        self.assertGreater(by["uncompetitive"], 10)

    def test_cheng_prusoff(self):
        self.assertAlmostEqual(js("kinetics.py", "ki", "--ic50", 2, "--substrate", 10, "--km", 5, "--mode", "competitive")["ki"], 2 / 3, places=9)
        self.assertAlmostEqual(js("kinetics.py", "ki", "--ic50", 2, "--substrate", 10, "--km", 5, "--mode", "uncompetitive")["ki"], 2 / (1 + 5 / 10), places=9)
        self.assertAlmostEqual(js("kinetics.py", "ki", "--ic50", 2, "--substrate", 10, "--km", 5, "--mode", "noncompetitive")["ki"], 2.0, places=9)
        run("kinetics.py", "ki", "--ic50", 2, "--substrate", 10, "--mode", "competitive", expect=2)


class Qpcr(unittest.TestCase):
    def test_efficiency_exact(self):
        r = js("qpcr.py", "efficiency", "--input", DATA / "qpcr_efficiency_exact.csv")
        self.assertAlmostEqual(r["efficiency"], 1.0, places=9)
        self.assertAlmostEqual(r["slope"], -math.log2(10), places=9)
        self.assertAlmostEqual(r["r_squared"], 1.0, places=9)

    def test_ddcq_fold_change_is_four(self):
        r = js("qpcr.py", "ddct", "--input", DATA / "qpcr_cq_exact.csv", "--target", "IL6", "--reference", "ACTB", "--control-group", "vehicle", "--assume-doubling")
        g = {x["group"]: x for x in r["groups"]}
        self.assertAlmostEqual(g["treated"]["geometric_mean_ratio"], 4.0, places=9)
        self.assertAlmostEqual(g["vehicle"]["geometric_mean_ratio"], 1.0, places=9)
        self.assertIn("assumed doubling", r["basis"])
        self.assertEqual(g["treated"]["n_biological"], 4)

    def test_pfaffl_with_measured_efficiency(self):
        r = js("qpcr.py", "ddct", "--input", DATA / "qpcr_cq_exact.csv", "--target", "IL6", "--reference", "ACTB", "--control-group", "vehicle", "--efficiency-target", 0.9, "--efficiency-reference", 1.0)
        g = {x["group"]: x for x in r["groups"]}
        self.assertAlmostEqual(g["treated"]["geometric_mean_ratio"], 1.9 ** 2, places=9)

    def test_pfaffl_reference_correction(self):
        rows = ["sample,group,gene,cq"]
        for g, t, ref in (("c", 25.0, 18.0), ("t", 23.0, 17.0)):
            for i in range(3):
                for gene, v in (("T", t), ("R", ref)):
                    rows.append(f"{g}{i},{g},{gene},{v}")
        r = js("qpcr.py", "ddct", "--input", tmpfile("\n".join(rows) + "\n"), "--target", "T", "--reference", "R", "--control-group", "c", "--efficiency-target", 0.95, "--efficiency-reference", 0.9)
        want = 1.95 ** 2 / 1.9 ** 1
        self.assertAlmostEqual({x["group"]: x for x in r["groups"]}["t"]["geometric_mean_ratio"], want, places=9)
        self.assertTrue(any("reference Cq differs" in f for f in r["findings"]))

    def test_technical_replicates_are_not_n(self):
        r = js("qpcr.py", "ddct", "--input", DATA / "qpcr_cq_exact.csv", "--target", "IL6", "--reference", "ACTB", "--control-group", "vehicle", "--assume-doubling")
        self.assertEqual(len(r["per_sample"]), 8)

    def test_small_n_has_no_interval(self):
        rows = ["sample,group,gene,cq"]
        for g, t in (("c", 25.0), ("t", 23.0)):
            for i in range(2):
                for gene, v in (("T", t + 0.1 * i), ("R", 18.0)):
                    rows.append(f"{g}{i},{g},{gene},{v}")
        p = run("qpcr.py", "ddct", "--input", tmpfile("\n".join(rows) + "\n"), "--target", "T", "--reference", "R", "--control-group", "c", "--assume-doubling", "--format", "json")
        g = {x["group"]: x for x in json.loads(p.stdout)["groups"]}
        self.assertNotIn("fold_change_ci95_welch", g["t"])
        self.assertEqual(p.returncode, 1)

    def test_missing_gene_for_a_sample_is_an_error(self):
        rows = open(DATA / "qpcr_cq_exact.csv").read().splitlines()
        rows = [r for r in rows if not (r.startswith("treated2,") and ",ACTB," in r)]
        run("qpcr.py", "ddct", "--input", tmpfile("\n".join(rows) + "\n"), "--target", "IL6", "--reference", "ACTB", "--control-group", "vehicle", "--assume-doubling", expect=2)

    def test_undetermined_cq_is_an_error(self):
        rows = open(DATA / "qpcr_cq_exact.csv").read().replace("vehicle1,vehicle,IL6,24.9", "vehicle1,vehicle,IL6,Undetermined")
        run("qpcr.py", "ddct", "--input", tmpfile(rows), "--target", "IL6", "--reference", "ACTB", "--control-group", "vehicle", "--assume-doubling", expect=2)

    def test_genorm_against_independent_m(self):
        r = js("qpcr.py", "genorm", "--input", DATA / "genorm_candidates.csv", "--assume-doubling")
        import csv
        d = {}
        for row in csv.DictReader(open(DATA / "genorm_candidates.csv")):
            d.setdefault(row["gene"], {})[row["sample"]] = float(row["cq"])
        genes = sorted(d)
        samples = sorted(d["A"])
        Q = {g: np.array([2.0 ** (-(d[g][s] - min(d[g].values()))) for s in samples]) for g in genes}

        def M(sub):
            out = {}
            for a in sub:
                out[a] = np.mean([np.std(np.log2(Q[a] / Q[b]), ddof=1) for b in sub if b != a])
            return out
        m4 = M(genes)
        self.assertEqual(max(m4, key=m4.get), "D")
        self.assertAlmostEqual(r["elimination_steps"][0]["m_values"]["D"], m4["D"], places=9)
        self.assertAlmostEqual(r["elimination_steps"][0]["m_values"]["A"], m4["A"], places=9)
        self.assertEqual(r["ranking_most_to_least_stable"][-1], "D")
        self.assertEqual(set(r["ranking_most_to_least_stable"][:2]), {"A", "B"})
        self.assertAlmostEqual(r["final_pair_m"]["A"], 0.0, places=9)

    def test_genorm_needs_three_genes(self):
        rows = [ln for ln in open(DATA / "genorm_candidates.csv").read().splitlines() if ",C," not in ln and ",D," not in ln]
        run("qpcr.py", "genorm", "--input", tmpfile("\n".join(rows) + "\n"), "--assume-doubling", expect=2)


class StandardCurve(unittest.TestCase):
    def fit(self, *extra):
        return js("standard_curve.py", "fit", "--standards", DATA / "elisa_standards.csv", "--unknowns", DATA / "elisa_unknowns.csv", "--conc-unit", "pg/mL", *extra)

    def test_exact_curve_recovers_every_standard(self):
        r = self.fit("--drop-standard", 7.8)
        self.assertEqual(r["lloq"], 15.6)
        self.assertEqual(r["uloq"], 2000.0)
        for row in r["standards"]:
            self.assertAlmostEqual(row["recovery_percent"], 100.0, places=6)
        self.assertAlmostEqual(r["parameters"]["h"], 1.1, places=6)

    def test_unknowns_inside_and_outside_range(self):
        u = {x["label"]: x for x in self.fit("--drop-standard", 7.8)["unknowns"]}
        self.assertAlmostEqual(u["u1"]["concentration_in_sample"], 100.0, places=6)
        self.assertAlmostEqual(u["u3"]["in_well"], 1500.0, places=5)
        self.assertAlmostEqual(u["u3"]["concentration_in_sample"], 3000.0, places=5)
        self.assertIn("below LLOQ", u["u2"]["result"])
        self.assertNotIn("in_well", u["u2"])
        self.assertIn("above ULOQ", u["u4"]["result"])
        self.assertNotIn("in_well", u["u4"])

    def test_bad_standard_fails_its_recovery(self):
        r = self.fit()
        first = r["standards"][0]
        self.assertFalse(first["passes"])
        self.assertTrue(any("fail the criteria" in f for f in r["findings"]))

    def test_dilution_linearity(self):
        sig = lambda x: 0.05 + (2.8 - 0.05) * (1 - 1 / (1 + (x / 200.0) ** 1.1))
        rows = ["sample,dilution,signal"]
        for dil in (2, 4, 8, 16):
            rows.append(f"s1,{dil},{sig(2000.0 / dil)}")
        for dil, factor in ((2, 1.0), (4, 1.0), (8, 1.6), (16, 1.9)):
            rows.append(f"s2,{dil},{sig(2000.0 / dil * factor)}")
        r = js("standard_curve.py", "linearity", "--standards", DATA / "elisa_standards.csv", "--samples", tmpfile("\n".join(rows) + "\n"), "--conc-unit", "pg/mL", "--drop-standard", 7.8)
        by = {s["sample"]: s for s in r["samples"]}
        self.assertTrue(by["s1"]["passes"])
        self.assertAlmostEqual(by["s1"]["cv_percent"], 0.0, places=6)
        self.assertFalse(by["s2"]["passes"])

    def test_spike_recovery(self):
        sig = lambda x: 0.05 + (2.8 - 0.05) * (1 - 1 / (1 + (x / 200.0) ** 1.1))
        rows = f"sample,signal_unspiked,signal_spiked,spike_added\nm1,{sig(100)},{sig(300)},200\nm2,{sig(100)},{sig(200)},200\n"
        r = js("standard_curve.py", "recovery", "--standards", DATA / "elisa_standards.csv", "--samples", tmpfile(rows), "--conc-unit", "pg/mL", "--drop-standard", 7.8)
        by = {s["sample"]: s for s in r["samples"]}
        self.assertAlmostEqual(by["m1"]["recovery_percent"], 100.0, places=5)
        self.assertAlmostEqual(by["m2"]["recovery_percent"], 50.0, places=5)
        self.assertFalse(by["m2"]["passes"])

    def test_linear_model_and_weights(self):
        rows = "concentration,signal\n" + "\n".join(f"{c},{0.1 + 0.01 * c}" for c in (0, 10, 20, 40, 80, 160)) + "\n"
        u = "signal,dilution\n0.9,1\n0.0,1\n"
        r = js("standard_curve.py", "fit", "--standards", tmpfile(rows), "--unknowns", tmpfile(u), "--conc-unit", "ng/mL", "--model", "linear", "--weights", "1/y2")
        self.assertAlmostEqual(r["unknowns"][0]["in_well"], 80.0, places=6)

    def test_recovery_direction(self):
        # one standard reads 1.5 times too high: its recovery must be above 100 percent, not below
        conc = (0, 10, 20, 40, 80, 160, 320)
        rows = "concentration,signal\n" + "\n".join(f"{c},{0.1 + 0.01 * (c * 1.5 if c == 80 else c)}" for c in conc for _ in (0, 1)) + "\n"
        r = js("standard_curve.py", "fit", "--standards", tmpfile(rows), "--conc-unit", "ng/mL", "--model", "linear", "--max-cv", 50)
        bad = [s for s in r["standards"] if s["nominal"] == 80.0][0]
        self.assertGreater(bad["recovery_percent"], 100.0)
        self.assertAlmostEqual(bad["recovery_percent"], bad["mean_back_calculated"] / 80.0 * 100, places=6)

    def test_all_standards_failing_reports_nothing(self):
        rows = "concentration,signal\n" + "\n".join(f"{c},{s}" for c, s in ((1, 1.0), (1, 1.0), (2, 1.0), (2, 1.0), (4, 1.0), (4, 1.0), (8, 1.1), (8, 1.1), (16, 1.0), (16, 1.0))) + "\n"
        p = run("standard_curve.py", "fit", "--standards", tmpfile(rows), "--unknowns", DATA / "elisa_unknowns.csv", "--conc-unit", "x", "--model", "4pl")
        self.assertIn(p.returncode, (1, 2))


class PlateQC(unittest.TestCase):
    def test_z_prime_by_independent_formula(self):
        r = js("plate_qc.py", "--input", DATA / "plate_96.csv")
        neg = np.array([97, 103, 99, 101, 98, 102, 100, 100], float)
        pos = np.array([990, 1010, 1005, 995, 1000, 1000, 985, 1015], float)
        z = 1 - 3 * (pos.std(ddof=1) + neg.std(ddof=1)) / abs(pos.mean() - neg.mean())
        self.assertAlmostEqual(r["controls"]["z_prime"], z, places=9)
        self.assertAlmostEqual(r["controls"]["signal_to_background"], pos.mean() / neg.mean(), places=9)
        self.assertAlmostEqual(r["controls"]["ssmd"], (pos.mean() - neg.mean()) / math.sqrt(pos.var(ddof=1) + neg.var(ddof=1)), places=9)

    def test_edge_effect_found(self):
        p = run("plate_qc.py", "--input", DATA / "plate_96.csv", "--format", "json")
        r = json.loads(p.stdout)
        self.assertEqual(p.returncode, 1)
        s = [e for e in r["edge_effect"] if e["type"] == "sample"][0]
        self.assertEqual((s["n_edge"], s["n_inner"]), (18, 60))
        self.assertAlmostEqual(s["edge_minus_inner_percent_of_inner"], (0.85 * 500 - 500) / 500 * 100, places=9)  # inner 500, edge 425
        self.assertTrue(any("edge effect" in f for f in r["findings"]))

    def test_blank_subtraction(self):
        r = js("plate_qc.py", "--input", DATA / "plate_96.csv", "--subtract-blank")
        self.assertAlmostEqual(r["controls"]["mean_negative"], 80.0, places=9)
        self.assertAlmostEqual(r["controls"]["mean_positive"], 980.0, places=9)

    def test_blank_subtraction_without_blanks_is_refused(self):
        rows = [ln for ln in open(DATA / "plate_96.csv").read().splitlines() if ",blank," not in ln]
        run("plate_qc.py", "--input", tmpfile("\n".join(rows) + "\n"), "--subtract-blank", expect=2)

    def test_duplicate_well_and_bad_type(self):
        rows = open(DATA / "plate_96.csv").read().splitlines()
        run("plate_qc.py", "--input", tmpfile("\n".join(rows + [rows[1]]) + "\n"), expect=2)
        run("plate_qc.py", "--input", tmpfile(rows[0] + "\nA1,control,5,\n"), expect=2)

    def test_poor_controls_fail_z_prime(self):
        rows = ["well,type,value,set"]
        rng = np.random.default_rng(1)
        for i in range(8):
            rows.append(f"A{i + 1},negative,{100 + rng.normal(0, 40)},")
            rows.append(f"B{i + 1},positive,{160 + rng.normal(0, 40)},")
        p = run("plate_qc.py", "--input", tmpfile("\n".join(rows) + "\n"), "--format", "json")
        r = json.loads(p.stdout)
        self.assertLess(r["controls"]["z_prime"], 0.5)
        self.assertTrue(any("Z-prime" in f for f in r["findings"]))


class Densitometry(unittest.TestCase):
    def test_linear_range(self):
        r = js("densitometry.py", "linear-range", "--input", DATA / "blot_load_series.csv")
        self.assertEqual(r["linear_range"]["load"], [1.0, 16.0])
        self.assertAlmostEqual(r["linear_range"]["slope"], 100.0, places=6)

    def test_saturated_level_is_left_out(self):
        rows = open(DATA / "blot_load_series.csv").read().splitlines()
        rows = [rows[0] + ",saturated"] + [ln + (",yes" if ln.startswith("64,") else ",no") for ln in rows[1:]]
        r = js("densitometry.py", "linear-range", "--input", tmpfile("\n".join(rows) + "\n"))
        self.assertEqual(r["saturated_loads_excluded"], [64.0])

    def test_no_linear_range_found(self):
        rows = "load,intensity\n1,100\n2,150\n4,170\n8,175\n16,176\n32,176\n"
        r = js("densitometry.py", "linear-range", "--input", tmpfile(rows))
        self.assertIsNone(r["linear_range"])

    def test_normalisation_fold(self):
        r = js("densitometry.py", "normalize", "--input", DATA / "blot_bands.csv", "--control-group", "control", "--target-range", "500,3000", "--normalizer-range", "1000,9000")
        g = {x["group"]: x for x in r["groups"]}
        self.assertAlmostEqual(g["treated"]["fold_vs_control"], 2.0, places=2)
        self.assertEqual(r["findings"], [])

    def test_out_of_range_and_saturated_lanes_are_excluded(self):
        rows = open(DATA / "blot_bands.csv").read().splitlines()
        rows = [rows[0] + ",saturated"] + [ln + (",yes" if ln.startswith("treated1,") else ",no") for ln in rows[1:]]
        r = js("densitometry.py", "normalize", "--input", tmpfile("\n".join(rows) + "\n"), "--control-group", "control", "--target-range", "500,2100", "--normalizer-range", "1000,9000")
        reasons = {e["sample"]: e["reason"] for e in r["excluded"]}
        self.assertEqual(reasons["treated1"], "saturated band")
        self.assertIn("outside", reasons["treated4"])
        self.assertTrue(any("excluded" in f for f in r["findings"]))

    def test_moving_normaliser_is_flagged(self):
        rows = open(DATA / "blot_bands.csv").read().replace("5000", "9000").splitlines()
        rows = [ln.replace("9000", "5000") if ln.startswith("control") else ln for ln in rows]
        r = js("densitometry.py", "normalize", "--input", tmpfile("\n".join(rows) + "\n"), "--control-group", "control", "--target-range", "500,3000", "--normalizer-range", "1000,9500")
        self.assertTrue(any("normaliser differs" in f for f in r["findings"]))

    def test_unstated_range_is_a_finding(self):
        r = js("densitometry.py", "normalize", "--input", DATA / "blot_bands.csv", "--control-group", "control")
        self.assertTrue(any("not verified" in f for f in r["findings"]))


class Growth(unittest.TestCase):
    def test_gompertz_recovers_exact_parameters(self):
        r = js("growth.py", "--input", DATA / "growth_gompertz_exact.csv", "--time-unit", "h", "--od-linear-max", 1.5)
        c = r["curves"]["all"]["1"]
        self.assertAlmostEqual(c["gompertz"]["mu_max"], 0.5, places=4)
        self.assertAlmostEqual(c["gompertz"]["lag"], 3.0, places=3)
        self.assertAlmostEqual(c["gompertz"]["fitted_plateau_od"], 1.2, places=3)
        # the model-free window slope is a lower bound of the true maximum slope by construction
        self.assertLessEqual(c["model_free"]["mu_max"], 0.5 + 1e-9)
        self.assertGreater(c["model_free"]["mu_max"], 0.40)
        self.assertAlmostEqual(c["model_free"]["doubling_time"], math.log(2) / c["model_free"]["mu_max"], places=9)

    def test_model_free_lag_and_rate_on_a_broken_line(self):
        rows = "time,od\n" + "\n".join(f"{t},{0.05 * math.exp(0.5 * max(t - 4, 0))}" for t in range(0, 13)) + "\n"
        r = js("growth.py", "--input", tmpfile(rows), "--time-unit", "h", "--od-unchecked")
        mf = r["curves"]["all"]["1"]["model_free"]
        self.assertAlmostEqual(mf["mu_max"], 0.5, places=6)
        self.assertAlmostEqual(mf["lag_tangent"], 4.0, places=6)
        self.assertAlmostEqual(mf["doubling_time"], math.log(2) / 0.5, places=6)

    def test_points_above_reader_limit_are_excluded(self):
        p = run("growth.py", "--input", DATA / "growth_gompertz_exact.csv", "--time-unit", "h", "--od-linear-max", 0.6, "--format", "json")
        r = json.loads(p.stdout)
        self.assertTrue(any("excluded" in f for f in r["findings"]))
        self.assertIsNone(r["curves"]["all"]["1"]["plateau_od"])

    def test_unchecked_reader_is_a_finding(self):
        p = run("growth.py", "--input", DATA / "growth_gompertz_exact.csv", "--time-unit", "h", "--od-unchecked", "--format", "json")
        self.assertTrue(any("not checked" in f for f in json.loads(p.stdout)["findings"]))

    def test_nonpositive_od_after_blank_is_an_error(self):
        run("growth.py", "--input", DATA / "growth_gompertz_exact.csv", "--time-unit", "h", "--od-unchecked", "--blank", 0.05, expect=2)

    def test_no_growth_is_not_dressed_up(self):
        rows = "time,od\n" + "\n".join(f"{t},{0.1 - 0.001 * t}" for t in range(12)) + "\n"
        r = js("growth.py", "--input", tmpfile(rows), "--time-unit", "h", "--od-unchecked")
        self.assertIn("no growth", r["curves"]["all"]["1"]["model_free"]["status"])


class StaticSafety(unittest.TestCase):
    """The analysis scripts read one local CSV and print. No network, process, serialisation of code, or dynamic evaluation."""

    BANNED_IMPORTS = {"socket", "ssl", "http", "urllib", "requests", "httpx", "ftplib", "smtplib", "subprocess", "multiprocessing", "pickle", "marshal", "shelve", "ctypes", "importlib", "webbrowser", "shutil", "tempfile"}
    ANALYSIS = ("_common.py", "_fit.py", "dose_response.py", "synergy.py", "kinetics.py", "qpcr.py", "standard_curve.py", "plate_qc.py", "densitometry.py", "growth.py", "replicates.py")

    def test_no_banned_imports_calls_or_writes(self):
        import ast
        for name in self.ANALYSIS:
            tree = ast.parse((HERE / name).read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    mods = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    mods = [(node.module or "").split(".")[0]]
                else:
                    mods = []
                for m in mods:
                    self.assertNotIn(m, self.BANNED_IMPORTS, f"{name} imports {m}")
                if isinstance(node, ast.Call):
                    fn = node.func
                    called = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
                    self.assertNotIn(called, {"eval", "exec", "compile", "__import__", "system", "popen"}, f"{name} calls {called}")
                    if called == "open":
                        modes = [a.value for a in node.args[1:2] if isinstance(a, ast.Constant)] + [k.value.value for k in node.keywords if k.arg == "mode" and isinstance(k.value, ast.Constant)]
                        self.assertTrue(all(m == "r" for m in modes) or not modes, f"{name} opens a file for writing")
            self.assertNotIn("os.system", (HERE / name).read_text())

    def test_every_script_pins_its_dependencies(self):
        for name in self.ANALYSIS + ("make_example_data.py", "test_bench.py"):
            head = (HERE / name).read_text().split('"""')[0]
            self.assertIn("numpy==2.5.5", head, name)

    def test_no_em_dashes_in_the_skill(self):
        for p in HERE.parent.rglob("*"):
            if p.is_file() and p.suffix in {".md", ".py", ".csv"} and "\u2014" in p.read_text():
                self.fail(f"em dash in {p}")


class Replicates(unittest.TestCase):
    def test_units_not_rows(self):
        r = js("replicates.py", "--input", DATA / "replicates_values.csv", "--reference", "vehicle")
        g = {x["group"]: x for x in r["groups"]}
        self.assertEqual(r["technical_rows"], 18)
        self.assertEqual(g["treated"]["n_biological"], 3)
        self.assertAlmostEqual(g["vehicle"]["mean"], 11.0, places=9)
        self.assertAlmostEqual(g["treated"]["sd"], 2.0, places=9)
        c = r["comparisons"][0]
        self.assertAlmostEqual(c["difference"], 11.0, places=9)
        # Welch by hand: se = sqrt(1/3 + 4/3)
        se = math.sqrt(1 / 3 + 4 / 3)
        self.assertAlmostEqual(c["difference"] / se, 11.0 / se, places=9)
        self.assertTrue(c["ci95_welch"][0] < 11.0 < c["ci95_welch"][1])

    def test_two_units_give_no_interval(self):
        rows = "unit,group,value\nu1,a,1\nu1,a,1.1\nu2,a,2\nu3,b,3\nu4,b,4\n"
        p = run("replicates.py", "--input", tmpfile(rows), "--reference", "a", "--format", "json")
        self.assertEqual(p.returncode, 1)
        self.assertIn("status", json.loads(p.stdout)["comparisons"][0])

    def test_unit_in_two_groups_is_an_error(self):
        run("replicates.py", "--input", tmpfile("unit,group,value\nu1,a,1\nu1,b,2\n"), expect=2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
