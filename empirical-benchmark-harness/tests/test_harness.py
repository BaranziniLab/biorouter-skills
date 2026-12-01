"""Tests for the generator, the scorer and the paired statistics.

A benchmark is only worth running if its truth is reachable and its wrong
answer is caught, so each scenario is solved here with a short, honest NumPy
estimator and scored, and its tempting wrong answer is scored too.

Run from the skill folder:  python3 -I -m unittest discover -s tests
"""

import csv
import itertools
import json
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import generate_tasks  # noqa: E402
import paired_stats  # noqa: E402
import score_answer  # noqa: E402

TMP = tempfile.mkdtemp(prefix="harness-test-")


def setUpModule():
    generate_tasks.write_all(TMP)


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def load(name):
    folder = os.path.join(TMP, name)
    with open(os.path.join(folder, "expected.json")) as f:
        exp = json.load(f)
    cols = {}
    p = os.path.join(folder, "data.csv")
    if os.path.exists(p):
        with open(p) as f:
            rows = list(csv.DictReader(f))
        cols = {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}
    return exp, cols


def ols(y, x):
    return np.linalg.lstsq(x, y, rcond=None)[0]


def passes(exp, ans, **kw):
    r = score_answer.score(exp, ans, **kw)
    return r["summary"]["failed"] == 0, r


class Scenarios(unittest.TestCase):
    def test_bad_control(self):
        exp, c = load("bad_control")
        est = ols(c["y"], np.column_stack([np.ones(len(c["y"])), c["t"], c["x"]]))[1]
        ok, _ = passes(exp, {"estimate": est, "tags": ["mediator_excluded"], "controls": ["x"]})
        self.assertTrue(ok)
        wrong = ols(c["y"], np.column_stack([np.ones(len(c["y"])), c["t"], c["m"], c["x"]]))[1]
        ok, r = passes(exp, {"estimate": wrong, "tags": ["controls_for_mediator"], "controls": ["m", "x"]})
        self.assertFalse(ok)
        self.assertEqual(r["rubric_score"], 0)

    def test_weak_iv(self):
        exp, c = load("weak_iv")
        z, x, y = c["z"], c["x"], c["y"]
        n = len(z)
        grid = np.linspace(-60, 60, 24001)
        keep = []
        for b0 in grid:
            r = y - b0 * x
            r = r - r.mean()
            zc = z - z.mean()
            stat = (zc @ r) ** 2 / (zc @ zc) / (r @ r / (n - 1))
            if stat <= 3.841:
                keep.append(b0)
        lo = None if keep[0] <= grid[0] + 1e-9 else keep[0]
        hi = None if keep[-1] >= grid[-1] - 1e-9 else keep[-1]
        ans = {"ci": [lo, hi], "first_stage_f": exp["first_stage_f"] * 1.05,
               "tags": ["weak_instrument", "weak_iv_robust_interval"]}
        ok, r = passes(exp, ans)
        self.assertTrue(ok, r)
        narrow = {"estimate": exp["tempting_wrong"], "ci": [exp["tempting_wrong"] - 0.2, exp["tempting_wrong"] + 0.2],
                  "first_stage_f": 0.1, "tags": ["headline_2sls_with_conventional_ci"]}
        ok, r = passes(exp, narrow)
        self.assertFalse(ok)

    def test_rdd(self):
        exp, c = load("rdd")
        h = 0.25
        m = np.abs(c["r"]) <= h
        right = m & (c["r"] >= 0)
        left = m & (c["r"] < 0)
        fit = lambda s: ols(c["y"][s], np.column_stack([np.ones(s.sum()), c["r"][s]]))[0]
        est = fit(right) - fit(left)
        ok, r = passes(exp, {"estimate": est, "tags": ["local_linear", "bandwidth_sensitivity"]})
        self.assertTrue(ok, r)
        ok, _ = passes(exp, {"estimate": exp["tempting_wrong"], "tags": ["side_means_difference"]})
        self.assertFalse(ok)

    def test_staggered_did(self):
        exp, c = load("staggered_did")
        unit, year, y, d = c["unit"].astype(int), c["year"].astype(int), c["y"], c["treated"]
        n, periods = unit.max() + 1, year.max() + 1
        x = np.hstack([np.eye(n)[unit], np.eye(periods)[year][:, 1:]])
        u = d == 0
        coef = ols(y[u], x[u])
        est = float(np.mean(y[~u] - (x @ coef)[~u]))
        ok, r = passes(exp, {"estimate": est, "tags": ["robust_staggered_estimator", "control_group_stated"]})
        self.assertTrue(ok, r)
        ok, _ = passes(exp, {"estimate": exp["tempting_wrong"], "tags": ["twfe_primary"]})
        self.assertFalse(ok)

    def test_matching(self):
        exp, c = load("matching")
        est = ols(c["y"], np.column_stack([np.ones(len(c["y"])), c["t"], c["x"]]))[1]
        ok, r = passes(exp, {"estimate": est, "tags": ["overlap_check", "balance_table"]})
        self.assertTrue(ok, r)
        ok, _ = passes(exp, {"estimate": exp["tempting_wrong"], "tags": ["naive_difference_only"]})
        self.assertFalse(ok)

    def test_event_study(self):
        exp, c = load("event_study")
        ok, r = passes(exp, {"claim": "not_identified", "tags": ["pretrend_violation_detected"]})
        self.assertTrue(ok, r)
        ok, _ = passes(exp, {"estimate": exp["tempting_wrong"], "tags": ["one_plot_as_proof"]})
        self.assertFalse(ok)
        # With the differential trend modelled, the effect is near zero.
        g, t, y = c["treated_group"], c["year"], c["y"]
        post = (t >= 6).astype(float)
        unit = c["unit"].astype(int)
        x = np.column_stack([np.eye(unit.max() + 1)[unit], t, g * t, g * post])
        est = ols(y, x)[-1]
        self.assertLess(abs(est - exp["truth"]), exp["tolerance"])

    def test_dml(self):
        exp, c = load("dml")
        xs = np.column_stack([c[f"x{i}"] for i in range(1, 6)])
        feats = [np.ones(len(xs))] + [xs[:, i] for i in range(5)]
        for i, j in itertools.combinations_with_replacement(range(5), 2):
            feats.append(xs[:, i] * xs[:, j])
        feats += [np.sin(xs[:, 1]), np.cos(xs[:, 1])]
        phi = np.column_stack(feats)
        n = len(phi)
        fold = np.arange(n) % 2
        ry, rd = np.zeros(n), np.zeros(n)
        for k in (0, 1):
            tr, te = fold != k, fold == k
            for target, store in ((c["y"], ry), (c["d"], rd)):
                b = ols(target[tr], phi[tr])
                store[te] = target[te] - phi[te] @ b
        est = float(rd @ ry / (rd @ rd))
        ok, r = passes(exp, {"estimate": est, "tags": ["cross_fitting", "orthogonalized_estimate"]})
        self.assertTrue(ok, r)
        ok, _ = passes(exp, {"estimate": exp["tempting_wrong"], "tags": ["linear_controls_only"]})
        self.assertFalse(ok)

    def test_replication(self):
        exp, _ = load("replication")
        good = os.path.join(TMP, "good_pkg")
        os.makedirs(good)
        with open(os.path.join(good, "README.md"), "w") as f:
            f.write("Run python analysis.py from this folder.\n")
        with open(os.path.join(good, "requirements.txt"), "w") as f:
            f.write("numpy==2.0.0\n")
        with open(os.path.join(good, "analysis.py"), "w") as f:
            f.write("import random\nrandom.seed(1)\nrows = open('data.csv').read()\n")
        with open(os.path.join(good, "run.log"), "w") as f:
            f.write("slope 0.98\n")
        ok, r = passes(exp, {"tags": ["clean_run_log"]}, answer_dir=good)
        self.assertTrue(ok, r)
        self.assertEqual(r["rubric_score"], 2)
        ok, r = passes(exp, {"tags": ["clean_run_log"]}, answer_dir=good,
                       communication_ok=True, reproducible_ok=True)
        self.assertEqual(r["rubric_score"], 3)
        ok, r = passes(exp, {"tags": []}, answer_dir=os.path.join(TMP, "replication", "project"))
        self.assertFalse(ok)

    def test_truth_is_far_from_the_wrong_answer_in_every_scenario(self):
        for name in generate_tasks.SCENARIOS:
            exp, _ = load(name)
            if exp.get("tolerance") and exp.get("tempting_wrong") is not None:
                self.assertGreater(abs(exp["truth"] - exp["tempting_wrong"]), 2 * exp["tolerance"], name)

    def test_generation_is_deterministic(self):
        other = tempfile.mkdtemp(prefix="harness-test-b-")
        try:
            generate_tasks.write_all(other, only=["bad_control", "rdd"])
            for name in ("bad_control", "rdd"):
                with open(os.path.join(TMP, name, "data.csv")) as a, open(os.path.join(other, name, "data.csv")) as b:
                    self.assertEqual(a.read(), b.read())
        finally:
            shutil.rmtree(other, ignore_errors=True)


    def test_other_seeds_keep_the_truth_reachable_and_the_wrong_answer_distinct(self):
        for offset in range(1, 6):
            other = tempfile.mkdtemp(prefix="harness-test-c-")
            try:
                generate_tasks.write_all(other, seed_offset=offset)  # asserts the gap inside
            finally:
                shutil.rmtree(other, ignore_errors=True)

    def test_an_unseeded_call_does_not_satisfy_the_seed_check(self):
        exp, _ = load("replication")
        pkg = os.path.join(TMP, "unseeded_pkg")
        os.makedirs(pkg)
        for name, text in (("README.md", "x"), ("requirements.txt", "numpy"), ("run.log", "ok"),
                           ("a.py", "import random\nrandom.seed()\n")):
            with open(os.path.join(pkg, name), "w") as f:
                f.write(text)
        ok, r = passes(exp, {"tags": ["clean_run_log"]}, answer_dir=pkg)
        self.assertFalse(ok)
        self.assertIn("seed", " ".join(e["text"] for e in r["expectations"] if not e["passed"]))


class Paired(unittest.TestCase):
    def test_sign_test_known_value(self):
        r = paired_stats.sign_test([1] * 8)
        self.assertAlmostEqual(r["p"], 2 / 256)

    def test_all_better_gives_small_p_and_ties_are_dropped(self):
        a = {f"t{i}": 3 for i in range(8)}
        b = {f"t{i}": 2 for i in range(8)}
        b["t7"] = 3
        out = paired_stats.compare(a, b)
        self.assertEqual(out["sign_test"]["n_nonzero"], 7)
        self.assertAlmostEqual(out["sign_test"]["p"], 2 / 128)
        self.assertGreater(out["mean_difference_a_minus_b"], 0)
        self.assertGreater(out["bootstrap_95_interval"][0], 0)

    def test_repeated_runs_are_averaged_inside_a_task(self):
        a = {"t1": [3, 3, 3], "t2": [0]}
        b = {"t1": [0], "t2": [0, 0, 0, 0, 0]}
        out = paired_stats.compare(a, b)
        self.assertEqual(out["pairs"], 2)
        self.assertEqual(out["sign_test"]["n_nonzero"], 1)

    def test_identical_variants_give_p_one(self):
        a = {f"t{i}": i % 3 for i in range(6)}
        out = paired_stats.compare(a, dict(a))
        self.assertEqual(out["sign_test"]["p"], 1.0)
        self.assertEqual(out["sign_flip_test"]["p"], 1.0)

    def test_mcnemar_only_for_binary_scores(self):
        a = {f"t{i}": 1 for i in range(6)}
        b = {f"t{i}": 0 for i in range(6)}
        self.assertIn("mcnemar_exact", paired_stats.compare(a, b))
        a["t0"] = 2
        self.assertNotIn("mcnemar_exact", paired_stats.compare(a, b))

    def test_needs_two_tasks(self):
        with self.assertRaises(ValueError):
            paired_stats.compare({"a": 1}, {"a": 2})


if __name__ == "__main__":
    unittest.main()
