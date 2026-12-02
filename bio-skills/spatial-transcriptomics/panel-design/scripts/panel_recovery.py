#!/usr/bin/env python3
"""Test how well a gene panel recovers cell types on held-out reference cells.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Needs numpy and pandas only, uses no network, writes only --out and
refuses to overwrite it.

Input --cells: a CSV with one row per reference cell, one column per gene holding ALREADY
normalised expression (for example log1p of counts per 10,000), and one label column.
Reference cells are split into a fit half and a held-out half within each type (seeded). A
nearest-centroid classifier is fitted on the fit half using only the panel genes, and scored on
the held-out half. The same is done for --random-panels random gene sets of the panel's size
drawn from the other columns, so the panel's score has a baseline of equal size.

Reports per-type recall on held-out cells, balanced accuracy, the most confused type pairs, and
where the panel falls among the random panels. Exit status: 0 pass, 1 a type is below
--min-recall or the panel does not beat the median random panel, 2 usage or input error.
Cell types with fewer than --min-cells-per-type cells are listed and left out.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def split_indices(labels, rng):
    fit, held = [], []
    for t in sorted(set(labels)):
        idx = np.flatnonzero(labels == t)
        rng.shuffle(idx)
        h = len(idx) // 2
        held.extend(idx[:h])
        fit.extend(idx[h:])
    return np.array(fit), np.array(held)


def centroid_scores(x, labels, fit, held, cols):
    types = sorted(set(labels[fit]))
    xs = x[:, cols]
    cents = np.vstack([xs[fit][labels[fit] == t].mean(axis=0) for t in types])
    cents = cents - cents.mean(axis=1, keepdims=True)
    q = xs[held] - xs[held].mean(axis=1, keepdims=True)
    cn = np.linalg.norm(cents, axis=1)
    qn = np.linalg.norm(q, axis=1)
    cn[cn == 0] = 1.0
    qn[qn == 0] = 1.0
    sim = (q / qn[:, None]) @ (cents / cn[:, None]).T
    pred = np.array(types)[sim.argmax(axis=1)]
    return pred, types


def balanced_accuracy(truth, pred, types):
    rec = []
    for t in types:
        m = truth == t
        rec.append(float((pred[m] == t).mean()) if m.any() else float("nan"))
    return rec, float(np.nanmean(rec))


def run(df, label_col, panel_genes, n_random, seed, min_cells, min_recall):
    labels_all = df[label_col].astype(str).to_numpy()
    counts = pd.Series(labels_all).value_counts()
    small = sorted(counts[counts < min_cells].index)
    keep = np.isin(labels_all, [t for t in counts.index if t not in small])
    df = df.loc[keep]
    labels = df[label_col].astype(str).to_numpy()
    genes = [c for c in df.columns if c != label_col]
    lower = {g.upper(): g for g in genes}
    missing = [g for g in panel_genes if g.upper() not in lower]
    panel_cols = [genes.index(lower[g.upper()]) for g in panel_genes if g.upper() in lower]
    if len(panel_cols) < 2:
        raise ValueError("fewer than two panel genes are columns of the cell table")
    x = df[genes].to_numpy(dtype=float)
    rng = np.random.default_rng(seed)
    fit, held = split_indices(labels, rng)
    pred, types = centroid_scores(x, labels, fit, held, panel_cols)
    truth = labels[held]
    rec, bal = balanced_accuracy(truth, pred, types)
    confusion = {}
    for t, p in zip(truth, pred):
        if t != p:
            confusion[(t, p)] = confusion.get((t, p), 0) + 1
    top = sorted(confusion.items(), key=lambda kv: -kv[1])[:5]
    others = [i for i in range(len(genes)) if i not in set(panel_cols)]
    rand = []
    k = min(len(panel_cols), len(others))
    for _ in range(n_random):
        cols = list(rng.choice(others, size=k, replace=False)) if k else []
        if len(cols) < 2:
            break
        pr, ty = centroid_scores(x, labels, fit, held, cols)
        rand.append(balanced_accuracy(truth, pr, ty)[1])
    med = float(np.median(rand)) if rand else None
    beat = float(np.mean([bal > r for r in rand])) if rand else None
    failures = []
    for t, r in zip(types, rec):
        if r < min_recall:
            failures.append(f"type {t} held-out recall {r:.2f} is below {min_recall}")
    if med is not None and bal <= med:
        failures.append(f"balanced accuracy {bal:.2f} does not beat the median random panel of the same size ({med:.2f})")
    return {
        "panel_genes_used": len(panel_cols),
        "panel_genes_missing_from_cells": missing,
        "types_left_out_too_few_cells": small,
        "held_out_cells": int(len(held)),
        "per_type_recall": {t: round(r, 3) for t, r in zip(types, rec)},
        "balanced_accuracy": round(bal, 3),
        "random_panels": len(rand),
        "random_median": None if med is None else round(med, 3),
        "fraction_of_random_panels_beaten": None if beat is None else round(beat, 3),
        "most_confused": [{"true": a, "called": b, "cells": n} for (a, b), n in top],
        "failures": failures,
        "passed": not failures,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", required=True)
    ap.add_argument("--label-column", required=True)
    ap.add_argument("--panel", required=True, help="CSV with a gene column")
    ap.add_argument("--random-panels", type=int, default=50)
    ap.add_argument("--min-recall", type=float, default=0.6)
    ap.add_argument("--min-cells-per-type", type=int, default=10)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if a.out and Path(a.out).exists():
            print(f"refusing to overwrite {a.out}", file=sys.stderr)
            return 2
        df = pd.read_csv(a.cells)
        panel = pd.read_csv(a.panel)
        if a.label_column not in df.columns:
            print(f"no column {a.label_column} in the cell table", file=sys.stderr)
            return 2
        if "gene" not in panel.columns:
            print("the panel needs a gene column", file=sys.stderr)
            return 2
        res = run(df, a.label_column, [str(g) for g in panel["gene"]], a.random_panels, a.seed,
                  a.min_cells_per_type, a.min_recall)
    except (OSError, ValueError, pd.errors.ParserError) as e:
        print(f"cannot run: {e}", file=sys.stderr)
        return 2
    text = json.dumps(res, indent=2)
    if a.out:
        with open(a.out, "x", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
