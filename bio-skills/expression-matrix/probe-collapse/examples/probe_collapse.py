#!/usr/bin/env python3
"""Collapse a probe-level expression table to one row per gene.

Written for Biorouter (Baranzini Lab, UCSF). Needs Python 3.9+, numpy and pandas.

  python3 -I probe_collapse.py --expression probes.csv --annotation annot.csv \
      --probe-col ID --gene-col "Gene Symbol" --scale log --out-dir collapsed
  python3 -I probe_collapse.py --demo

--scale is required: log (values are log-transformed, the usual state of a
processed microarray series) or linear. Methods:
  max-mean   keep, per gene, the probe with the highest mean across samples (default)
  median     per-gene median of its probes' values, sample by sample
  mean       per-gene mean of its probes' values (on a log scale this is a geometric mean)
  sum-split  linear scale only: divide each probe among its genes, then sum per gene
Probes that name more than one gene are dropped unless --multi all (the probe then
counts for every gene it names). Gene fields are split on '///', '//', ';', '|' and ','
and each token must look like a symbol; free text is never scanned for symbols.
Writes gene_matrix.csv, probe_to_gene.csv and report.txt into a new folder. Never overwrites.
"""
import argparse
import os
import re
import sys
import tempfile

import numpy as np
import pandas as pd

SPLIT = re.compile(r"\s*(?:///|//|;|\||,)\s*")
SYMBOL = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,24}$")
PLACEHOLDER = {"", "---", "--", "na", "n/a", "nan", "none", "null", "unknown"}


def read_table(path):
    sep = "\t" if path.endswith((".tsv", ".txt")) else ","
    return pd.read_csv(path, sep=sep, dtype=str, keep_default_na=False)


def parse_genes(field):
    out = []
    for tok in SPLIT.split(str(field).strip()):
        tok = tok.strip()
        if tok.lower() in PLACEHOLDER or not SYMBOL.match(tok):
            continue
        if tok not in out:
            out.append(tok)
    return out


def collapse(expr, ann, probe_col, gene_col, scale, method="max-mean", multi="drop"):
    if scale not in ("log", "linear"):
        raise SystemExit("--scale must be log or linear")
    if method == "sum-split" and scale != "linear":
        raise SystemExit("sum-split adds values, which is only valid on a linear scale; "
                         "on log values use max-mean or median")
    if method not in ("max-mean", "median", "mean", "sum-split"):
        raise SystemExit(f"unknown method {method!r}")
    if expr.index.duplicated().any():
        raise SystemExit("duplicated probe IDs in the expression table: fix before collapsing")
    ann = ann[ann[probe_col].isin(expr.index)].copy()
    ann = ann.drop_duplicates(subset=[probe_col], keep="first")
    ann["genes"] = ann[gene_col].map(parse_genes)
    stats = {"probes": len(expr), "annotated": len(ann)}
    stats["no_gene"] = int((ann["genes"].map(len) == 0).sum()) + (len(expr) - len(ann))
    multi_mask = ann["genes"].map(len) > 1
    stats["multi_gene"] = int(multi_mask.sum())
    ann = ann[ann["genes"].map(len) >= 1]
    if multi == "drop":
        ann = ann[ann["genes"].map(len) == 1]
    rows = [(p, g, len(gs)) for p, gs in zip(ann[probe_col], ann["genes"]) for g in gs]
    pg = pd.DataFrame(rows, columns=["probe", "gene", "genes_on_probe"])
    if pg.empty:
        raise SystemExit("no probe maps to a gene symbol: check the gene column and delimiters")
    x = expr.loc[pg["probe"]].apply(pd.to_numeric, errors="coerce")
    x.index = pg.index  # one row per (probe, gene) pair, addressed by position
    chosen = []
    if method == "max-mean":
        mean = x.mean(axis=1, skipna=True)
        pg["mean"] = mean.values
        best = pg.sort_values(["gene", "mean", "probe"], ascending=[True, False, True]).groupby("gene").head(1)
        out = x.loc[best.index].copy()
        out.index = best["gene"].values
        chosen = best["probe"].tolist()
    else:
        x2 = x.copy()
        x2.index = pg["gene"].values  # rows grouped by gene below
        if method == "median":
            out = x2.groupby(level=0).median()
        elif method == "mean":
            out = x2.groupby(level=0).mean()
        else:
            out = x2.div(pg["genes_on_probe"].values, axis=0).groupby(level=0).sum(min_count=1)
        chosen = pg["probe"].tolist()
    out = out.sort_index()
    stats.update({"genes": len(out), "probes_used": len(set(chosen)), "method": method, "multi": multi, "scale": scale})
    pg["used"] = pg["probe"].isin(set(chosen))
    return out, pg, stats


def guess_scale_warning(expr, scale):
    v = expr.apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    hi = np.nanmax(v)
    if scale == "log" and hi > 100:
        return f"WARNING: scale says log but the largest value is {hi:.1f}; the data may be linear"
    if scale == "linear" and hi < 30:
        return f"WARNING: scale says linear but the largest value is {hi:.1f}; the data may be log2"
    return ""


def run(args):
    if os.path.exists(args.out_dir):
        raise SystemExit(f"{args.out_dir} already exists; this script never overwrites")
    expr = read_table(args.expression)
    expr = expr.set_index(expr.columns[0])
    ann = read_table(args.annotation)
    for c in (args.probe_col, args.gene_col):
        if c not in ann.columns:
            raise SystemExit(f"annotation has no column {c!r}; columns are {list(ann.columns)[:10]}")
    out, pg, stats = collapse(expr, ann, args.probe_col, args.gene_col, args.scale, args.method, args.multi)
    os.makedirs(args.out_dir)
    out.to_csv(os.path.join(args.out_dir, "gene_matrix.csv"))
    pg.to_csv(os.path.join(args.out_dir, "probe_to_gene.csv"), index=False)
    lines = [f"{k}: {v}" for k, v in stats.items()]
    warn = guess_scale_warning(expr, args.scale)
    if warn:
        lines.append(warn)
    with open(os.path.join(args.out_dir, "report.txt"), "x") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def demo():
    with tempfile.TemporaryDirectory() as tmp:
        e = os.path.join(tmp, "e.csv")
        a = os.path.join(tmp, "a.csv")
        pd.DataFrame({
            "ID": ["p1", "p2", "p3", "p4", "p5", "p6"],
            "s1": [5.0, 9.0, 3.0, 7.0, 6.0, 4.0],
            "s2": [5.5, 9.5, 3.5, 7.5, 6.5, 4.5],
        }).to_csv(e, index=False)
        pd.DataFrame({
            "ID": ["p1", "p2", "p3", "p4", "p5", "p6"],
            "Gene Symbol": ["TP53", "TP53", "EGFR /// ERBB2", "BRCA1", "---", "free text mRNA"],
        }).to_csv(a, index=False)
        out_dir = os.path.join(tmp, "out")
        run(argparse.Namespace(expression=e, annotation=a, probe_col="ID", gene_col="Gene Symbol",
                               scale="log", method="max-mean", multi="drop", out_dir=out_dir))
        g = pd.read_csv(os.path.join(out_dir, "gene_matrix.csv"), index_col=0)
        assert list(g.index) == ["BRCA1", "TP53"], list(g.index)
        assert g.loc["TP53", "s1"] == 9.0, "max-mean must keep p2, the higher-mean probe"
        assert "EGFR" not in g.index, "a two-gene probe is dropped by default"
        # multi all keeps both genes of p3
        x = pd.read_csv(e).set_index("ID")
        out, pg, st = collapse(x, pd.read_csv(a), "ID", "Gene Symbol", "log", "max-mean", "all")
        assert {"EGFR", "ERBB2"} <= set(out.index)
        # sum-split on log scale is refused
        try:
            collapse(x, pd.read_csv(a), "ID", "Gene Symbol", "log", "sum-split", "all")
        except SystemExit:
            pass
        else:
            raise AssertionError("sum-split on log scale was not refused")
        # sum-split on linear splits p3 between two genes
        out, pg, st = collapse(x, pd.read_csv(a), "ID", "Gene Symbol", "linear", "sum-split", "all")
        assert abs(out.loc["EGFR", "s1"] - 1.5) < 1e-9 and abs(out.loc["TP53", "s1"] - 14.0) < 1e-9
        # overwrite refused
        try:
            run(argparse.Namespace(expression=e, annotation=a, probe_col="ID", gene_col="Gene Symbol",
                                   scale="log", method="max-mean", multi="drop", out_dir=out_dir))
        except SystemExit:
            pass
        else:
            raise AssertionError("overwrite was not refused")
        print("DEMO PASS")


def main():
    if sys.argv[1:] == ["--demo"]:
        return demo()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--expression", required=True)
    p.add_argument("--annotation", required=True)
    p.add_argument("--probe-col", required=True)
    p.add_argument("--gene-col", required=True)
    p.add_argument("--scale", required=True, choices=["log", "linear"])
    p.add_argument("--method", default="max-mean", choices=["max-mean", "median", "mean", "sum-split"])
    p.add_argument("--multi", default="drop", choices=["drop", "all"])
    p.add_argument("--out-dir", required=True)
    run(p.parse_args())


if __name__ == "__main__":
    main()
