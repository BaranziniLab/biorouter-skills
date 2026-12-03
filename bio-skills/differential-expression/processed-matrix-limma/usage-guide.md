# Processed Matrix limma: usage guide

## When to use

You have one public cohort as a processed, log-scale gene matrix (a GEO microarray series, for example) and a trait. You want a per-gene effect, its standard error and an adjusted p-value.

## Example prompts

- "Run limma on this series for tumour versus normal, adjusting for age and sex if they are complete."
- "Is this matrix log-scale? The values go up to 12000."
- "I need the effect and its standard error for each gene so I can pool three cohorts."

## What you need

- `gene_matrix.csv` (genes by samples) from probe-collapse.
- `covariates.csv` from characteristics-to-covariates: `sample`, `trait`, optional `age` and `sex`.
- R with the limma package.

## Typical session

1. Check the ledger from feasibility-gates says usable.
2. State the scale: `--assume-log` for already-logged values, `--log2` for a non-negative linear matrix.
3. Run the script, read the notes it prints (median spread, samples lost), and open the CSV.
4. Keep `gene`, `logFC` and `SE` for each cohort for the pooling step.

## Output columns

`gene`, `logFC` (trait 1 minus 0, or per unit of a continuous trait), `SE` (moderated), `t`, `P.Value`, `adj.P.Val` (BH), `AveExpr`, `n` (samples in the model).

## Limits

Independent samples only. No count data. No batch term beyond what the covariate table carries. One contrast. For several groups or interactions build the design by hand with the metadata-joins guidance and limma's `makeContrasts`.
