"""Known-answer tests for scripts/check_reported_statistics.py (standard library only).

Run: python3 -I -m unittest discover -s tests   (from the skill folder)
"""
import itertools
import math
import os
import statistics
import sys
import unittest
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import check_reported_statistics as crs  # noqa: E402


def run(**kw):
    row = {k: str(v) for k, v in kw.items()}
    return crs.run_row(row)


def q2(x):
    return str(Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


class Grim(unittest.TestCase):
    def test_pass_mean_343_n7(self):
        r = run(check="grim", mean="3.43", n=7, integer_data="yes")
        self.assertEqual(r["status"], "consistent")  # 24/7 = 3.4286 rounds to 3.43

    def test_fail_mean_344_n7(self):
        r = run(check="grim", mean="3.44", n=7, integer_data="yes")
        self.assertEqual(r["status"], "mismatch")

    def test_fail_519_n28(self):
        # 145/28 = 5.18 and 146/28 = 5.21, so 5.19 cannot be a mean of 28 whole numbers
        self.assertEqual(run(check="grim", mean="5.19", n=28, integer_data="yes")["status"], "mismatch")

    def test_trailing_zero_is_kept(self):
        # 3.40 with n = 5 is 17/5, fine; 3.4 with n = 5 has one decimal and n is not below 10, so not computable
        self.assertEqual(run(check="grim", mean="3.40", n=5, integer_data="yes")["status"], "consistent")
        r = run(check="grim", mean="3.4", n=50, integer_data="yes")
        self.assertEqual((r["status"], r["code"]), ("not_computable", "granularity_too_fine"))

    def test_preconditions(self):
        r = run(check="grim", mean="3.43", n=120, integer_data="yes")
        self.assertEqual((r["status"], r["code"]), ("not_computable", "granularity_too_fine"))
        r = run(check="grim", mean="3.43", n=7)
        self.assertEqual((r["status"], r["code"]), ("not_computable", "data_not_declared_integer"))
        r = run(check="grim", mean="3.43", n="7.5", integer_data="yes")
        self.assertEqual(r["code"], "n_not_a_positive_integer")

    def test_items_multiply_n(self):
        # a 4-item scale of whole-number items with n = 30 has 120 possible sums, not below 100
        r = run(check="grim", mean="3.43", n=30, items=4, integer_data="yes")
        self.assertEqual(r["code"], "granularity_too_fine")

    def test_agrees_with_brute_force(self):
        for n in (4, 7, 11):
            reachable = {q2(k / n) for k in range(0, 7 * n + 1)}
            for hundredths in range(100, 700):
                m = f"{hundredths / 100:.2f}"
                got = run(check="grim", mean=m, n=n, integer_data="yes")["status"]
                self.assertEqual(got == "consistent", m in reachable, (n, m))


class GrimmerSprite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.feasible = set()
        n = 5
        for data in itertools.product(range(1, 6), repeat=n):
            m = q2(sum(data) / n)
            s = q2(statistics.stdev(data))
            cls.feasible.add((m, s))
        cls.n = n

    def test_never_rejects_a_feasible_pair(self):
        for m, s in sorted(self.feasible):
            r = run(check="grimmer", mean=m, sd=s, n=self.n, integer_data="yes", min=1, max=5)
            self.assertEqual(r["status"], "consistent", (m, s, r["message"]))

    def test_rejects_some_infeasible_pairs_and_only_infeasible_ones(self):
        flagged = 0
        for mh in range(100, 501, 20):
            for sh in range(0, 201, 7):
                m, s = f"{mh / 100:.2f}", f"{sh / 100:.2f}"
                r = run(check="grimmer", mean=m, sd=s, n=self.n, integer_data="yes", min=1, max=5)
                if r["status"] == "mismatch":
                    flagged += 1
                    self.assertNotIn((m, s), self.feasible)
        self.assertGreater(flagged, 20)

    def test_parity_condition_does_the_rejecting_in_some_cases(self):
        from fractions import Fraction
        parity_only = 0
        for mh in range(100, 501, 5):
            for sh in range(0, 201):
                m, s_ = f"{mh / 100:.2f}", f"{sh / 100:.2f}"
                mean, sd = crs.Num(m), crs.Num(s_)
                ks = crs.grim_sums(mean, self.n)
                if not ks:
                    continue
                spread_only = False
                for k, _, _ in ks:
                    lo = max(Fraction(0), sd.fr - sd.half)
                    hi = sd.fr + sd.half
                    q_lo = -((-(4 * lo * lo + Fraction(k * k, 5)).numerator) // (4 * lo * lo + Fraction(k * k, 5)).denominator)
                    q_hi = (4 * hi * hi + Fraction(k * k, 5)).numerator // (4 * hi * hi + Fraction(k * k, 5)).denominator
                    a, r = divmod(k, 5)
                    q_lo = max(q_lo, (5 - r) * a * a + r * (a + 1) ** 2)
                    if q_lo <= q_hi:
                        spread_only = True
                got = run(check="grimmer", mean=m, sd=s_, n=self.n, integer_data="yes")["status"]  # no range given
                if spread_only and got == "mismatch":
                    parity_only += 1
                    self.assertNotIn((m, s_), self.feasible)
        self.assertGreater(parity_only, 0)

    def test_sprite_builds_a_dataset_that_reproduces_the_summary(self):
        found = 0
        pairs = sorted(self.feasible)[::9]
        for m, s in pairs:
            r = run(check="sprite", mean=m, sd=s, n=self.n, integer_data="yes", min=1, max=5)
            self.assertIn(r["status"], {"consistent", "not_computable"})
            if r["status"] == "consistent":
                found += 1
                data = [int(v) for v, c in r["details"]["counts"].items() for _ in range(c)]
                self.assertEqual(len(data), self.n)
                self.assertEqual(q2(sum(data) / self.n), m)
                self.assertEqual(q2(statistics.stdev(data)), s)
        self.assertGreaterEqual(found, 0.9 * len(pairs))

    def test_sprite_proves_impossible_range(self):
        # five values from 1 to 5 cannot have SD 2.50
        r = run(check="sprite", mean="3.00", sd="2.50", n=5, integer_data="yes", min=1, max=5)
        self.assertEqual(r["status"], "mismatch")

    def test_sprite_needs_range(self):
        r = run(check="sprite", mean="3.00", sd="1.00", n=5, integer_data="yes")
        self.assertEqual(r["code"], "range_missing")


class PValues(unittest.TestCase):
    def test_critical_values(self):
        cases = [("t", 2.228139, 10, None), ("t", 12.7062, 1, None), ("z", 1.959964, None, None),
                 ("chi2", 3.841459, 1, None), ("chi2", 11.0705, 5, None), ("F", 4.102821, 2, 10)]
        for kind, v, d1, d2 in cases:
            if kind == "t":
                p = crs.p_t_two(v, d1)
            elif kind == "z":
                p = crs.p_z_two(v)
            elif kind == "chi2":
                p = crs.p_chi2(v, d1)
            else:
                p = crs.p_f(v, d1, d2)
            self.assertAlmostEqual(p, 0.05, places=5, msg=(kind, v))

    def test_tail_values_against_known_table(self):
        self.assertAlmostEqual(crs.p_t_two(3.169, 10), 0.01, places=4)
        self.assertAlmostEqual(crs.p_chi2(6.635, 1), 0.01, places=4)
        self.assertAlmostEqual(crs.p_f(5.143, 2, 6) , 0.05, places=3)

    def test_consistent_and_mismatch(self):
        self.assertEqual(run(check="p_from_stat", stat="t", value="2.23", df1=10, p="0.05")["status"], "consistent")
        r = run(check="p_from_stat", stat="t", value="2.23", df1=10, p="0.01")
        self.assertEqual(r["status"], "mismatch")
        self.assertEqual(run(check="p_from_stat", stat="chi2", value="3.84", df1=1, p="0.05")["status"], "consistent")
        self.assertEqual(run(check="p_from_stat", stat="z", value="1.96", p="<0.05", tails="two")["status"], "consistent")
        self.assertEqual(run(check="p_from_stat", stat="F", value="4.10", df1=2, df2=10, p="0.05")["status"], "consistent")

    def test_less_than_threshold(self):
        self.assertEqual(run(check="p_from_stat", stat="t", value="4.50", df1=20, p="<0.001")["status"], "consistent")
        self.assertEqual(run(check="p_from_stat", stat="t", value="2.00", df1=20, p="<0.001")["status"], "mismatch")

    def test_unstated_tails_are_both_shown_and_one_tailed_is_noted(self):
        r = run(check="p_from_stat", stat="t", value="2.23", df1=10, p="0.025")
        self.assertEqual(r["status"], "consistent")
        self.assertTrue(r["details"].get("matched_only_one_tailed"))
        self.assertIn("one-tailed", r["message"])
        self.assertIn("two-tailed", r["message"])
        r2 = run(check="p_from_stat", stat="t", value="2.23", df1=10, p="0.025", tails="two")
        self.assertEqual(r2["status"], "mismatch")

    def test_decision_error_is_named(self):
        r = run(check="p_from_stat", stat="t", value="1.50", df1=30, p="0.03", tails="two")
        self.assertEqual(r["status"], "mismatch")
        self.assertIn("above it", r["message"])

    def test_df_that_cannot_be_recomputed(self):
        for kind in ("welch", "mixed-model", "weighted", "imputed"):
            r = run(check="p_from_stat", stat="t", value="2.2", df1=10, p="0.05", df_kind=kind)
            self.assertEqual((r["status"], r["code"]), ("not_computable", "df_not_standard"), kind)
        r = run(check="p_from_stat", stat="t", value="2.2", df1="17.3", p="0.04")
        self.assertEqual(r["code"], "df_not_whole")
        self.assertEqual(run(check="p_from_stat", stat="t", value="2.2", df1=10, p="ns")["code"], "p_not_numeric")


class Intervals(unittest.TestCase):
    def test_p_from_ratio_and_interval(self):
        # OR 1.50 (1.02 to 2.20): se = (ln 2.20 - ln 1.02)/3.92, z = 2.07, p about 0.038
        r = run(check="p_from_estimate_ci", est="1.50", lo="1.02", hi="2.20", kind="or", p="0.04")
        self.assertEqual(r["status"], "consistent")
        r = run(check="p_from_estimate_ci", est="1.50", lo="1.02", hi="2.20", kind="or", p="0.001")
        self.assertEqual(r["status"], "mismatch")
        r = run(check="p_from_estimate_ci", est="1.50", lo="0.90", hi="2.50", kind="or", p="<0.05")
        self.assertEqual(r["status"], "mismatch")  # the interval holds 1, so p is above .05

    def test_difference_scale(self):
        r = run(check="p_from_estimate_ci", est="2.0", lo="0.04", hi="3.96", kind="difference", p="0.05")
        self.assertEqual(r["status"], "consistent")

    def test_symmetry(self):
        self.assertEqual(run(check="ci_symmetry", est="1.50", lo="1.02", hi="2.20", kind="hr")["status"], "consistent")
        r = run(check="ci_symmetry", est="1.90", lo="1.02", hi="2.20", kind="hr")
        self.assertEqual(r["status"], "mismatch")
        # a difference interval is symmetric on the natural scale
        self.assertEqual(run(check="ci_symmetry", est="2.0", lo="0.5", hi="3.5", kind="difference")["status"], "consistent")
        self.assertEqual(run(check="ci_symmetry", est="2.0", lo="0.5", hi="5.5", kind="difference")["status"], "mismatch")
        self.assertEqual(run(check="ci_symmetry", est="3.0", lo="1.1", hi="2.2", kind="or")["status"], "mismatch")

    def test_sd_se_ci(self):
        self.assertEqual(run(check="sd_se_ci", sd="5.0", se="1.12", n=20)["status"], "consistent")
        self.assertEqual(run(check="sd_se_ci", sd="5.0", se="1.50", n=20)["status"], "mismatch")
        r = run(check="sd_se_ci", mean="10.0", se="1.0", lo="7.9", hi="12.1", n=20)  # t(19) = 2.093
        self.assertEqual(r["status"], "consistent")
        r = run(check="sd_se_ci", mean="10.0", se="1.0", lo="8.6", hi="11.4", n=20)
        self.assertEqual(r["status"], "mismatch")
        self.assertEqual(run(check="sd_se_ci", mean="10.0")["code"], "missing_input")


class Counts(unittest.TestCase):
    def test_percent(self):
        self.assertEqual(run(check="percent_count", count=12, percent="33.3", denominator=36)["status"], "consistent")
        self.assertEqual(run(check="percent_count", count=12, percent="34.0", denominator=36)["status"], "mismatch")
        self.assertEqual(run(check="percent_count", count=40, percent="50", denominator=36)["status"], "mismatch")
        r = run(check="percent_count", count=7, percent="29.2", n_min=20, n_max=30)
        self.assertEqual((r["status"], r["details"]["denominators"]), ("consistent", [24]))
        self.assertEqual(run(check="percent_count", count=7, percent="29.2", n_min=25, n_max=30)["status"], "mismatch")

    def test_sum_parts(self):
        self.assertEqual(run(check="sum_parts", parts="33.3;33.3;33.3", total="100.0")["status"], "consistent")
        self.assertEqual(run(check="sum_parts", parts="33.3;33.3;33.3", total="99.0")["status"], "mismatch")
        self.assertEqual(run(check="sum_parts", parts="40;35;30", total="100")["status"], "mismatch")

    def test_n_from_df(self):
        self.assertEqual(run(check="n_from_df", identity="t_independent", df=38, reported_n=40)["status"], "consistent")
        r = run(check="n_from_df", identity="t_independent", df=38, reported_n=60)
        self.assertEqual((r["status"], r["details"]["direction"]), ("mismatch", "implied_below"))
        r = run(check="n_from_df", identity="t_paired", df=29, reported_n=25)
        self.assertEqual(r["details"]["direction"], "implied_above")
        self.assertEqual(run(check="n_from_df", identity="anova_oneway", df=57, groups=3, reported_n=60)["status"], "consistent")
        self.assertEqual(run(check="n_from_df", identity="regression", df=46, predictors=3, reported_n=50)["status"], "consistent")
        self.assertEqual(run(check="n_from_df", identity="mixed", df=46, reported_n=50)["code"], "identity_not_named")


class Input(unittest.TestCase):
    def test_unknown_check_is_not_computable_not_a_crash(self):
        self.assertEqual(run(check="nope")["code"], "bad_input")

    def test_exit_code_and_json(self):
        import json
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            t = os.path.join(d, "t.csv")
            with open(t, "w") as fh:
                fh.write("id,check,mean,n,integer_data\na,grim,3.44,7,yes\n")
            out = os.path.join(d, "o.json")
            p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "..", "scripts", "check_reported_statistics.py"), t, "--json", out],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            with open(out) as fh:
                self.assertEqual(json.load(fh)["counts"]["mismatch"], 1)
            p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "..", "scripts", "check_reported_statistics.py"), os.path.join(d, "missing.csv")],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)

    def test_json_keeps_trailing_zeros(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            t = os.path.join(d, "t.json")
            with open(t, "w") as fh:
                fh.write('[{"id":"a","check":"grim","mean":3.40,"n":5,"integer_data":"yes"}]')
            rows = crs.read_rows(t)
            self.assertEqual(rows[0]["mean"], "3.40")


if __name__ == "__main__":
    unittest.main()
