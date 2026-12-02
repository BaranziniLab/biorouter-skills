# How many patients a prediction model needs

> **What this is.** The minimum-sample-size method of Riley and colleagues for developing a clinical prediction model, with a small script that reproduces the closed forms for a binary outcome, and the rule of thumb for validating a model.
> **Status:** Current. Written for Biorouter, 2026-12.
> **Audience:** anyone planning a prediction-model study or reviewing one that justified its sample size with events per variable.

## Why not events per variable

A rule such as ten events per candidate predictor looks for a single number, but the sample that avoids overfitting depends on the outcome frequency, the number of parameters to be estimated and how much the model is expected to explain. Riley et al. replace it with several criteria computed from those quantities and take the largest sample any criterion asks for.

References: Riley RD, Ensor J, Snell KIE, et al. Calculating the sample size required for developing a clinical prediction model. BMJ 2020;368:m441. Riley RD, Snell KIE, Ensor J, et al. Minimum sample size for developing a multivariable prediction model: Part I (continuous outcomes) and Part II (binary and time-to-event outcomes). Statistics in Medicine 2019;38:1262-1275 and 38:1276-1296.

## The criteria for a binary outcome

Let P be the number of candidate predictor parameters (a factor with k levels counts k - 1, and so do splines and interaction terms), phi the outcome proportion, and R2 the Cox-Snell R squared you expect the final model to reach.

1. **Shrinkage.** Choose n so that the expected uniform shrinkage factor is at least 0.9. The closed form is n = P / ((S - 1) ln(1 - R2 / S)) with S = 0.9.
2. **Optimism.** Choose n so that the apparent and adjusted Nagelkerke R squared differ by at most 0.05. This is the same formula with a shrinkage S2 = R2 / (R2 + 0.05 x maxR2), where maxR2 = 1 - (phi^phi x (1 - phi)^(1 - phi))^2 is the largest Cox-Snell R squared the outcome frequency allows.
3. **Precision.** Choose n so the overall outcome proportion is estimated within a margin of 0.05, which is n = (1.96 / 0.05)^2 x phi x (1 - phi).

The required sample is the largest of the three. Convert it to events as n x phi. For a time-to-event outcome the same three ideas apply, with the outcome rate, the mean follow-up and the horizon in place of the proportion; use the pmsampsize package for those, since the time-to-event inputs are easy to get wrong.

## The input you must justify: R2

The anticipated R squared is the weakest number in the calculation, and the result is sensitive to it. In order of preference:

1. The Cox-Snell R squared of a published model for the same outcome and population.
2. A value derived from a published C-statistic with the approximation in Riley RD, Van Calster B, Collins GS, Statistics in Medicine 2021;40:859-864 (pmsampsize accepts the C-statistic directly).
3. The default of 15 percent of the maximum Cox-Snell R squared, which Riley et al. offer as a cautious default when nothing else is known.

Run the calculation at two or three plausible values and report the range. A model that expects very good performance needs fewer people for shrinkage and optimism, so assuming too much is the optimistic error.

## Run it

`scripts/sample_size.py` uses only the standard library and reads no file:

```bash
python3 -I scripts/sample_size.py --prevalence 0.174 --parameters 30 --r2cs 0.288
python3 -I scripts/sample_size.py --prevalence 0.1 --parameters 20      # default R2
python3 -I scripts/sample_size.py --selftest
```

The output lists the sample size under each criterion, the binding one, and the events needed. The self test checks the formulas against hand arithmetic. It does not compare against pmsampsize, so confirm any number that goes into a protocol with `pmsampsize::pmsampsize()` in R.

## Validating a model on new data

An evaluation set needs enough events for the metrics to be stable. Two standing guides:

- At least 100 events and preferably 200 or more, for estimates such as the calibration slope to have usable precision (Collins GS, Ogundimu EO, Altman DG. Statistics in Medicine 2016;35:214-226).
- A calculation tied to the precision you want for each measure, in Riley RD, Debray TPA, Collins GS, et al. Statistics in Medicine 2021;40:4230-4251, with the pmvalsampsize package.

An evaluation that falls short should say so and report intervals, not a point estimate.

## What the number does not cover

- Candidate parameters are counted before any screening. Dropping predictors after looking at the outcome does not lower P.
- Clustered data (many rows per patient, many patients per site) have less information than the row count suggests.
- Subgroup claims, fairness estimates and per-site performance each need their own precision, and usually more data than the overall model.
- Methods that tune many hyperparameters or use very flexible learners need larger samples than the formulas for a regression model suggest. Treat the result as a floor.

## Related documentation

- `reporting-checklists.md` for how to report the justification.
- `recalibration-and-transportability.md` for validation design.
- `clinical-biostatistics` (power for trials, not for prediction models).
