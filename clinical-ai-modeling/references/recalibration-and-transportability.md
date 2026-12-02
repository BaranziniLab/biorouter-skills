# Calibration, recalibration and transportability across sites

> **What this is.** How to check whether a clinical prediction model's risks are right in a new setting, how to update it when they are not, and how to say honestly how far a result travels.
> **Status:** Current. Written for Biorouter, 2026-12.
> **Audience:** anyone validating a model at a second site, a later period or a different population.

A model that ranks patients well can still give risks that are wrong by a factor of two at another hospital, and those risks drive any decision threshold. Discrimination alone does not show this, so test calibration in every evaluation and report it first.

## The four levels of calibration

Follow the hierarchy of Van Calster et al., Journal of Clinical Epidemiology 2016;74:167-176.

| Level | Question | How to measure |
|---|---|---|
| Mean | Do the average predicted and observed risks agree? | Observed over expected ratio, or calibration-in-the-large (the intercept with the slope fixed at 1) |
| Weak | Is the spread of the predictions right? | Calibration intercept and slope from a logistic regression of the outcome on the logit of the predicted risk |
| Moderate | Does a predicted 20 percent mean 20 percent across the range? | A smooth calibration curve with a confidence band, plus a summary such as the integrated calibration index and E90 (Austin and Steyerberg, Statistics in Medicine 2019;38:4051-4065) |
| Strong | Is every covariate pattern calibrated? | Not achievable in practice; do not claim it |

Read the numbers this way. A slope below 1 means the predictions are too extreme, which is what overfitting produces and what a weaker relationship at the new site produces. A slope above 1 means they are too cautious. An intercept away from 0 with a slope near 1 means the risks are all too high or all too low, which is typical of a different baseline rate. Do not use the Hosmer-Lemeshow test as the check: it has little power, depends on the grouping and says nothing about the direction of the error.

## Run it

`scripts/calibration_check.py` uses only the standard library and one local CSV with an outcome column and a predicted-risk column:

```bash
python3 -I scripts/calibration_check.py --input preds.csv --outcome y --pred p
python3 -I scripts/calibration_check.py --selftest
```

It prints the O:E ratio, calibration-in-the-large, intercept and slope, and the Brier score as given and after each update. The Brier scores after an update are apparent: fitted and scored on the same rows. Treat them as what the update does to the data in hand, never as proof it will help new patients. For a survival outcome, calibrate at a stated horizon (see `time-to-event.md`).

## Why a model does not transport

Debray et al. (Journal of Clinical Epidemiology 2015;68:279-289) separate two things that an external validation mixes together, and the distinction decides what you may conclude.

- **Case-mix.** The new patients differ in who they are (age, severity, referral). A model can be right for each type of patient and still perform differently on a different mix. Check how well the new cohort's predictor values are told apart from the development cohort's, for instance by fitting a model that predicts which dataset a row came from. A high accuracy means the cohorts differ a great deal, and a good result there is a stronger test than the same result in a similar cohort.
- **Relatedness of the coefficients.** The true predictor effects differ at the new site, or the outcome is measured differently, or care changes what happens after the prediction. Only this kind of difference calls for updating the model.

Other causes of drift to look for: a changed lab assay or unit, a change in coding (an ICD version, a new order set), a change in the care pathway, a pandemic period, a new device, and a prediction time that is recorded differently. These are dataset shift (Finlayson et al., New England Journal of Medicine 2021;385:283-286). Performance in a later period is called temporal validation, and in a different place geographical validation. A random split of one dataset is neither, and says less than either.

## Updating the model

Janssen et al. (Journal of Clinical Epidemiology 2008;61:76-86) order the update methods from least to most, and the right one depends on how much data the new site has.

1. Update the intercept only (recalibration-in-the-large). Use when the new site mostly differs in baseline risk. It needs the fewest events.
2. Update the intercept and one slope on the original linear predictor. Use when the spread is also off.
3. Re-estimate selected coefficients, or all of them. Use only with enough local events (see `sample-size.md`); you are now building a new model that happens to start from the old one.
4. Add a predictor the model lacks.

Rules for doing it:

- Update on one dataset and score the update on another, later or separate one. The same-row Brier score above always improves.
- An updated model is a new model version. Give it its own name and number, record the data, period and method behind it, and keep the original.
- Updating the same model at each site gives each site its own intercept. Say which version each site used.
- Never update on the test set and then report that set as the validation.

## Handling the data and the privacy tier

- Row-level site data stays at its site. Share and compare calibration slopes and intercepts, coefficients and counts, which are aggregate.
- When a site's rows are private, run the checks in a chat that is allowed to hold them. Send a public model only aggregate results.
- Pass the table through `phi-deidentification` before it is read in any chat that is not approved for identifiers.

## Reading a multi-site result

With data from several sites, estimate performance at each site and pool the estimates by a random-effects meta-analysis so that the spread between sites is visible (Riley et al., BMJ 2016;353:i3140). Report the pooled value, its interval and a prediction interval for a new site. A model whose pooled slope is 0.95 but whose sites run from 0.6 to 1.3 does not transport reliably.

## What to write down

- The setting, period and population of each evaluation, and how each differs from development.
- The calibration intercept, slope and curve with intervals, for each site and period.
- Whether, how and on which data a model was updated.
- Decision-curve or threshold results only at thresholds chosen for clinical reasons beforehand, and only when calibration is acceptable; a miscalibrated model's net benefit is not trustworthy.
- Subgroup calibration, since a model can be calibrated overall and not within a group.

## Related documentation

- `time-to-event.md` for calibration at a horizon.
- `reporting-checklists.md` for where each item goes in a report.
- `scientific-machine-learning` for training-time splits and leakage-safe cross-validation; the `machine-learning/model-validation` component for validation of omics and biomarker models.
