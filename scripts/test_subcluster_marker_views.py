"""Tests for single-cell/markers-annotation/scripts/subcluster_marker_views.py, on invented data.

Run: python3 -I scripts/test_subcluster_marker_views.py
Needs anndata, h5py, numpy, pandas, scipy.
"""

import importlib.util
import tempfile
import unittest
from pathlib import Path

import anndata
import h5py
import numpy as np
import pandas as pd
import scipy.sparse as sp

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bio-skills" / "single-cell" / "markers-annotation" / "scripts" / "subcluster_marker_views.py"
spec = importlib.util.spec_from_file_location("subcluster_marker_views", SCRIPT)
mv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mv)


def invented(sparse=False):
    """150 cells: 60 other lineage, 90 'Myeloid' in subclusters m1 (40), m2 (30), m3 (20). Invented genes."""
    rng = np.random.default_rng(7)
    genes = ["LINEAGE", "OTHER", "M1_ONLY", "M2_ONLY", "M3_ONLY", "SHARED_SIB", "NOISE1", "NOISE2", "=EVIL"]
    n = 150
    x = rng.poisson(0.2, size=(n, len(genes))).astype(float)
    obs = pd.DataFrame(index=[f"c{i}" for i in range(n)])
    broad = np.array(["Other"] * 60 + ["Myeloid"] * 90)
    sub = np.array(["na"] * 60 + ["m1"] * 40 + ["m2"] * 30 + ["m3"] * 20)
    x[60:, 0] += 5          # LINEAGE on all myeloid cells
    x[:60, 1] += 5          # OTHER on the other lineage
    x[60:100, 2] += 6       # m1
    x[100:130, 3] += 6      # m2
    x[130:150, 4] += 6      # m3
    x[60:130, 5] += 4       # SHARED_SIB on m1 and m2 only
    x = np.log1p(x)
    obs["broad"] = broad
    obs["sub"] = sub
    matrix = sp.csr_matrix(x) if sparse else x
    return anndata.AnnData(X=matrix, obs=obs, var=pd.DataFrame(index=genes))


class Views(unittest.TestCase):
    def check(self, sparse):
        res = mv.compute_marker_views(invented(sparse), "broad", "Myeloid", "sub", n_genes=3)
        for view in ("local", "global"):
            t = res[view]
            for sc_id, gene in (("m1", "M1_ONLY"), ("m2", "M2_ONLY"), ("m3", "M3_ONLY")):
                top = t[(t["subcluster"] == sc_id)].sort_values("rank").iloc[0]["gene"]
                self.assertEqual(top, gene, (view, sc_id))
        bg = res["background"]
        m1 = bg[bg["subcluster"] == "m1"]["gene"].tolist()
        self.assertIn("LINEAGE", m1)
        self.assertNotIn("OTHER", m1)
        loc = res["local"]
        self.assertNotIn("LINEAGE", loc[loc["subcluster"] == "m1"]["gene"].tolist())
        self.assertEqual(res["metadata"]["cells_per_subcluster"], {"m1": 40, "m2": 30, "m3": 20})
        self.assertEqual(len(res["combined"]), 3)

    def test_dense(self):
        self.check(False)

    def test_sparse(self):
        self.check(True)

    def test_shared_sibling_gene_is_background_not_local(self):
        res = mv.compute_marker_views(invented(), "broad", "Myeloid", "sub", n_genes=10)
        loc = res["local"]
        self.assertNotIn("SHARED_SIB", loc[loc["subcluster"] == "m1"]["gene"].tolist()[:1])
        bg = res["background"]
        self.assertIn("SHARED_SIB", bg[bg["subcluster"] == "m1"]["gene"].tolist())

    def test_scaled_data_refused(self):
        ad = invented()
        ad.X = ad.X - 1.0
        with self.assertRaises(mv.MarkerViewError):
            mv.compute_marker_views(ad, "broad", "Myeloid", "sub")

    def test_bad_inputs_refused(self):
        ad = invented()
        for args in (("nope", "Myeloid", "sub"), ("broad", "Missing", "sub"), ("broad", "Myeloid", "nope")):
            with self.assertRaises(mv.MarkerViewError):
                mv.compute_marker_views(ad, *args)
        with self.assertRaises(mv.MarkerViewError):
            mv.compute_marker_views(ad, "broad", "Myeloid", "sub", n_genes=0)

    def test_single_subcluster_has_empty_local_view(self):
        ad = invented()
        ad.obs.loc[ad.obs["broad"] == "Myeloid", "sub"] = "only"
        res = mv.compute_marker_views(ad, "broad", "Myeloid", "sub")
        self.assertTrue(res["local"].empty)
        self.assertFalse(res["background"].empty)

    def test_whole_object_parent_has_empty_background(self):
        ad = invented()
        ad.obs["broad"] = "Myeloid"
        res = mv.compute_marker_views(ad, "broad", "Myeloid", "sub")
        self.assertTrue(res["background"].empty)


class Files(unittest.TestCase):
    def test_outputs_are_new_files_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = mv.compute_marker_views(invented(), "broad", "Myeloid", "sub", n_genes=3)
            out = Path(tmp) / "out"
            written = mv.write_outputs(res, str(out))
            self.assertEqual(sorted(written), sorted(mv.OUTPUT_NAMES))
            before = (out / "local_markers.csv").read_bytes()
            with self.assertRaises(mv.MarkerViewError):
                mv.write_outputs(res, str(out))
            self.assertEqual(before, (out / "local_markers.csv").read_bytes())

    def test_formula_like_gene_name_is_neutralised(self):
        ad = invented()
        ad.X = np.asarray(ad.X)
        ad.X[60:100, 8] = 6.0
        res = mv.compute_marker_views(ad, "broad", "Myeloid", "sub", n_genes=5)
        with tempfile.TemporaryDirectory() as tmp:
            mv.write_outputs(res, str(Path(tmp) / "o"))
            text = (Path(tmp) / "o" / "local_markers.csv").read_text()
        self.assertIn("'=EVIL", text)
        for line in text.splitlines():
            for cell in line.split(","):
                self.assertFalse(cell.startswith("="), cell)


class Guard(unittest.TestCase):
    def write(self, tmp, name="ok.h5ad"):
        path = Path(tmp) / name
        invented().write_h5ad(path)
        return path

    def test_clean_file_runs_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp)
            out = Path(tmp) / "res"
            rc = mv.main([str(path), "--parent-col", "broad", "--parent-label", "Myeloid",
                          "--subcluster-col", "sub", "--out-dir", str(out), "--n-genes", "3"])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "combined_markers.csv").is_file())

    def test_external_link_file_is_refused_before_reading(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp) / "other.h5"
            with h5py.File(other, "w") as f:
                f.create_dataset("secret", data=np.arange(5))
            path = self.write(tmp, "bad.h5ad")
            with h5py.File(path, "a") as f:
                f["obs"]["linked"] = h5py.ExternalLink(str(other), "/secret")
            out = Path(tmp) / "res"
            rc = mv.main([str(path), "--parent-col", "broad", "--parent-label", "Myeloid",
                          "--subcluster-col", "sub", "--out-dir", str(out)])
            self.assertEqual(rc, 1)
            self.assertFalse(out.exists())
            with self.assertRaises(mv.MarkerViewError):
                mv.load_checked(str(path))

    def test_external_storage_file_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "bytes.bin"
            raw.write_bytes(b"x" * 64)
            path = self.write(tmp, "ext.h5ad")
            with h5py.File(path, "a") as f:
                f.create_dataset("uns_ext", shape=(8,), dtype="i8", external=[(str(raw), 0, 64)])
            with self.assertRaises(mv.MarkerViewError):
                mv.load_checked(str(path))

    def test_wrong_suffix_and_missing_guard_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(mv.MarkerViewError):
                mv.load_checked(str(Path(tmp) / "x.csv"))
            # a copy of the script with no sibling guard folder fails closed
            lone = Path(tmp) / "a" / "b" / "scripts"
            lone.mkdir(parents=True)
            copy = lone / "subcluster_marker_views.py"
            copy.write_text(SCRIPT.read_text())
            spec2 = importlib.util.spec_from_file_location("lone_mv", copy)
            lone_mv = importlib.util.module_from_spec(spec2)
            spec2.loader.exec_module(lone_mv)
            good = self.write(tmp)
            with self.assertRaises(lone_mv.MarkerViewError):
                lone_mv.load_checked(str(good))


if __name__ == "__main__":
    unittest.main()
