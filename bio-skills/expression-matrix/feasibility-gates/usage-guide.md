# Feasibility Gates: usage guide

Research use only.

## When to use

Before testing any public cohort for a trait, and before pooling several. It stops cohorts that cannot answer the question and keeps the reason.

## Example prompts

- "Run the usability gates on these five GEO cohorts and give me the ledger."
- "Why was GSE0000 dropped? Show me the fail reason and the thresholds."
- "My smallest class has 6 samples; should I go ahead?"

## What you need

- `gene_matrix.csv`: genes by samples, first column the gene symbol (from probe-collapse).
- `covariates.csv`: columns `sample`, `trait`, and optionally `age` and `sex` (from characteristics-to-covariates).
- Python 3.9 or later with numpy, pandas and scipy.

## Reading a ledger

`usable` is the decision. `fail_reasons` carry a gate code and numbers. `warnings` are things to decide, each with the fraction or p-value behind it. `thresholds_applied` lists every cutoff, so the record stands alone in a methods section. `counts` holds sample and gene numbers at each stage and the covariates that were kept.

## Changing a threshold

Change it only with a reason and write the reason down. A threshold lowered because a cohort failed it is a way of getting a result, not of checking one. Set thresholds before looking at the cohorts.
