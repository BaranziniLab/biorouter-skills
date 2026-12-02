# Bulk Immune Deconvolution - Usage Guide

## Overview

Estimate immune-cell infiltration from a bulk expression matrix and compare groups without over-reading the numbers. The guide helps you choose between enrichment scores and reference deconvolution, check input scale, gene IDs and signature overlap, and report the result so it can be repeated.

## Prerequisites

```bash
pip install pandas numpy scipy
```

For production scoring, install the R package GSVA from Bioconductor and, for fractions, the reference method you chose. Install them yourself; the skill does not install or run anything on its own.

## Quick start

Tell your AI agent what you want to do:
- "Score immune infiltration in my tumour RNA-seq and compare responders with non-responders"
- "Should I use ssGSEA or CIBERSORT for this cohort?"
- "My deconvolution fractions look wrong; check the input scale and the gene overlap"
- "Compare immune signatures between cases and controls and control the false-discovery rate"

## Example prompts

### Choosing a method

> "I have TPM values for 40 tumour biopsies. I want to know whether cytotoxic T-cell signal differs between two treatment arms. Which approach fits, and what must I report?"

> "I need cell fractions that sum to one per sample for a blood cohort. Which reference method fits and what input scale does it need?"

### Checking a result

> "ssGSEA scores for every cell type are almost identical across my samples. What should I check first?"

> "Adding five new samples changed every score in my earlier run. Why?"

### Group tests

> "Run a per-cell-type group comparison with Benjamini-Hochberg control and give me medians and group sizes next to each p-value."

## Try the bundled scorer

```bash
python3 -I examples/ssgsea_scores.py --demo ./demo_out
```

The command writes invented data into a new folder, scores it, and fails loudly if the planted signal is not found. The folder must not exist; the script never overwrites or deletes.

## What a good answer contains

1. The question restated as relative signal, ranking of one cell type, or fraction.
2. The method, its version and the input scale used.
3. The signature source and how many genes of each set were found.
4. The test, the false-discovery control, the effect size and the group sizes.
5. The limits: purity, batch, shared markers and the fact that scores are not percentages.

## Tips

- Keep sample and gene identifiers exact; fix them upstream, not by position.
- Score the whole cohort in one run.
- Treat correlations between cell-type scores as hints.
- Never use these scores for a decision about one patient.

## Related Skills

- normalization: scale and transform the matrix before scoring
- gene-id-mapping: map identifiers and fix renamed symbols before a signature is matched
- metadata-joins: align samples and build the design for covariate-adjusted tests
