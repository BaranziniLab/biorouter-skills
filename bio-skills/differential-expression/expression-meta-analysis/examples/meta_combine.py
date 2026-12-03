#!/usr/bin/env python3
"""Combine per-cohort gene effects (logFC and SE) into one estimate per gene.

Written for Biorouter (Baranzini Lab, UCSF). Needs Python 3.9+, numpy, pandas, scipy.

  python3 -I meta_combine.py --out meta.csv cohortA=limmaA.csv cohortB=limmaB.csv cohortC=limmaC.csv
  python3 -I meta_combine.py --demo

Each input CSV needs columns gene, logFC and SE (the output of processed_limma.R has them).
The effects must be in the same direction and unit in every cohort: the same contrast, the
same log scale. Per gene the script reports: number of cohorts k, the fixed-effect
inverse-variance estimate, the DerSimonian-Laird random-effects estimate, Cochran Q and its
p-value, I-squared, tau-squared, a Knapp-Hartung p-value (t with k-1 df, the variance factor
never below 1), the number of cohorts agreeing in sign with the pooled estimate, the largest
random-effects p after dropping each cohort in turn (leave-one-out), and BH-adjusted p-values
across genes. Genes seen in fewer than --min-cohorts cohorts are left out and counted.
The output file must not exist.
"""
import argparse
import os
import sys
import tempfile

import numpy as np
import pandas as pd
from scipy import stats


def bh(p):
    p = np.asarray(p, dtype=float)
    out = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    q = p[ok]
    order = np.argsort(q)
    ranked = q[order] * len(q) / (np.arange(len(q)) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    res = np.empty_like(q)
    res[order] = np.minimum(ranked, 1.0)
    out[ok] = res
    return out


def pool(y, se):
    """y, se: 1-D arrays for one gene across cohorts. Returns a dict of statistics."""
    k = len(y)
    w = 1.0 / se**2
    mu_f = np.sum(w * y) / np.sum(w)
    se_f = np.sqrt(1.0 / np.sum(w))
    q = float(np.sum(w * (y - mu_f) ** 2))
    df = k - 1
    c = np.sum(w) - np.sum(w**2) / np.sum(w)
    tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
    wr = 1.0 / (se**2 + tau2)
    mu_r = np.sum(wr * y) / np.sum(wr)
    se_r = np.sqrt(1.0 / np.sum(wr))
    p_r = 2 * stats.norm.sf(abs(mu_r / se_r))
    qh = max(1.0, float(np.sum(wr * (y - mu_r) ** 2) / df))
    se_hk = np.sqrt(qh / np.sum(wr))
    p_hk = 2 * stats.t.sf(abs(mu_r / se_hk), df)
    return dict(k=k, fixed=mu_f, fixed_se=se_f, fixed_p=2 * stats.norm.sf(abs(mu_f / se_f)),
                random=mu_r, random_se=se_r, random_p=p_r, hk_p=p_hk,
                Q=q, Q_p=float(stats.chi2.sf(q, df)), tau2=tau2,
                I2=max(0.0, (q - df) / q) if q > 0 else 0.0,
                same_sign=int(np.sum(np.sign(y) == np.sign(mu_r))))


def combine(tables, min_cohorts=2):
    names = list(tables)
    if len(names) < 2:
        raise SystemExit("need at least two cohorts")
    long = []
    for n, t in tables.items():
        for c in ("gene", "logFC", "SE"):
            if c not in t.columns:
                raise SystemExit(f"{n}: missing column {c}")
        t = t[["gene", "logFC", "SE"]].copy()
        t = t[np.isfinite(t["logFC"]) & np.isfinite(t["SE"]) & (t["SE"] > 0)]
        if t["gene"].duplicated().any():
            raise SystemExit(f"{n}: duplicated genes; collapse probes first")
        t["cohort"] = n
        long.append(t)
    long = pd.concat(long)
    rows, dropped = [], 0
    for gene, g in long.groupby("gene", sort=True):
        if len(g) < min_cohorts:
            dropped += 1
            continue
        y, se = g["logFC"].to_numpy(float), g["SE"].to_numpy(float)
        r = pool(y, se)
        if len(g) > 2:
            loo = [pool(np.delete(y, i), np.delete(se, i))["random_p"] for i in range(len(g))]
            r["loo_max_random_p"] = float(max(loo))
        else:
            r["loo_max_random_p"] = np.nan
        r["gene"] = gene
        r["cohorts"] = ";".join(g["cohort"])
        rows.append(r)
    out = pd.DataFrame(rows)
    if out.empty:
        raise SystemExit("no gene is present in enough cohorts: check gene symbols")
    out["random_adj_p"] = bh(out["random_p"])
    out["hk_adj_p"] = bh(out["hk_p"])
    cols = ["gene", "k", "cohorts", "fixed", "fixed_se", "fixed_p", "random", "random_se", "random_p",
            "random_adj_p", "hk_p", "hk_adj_p", "Q", "Q_p", "I2", "tau2", "same_sign", "loo_max_random_p"]
    return out[cols], dropped


def run(args):
    if os.path.exists(args.out):
        raise SystemExit(f"{args.out} already exists; this script never overwrites")
    tables = {}
    for spec in args.cohort_files:
        if "=" not in spec:
            raise SystemExit(f"{spec!r}: write each input as name=file.csv")
        name, path = spec.split("=", 1)
        tables[name] = pd.read_csv(path)
    out, dropped = combine(tables, args.min_cohorts)
    out.to_csv(args.out, index=False)
    print(f"{len(out)} genes pooled from {len(tables)} cohorts; {dropped} genes seen in fewer than {args.min_cohorts} cohorts left out")
    print(f"{int((out['random_adj_p'] < 0.05).sum())} genes with random-effects BH-adjusted p < 0.05")


def demo():
    rng = np.random.default_rng(5)
    genes = [f"G{i:03d}" for i in range(200)]
    true = np.zeros(200)
    true[:10] = 1.0                    # consistent effect in every cohort
    het = np.zeros(200)
    het[10:15] = [2.0, -2.0, 2.0, -2.0, 2.0]  # opposite effect in alternating cohorts (heterogeneous)
    tabs = {}
    for ci, name in enumerate(["A", "B", "C", "D"]):
        se = rng.uniform(0.15, 0.3, 200)
        eff = true + het * (1 if ci % 2 == 0 else -1)
        tabs[name] = pd.DataFrame({"gene": genes, "logFC": eff + rng.normal(0, se), "SE": se})
    # one cohort lacks a gene
    tabs["D"] = tabs["D"].iloc[1:]
    out, dropped = combine(tabs, 2)
    o = out.set_index("gene")
    assert (o.loc[genes[1:10], "random_adj_p"] < 0.01).all(), "consistent effects must be found"
    assert (o.loc[genes[1:10], "I2"] < 0.6).all()
    assert (o.loc[genes[10:15], "I2"] > 0.9).all(), "opposite effects must show high I-squared"
    assert (o.loc[genes[10:15], "same_sign"] <= 2).all()
    assert (o.loc[genes[15:], "random_adj_p"] < 0.05).sum() <= 5, "null genes must stay mostly null"
    assert o.loc["G000", "k"] == 3 and dropped == 0
    # fixed effect on a hand-checkable case
    r = pool(np.array([1.0, 3.0]), np.array([1.0, 1.0]))
    assert abs(r["fixed"] - 2.0) < 1e-12 and abs(r["Q"] - 2.0) < 1e-12 and r["same_sign"] == 2
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for n, t in tabs.items():
            p = os.path.join(tmp, n + ".csv")
            t.to_csv(p, index=False)
            paths.append(f"{n}={p}")
        ns = argparse.Namespace(out=os.path.join(tmp, "meta.csv"), cohort_files=paths, min_cohorts=2)
        run(ns)
        try:
            run(ns)
        except SystemExit:
            pass
        else:
            raise AssertionError("overwrite was not refused")
    print("DEMO PASS")


def main():
    if sys.argv[1:] == ["--demo"]:
        return demo()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--min-cohorts", type=int, default=2)
    p.add_argument("cohort_files", nargs="+")
    run(p.parse_args())


if __name__ == "__main__":
    main()
