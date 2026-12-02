#!/usr/bin/env python3
"""Score predicted expression of held-out genes against what was measured.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Needs numpy and pandas, uses no network, writes only --out and --table and
refuses to overwrite them.

Inputs (CSV, first column the cell or spot id, then one column per gene):
  --measured    measured expression, normalised the same way as the prediction
  --predicted   predicted expression for the same ids (more genes than the held-out set is fine)
  --split       split.json from split_genes.py
Optional baseline, which the mapping has to beat to be worth more than label transfer:
  --baseline    predicted values of a plain baseline (same shape rules), or
  --reference-means + --assigned   a table of type means (first column type, then genes) and a
                CSV of id,type; each id then gets its assigned type's mean for the gene

Only genes in the split's held-out list are scored. A held-out gene that is also in the train
list is refused. Per gene it reports cosine similarity and Spearman correlation between measured
and predicted values across ids, plus the fraction of zeros in the measured gene. Imputed values
are model inference: do not run tests for spatially variable genes or differential expression on
them as if they were measured.
Exit status: 0 scored, 1 refused (too few held-out genes, or an overlap with the train list),
2 usage or input error.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HARD_MIN = 3


def cosine(a, b):
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float("nan") if na == 0 or nb == 0 else float(a @ b / (na * nb))


def spearman(a, b):
    if np.std(a) == 0 or np.std(b) == 0:
        return float("nan")
    return float(pd.Series(a).rank().corr(pd.Series(b).rank()))


def per_gene(measured, predicted, genes):
    rows = []
    for g in genes:
        m = measured[g].to_numpy(float)
        p = predicted[g].to_numpy(float)
        rows.append({"gene": g, "cosine": cosine(m, p), "spearman": spearman(m, p),
                     "zero_fraction_measured": float((m == 0).mean())})
    return pd.DataFrame(rows)


def read_table(path):
    df = pd.read_csv(path, index_col=0)
    df.index = df.index.astype(str)
    if df.index.duplicated().any():
        raise ValueError(f"{path} has a repeated id in its first column")
    return df


def summarise(x):
    x = x.dropna()
    if x.empty:
        return None
    return {"median": round(float(x.median()), 3), "q25": round(float(x.quantile(.25)), 3),
            "q75": round(float(x.quantile(.75)), 3), "n": int(len(x))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--measured", required=True)
    ap.add_argument("--predicted", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--baseline")
    ap.add_argument("--reference-means")
    ap.add_argument("--assigned")
    ap.add_argument("--min-test", type=int, default=10)
    ap.add_argument("--out", required=True)
    ap.add_argument("--table", required=True)
    a = ap.parse_args(argv)
    try:
        for o in (a.out, a.table):
            if Path(o).exists():
                print(f"refusing to overwrite {o}", file=sys.stderr)
                return 2
        split = json.loads(Path(a.split).read_text(encoding="utf-8"))
        test, train = list(split["test"]), set(split["train"])
        overlap = sorted(set(test) & train)
        if overlap:
            print(f"refused: {len(overlap)} held-out genes are also in the train list, for example {overlap[:3]}", file=sys.stderr)
            return 1
        need = max(a.min_test, HARD_MIN)
        measured, predicted = read_table(a.measured), read_table(a.predicted)
        genes = [g for g in test if g in measured.columns and g in predicted.columns]
        if len(genes) < need:
            print(f"refused: only {len(genes)} held-out genes are in both tables, at least {need} are needed", file=sys.stderr)
            return 1
        ids = measured.index.intersection(predicted.index)
        if len(ids) < 10:
            print("refused: fewer than 10 ids are shared by the measured and predicted tables", file=sys.stderr)
            return 1
        measured, predicted = measured.loc[ids], predicted.loc[ids]
        base = None
        if a.baseline:
            base = read_table(a.baseline).reindex(ids)
        elif a.reference_means and a.assigned:
            means = pd.read_csv(a.reference_means, index_col=0)
            means.index = means.index.astype(str)
            asg = pd.read_csv(a.assigned, index_col=0).iloc[:, 0].astype(str)
            asg.index = asg.index.astype(str)
            if not set(asg.loc[ids]).issubset(set(means.index)):
                print("refused: an assigned type has no row in the reference means", file=sys.stderr)
                return 1
            base = means.loc[asg.loc[ids].to_numpy()]
            base.index = ids
        elif a.baseline or a.reference_means or a.assigned:
            print("give --baseline, or --reference-means together with --assigned", file=sys.stderr)
            return 2
    except (OSError, ValueError, KeyError, json.JSONDecodeError, pd.errors.ParserError) as e:
        print(f"cannot run: {e}", file=sys.stderr)
        return 2
    tab = per_gene(measured, predicted, genes)
    res = {"held_out_genes_scored": len(genes), "ids": int(len(ids)),
           "cosine": summarise(tab["cosine"]), "spearman": summarise(tab["spearman"])}
    if base is not None:
        bg = [g for g in genes if g in base.columns]
        btab = per_gene(measured, base, bg).set_index("gene")
        tab = tab.merge(btab[["spearman"]].rename(columns={"spearman": "baseline_spearman"}),
                        left_on="gene", right_index=True, how="left")
        both = tab.dropna(subset=["spearman", "baseline_spearman"])
        res["baseline_genes"] = int(len(both))
        res["fraction_genes_beating_baseline"] = (round(float((both["spearman"] > both["baseline_spearman"]).mean()), 3)
                                                  if len(both) else None)
        res["baseline_spearman"] = summarise(both["baseline_spearman"])
    res["note"] = "Imputed values are inference. A high training score is not evidence of generalisation; this table is."
    with open(a.table, "x", encoding="utf-8", newline="") as fh:
        tab.to_csv(fh, index=False)
    with open(a.out, "x", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
