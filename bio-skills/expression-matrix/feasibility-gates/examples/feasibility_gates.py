#!/usr/bin/env python3
"""Decide whether one expression cohort is usable for a trait analysis, and say why.

Written for Biorouter (Baranzini Lab, UCSF). Needs Python 3.9+, numpy, pandas, scipy.

  python3 -I feasibility_gates.py --cohort GSE0000 --genes gene_matrix.csv \
      --covariates covariates.csv --out cohort_ledger.json [--trait-type auto]
  python3 -I feasibility_gates.py --demo

Inputs: a genes-by-samples table (first column gene symbol) and a covariate table with
columns sample, trait and optionally age and sex. Writes one JSON ledger record to a new
file. Exit code 0 usable, 3 not usable, 2 invalid input. Anything that cannot be computed
counts as a failure: an unknown never passes. Thresholds are arguments, with defaults that
are stated in the ledger so a later reader sees what was applied.
"""
import argparse
import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd
from scipy import stats

DEFAULTS = {
    "min_genes": 1000,
    "min_samples": 20,
    "min_per_class": 5,
    "rare_class_share_warn": 0.10,
    "max_gene_missing": 0.20,
    "max_sample_missing": 0.05,
    "max_covariate_missing": 0.20,
    "confound_p": 0.01,
}


def evaluate(genes, cov, cfg, trait_type="auto"):
    fails, warns, info = [], [], {}
    # G1 expression data present
    genes = genes.apply(pd.to_numeric, errors="coerce")
    if genes.shape[0] < cfg["min_genes"]:
        fails.append(f"G1_FEW_GENES: {genes.shape[0]} genes, need {cfg['min_genes']}")
    if "trait" not in cov.columns:
        fails.append("G2_NO_TRAIT_COLUMN")
        return fails, warns, info
    # G2 sample alignment
    cov = cov.drop_duplicates(subset="sample").set_index("sample")
    common = [s for s in genes.columns if s in cov.index]
    info["samples_in_expression"] = int(genes.shape[1])
    info["samples_in_covariates"] = int(cov.shape[0])
    info["samples_matched"] = len(common)
    if len(common) < 0.8 * min(genes.shape[1], cov.shape[0]) or not common:
        fails.append(f"G3_SAMPLE_MISMATCH: {len(common)} matched of {genes.shape[1]} expression and {cov.shape[0]} covariate samples")
        return fails, warns, info
    genes, cov = genes[common], cov.loc[common].apply(pd.to_numeric, errors="coerce")
    # G3 trait present and varying
    cov = cov[cov["trait"].notna()]
    genes = genes[cov.index]
    info["samples_with_trait"] = int(len(cov))
    values = sorted(cov["trait"].unique().tolist())
    kind = trait_type
    if kind == "auto":
        kind = "binary" if len(values) == 2 else "continuous"
    if len(values) < 2:
        fails.append("G4_TRAIT_CONSTANT_OR_MISSING")
    elif kind == "binary":
        if len(values) != 2:
            fails.append(f"G4_TRAIT_NOT_BINARY: {len(values)} distinct values")
        else:
            counts = cov["trait"].value_counts()
            info["class_counts"] = {str(k): int(v) for k, v in counts.items()}
            if counts.min() < cfg["min_per_class"]:
                fails.append(f"G5_RARE_CLASS: smallest class has {int(counts.min())}, need {cfg['min_per_class']}")
            elif counts.min() / counts.sum() < cfg["rare_class_share_warn"]:
                warns.append(f"W_RARE_CLASS_SHARE: smallest class is {counts.min() / counts.sum():.1%} of samples")
    else:
        if len(values) < 3:
            fails.append("G4_TRAIT_TOO_FEW_VALUES")
        elif len(values) <= 5 and all(float(v).is_integer() for v in values):
            warns.append("W_TRAIT_MAY_BE_CATEGORICAL: continuous trait with 3 to 5 integer values")
    # G4 missingness in expression
    miss_gene = genes.isna().mean(axis=1)
    genes = genes[miss_gene <= cfg["max_gene_missing"]]
    info["genes_removed_for_missing"] = int((miss_gene > cfg["max_gene_missing"]).sum())
    miss_sample = genes.isna().mean(axis=0)
    keep = miss_sample[miss_sample <= cfg["max_sample_missing"]].index
    info["samples_removed_for_missing"] = int(genes.shape[1] - len(keep))
    genes, cov = genes[keep], cov.loc[keep]
    info["genes_final"], info["samples_final"] = int(genes.shape[0]), int(genes.shape[1])
    if genes.shape[0] < cfg["min_genes"]:
        fails.append(f"G6_FEW_GENES_AFTER_MISSING: {genes.shape[0]} left")
    if genes.shape[1] < cfg["min_samples"]:
        fails.append(f"G7_FEW_SAMPLES: {genes.shape[1]} left, need {cfg['min_samples']}")
    if kind == "binary" and cov["trait"].nunique() == 2:
        counts = cov["trait"].value_counts()
        if counts.min() < cfg["min_per_class"] and not any(f.startswith("G5") for f in fails):
            fails.append(f"G5_RARE_CLASS: after filtering smallest class has {int(counts.min())}")
        info["class_counts_final"] = {str(k): int(v) for k, v in counts.items()}
    # G5 covariates: kept, dropped, never silently imputed
    kept = []
    for c in ("age", "sex"):
        if c not in cov.columns:
            continue
        frac = float(cov[c].isna().mean())
        info[f"{c}_missing_fraction"] = round(frac, 4)
        if cov[c].dropna().nunique() < 2:
            warns.append(f"W_{c.upper()}_DROPPED: constant or empty")
        elif frac > cfg["max_covariate_missing"]:
            warns.append(f"W_{c.upper()}_DROPPED: {frac:.0%} missing, above {cfg['max_covariate_missing']:.0%}; not imputed")
        else:
            kept.append(c)
            if frac > 0:
                warns.append(f"W_{c.upper()}_NEEDS_DECISION: {frac:.0%} missing; complete-case or imputation, record which")
    info["covariates_kept"] = kept
    # G6 confounding of trait with kept covariates (warning only)
    if "trait" in cov.columns and cov["trait"].nunique() >= 2:
        for c in kept:
            sub = cov[["trait", c]].dropna()
            try:
                if sub["trait"].nunique() == 2 and sub[c].nunique() == 2:
                    p = stats.fisher_exact(pd.crosstab(sub["trait"], sub[c]))[1]
                elif sub["trait"].nunique() == 2:
                    a, b = [g[c].values for _, g in sub.groupby("trait")]
                    p = stats.mannwhitneyu(a, b).pvalue
                else:
                    p = stats.spearmanr(sub["trait"], sub[c]).pvalue
                info[f"trait_vs_{c}_p"] = float(p)
                if p < cfg["confound_p"]:
                    warns.append(f"W_TRAIT_CONFOUNDED_WITH_{c.upper()}: p = {p:.3g}; adjust or stratify")
            except Exception as exc:  # unknown never passes silently
                warns.append(f"W_CONFOUND_CHECK_FAILED_{c.upper()}: {type(exc).__name__}")
    return fails, warns, info


def run(args):
    if os.path.exists(args.out):
        raise SystemExit(f"{args.out} already exists; this script never overwrites")
    cfg = dict(DEFAULTS)
    for k in DEFAULTS:
        v = getattr(args, k, None)
        if v is not None:
            cfg[k] = v
    try:
        g = pd.read_csv(args.genes, index_col=0)
        c = pd.read_csv(args.covariates)
        if "sample" not in c.columns:
            raise ValueError("covariates need a 'sample' column")
        fails, warns, info = evaluate(g, c, cfg, args.trait_type)
    except Exception as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    record = {"cohort": args.cohort, "usable": not fails, "fail_reasons": fails, "warnings": warns,
              "thresholds_applied": cfg, "trait_type": args.trait_type, "counts": info,
              "note": "Research gate on data availability and balance. Usable does not mean the result is valid."}
    with open(args.out, "x") as fh:
        json.dump(record, fh, indent=2)
    print(json.dumps({k: record[k] for k in ("cohort", "usable", "fail_reasons", "warnings")}, indent=2))
    return 0 if record["usable"] else 3


def _synthetic(n=30, genes=1500, seed=3, trait_split=15, miss=0.0):
    rng = np.random.default_rng(seed)
    samples = [f"S{i}" for i in range(n)]
    g = pd.DataFrame(rng.normal(8, 1, (genes, n)), index=[f"G{i}" for i in range(genes)], columns=samples)
    if miss:
        g = g.mask(rng.random(g.shape) < miss)
    trait = [1] * trait_split + [0] * (n - trait_split)
    cov = pd.DataFrame({"sample": samples, "trait": trait,
                        "age": rng.normal(60, 8, n).round(), "sex": rng.integers(0, 2, n).astype(float)})
    return g, cov


def demo():
    cfg = dict(DEFAULTS)
    g, cov = _synthetic()
    f, w, _ = evaluate(g, cov, cfg)
    assert not f, f
    g, cov = _synthetic(trait_split=2)
    f, _, _ = evaluate(g, cov, cfg)
    assert any(x.startswith("G5") for x in f), "a class of 2 must fail"
    g, cov = _synthetic(genes=300)
    f, _, _ = evaluate(g, cov, cfg)
    assert any(x.startswith("G1") for x in f), "300 genes must fail"
    g, cov = _synthetic()
    cov["trait"] = 1
    f, _, _ = evaluate(g, cov, cfg)
    assert any(x.startswith("G4") for x in f), "constant trait must fail"
    g, cov = _synthetic()
    cov["sex"] = (cov["trait"]).astype(float)
    _, w, _ = evaluate(g, cov, cfg)
    assert any("CONFOUNDED_WITH_SEX" in x for x in w), "sex equal to trait must warn"
    g, cov = _synthetic()
    cov.loc[:20, "age"] = np.nan
    _, w, i = evaluate(g, cov, cfg)
    assert "age" not in i["covariates_kept"] and any("AGE_DROPPED" in x for x in w)
    g, cov = _synthetic()
    cov["sample"] = [f"X{i}" for i in range(len(cov))]
    f, _, _ = evaluate(g, cov, cfg)
    assert any(x.startswith("G3") for x in f), "unmatched samples must fail"
    with tempfile.TemporaryDirectory() as tmp:
        g, cov = _synthetic()
        gp, cp, op = (os.path.join(tmp, n) for n in ("g.csv", "c.csv", "o.json"))
        g.to_csv(gp)
        cov.to_csv(cp, index=False)
        ns = argparse.Namespace(cohort="DEMO", genes=gp, covariates=cp, out=op, trait_type="auto",
                                **{k: None for k in DEFAULTS})
        assert run(ns) == 0
        assert json.load(open(op))["usable"] is True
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
    p.add_argument("--cohort", required=True)
    p.add_argument("--genes", required=True)
    p.add_argument("--covariates", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--trait-type", default="auto", choices=["auto", "binary", "continuous"])
    for k, v in DEFAULTS.items():
        p.add_argument("--" + k.replace("_", "-"), dest=k, type=type(v), default=None)
    sys.exit(run(p.parse_args()))


if __name__ == "__main__":
    main()
