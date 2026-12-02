"""Run with: python3 -I -m unittest discover code-modernization/tests"""
import subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "parity_table.py"


def run(a, b, *args, equiv=None):
    with tempfile.TemporaryDirectory() as d:
        pa, pb = Path(d, "a.csv"), Path(d, "b.csv")
        pa.write_text("quantity,value\n" + a, encoding="utf-8")
        pb.write_text("quantity,value\n" + b, encoding="utf-8")
        extra = list(args)
        if equiv is not None:
            pe = Path(d, "e.csv")
            pe.write_text("quantity,reason\n" + equiv, encoding="utf-8")
            extra += ["--equivalent", str(pe)]
        r = subprocess.run([sys.executable, "-I", str(SCRIPT), str(pa), str(pb), *extra], capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr


class ParityTable(unittest.TestCase):
    def test_exact_and_numerical_pass(self):
        rc, out, _ = run("n:obs,100\ncoef:x,1.5\nse:x,0.2\n", "n:obs,100\ncoef:x,1.5000000001\nse:x,0.2\n")
        self.assertEqual(rc, 0)
        self.assertIn("NUMERICAL", out)

    def test_count_mismatch_is_discrepant(self):
        rc, out, _ = run("n:obs,100\n", "n:obs,101\n")
        self.assertEqual(rc, 1)
        self.assertIn("DISCREPANT", out)

    def test_p_value_straddling_threshold_is_discrepant(self):
        rc, out, _ = run("n:obs,5\np:x,0.0499\n", "n:obs,5\np:x,0.0501\n", "--rtol-p", "0.01")
        self.assertEqual(rc, 1)
        self.assertIn("straddles", out)
        self.assertIn("DISCREPANT", out)

    def test_p_value_straddle_not_excused_by_equivalence(self):
        rc, out, _ = run("n:obs,5\np:x,0.0499\n", "n:obs,5\np:x,0.0501\n", equiv="p:x,rounding convention\n")
        self.assertEqual(rc, 1)
        self.assertNotIn("EQUIVALENT", out)

    def test_tolerance_above_one_percent_refused(self):
        for flag, val in (("--rtol-coef", "0.05"), ("--equivalent-rtol", "0.02"), ("--atol", "1e-3")):
            rc, _, err = run("n:obs,1\n", "n:obs,1\n", flag, val)
            self.assertEqual(rc, 2, flag)
            self.assertIn("refused", err)

    def test_count_missing_on_both_sides_is_discrepant(self):
        rc, out, _ = run("n:obs,.\n", "n:obs,NA\n")
        self.assertEqual(rc, 1)
        self.assertIn("missing on both sides", out)

    def test_no_shared_quantity_exits_2(self):
        rc, _, err = run("n:a,1\n", "n:b,1\n")
        self.assertEqual(rc, 2)
        self.assertIn("share no quantity", err)

    def test_no_n_row_exits_2(self):
        rc, _, err = run("coef:x,1\n", "coef:x,1\n")
        self.assertEqual(rc, 2)
        self.assertIn("n: row", err)

    def test_equivalence_capped_by_equivalent_rtol(self):
        a, b = "n:obs,5\ncoef:x,1.000\n", "n:obs,5\ncoef:x,1.005\n"
        rc, out, _ = run(a, b, equiv="coef:x,different degrees of freedom convention\n")
        self.assertEqual(rc, 0)
        self.assertIn("EQUIVALENT", out)
        rc, out, _ = run(a, b, "--equivalent-rtol", "0.001", equiv="coef:x,different degrees of freedom convention\n")
        self.assertEqual(rc, 1)
        self.assertIn("DISCREPANT", out)

    def test_equivalence_needs_reason(self):
        rc, _, err = run("n:obs,1\ncoef:x,1\n", "n:obs,1\ncoef:x,1\n", equiv="coef:x,\n")
        self.assertEqual(rc, 2)

    def test_one_sided_fails(self):
        rc, out, _ = run("n:obs,1\ncoef:x,1\n", "n:obs,1\n")
        self.assertEqual(rc, 1)
        self.assertIn("ONE-SIDED", out)


if __name__ == "__main__":
    unittest.main()
