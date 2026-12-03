"""Known-answer tests for numeric_check.py. All numbers are invented and the expected values were
worked by hand. Run from the skill folder:  python3 -I -m unittest discover -s tests
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "numeric_check.py"
sys.path.insert(0, str(HERE.parent / "scripts"))
import numeric_check as nc  # noqa: E402


def one(**kw):
    return nc.run({"checks": [kw]})[0]


class Percent(unittest.TestCase):
    def test_match_and_mismatch(self):
        self.assertEqual(one(id="t1", kind="percent", n=14, N=120, reported=11.7)["status"], "match")
        self.assertEqual(one(id="t1", kind="percent", n=14, N=120, reported=12.0)["status"], "mismatch")

    def test_rounding_edge(self):
        self.assertEqual(one(kind="percent", n=1, N=8, reported=12.5, decimals=1)["status"], "match")
        self.assertEqual(one(kind="percent", n=1, N=3, reported=33, decimals=0)["status"], "match")
        self.assertEqual(one(kind="percent", n=1, N=3, reported=34, decimals=0)["status"], "mismatch")

    def test_bad_inputs_are_not_checked(self):
        self.assertEqual(one(kind="percent", n=5, N=0, reported=1)["status"], "cannot-check")
        self.assertEqual(one(kind="percent", n=9, N=4, reported=1)["status"], "cannot-check")
        self.assertEqual(one(kind="percent", n="x", N=4, reported=1)["status"], "cannot-check")


class Effects(unittest.TestCase):
    # exposed: 30 events, 70 non-events; comparison: 15 and 85.  Risks 0.30 and 0.15.
    base = dict(kind="effect_counts", a=30, b=70, c=15, d=85)

    def test_rr_or_rd(self):
        self.assertEqual(one(measure="RR", reported=2.0, **self.base)["status"], "match")
        self.assertEqual(one(measure="OR", reported=2.43, **self.base)["status"], "match")
        self.assertEqual(one(measure="OR", reported=2.0, **self.base)["status"], "mismatch")
        self.assertEqual(one(measure="RD", reported=0.15, **self.base)["status"], "match")
        self.assertEqual(one(measure="RD", reported=15.0, scale=100, **self.base)["status"], "match")

    def test_an_odds_ratio_reported_as_a_risk_ratio_is_caught(self):
        self.assertEqual(one(measure="RR", reported=2.43, **self.base)["status"], "mismatch")

    def test_undefined_cases(self):
        zero = dict(kind="effect_counts", a=3, b=7, c=0, d=10)
        self.assertEqual(one(measure="RR", reported=1, **zero)["status"], "cannot-check")
        self.assertEqual(one(measure="OR", reported=1, **zero)["status"], "cannot-check")
        self.assertEqual(one(measure="XX", reported=1, **self.base)["status"], "cannot-check")


class Intervals(unittest.TestCase):
    def test_ratio_interval(self):
        self.assertEqual(one(kind="ci_consistent", estimate=2.0, lower=1.1, upper=3.6, scale="ratio", decimals=1)["status"], "match")
        self.assertEqual(one(kind="ci_consistent", estimate=2.0, lower=1.8, upper=6.0, scale="ratio", decimals=1)["status"], "mismatch")

    def test_difference_interval(self):
        self.assertEqual(one(kind="ci_consistent", estimate=-4.2, lower=-6.9, upper=-1.5, scale="difference", decimals=1)["status"], "match")
        self.assertEqual(one(kind="ci_consistent", estimate=-4.2, lower=-6.9, upper=-0.5, scale="difference", decimals=1)["status"], "mismatch")

    def test_estimate_outside_interval(self):
        r = one(kind="ci_consistent", estimate=5.0, lower=1.0, upper=3.0, scale="difference")
        self.assertEqual(r["status"], "mismatch")
        self.assertIn("outside", r["note"])

    def test_bad_scale(self):
        self.assertEqual(one(kind="ci_consistent", estimate=1, lower=0.5, upper=2, scale="log")["status"], "cannot-check")
        self.assertEqual(one(kind="ci_consistent", estimate=-1, lower=-2, upper=-0.5, scale="ratio")["status"], "cannot-check")


class PValues(unittest.TestCase):
    # difference -4.2, 95% CI -6.9 to -1.5: se 1.3776, z -3.049, p 0.0023
    d = dict(kind="p_from_ci", estimate=-4.2, lower=-6.9, upper=-1.5, scale="difference")

    def test_plausible_reported_p(self):
        self.assertEqual(one(reported_p=0.002, **self.d)["status"], "match")
        self.assertEqual(one(reported_p="<0.01", **self.d)["status"], "match")
        self.assertEqual(one(reported_p="<0.001", **self.d)["status"], "mismatch")

    def test_wrong_reported_p(self):
        self.assertEqual(one(reported_p=0.2, **self.d)["status"], "mismatch")
        self.assertEqual(one(reported_p=">0.05", **self.d)["status"], "mismatch")

    def test_interval_crossing_null_against_a_significant_p(self):
        crossing = dict(kind="p_from_ci", estimate=0.4, lower=-0.8, upper=1.6, scale="difference")
        self.assertEqual(one(reported_p=0.01, **crossing)["status"], "mismatch")
        self.assertEqual(one(reported_p=0.5, **crossing)["status"], "match")

    def test_reported_p_on_the_other_side_of_05(self):
        # estimate 1.8 with se 1.0 (interval -0.16 to 3.76) gives z 1.80 and p 0.0719 by the interval; a reported 0.045 is within a factor of two but on the other side of 0.05
        edge = dict(kind="p_from_ci", estimate=1.8, lower=-0.16, upper=3.76, scale="difference")
        self.assertEqual(one(reported_p=0.045, **edge)["status"], "mismatch")
        self.assertEqual(one(reported_p=0.07, **edge)["status"], "match")

    def test_ratio_scale(self):
        # ratio 2.0, CI 1.1 to 3.6: se of log = (ln 3.6 - ln 1.1)/3.92 = 0.3024; z = 2.292; p = 0.0219
        r = dict(kind="p_from_ci", estimate=2.0, lower=1.1, upper=3.6, scale="ratio")
        self.assertEqual(one(reported_p=0.02, **r)["status"], "match")
        self.assertEqual(one(reported_p=0.2, **r)["status"], "mismatch")

    def test_other_confidence_level(self):
        self.assertAlmostEqual(nc.z_for(0.95), 1.95996, places=4)
        self.assertAlmostEqual(nc.z_for(0.90), 1.64485, places=4)


class SumsAndDifferences(unittest.TestCase):
    def test_sum(self):
        self.assertEqual(one(kind="sum", parts=[120, 118], total=238)["status"], "match")
        self.assertEqual(one(kind="sum", parts=[120, 118], total=240)["status"], "mismatch")
        self.assertEqual(one(kind="sum", parts=[33.3, 33.3, 33.3], total=100, decimals=1)["status"], "match")
        self.assertEqual(one(kind="sum", parts=[], total=1)["status"], "cannot-check")

    def test_difference(self):
        self.assertEqual(one(kind="difference", a=130.2, b=134.4, reported=-4.2)["status"], "match")
        self.assertEqual(one(kind="difference", a=130.2, b=134.4, reported=4.2)["status"], "mismatch")


class Command(unittest.TestCase):
    def run_cli(self, doc):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "checks.json"
            p.write_text(doc if isinstance(doc, str) else json.dumps(doc), encoding="utf-8")
            return subprocess.run([sys.executable, "-I", str(SCRIPT), "--file", str(p)], capture_output=True, text=True)

    def test_exit_codes(self):
        ok = {"checks": [{"id": "a", "kind": "percent", "n": 1, "N": 4, "reported": 25.0}]}
        bad = {"checks": [{"id": "a", "kind": "percent", "n": 1, "N": 4, "reported": 30.0}]}
        unk = {"checks": [{"id": "a", "kind": "mystery"}]}
        self.assertEqual(self.run_cli(ok).returncode, 0)
        self.assertEqual(self.run_cli(bad).returncode, 2)
        self.assertEqual(self.run_cli(unk).returncode, 3)
        mixed = {"checks": bad["checks"] + unk["checks"]}
        self.assertEqual(self.run_cli(mixed).returncode, 2)

    def test_unreadable(self):
        self.assertEqual(self.run_cli("not json").returncode, 1)
        self.assertEqual(self.run_cli({"nothing": []}).returncode, 1)

    def test_no_side_effects(self):
        src = SCRIPT.read_text()
        for bad in ("subprocess", "os.system", "socket", "urllib", "requests", "eval(", "exec("):
            self.assertNotIn(bad, src, bad)


if __name__ == "__main__":
    unittest.main()
