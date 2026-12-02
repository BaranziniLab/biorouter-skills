#!/usr/bin/env python3
"""Minimal PyDESeq2 differential-expression run on INVENTED counts.

Written for Biorouter (Baranzini Lab, UCSF). It simulates a small negative-binomial
experiment (12 samples, 2 batches, 300 genes, 30 of them truly up in the treated
group), then runs the checks and the fit that SKILL.md describes: validate the
inputs, fit, test one named contrast with the Wald test, shrink the same single
coefficient, and write the full unshrunk table beside the shrunk one.

Tested with PyDESeq2 0.5.4 (Python 3.11 or newer). Usage:
    python3 pydeseq2_minimal.py OUTPUT_DIR
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pydeseq2.dds import DeseqDataSet
from pydeseq2.default_inference import DefaultInference
from pydeseq2.ds import DeseqStats


def simulate(seed=7, n_genes=300, n_de=30):
    rng = np.random.default_rng(seed)
    samples = [f"s{i:02d}" for i in range(12)]
    metadata = pd.DataFrame(
        {
            "condition": ["control"] * 6 + ["treated"] * 6,
            "batch": ["b1", "b2"] * 6,
        },
        index=samples,
    )
    base = rng.lognormal(mean=4.0, sigma=1.0, size=n_genes)      # mean counts per gene
    depth = rng.uniform(0.7, 1.4, size=len(samples))             # library-size factors
    lfc = np.zeros(n_genes)
    lfc[:n_de] = 1.5                                             # log2 fold change of the first genes
    mu = np.outer(depth, base)
    mu[6:, :] *= 2.0 ** lfc                                      # treated samples are rows 6..11
    dispersion = 0.1
    # Negative binomial with mean mu and variance mu + dispersion * mu^2.
    n = 1.0 / dispersion
    counts = rng.negative_binomial(n, n / (n + mu))
    counts_df = pd.DataFrame(counts, index=samples, columns=[f"g{j:03d}" for j in range(n_genes)])
    return counts_df, metadata


def main(outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    counts_df, metadata = simulate()

    # 1. Input checks: samples x genes, raw non-negative integers, aligned metadata.
    assert counts_df.index.is_unique and counts_df.columns.is_unique
    assert counts_df.index.equals(metadata.index), "metadata rows must match count rows"
    values = counts_df.to_numpy()
    assert (values >= 0).all() and (values == np.floor(values)).all(), "raw integer counts only"
    assert metadata["condition"].notna().all()

    # 2. A prespecified gene prefilter (an example rule, not a universal threshold).
    counts_df = counts_df.loc[:, counts_df.sum(axis=0) >= 10].copy()

    # 3. Reference levels are stated, never left to alphabetical order.
    metadata = metadata.copy()
    metadata["condition"] = pd.Categorical(metadata["condition"], categories=["control", "treated"])
    metadata["batch"] = pd.Categorical(metadata["batch"], categories=["b1", "b2"])

    inference = DefaultInference(n_cpus=1)
    dds = DeseqDataSet(counts=counts_df, metadata=metadata, design="~batch + condition",
                       refit_cooks=True, inference=inference)
    design = dds.obsm["design_matrix"]
    assert np.linalg.matrix_rank(design.to_numpy()) == design.shape[1] < design.shape[0]
    dds.deseq2()
    assert (dds.obs["size_factors"] > 0).all()

    # 4. One named contrast, tested with the Wald test.
    contrast = ["condition", "treated", "control"]   # positive log2FoldChange = higher in treated
    stats = DeseqStats(dds, contrast=contrast, alpha=0.05, inference=inference)
    stats.summary()
    unshrunk = stats.results_df.copy(deep=True)
    unshrunk.to_csv(out / "results_unshrunk.csv")

    # 5. Shrink only if the contrast is exactly one coefficient of the design.
    coeff = "condition[T.treated]"
    vector = np.asarray(dds.contrast(column="condition", baseline="control", group_to_compare="treated"))
    unit = np.zeros(design.shape[1])
    unit[design.columns.get_loc(coeff)] = 1
    assert np.allclose(vector, unit), "contrast is not a single coefficient; do not shrink it"
    stats.lfc_shrink(coeff=coeff)                    # changes log2FoldChange and lfcSE only
    stats.results_df.to_csv(out / "results_shrunk.csv")

    hits = unshrunk.loc[unshrunk["padj"] < 0.05].index
    truly_de = {f"g{j:03d}" for j in range(30)}
    n_found = len(truly_de & set(hits))
    print(f"genes tested with a finite p-value: {int(unshrunk['pvalue'].notna().sum())}")
    print(f"padj < 0.05: {len(hits)} genes, {n_found} of the 30 simulated up-regulated genes")
    print(f"genes with missing padj (kept as missing): {int(unshrunk['padj'].isna().sum())}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
