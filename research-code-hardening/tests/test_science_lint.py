"""Run with: python3 -I -m unittest discover research-code-hardening/tests"""
import subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import science_lint as sl  # noqa: E402


def rules(src):
    return {r for _, r, _ in sl.lint_source(src)}


class ScienceLint(unittest.TestCase):
    def test_each_rule_fires(self):
        cases = {
            "SL01": "x = 1\nif x == 0.1: pass\n",
            "SL02": "import numpy as np\nnp.random.seed(1)\nnp.random.normal()\n",
            "SL03": "import numpy as np\nnp.linalg.inv(a)\n",
            "SL04": "import numpy as np\nnp.prod(norm.pdf(x))\nnp.log(np.sum(np.exp(x)))\n",
            "SL05": "from scipy.optimize import minimize\nr = minimize(f, 0)\n",
            "SL06": "try:\n    f()\nexcept:\n    pass\n",
            "SL07": "import numpy as np\nnp.log(1 + x)\nnp.exp(x) - 1\n",
            "SL08": "df.fillna(0)\n",
        }
        for rule, src in cases.items():
            self.assertIn(rule, rules(src), rule)

    def test_clean_code_has_no_findings(self):
        src = ("import numpy as np\nrng = np.random.default_rng(1)\nx = rng.normal()\n"
               "y = np.linalg.solve(a, b)\nz = np.log1p(x)\n"
               "from scipy.optimize import minimize\nr = minimize(f, 0)\nok = r.success\n")
        self.assertEqual(rules(src), set())

    def test_success_flag_silences_sl05(self):
        self.assertNotIn("SL05", rules("r = minimize(f, 0)\nprint(r.success)\n"))

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPTS / "science_lint.py"), *args], capture_output=True, text=True)

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            bad, good, broken = Path(d, "bad.py"), Path(d, "good.py"), Path(d, "broken.py")
            bad.write_text("df.fillna(0)\n")
            good.write_text("x = 1\n")
            broken.write_text("def (:\n")
            self.assertEqual(self.run_cli(str(good)).returncode, 0)
            self.assertEqual(self.run_cli(str(bad)).returncode, 0)
            self.assertEqual(self.run_cli(str(bad), "--fail-on-findings").returncode, 1)
            self.assertEqual(self.run_cli(str(broken)).returncode, 2)
            self.assertEqual(self.run_cli(str(Path(d, "missing.py"))).returncode, 2)
            self.assertEqual(self.run_cli().returncode, 2)

    def test_empty_folder_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_cli(d).returncode, 2)


if __name__ == "__main__":
    unittest.main()
