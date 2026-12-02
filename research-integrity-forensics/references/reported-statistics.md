# The numbers track: recompute what a paper reports

**The model transcribes; a script computes.** Reading a table and copying a value is something a model can do. Doing arithmetic and comparing is something it does badly and a script does exactly. So the model's job here is to copy each reported value, with its location, into `reported_values.csv`, and `scripts/check_reported_statistics.py` does the rest.

```
python3 -I scripts/check_reported_statistics.py reported_values.csv --json results/stats.json
```

Each row gets one status. `consistent`: the reported values agree with the recomputation, allowing for rounding. `mismatch`: they cannot agree whatever the rounding. `not_computable`: the check cannot be run, and the reason is a closed code. No procedure runs past its preconditions. A mismatch is an inconsistency to look at against the source. It is not a finding of error and it says nothing about why.

## Transcribing

Copy the number exactly as printed, as text, with its trailing zeros (`3.40`, not `3.4`). The script reads the number of decimals from what you wrote, and rounding allowance follows from it. In JSON, write numbers as strings. Put the page, table or figure in `location` and give each row an `id`. Do not correct, round or convert a value while copying. Do not copy values you cannot read clearly: leave the row out and say so in the manifest.

`python3 -I scripts/check_reported_statistics.py --template` prints the CSV header, and `--list-checks` prints the checks. Leave unused cells empty.

## The checks

| check | needs | what it asks |
|---|---|---|
| `grim` | mean, n, `integer_data=yes` (and `items`) | does some whole-number sum k give k/n rounding to the mean |
| `grimmer` | mean, SD, n, `integer_data=yes` | do the parity and spread conditions hold for some sum that fits the mean |
| `sprite` | mean, SD, n, min, max, `integer_data=yes` | does a whole-number dataset exist with these summaries |
| `percent_count` | count, percent, denominator (or `n_min` and `n_max`) | does count/N round to the percent |
| `sum_parts` | `parts` separated by semicolons, `total` | do the parts add to the total within rounding |
| `p_from_stat` | `stat` (t, F, chi2, z), `value`, `df1` (and `df2`), `p`, optional `tails` | the p implied by the statistic, against the reported p |
| `p_from_estimate_ci` | `est`, `lo`, `hi`, `kind`, `p`, optional `level`, `df` | the p implied by an estimate and its interval |
| `ci_symmetry` | `est`, `lo`, `hi`, `kind` | is the estimate at the midpoint of its interval, on the log scale for ratios |
| `sd_se_ci` | sd, se, n, or mean, se, lo, hi, or sd, lo, hi, n | do SD, SE and the interval agree for a mean |
| `n_from_df` | `identity`, `df`, `reported_n` | does the reported N match the N implied by the df |

## Preconditions that stop a check

- **GRIM** works only when the data can take whole-number values only (counts, ratings on a whole-number scale) and the number of values is small enough that not every mean is reachable: n times the number of items must be below 10 to the power of the reported decimals. With two decimals and n = 120, every two-decimal mean is reachable, so the check says `granularity_too_fine`. A scale built from several items multiplies n by the item count. If the methods do not say the data are whole numbers, the check says `data_not_declared_integer`. Set `integer_data=yes` only after reading the methods. Means of means, means of weighted or imputed data, and means of fractional values are out.
- **GRIMMER** adds the SD. For whole-number data with sum k, the sum of squares is a whole number with the same parity as k, and it cannot be below the value the most even spread gives. The script checks exactly those conditions for every sum that fits the mean. It proves a mismatch when none holds, and it reports `consistent` only as "the necessary conditions hold". It is not a proof that data exist. For that, run `sprite`.
- **SPRITE** builds a dataset. It first proves impossibility when the SD lies outside what the range allows. Otherwise it searches with a fixed seed and a move budget. If it finds a dataset it prints the counts, after recomputing the dataset's mean and SD exactly and confirming that they round to the printed values. If it does not find one, the result is `not_computable` with `search_exhausted`, which does not show that none exists.
- **p from a statistic** is recomputed from the test statistic and its df, over the rounding interval of the statistic. For t and z both tails are shown. If the paper does not say one-tailed, a match only as one-tailed is reported as consistent with a note, because that is something to look at. F and chi-square are upper-tail only. A df that is not a whole number, or that comes from a Welch, mixed-model, weighted, imputed, robust or clustered analysis, gives `not_computable`: the p cannot be recomputed from what is in the table. Reported p can be `0.034`, `<.001`, `>0.05`, and an `ns` gives `p_not_numeric`.
- **p from an estimate and interval** uses the normal approximation: se = (ln upper minus ln lower) / (2 x 1.96) for a ratio, and z = ln(estimate) / se. For a difference the same on the natural scale. Give `df` to use a t critical value. The rounding of all three numbers is allowed for, so a 95% interval printed to two decimals gives a range of p, not one value. Altman and Bland (BMJ 2011;343:d2304) give the method.
- **CI symmetry**: on the log scale for OR, RR and HR (`kind` ratio), on the natural scale for a difference. A published interval from a Wald model is symmetric on that scale up to rounding. An interval from a profile likelihood, an exact method or a bootstrap need not be, so a mismatch here is a question about method before it is anything else.
- **SD, SE and interval**: SE = SD / sqrt(n); a 95% interval for a mean is the mean plus or minus the t critical value times SE (normal if n is not given or you say `dist=z`); the SD follows from the interval width and n. The check runs every relation your row has the inputs for.
- **N from df**: `t_independent` N = df + 2, `t_paired` and `t_one_sample` N = df + 1, `correlation` N = df + 2, `anova_oneway` N = df + groups, `regression` N = df + predictors + 1. Another identity is `identity_not_named`. If the df implies fewer people than were reported, missing data or exclusions can explain it, so treat it as a question. If the df implies more people than were reported, nothing explains it.

## What each result is worth

A GRIM or GRIMMER failure on data you have confirmed are whole numbers is a strong, checkable inconsistency, and most often a typing error, a wrong n, or a mean computed on something other than the stated sample. Check the table's n against the text before you write it up. A p that disagrees with its statistic is most often a transcription slip in the paper, a one-tailed test, or a statistic reported before a later correction. A single mismatch is Level 1. See `evidence-grading.md`.

## Methods and where they come from

Written from the primary papers, not from any tool:

- GRIM: Brown NJL, Heathers JAJ (2017). The GRIM test: a simple technique detects numerous anomalies in the reporting of results in psychology. Social Psychological and Personality Science 8(4):363-369.
- GRIMMER: Anaya J (2016). The GRIMMER test: a method for testing the validity of reported measures of variability. PeerJ Preprints 4:e2400v1.
- SPRITE: Heathers JAJ, Anaya J, van der Zee T, Brown NJL (2018). Recovering data from summary statistics: Sample Parameter Reconstruction via Iterative TEchniques. PeerJ Preprints 6:e26968v1.
- Recomputing p from a statistic as a consistency check: the idea of statcheck (Nuijten MB, Hartgerink CHJ, van Assen MALM, Epskamp S, Wicherts JM (2016). The prevalence of statistical reporting errors in psychology (1985-2013). Behavior Research Methods 48:1205-1226). The statcheck program is GPL-licensed and is not included here; it can be installed and run by the person as an external tool on text they supply.
- Estimates and intervals: Altman DG, Bland JM (2011). How to obtain the P value from a confidence interval. BMJ 343:d2304. Altman DG, Bland JM (2011). How to obtain the confidence interval from a P value. BMJ 343:d2090.

A worked example for the reader: a mean of 3.43 from 7 whole-number scores is consistent, because the sum 24 gives 24/7 = 3.428571, which rounds to 3.43. A mean of 3.44 from 7 scores is not, because no whole-number sum gives it.

## Where it fits

The reported-statistics checks of `claim-evidence-integrity` and the continuous-outcome extraction of `systematic-review-prisma` come here. `manuscript-peer-review` sends statistics checks here. This track works from the numbers a paper prints. It does not need the raw data. When the raw data exist, recompute from them.
