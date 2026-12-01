import csv
import os
import tempfile
import unittest

from helpers import EXAMPLES, load, run

cr = load("compare_runs")


def rows(a_vals, b_vals, seeds=(None,)):
    out = []
    for i, (x, y) in enumerate(zip(a_vals, b_vals)):
        for s in seeds:
            out.append((f"u{i}", "a", s, x))
            out.append((f"u{i}", "b", s, y))
    return out


class Compare(unittest.TestCase):
    def test_known_answer_all_positive(self):
        # five units, every difference +1: the exact sign-flip p-value is 2 / 2**5
        res = cr.compare(rows([0] * 5, [1] * 5), "a", ["b"], True, resamples=200)
        c = res["comparisons"][0]
        self.assertEqual(c["mean_difference"], 1.0)
        self.assertEqual(c["ci95"], [1.0, 1.0])
        self.assertAlmostEqual(c["p_sign_flip"], 2 / 32)
        self.assertEqual(c["p_method"], "exact")
        self.assertEqual(c["wins_losses_ties"], [5, 0, 0])

    def test_mixed_signs_exact_p(self):
        # diffs +1, +1, +1, -1: |sum| = 2; sign patterns with |sum| >= 2 out of 16
        res = cr.compare(rows([0, 0, 0, 1], [1, 1, 1, 0]), "a", ["b"], True, resamples=200)
        # sums for sign flips of [1,1,1,1] are 4,2,2,2,2,0,...; |sum|>=2 occurs 10 of 16 times
        self.assertAlmostEqual(res["comparisons"][0]["p_sign_flip"], 10 / 16)

    def test_direction(self):
        r = rows([5, 5, 5, 5, 5], [4, 4, 4, 4, 4])
        higher = cr.compare(r, "a", ["b"], True, resamples=200)["comparisons"][0]["mean_difference"]
        lower = cr.compare(r, "a", ["b"], False, resamples=200)["comparisons"][0]["mean_difference"]
        self.assertEqual(higher, -1.0)
        self.assertEqual(lower, 1.0)

    def test_holm_known_answer(self):
        self.assertEqual([round(x, 10) for x in cr.holm([0.01, 0.04, 0.03])], [0.03, 0.06, 0.06])
        self.assertEqual(cr.holm([0.5]), [0.5])
        self.assertEqual(cr.holm([0.4, 0.9]), [0.8, 0.9])

    def test_seed_spread_and_gap(self):
        # one unit-level gap of 1.0, seed means differ by 0.2 and 0.0 across seeds
        r = []
        for i in range(6):
            r += [(f"u{i}", "a", "0", 0.0), (f"u{i}", "a", "1", 0.0),
                  (f"u{i}", "b", "0", 1.1), (f"u{i}", "b", "1", 0.9)]
        c = cr.compare(r, "a", ["b"], True, resamples=200)["comparisons"][0]
        self.assertAlmostEqual(c["mean_difference"], 1.0)
        self.assertAlmostEqual(c["seed_sd"]["b"], (0.2 ** 2 / 2) ** 0.5, places=6)
        self.assertEqual(c["seed_sd"]["a"], 0.0)
        self.assertTrue(c["gap_exceeds_seed_spread"])

    def test_gap_inside_seed_spread(self):
        r = []
        for i in range(6):
            r += [(f"u{i}", "a", "0", 0.0), (f"u{i}", "a", "1", 2.0),
                  (f"u{i}", "b", "0", 0.1), (f"u{i}", "b", "1", 2.1)]
        c = cr.compare(r, "a", ["b"], True, resamples=200)["comparisons"][0]
        self.assertAlmostEqual(c["mean_difference"], 0.1)
        self.assertFalse(c["gap_exceeds_seed_spread"])

    def test_unpaired_units_are_reported(self):
        r = rows([0, 0, 0], [1, 1, 1]) + [("extra", "b", None, 9.0)]
        c = cr.compare(r, "a", ["b"], True, resamples=200)["comparisons"][0]
        self.assertEqual(c["unpaired_units_dropped"], ["extra"])
        self.assertEqual(c["units"], 3)

    def test_monte_carlo_above_sixteen_units(self):
        c = cr.compare(rows([0] * 20, [1] * 20), "a", ["b"], True, resamples=2000)["comparisons"][0]
        self.assertEqual(c["p_method"], "monte-carlo")
        self.assertLess(c["p_sign_flip"], 0.01)

    def test_no_difference_gives_p_of_one(self):
        c = cr.compare(rows([1, 2, 3], [1, 2, 3]), "a", ["b"], True, resamples=200)["comparisons"][0]
        self.assertEqual(c["p_sign_flip"], 1.0)

    def test_fixed_rng_seed_is_reproducible(self):
        r = rows([0.1, 0.5, 0.2, 0.9, 0.4, 0.7], [0.3, 0.4, 0.6, 1.2, 0.5, 0.6])
        one = cr.compare(r, "a", ["b"], True, resamples=500, rng_seed=3)
        two = cr.compare(r, "a", ["b"], True, resamples=500, rng_seed=3)
        self.assertEqual(one, two)

    def test_invalid_input(self):
        with self.assertRaises(cr.Invalid):
            cr.compare(rows([0, 0], [1, 1]), "a", ["zzz"], True, resamples=200)
        with self.assertRaises(cr.Invalid):
            cr.compare([("u", "a", None, 1.0), ("u", "b", None, 2.0)], "a", ["b"], True, resamples=200)

    def test_cli_on_example(self):
        r = run("compare_runs.py", os.path.join(EXAMPLES, "scores.csv"), "--a", "baseline", "--b", "method",
                "--b", "method-no-gate", "--higher-is-better")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("p_holm", r.stdout)

    def test_cli_requires_a_direction_and_valid_numbers(self):
        self.assertEqual(run("compare_runs.py", os.path.join(EXAMPLES, "scores.csv"), "--a", "baseline",
                             "--b", "method").returncode, 2)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.csv")
            with open(p, "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["unit", "system", "value"])
                w.writerow(["u1", "a", "nan"])
            r = run("compare_runs.py", p, "--a", "a", "--b", "b", "--higher-is-better")
            self.assertEqual(r.returncode, 2)
            self.assertIn("finite", r.stderr)


if __name__ == "__main__":
    unittest.main()
