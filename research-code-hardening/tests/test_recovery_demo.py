"""Run with: python3 -I -m unittest discover research-code-hardening/tests"""
import subprocess, sys, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "recovery_demo.py"


def run(*args):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True)


class RecoveryDemo(unittest.TestCase):
    def test_t_interval_passes_and_is_deterministic(self):
        a, b = run("--n", "10", "--reps", "3000", "--seed", "7"), run("--n", "10", "--reps", "3000", "--seed", "7")
        self.assertEqual(a.returncode, 0, a.stdout)
        self.assertEqual(a.stdout, b.stdout)
        self.assertIn("within four Monte Carlo errors", a.stdout)

    def test_normal_quantile_undercovers_at_small_n(self):
        r = run("--n", "5", "--reps", "5000", "--seed", "3")
        self.assertIn("undercovers", r.stdout)

    def test_unsupported_n_and_small_reps_exit_2(self):
        self.assertEqual(run("--n", "7").returncode, 2)
        self.assertEqual(run("--reps", "10").returncode, 2)

    def test_wrong_quantile_fails(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import recovery_demo as rd
        import contextlib, io
        old = dict(rd.T975)
        rd.T975[5] = 1.96  # a mutant: the normal quantile where t is needed
        try:
            sys.argv = ["recovery_demo.py", "--n", "5", "--reps", "5000"]
            with contextlib.redirect_stdout(io.StringIO()):
                rc = rd.main()
        finally:
            rd.T975.clear(); rd.T975.update(old)
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
