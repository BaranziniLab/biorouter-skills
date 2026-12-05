# Expression Meta-analysis: usage guide

Research use only.

## When to use

Two or more independent cohorts studied the same trait and you want one result per gene with an honest account of disagreement.

## Example prompts

- "Pool the three limma tables and tell me which genes replicate in sign and size."
- "This gene is significant in the meta-analysis but I only see it in one cohort; what is going on?"
- "I have only two cohorts; is a random-effects model sensible?"

## What you need

- One table per cohort with `gene`, `logFC`, `SE` for the same contrast and direction (the output of processed-matrix-limma).
- Python 3.9 or later with numpy, pandas and scipy.

## Typical session

1. List the cohorts found and mark which passed feasibility-gates.
2. Check each cohort's contrast direction and log scale.
3. Run the script on the cohorts that passed.
4. Read heterogeneity, sign agreement and leave-one-out before any p-value.
5. Report cohorts found, passed, pooled, and genes tested.

## Limits

Inverse-variance pooling needs standard errors, not only p-values. With mixed platforms the effect size is not comparable and only direction and rank carry over. The script does not do Stouffer or rank-product combinations, publication-bias tests or meta-regression. Two cohorts can be pooled but not studied for heterogeneity in any reliable way.
