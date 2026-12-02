#!/usr/bin/env python3
"""Hold genes out BEFORE any mapping model is trained.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Needs numpy and pandas, uses no network, writes only --out and refuses to
overwrite it.

Input --genes: a CSV with a gene column (the genes measured in the spatial data AND present in the
reference). Optional columns: sparsity (fraction of zeros in the spatial data, 0 to 1) and
is_marker (1 when the gene is a marker of a reference cell type). Genes are grouped by sparsity
tercile and marker status, and the held-out share is drawn inside each group, so the held-out set
is not all easy genes. The split is written to --out as JSON with its seed and settings.

Rules: the held-out set must have at least --min-test genes (default 10, never fewer than 3). If
the gene list is too small for that, the script stops instead of shrinking the set; a mapping
with no held-out genes cannot be validated. Marker selection for training must read the train list
only.
Exit status: 0 written, 1 refused (too few genes), 2 usage or input error.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HARD_MIN = 3


def split(df, frac, seed):
    rng = np.random.default_rng(seed)
    df = df.copy()
    if "sparsity" in df.columns:
        sp = pd.to_numeric(df["sparsity"], errors="coerce")
        if sp.isna().any():
            raise ValueError("the sparsity column has values that are not numbers")
        df["_s"] = pd.qcut(sp.rank(method="first"), 3, labels=False)
    else:
        df["_s"] = 0
    df["_m"] = df["is_marker"].astype(int) if "is_marker" in df.columns else 0
    test = []
    for _, g in df.groupby(["_s", "_m"]):
        names = list(g["gene"])
        rng.shuffle(names)
        k = int(round(len(names) * frac))
        test.extend(names[:k])
    return sorted(test)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--genes", required=True)
    ap.add_argument("--fraction", type=float, default=0.2)
    ap.add_argument("--min-test", type=int, default=10)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        if Path(a.out).exists():
            print(f"refusing to overwrite {a.out}", file=sys.stderr)
            return 2
        if not 0 < a.fraction < 1:
            print("--fraction must be between 0 and 1", file=sys.stderr)
            return 2
        df = pd.read_csv(a.genes)
        if "gene" not in df.columns:
            print("the gene list needs a gene column", file=sys.stderr)
            return 2
        df["gene"] = df["gene"].astype(str)
        if df["gene"].str.upper().duplicated().any():
            print("a gene symbol repeats (compared without regard to case)", file=sys.stderr)
            return 2
        test = split(df, a.fraction, a.seed)
    except (OSError, ValueError, pd.errors.ParserError) as e:
        print(f"cannot run: {e}", file=sys.stderr)
        return 2
    need = max(a.min_test, HARD_MIN)
    if len(test) < need:
        print(f"only {len(test)} genes would be held out, at least {need} are needed: add genes, raise --fraction, "
              "or accept that this mapping cannot be validated", file=sys.stderr)
        return 1
    train = sorted(set(df["gene"]) - set(test))
    rec = {"seed": a.seed, "fraction": a.fraction, "n_train": len(train), "n_test": len(test),
           "train": train, "test": test}
    with open(a.out, "x", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=2)
        fh.write("\n")
    print(f"wrote {a.out}: {len(train)} train genes, {len(test)} held-out genes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
