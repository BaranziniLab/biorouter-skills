#!/usr/bin/env python3
"""Three marker views per subcluster of one parent population.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF).
Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

The idea of comparing a subcluster three ways comes from the CASSIA project's
subcluster marker sets (Elliot Yixuan Xie and colleagues, MIT licence); this
code is written for Biorouter and shares none of that code.

For every subcluster of a parent population it ranks genes by effect size:

  local       the subcluster against its sibling subclusters
  global      the subcluster against every other cell in the object
  background  the subcluster against cells outside the parent population,
              siblings left out

Ranking uses the fold change of mean expression and the fraction of cells
expressing, never a p-value: clusters were chosen to separate, so their
p-values are descriptive only.

Run:

    python3 -I subcluster_marker_views.py FILE.h5ad --parent-col COL \\
        --parent-label LABEL --subcluster-col COL --out-dir NEWDIR

An .h5ad file is passed through the shared HDF5 guard first
(data-io/scripts/check_hdf5_input.py); the run stops when the guard is
missing or refuses the file. Expression must be log-normalised (log1p).
Needs anndata, numpy, pandas, scipy; makes no network calls.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

VIEWS = ("local", "global", "background")
OUTPUT_NAMES = [f"{v}_markers.csv" for v in VIEWS] + ["combined_markers.csv", "marker_view_metadata.json"]
MAX_LOG1P_VALUE = 20.0
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


class MarkerViewError(Exception):
    """A refusal or invalid input, with a message for the person."""


def _guard_module():
    here = Path(__file__).resolve()
    guard = here.parents[2] / "data-io" / "scripts" / "check_hdf5_input.py"
    if not guard.is_file():
        raise MarkerViewError(
            "the shared HDF5 guard data-io/scripts/check_hdf5_input.py is missing, so the file cannot be checked"
        )
    spec = importlib.util.spec_from_file_location("check_hdf5_input", guard)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_checked(path: str):
    """Read an .h5ad only after the shared guard accepts it."""
    p = Path(path)
    if p.suffix.lower() != ".h5ad":
        raise MarkerViewError("the input must be a .h5ad file")
    code, report = _guard_module().check(str(p))
    if code != 0:
        raise MarkerViewError(f"the HDF5 guard refused {p.name}: {report.get('reason', 'refused')}")
    try:
        import anndata
    except ImportError as exc:
        raise MarkerViewError("anndata is not installed") from exc
    return anndata.read_h5ad(p)


def _dense_or_sparse(matrix):
    return matrix if hasattr(matrix, "tocsr") else np.asarray(matrix)


def _stats(matrix, mask: np.ndarray):
    """Mean of expm1 values, mean of the logged values and fraction expressing, per gene."""
    sub = matrix[mask]
    n = sub.shape[0]
    if hasattr(sub, "tocsr"):
        sub = sub.tocsr()
        logmean = np.asarray(sub.mean(axis=0)).ravel()
        frac = np.asarray((sub > 0).sum(axis=0)).ravel() / n
        lin = sub.copy()
        lin.data = np.expm1(lin.data)
        linmean = np.asarray(lin.mean(axis=0)).ravel()
    else:
        logmean = sub.mean(axis=0)
        frac = (sub > 0).mean(axis=0)
        linmean = np.expm1(sub).mean(axis=0)
    return logmean, linmean, frac


def _rank(matrix, genes, group_mask, ref_mask, min_log2fc, min_pct, n_genes) -> pd.DataFrame:
    if group_mask.sum() == 0 or ref_mask.sum() == 0:
        return pd.DataFrame()
    g_log, g_lin, g_frac = _stats(matrix, group_mask)
    r_log, r_lin, r_frac = _stats(matrix, ref_mask)
    log2fc = np.log2((g_lin + 1e-9) / (r_lin + 1e-9))
    table = pd.DataFrame(
        {
            "gene": genes,
            "avg_log2FC": log2fc,
            "pct.1": g_frac,
            "pct.2": r_frac,
            "mean.1": g_log,
            "mean.2": r_log,
        }
    )
    table = table[(table["avg_log2FC"] >= min_log2fc) & (table["pct.1"] >= min_pct)]
    table = table.sort_values(["avg_log2FC", "pct.1"], ascending=False).head(n_genes)
    table.insert(0, "rank", range(1, len(table) + 1))
    return table.reset_index(drop=True)


def compute_marker_views(
    adata,
    parent_col: str,
    parent_label: str,
    subcluster_col: str,
    n_genes: int = 50,
    min_log2fc: float = 0.25,
    min_pct: float = 0.1,
    layer: str | None = None,
) -> dict:
    """Return per-view tables, a combined table and metadata for one parent population."""
    if n_genes <= 0:
        raise MarkerViewError("n_genes must be positive")
    for col in (parent_col, subcluster_col):
        if col not in adata.obs:
            raise MarkerViewError(f"column {col!r} is not in obs")
    if layer is not None and layer not in adata.layers:
        raise MarkerViewError(f"layer {layer!r} is not in the object")
    matrix = _dense_or_sparse(adata.layers[layer] if layer else adata.X)
    minimum = matrix.min() if not hasattr(matrix, "tocsr") else (matrix.data.min() if matrix.nnz else 0)
    if minimum < 0:
        raise MarkerViewError("the matrix has negative values (scaled data?); use log-normalised expression")
    values = matrix.data if hasattr(matrix, "tocsr") else np.asarray(matrix).ravel()
    if values.size:
        nonzero = values[values != 0]
        if nonzero.size and (np.all(nonzero == np.round(nonzero)) or float(nonzero.max()) > MAX_LOG1P_VALUE):
            raise MarkerViewError(
                "the matrix looks like raw counts (whole numbers only, or a maximum above "
                f"{MAX_LOG1P_VALUE:g}); normalise and log1p-transform it first, or pass --layer naming a log-normalised layer"
            )

    parent = adata.obs[parent_col].astype(str).to_numpy()
    sub = adata.obs[subcluster_col].astype(str).to_numpy()
    parent_mask = parent == str(parent_label)
    if not parent_mask.any():
        raise MarkerViewError(f"no cells have {parent_col} equal to {parent_label!r}")
    subclusters = list(dict.fromkeys(sub[parent_mask]))
    genes = [str(g) for g in adata.var_names]

    tables = {v: [] for v in VIEWS}
    counts = {}
    for sc_id in subclusters:
        target = parent_mask & (sub == sc_id)
        counts[sc_id] = int(target.sum())
        local_ref = parent_mask & ~target
        views = {
            "local": local_ref if len(subclusters) >= 2 else np.zeros_like(target),
            "global": ~target,
            "background": ~parent_mask,
        }
        for view, ref in views.items():
            t = _rank(matrix, genes, target, ref, min_log2fc, min_pct, n_genes)
            if not t.empty:
                t.insert(0, "subcluster", sc_id)
                t.insert(0, "view", view)
                tables[view].append(t)
    out = {v: (pd.concat(tables[v], ignore_index=True) if tables[v] else pd.DataFrame()) for v in VIEWS}

    rows = []
    for sc_id in subclusters:
        row = {"subcluster": sc_id, "n_cells": counts[sc_id]}
        for view in VIEWS:
            t = out[view]
            genes_v = t.loc[t["subcluster"] == sc_id, "gene"].tolist() if not t.empty else []
            row[f"{view}_markers"] = ", ".join(genes_v)
        rows.append(row)
    out["combined"] = pd.DataFrame(rows)
    out["metadata"] = {
        "parent_col": parent_col,
        "parent_label": str(parent_label),
        "subcluster_col": subcluster_col,
        "subclusters": subclusters,
        "cells_per_subcluster": counts,
        "n_parent_cells": int(parent_mask.sum()),
        "n_cells": int(adata.n_obs),
        "n_genes_per_view": n_genes,
        "min_log2fc": min_log2fc,
        "min_pct": min_pct,
        "layer": layer or "X",
        "ranking": "fold change of mean expression, then fraction expressing; no p-values",
    }
    return out


def _safe(value):
    if isinstance(value, str) and value.startswith(FORMULA_STARTS):
        return "'" + value
    return value


def _safe_frame(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    for col in frame.columns:
        if frame[col].dtype == object or pd.api.types.is_string_dtype(frame[col]):
            frame[col] = frame[col].map(_safe)
    return frame


def write_outputs(results: dict, out_dir: str) -> list[str]:
    """Write the files into a folder that holds none of them; never overwrite."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    existing = [n for n in OUTPUT_NAMES if (target / n).exists()]
    if existing:
        raise MarkerViewError(f"refusing to overwrite {', '.join(existing)} in {target.name}")
    written = []
    for view in VIEWS:
        path = target / f"{view}_markers.csv"
        _safe_frame(results[view]).to_csv(path, index=False, mode="x")
        written.append(path.name)
    path = target / "combined_markers.csv"
    _safe_frame(results["combined"]).to_csv(path, index=False, mode="x")
    written.append(path.name)
    path = target / "marker_view_metadata.json"
    with open(path, "x", encoding="utf-8") as handle:
        handle.write(json.dumps(results["metadata"], indent=2) + "\n")
    written.append(path.name)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("file", help="the .h5ad file (checked by the shared HDF5 guard first)")
    parser.add_argument("--parent-col", required=True)
    parser.add_argument("--parent-label", required=True)
    parser.add_argument("--subcluster-col", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--n-genes", type=int, default=50)
    parser.add_argument("--min-log2fc", type=float, default=0.25)
    parser.add_argument("--min-pct", type=float, default=0.1)
    parser.add_argument("--layer", default=None)
    args = parser.parse_args(argv)
    try:
        adata = load_checked(args.file)
        results = compute_marker_views(
            adata, args.parent_col, args.parent_label, args.subcluster_col,
            n_genes=args.n_genes, min_log2fc=args.min_log2fc, min_pct=args.min_pct, layer=args.layer,
        )
        written = write_outputs(results, args.out_dir)
    except MarkerViewError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "written": written, "subclusters": results["metadata"]["subclusters"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
