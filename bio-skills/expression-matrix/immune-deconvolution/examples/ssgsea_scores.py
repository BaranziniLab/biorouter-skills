#!/usr/bin/env python3
"""A small ssGSEA scorer with a two-group comparison per cell type.

Written for Biorouter by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.

Input files (CSV, or TSV when the name ends in .tsv):
  --expression  gene IDs in the first column, one numeric column per sample
  --groups      columns "sample" and "group"
  --gene-sets   columns "gene" and "cell_type"

Output: a new folder (it must not exist) holding scores_wide.csv,
gene_overlap.csv and group_compare.csv. The script reads the three input
files, writes only those three new files, deletes nothing and runs nothing
it reads. Needs numpy, pandas and scipy.

  python3 -I ssgsea_scores.py --demo ./demo_out
  python3 -I ssgsea_scores.py --expression e.csv --groups g.csv \
      --gene-sets s.csv --case treatment --control control --out-dir ./out
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, rankdata

SEP = {".tsv": "\t", ".txt": "\t"}


class InputError(Exception):
    """A problem with the input that the person can fix."""


def read_table(path):
    sep = SEP.get(os.path.splitext(path)[1].lower(), ",")
    try:
        return pd.read_csv(path, sep=sep, dtype=str)
    except FileNotFoundError:
        raise InputError(f"file not found: {path}")


def read_expression(path):
    raw = read_table(path)
    if raw.shape[1] < 3:
        raise InputError("the expression table needs a gene column and at least two samples")
    genes = raw.iloc[:, 0].str.strip()
    if genes.isna().any() or (genes == "").any():
        raise InputError("the expression table has an empty gene ID")
    dup = genes[genes.duplicated()].unique()
    if len(dup):
        raise InputError(
            f"{len(dup)} duplicated gene IDs (first: {dup[0]}); collapse them yourself and say how"
        )
    body = raw.iloc[:, 1:].apply(pd.to_numeric, errors="coerce")
    if body.isna().any().any():
        raise InputError("the expression table has missing or non-numeric values")
    if not np.isfinite(body.to_numpy(dtype=float)).all():
        raise InputError("the expression table has infinite values")
    if raw.columns[1:].duplicated().any():
        raise InputError("the expression table has duplicated sample names")
    body.index = genes.to_numpy()
    return body.astype(float)


def read_groups(path):
    g = read_table(path)
    if not {"sample", "group"} <= set(g.columns):
        raise InputError('the group table needs columns "sample" and "group"')
    g["sample"] = g["sample"].str.strip()
    g["group"] = g["group"].str.strip()
    if g["sample"].duplicated().any():
        raise InputError("a sample appears twice in the group table")
    return g.set_index("sample")["group"]


def read_gene_sets(path, upper):
    s = read_table(path)
    if not {"gene", "cell_type"} <= set(s.columns):
        raise InputError('the gene-set table needs columns "gene" and "cell_type"')
    s["gene"] = s["gene"].str.strip()
    s["cell_type"] = s["cell_type"].str.strip()
    if upper:
        s["gene"] = s["gene"].str.upper()
    sets = {}
    for cell, gene in zip(s["cell_type"], s["gene"]):
        sets.setdefault(cell, []).append(gene)
    return {k: list(dict.fromkeys(v)) for k, v in sets.items()}


def ssgsea_one(values, member_mask, alpha):
    """ssGSEA enrichment of one gene set in one sample (Barbie 2009 style).

    Genes are ordered from highest to lowest expression. The score is the sum,
    over positions, of the weighted fraction of set genes seen so far minus the
    fraction of other genes seen so far. Weights are the gene's rank to the
    power alpha. Only the order of genes matters, so a log transform changes
    nothing.
    """
    ranks = rankdata(values)  # ascending; the highest expression has the top rank
    order = np.argsort(-ranks, kind="stable")
    in_set = member_mask[order]
    if not in_set.any() or in_set.all():
        return float("nan")
    weights = np.where(in_set, ranks[order] ** alpha, 0.0)
    p_hit = np.cumsum(weights) / weights.sum()
    p_miss = np.cumsum(~in_set) / (~in_set).sum()
    return float(np.sum(p_hit - p_miss))


def score_matrix(expr, sets, min_genes, alpha, normalize):
    """Return (scores, overlap) for sets with at least min_genes found genes."""
    gene_pos = {g: i for i, g in enumerate(expr.index)}
    rows, kept = [], {}
    for cell, genes in sets.items():
        found = [g for g in genes if g in gene_pos]
        rows.append({"cell_type": cell, "set_size": len(genes), "genes_found": len(found),
                     "kept": len(found) >= min_genes})
        if len(found) >= min_genes:
            mask = np.zeros(len(expr.index), dtype=bool)
            mask[[gene_pos[g] for g in found]] = True
            kept[cell] = mask
    overlap = pd.DataFrame(rows)
    if not kept:
        raise InputError("no gene set has enough genes in the matrix; check gene IDs and --min-genes")
    scores = pd.DataFrame(
        {cell: [ssgsea_one(expr[s].to_numpy(), mask, alpha) for s in expr.columns]
         for cell, mask in kept.items()},
        index=expr.columns,
    )
    if normalize:  # rescales by the range seen across this cohort, so scores depend on it
        span = scores.max().max() - scores.min().min()
        if span > 0:
            scores = scores / span
    return scores, overlap


def bh(pvals):
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    adj = np.empty(n)
    running = 1.0
    for rank, idx in reversed(list(enumerate(order, start=1))):
        running = min(running, p[idx] * n / rank)
        adj[idx] = running
    return adj


def compare(scores, groups, case, control):
    cases = groups.index[groups == case]
    ctrls = groups.index[groups == control]
    if len(cases) < 2 or len(ctrls) < 2:
        raise InputError(f"need at least 2 samples per group (case {len(cases)}, control {len(ctrls)})")
    out = []
    for cell in scores.columns:
        a, b = scores.loc[cases, cell], scores.loc[ctrls, cell]
        p = mannwhitneyu(a, b, alternative="two-sided").pvalue
        out.append({"cell_type": cell, "n_case": len(a), "n_control": len(b),
                    "median_case": a.median(), "median_control": b.median(),
                    "median_difference": a.median() - b.median(), "p_value": p})
    res = pd.DataFrame(out)
    res["fdr_bh"] = bh(res["p_value"])
    return res.sort_values("p_value").reset_index(drop=True)


def safe_cell(v):
    """Stop a spreadsheet from running a label that starts like a formula."""
    return "'" + v if isinstance(v, str) and v[:1] in "=+-@" else v


def write_new_folder(out_dir, tables):
    if os.path.exists(out_dir):
        raise InputError(f"{out_dir} already exists; choose a new folder (nothing is overwritten)")
    os.makedirs(out_dir)
    for name, df in tables.items():
        df = df.copy()
        for col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].map(safe_cell)
        df.index = [safe_cell(i) if isinstance(i, str) else i for i in df.index]
        df.to_csv(os.path.join(out_dir, name), index=name == "scores_wide.csv", mode="x")


def run(expr, groups, sets, case, control, out_dir, min_genes=3, alpha=0.25, normalize=False):
    missing = sorted(set(expr.columns) ^ set(groups.index))
    if missing:
        raise InputError(f"sample names differ between expression and groups (first: {missing[0]})")
    groups = groups.loc[expr.columns]
    for g in (case, control):
        if g not in set(groups):
            raise InputError(f'group "{g}" is not in the group table')
    scores, overlap = score_matrix(expr, sets, min_genes, alpha, normalize)
    result = compare(scores, groups, case, control)
    write_new_folder(out_dir, {"scores_wide.csv": scores, "gene_overlap.csv": overlap,
                               "group_compare.csv": result})
    return scores, overlap, result


def make_demo(out_dir):
    """Invented data: 200 genes, 16 samples, three invented marker sets.

    The set "invented_T" is raised in the 8 treatment samples. The marker names
    are made up and are not a validated signature.
    """
    rng = np.random.default_rng(7)
    genes = [f"G{i:03d}" for i in range(200)]
    samples = [f"S{i:02d}" for i in range(16)]
    groups = pd.Series(["control"] * 8 + ["treatment"] * 8, index=samples)
    expr = pd.DataFrame(rng.normal(5, 1.5, (200, 16)), index=genes, columns=samples)
    sets = {"invented_T": genes[0:10], "invented_B": genes[10:20], "invented_M": genes[20:30]}
    expr.loc[sets["invented_T"], groups.index[groups == "treatment"]] += 2.0
    os.makedirs(out_dir, exist_ok=False)
    e = expr.copy()
    e.insert(0, "gene", e.index)
    e.to_csv(os.path.join(out_dir, "expr.csv"), index=False)
    groups.rename("group").rename_axis("sample").reset_index().to_csv(
        os.path.join(out_dir, "groups.csv"), index=False)
    pd.DataFrame([(g, c) for c, gs in sets.items() for g in gs], columns=["gene", "cell_type"]).to_csv(
        os.path.join(out_dir, "sets.csv"), index=False)
    return expr, groups, sets


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--expression")
    ap.add_argument("--groups")
    ap.add_argument("--gene-sets")
    ap.add_argument("--case")
    ap.add_argument("--control")
    ap.add_argument("--out-dir")
    ap.add_argument("--min-genes", type=int, default=3)
    ap.add_argument("--alpha", type=float, default=0.25, help="rank weight exponent")
    ap.add_argument("--no-upper", action="store_true", help="keep gene symbol case as written")
    ap.add_argument("--normalize-range", action="store_true",
                    help="divide scores by the cohort range (scores then depend on the samples supplied)")
    ap.add_argument("--demo", metavar="NEW_FOLDER", help="write invented data, score it and check the planted signal")
    a = ap.parse_args(argv)
    try:
        if a.demo:
            expr, groups, sets = make_demo(a.demo)
            _, _, res = run(expr, groups, sets, "treatment", "control", os.path.join(a.demo, "out"))
            print(res.to_string(index=False))
            top = res.iloc[0]
            if top["cell_type"] != "invented_T" or top["fdr_bh"] >= 0.05:
                print("DEMO CHECK FAILED: the planted signal was not recovered", file=sys.stderr)
                return 1
            if (res[res["cell_type"] != "invented_T"]["fdr_bh"] < 0.05).any():
                print("DEMO CHECK FAILED: a null set came out significant", file=sys.stderr)
                return 1
            print("demo check passed: invented_T is higher in treatment, the other sets are not")
            return 0
        need = [a.expression, a.groups, a.gene_sets, a.case, a.control, a.out_dir]
        if not all(need):
            ap.error("give --expression, --groups, --gene-sets, --case, --control and --out-dir (or --demo)")
        expr = read_expression(a.expression)
        upper = not a.no_upper
        if upper:
            expr.index = expr.index.str.upper()
            if expr.index.duplicated().any():
                raise InputError("gene IDs collide after upper-casing; use --no-upper or fix the IDs")
        sets = read_gene_sets(a.gene_sets, upper)
        groups = read_groups(a.groups)
        _, overlap, res = run(expr, groups, sets, a.case, a.control, a.out_dir,
                              a.min_genes, a.alpha, a.normalize_range)
        dropped = overlap[~overlap["kept"]]
        if len(dropped):
            print(f"{len(dropped)} gene sets dropped for too few genes found: "
                  + ", ".join(dropped["cell_type"]), file=sys.stderr)
        print(res.to_string(index=False))
        return 0
    except InputError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except FileExistsError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
