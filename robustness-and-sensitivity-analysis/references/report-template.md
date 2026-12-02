# Report template

Use this for the written result of a sensitivity analysis. Keep it to what was done and found. Do
not claim more than the checks support.

## 1. Primary result

Estimand, design, estimate, interval, N, standard-error method, and the date the primary analysis
was fixed (before the alternatives were run).

## 2. Assumptions probed

One row per assumption. Leave a row out only if the check does not apply to the design, and say so.

| Assumption | Check | Parameter and scale | Value | Benchmark | Reading |
|---|---|---|---|---|---|
| No unmeasured confounding | E-value (RR scale, rare outcome) | RR 1.62 (1.21 to 2.17) | 2.62; interval 1.71 | strongest measured covariate RR 1.4 with both | A confounder associated with both exposure and outcome by a risk ratio of 2.6 each would fully explain the estimate, and 1.7 each would move the interval to include 1; both exceed the strongest measured covariate |
| Exclusion restriction | direct effect gamma (grid) | share of the reduced form | interval first includes 0 at 35 percent | no prior; judged against known direct pathways | A direct effect of the instrument at about a third of the reduced form would remove significance |

The reading says what size of violation changes the conclusion, in words and on the stated scale.
Do not use "robust" or "fragile" without the number beside it.

## 3. Specifications

The full table from the specification curve or the contract: every specification, the primary
marked, status, estimate, interval. Then the median, range, share on each side of the null and the
primary's rank. Name where the sign or significance changes. State whether the grid was fixed
before running, and which specifications, if any, were added later and why.

## 4. Inference after search

If any search happened, say how many specifications were tried, whether the primary was
pre-specified, and which of these was applied: curve test, family-wise correction, null
calibration, holdout. Give the corrected or calibrated p-value next to the reported one.

## 5. Placebos and negative controls

Each one, why it qualifies, what result would have counted as failure, and what happened. Include
the ones that came out badly.

## 6. Limits

What these checks cannot show (for example that no unmeasured confounder exists), the
assumptions not probed and why, and anything run that could not be checked.

## 7. Reproducibility

Software and versions, seeds, the specification file, the script and data identifiers. For private
data, say where it was run and that nothing left that environment.

## Wording guide

| Instead of | Write |
|---|---|
| The result is robust. | The estimate stays positive in 14 of 16 specifications and under a confounder of RR up to 2.6 with both exposure and outcome. |
| The effect holds across all specifications. | The interval excludes zero in 9 of 12 specifications; in the three where it does not, the estimate is still positive. |
| The E-value is large, so there is no confounding. | The E-value says how strong confounding would have to be. It does not say whether it exists. |
| The pre-trend test passed. | The pre-trend test did not reject; it has power of 0.3 against a linear trend of the size that would explain the effect. |
