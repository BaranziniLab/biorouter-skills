"""Tests on invented data for subcluster_marker_views.py. Run: python3 -I -m unittest discover tests"""
import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

try:
    import anndata
except ImportError:  # pragma: no cover
    anndata = None

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "subcluster_marker_views.py"
spec = importlib.util.spec_from_file_location("smv", SCRIPT)
smv = importlib.util.module_from_spec(spec)
sys.modules["smv"] = smv
spec.loader.exec_module(smv)


def make(matrix):
    n = matrix.shape[0]
    obs = pd.DataFrame({"parent": ["P"] * (n // 2) + ["Q"] * (n - n // 2), "sub": ["a", "b"] * (n // 4) + ["c"] * (n - n // 2)})
    obs.index = [f"c{i}" for i in range(n)]
    return anndata.AnnData(X=matrix, obs=obs, var=pd.DataFrame(index=[f"g{i}" for i in range(matrix.shape[1])]))


@unittest.skipIf(anndata is None, "anndata not installed")
class ScaleCheck(unittest.TestCase):
    def run_views(self, matrix, **kw):
        return smv.compute_marker_views(make(matrix), "parent", "P", "sub", **kw)

    def test_raw_counts_refused(self):
        rng = np.random.default_rng(0)
        counts = rng.poisson(3, size=(40, 6)).astype(float)
        with self.assertRaises(smv.MarkerViewError):
            self.run_views(counts)

    def test_large_maximum_refused(self):
        m = np.full((40, 6), 0.5)
        m[0, 0] = 25.5
        with self.assertRaises(smv.MarkerViewError):
            self.run_views(m)

    def test_log1p_accepted(self):
        rng = np.random.default_rng(1)
        logged = np.log1p(rng.poisson(3, size=(40, 6)).astype(float))
        logged[::2, 0] += 1.5
        result = self.run_views(logged)
        self.assertIn("local", result)

    def test_negative_refused(self):
        with self.assertRaises(smv.MarkerViewError):
            self.run_views(-np.ones((40, 6)) * 0.5)


if __name__ == "__main__":
    unittest.main()
