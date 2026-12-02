# PyDESeq2 Usage Guide

## Overview

Bulk RNA-seq differential expression in Python with PyDESeq2. It runs the negative-binomial model, the Wald test for one named contrast and optional shrinkage of a single coefficient. It has no likelihood-ratio test; use R DESeq2 for that.

## Prerequisites

```bash
uv venv --python 3.13 .venv-pydeseq2
uv pip install --python .venv-pydeseq2/bin/python 'pydeseq2==0.5.4' 'anndata==0.13.4'
```

## Quick start

Tell your AI agent what you want to do:
- "Run PyDESeq2 on my count matrix and metadata for treated versus control, adjusting for batch"
- "Check my counts and metadata before fitting: orientation, integers, matching sample ids, design rank"
- "Shrink the fold changes for the treated-versus-control coefficient and keep the unshrunk table too"
- "Why is padj missing for these genes?"
- "I need a likelihood-ratio test across time points" (the agent should route this to R DESeq2)

## What the agent will do

1. Check that counts are raw integers in samples x genes order and that metadata matches.
2. Ask for, or state, the reference level and the contrast direction.
3. Build a full-rank design, fit, and read the warnings.
4. Run the Wald test, keep the full unshrunk table, and shrink only a single-coefficient contrast.
5. Report how many genes received a finite test, and the settings and package versions.

## Tips

- Run `examples/pydeseq2_minimal.py OUTPUT_DIR` once on its invented data to confirm the installed version works before running real data.
- The shrunk fold change is for ranking and plots; testing claims use the unshrunk table.
- Do not describe a PyDESeq2 result as an LRT.
