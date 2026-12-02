"""Self-tests for convergence_order.py and spectral_check.py, on invented data.

Run: python3 -I scripts/test_numerics_scripts.py   (spectral tests need NumPy and SciPy)
"""
import importlib.util
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
    handle.write(text)
    handle.close()
    return handle.name


class ConvergenceOrder(unittest.TestCase):
    def setUp(self):
        self.mod = load("convergence_order")

    def test_second_order_study_and_richardson(self):
        exact = 2.0
        rows = [(h, exact + 3.0 * h**2) for h in (0.4, 0.2, 0.1, 0.05)]
        res = self.mod.analyse(rows, exact)
        for tri in res["triples"]:
            self.assertAlmostEqual(tri["observed_order"], 2.0, places=9)
            self.assertAlmostEqual(tri["richardson_value"], exact, places=9)
        for p in res["order_from_exact"]:
            self.assertAlmostEqual(p, 2.0, places=9)

    def test_sign_change_is_flagged(self):
        rows = [(0.4, 1.0), (0.2, 1.5), (0.1, 1.2)]
        tri = self.mod.analyse(rows)["triples"][0]
        self.assertNotIn("observed_order", tri)
        self.assertIn("note", tri)

    def test_unequal_ratio_is_flagged(self):
        rows = [(0.4, 1.0), (0.2, 1.2), (0.15, 1.25)]
        self.assertIn("note", self.mod.analyse(rows)["triples"][0])

    def test_rejects_bad_input(self):
        for text in ("0.1,1\n0.2,1.1\n0.3,1.2\n", "0.1,1\n0.05,2\n", "0.2,nan\n0.1,1\n0.05,2\n"):
            path = write(text)
            try:
                with self.assertRaises(SystemExit):
                    self.mod.read_rows(path)
            finally:
                os.unlink(path)


class SpectralCheck(unittest.TestCase):
    def setUp(self):
        try:
            import numpy  # noqa: F401
            import scipy  # noqa: F401
        except ImportError:
            self.skipTest("NumPy and SciPy are not installed")
        self.mod = load("spectral_check")

    def test_tone_and_parseval(self):
        import numpy as np

        fs = 500.0
        t = np.arange(5000) / fs
        x = np.sin(2 * np.pi * 37.0 * t)
        res = self.mod.analyse(x, fs, 0.0)
        self.assertAlmostEqual(res["fft_peak_hz"], 37.0, delta=0.05)
        self.assertAlmostEqual(res["parseval_time_over_frequency"], 1.0, delta=1e-6)
        self.assertEqual(res["nyquist"], 250.0)

    def test_irregular_time_is_warned(self):
        import numpy as np

        t = np.arange(1000) / 100.0
        t[300:] += 0.004
        path = write("\n".join(f"{a},{math.sin(a)}" for a in t))
        try:
            x, fs, spread = self.mod.load(path, None)
        finally:
            os.unlink(path)
        self.assertTrue(self.mod.analyse(x, fs, spread)["irregular_sampling_warning"])

    def test_one_column_needs_fs(self):
        path = write("\n".join(str(i % 7) for i in range(64)))
        try:
            with self.assertRaises(SystemExit):
                self.mod.load(path, None)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
