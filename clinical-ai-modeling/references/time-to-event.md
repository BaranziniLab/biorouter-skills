# Time-to-event prediction: discrimination, calibration and prediction error

> **What this is.** How to evaluate a model whose outcome is the time to an event with censoring: which metric answers which question, the conventions that most often go wrong (the time unit, the direction of the score, the horizon, the cut-off), and a script that runs the metrics on a local file.
> **Status:** Current. Written for Biorouter, 2026-12.
> **Audience:** anyone building or reviewing a prognostic model for survival, relapse, readmission time or similar.

The checks on estimand and support in this guide follow K-Dense's scikit-survival skill (MIT), rewritten here. See PROVENANCE.md.

## Keep four questions apart

| Question | Measure | Needs |
|---|---|---|
| Does the score put patients in the right order of risk? | Harrell C, Uno C | a risk score |
| Is the order right at a horizon that matters? | cumulative/dynamic AUC at time t | a risk score and a horizon |
| Are the predicted probabilities right? | Calibration at the horizon, plus the Brier score | predicted survival probability at the horizon |
| Is the overall error small? | Integrated Brier score against a reference | predicted survival curves and a reference curve |

None of these is clinical usefulness, which needs a decision rule and its consequences. State the estimand, horizon and censoring method next to every number, and never print one number as "accuracy".

## Discrimination

- **Harrell C** is the share of comparable pairs in which the patient who had the event first got the higher risk. Its target changes with the amount of censoring (Uno et al., Statistics in Medicine 2011;30:1105-1117), so report the censored fraction beside it.
- **Uno C** weights the pairs by the inverse probability of remaining uncensored, and is truncated at a time tau. Fix tau before looking at results, at a time where enough patients remain under follow-up.
- **Cumulative/dynamic AUC at t** (Uno et al., JASA 2007;102:527-537; Blanche et al., Statistics in Medicine 2013;32:5381-5397) treats patients with an event by t as cases and those still event-free after t as controls. It answers a question that has a time on it, which suits a decision at a fixed horizon. The Heagerty and Zheng incident/dynamic definitions are different estimands, so name which you used.

All of them assume censoring is independent of the predictors given the weighting model. A censoring pattern that depends on the covariates (sicker patients leave follow-up) breaks the assumption, and a Kaplan-Meier censoring weight does not repair it.

## Calibration at a horizon

Compare the predicted risk at time t with an observed risk that accounts for censoring, among groups of similar predicted risk or along a smooth curve. Use a Kaplan-Meier estimate for each group, or the hazard-regression approach and the integrated calibration index of Austin et al., Statistics in Medicine 2020;39:2714-2742. Do not use a binary calibration plot on censored labels, since dropping or counting the censored patients as event-free biases it. For Cox models, McLernon et al., Annals of Internal Medicine 2023;176:105-114, give a step-by-step guide to performance and clinical usefulness.

## Prediction error

The Brier score at t is the censoring-weighted squared error between the predicted survival probability and the status at t (Graf et al., Statistics in Medicine 1999;18:2529-2545). The integrated Brier score averages it over a stated interval, so two values over different intervals are not comparable. Always compare it with a reference model that uses no covariates, a Kaplan-Meier curve fitted on the development data, or the score tells you little. It mixes discrimination and calibration and is not a calibration measure.

## Conventions that cause wrong numbers

1. **Fix the time unit once, in the code.** Convert follow-up once with exact factors (365.25 days a year, 30.4375 days a month) and state the unit in every result. Do not infer the unit from the size of the numbers: a rule such as "divide by 365 if the largest time is above 365" turns a cohort followed for 400 months into 1.1 years and leaves a cohort followed for 300 days alone, and the same horizon argument means different things in each. Horizons, tau, nomogram axes and plot labels use the same unit as the data after conversion.
2. **Know which way the score points.** A higher value must mean an earlier event for the metrics above. R's `survival::concordance(Surv(time, event) ~ score)` assumes the opposite, so a risk score needs `reverse = TRUE`; leave it out and the result is 1 minus the C-index, which looks like a poor model. scikit-survival's `concordance_index_censored` takes a risk score, and lifelines' `concordance_index` takes a predicted survival time, so the same model's output goes in with opposite signs. Check on a case you know: invert the score and confirm C becomes 1 minus C.
3. **Keep the horizon inside the follow-up.** A horizon at or past the last observed time, or one where almost no patient is still at risk, gives a meaningless AUC or Brier score. Report the number at risk at each horizon, and refuse a horizon with no cases or no controls.
4. **Fit the censoring weights and any cut-off on the development data.** Splitting a validation cohort at its own median risk score uses information from the validation data to set the groups and makes the log-rank test and the hazard ratio look better than they will be. Fix the cut-off on the development data, or use the continuous score.
5. **Separate apparent from corrected performance.** The C-index of a model on the data that built it is apparent. Report an optimism-corrected value from a bootstrap that repeats every fitting and selection step, and an evaluation on separate data where there is one.
6. **Do not let a nomogram stand in for validation.** A nomogram displays a model; it does not make it calibrated or validated. Report its calibration and its discrimination on separate data, and label its survival axes with the real horizon and unit.
7. **Handle competing events.** One minus the Kaplan-Meier estimate that censors a competing cause overstates the cumulative incidence of the event of interest. Use the cumulative incidence function and a cause-specific or subdistribution analysis. Say which one a number is.

## Run it

`scripts/time_to_event_metrics.py` uses only the standard library and reads one local CSV with a time column, an event column (1 or 0) and a score column:

```bash
python3 -I scripts/time_to_event_metrics.py --input cohort.csv --time days --event died \
    --score risk --unit-in day --unit-out year --horizons 1,3,5 --tau 5
python3 -I scripts/time_to_event_metrics.py --input cohort.csv --time days --event died \
    --score pred_surv_time --score-is survival --unit-in day --unit-out year --horizons 1,3
python3 -I scripts/time_to_event_metrics.py --selftest
```

It refuses a horizon or tau beyond follow-up, a missing unit, and unequal columns. The units are never guessed. It reports Harrell C, Uno C, the AUC at each horizon and, if you pass one predicted-survival column per horizon with `--surv-cols`, the Brier score at each and the integrated score. It uses a Kaplan-Meier censoring distribution fitted on the rows it is given, so run it on a held-out file with a model fitted elsewhere, and treat a result on the development rows as apparent. The self test uses invented exponential data, and it checks the direction rule and that a model with the true risks beats a model without covariates. The Harrell C matches R's `survival::concordance(..., reverse = TRUE)` on invented data; the Uno C, AUC and Brier functions were not compared against another package.

For fitting and tuning survival models, use the `machine-learning/survival-analysis` component, which owns that work for omics and biomarker data, and `clinical-biostatistics/survival-analysis` for a trial's Kaplan-Meier, log-rank and Cox analyses. If you use scikit-survival, note that the package is licensed GPL-3.0-or-later; running it in an analysis is fine, but bundling or redistributing it is a licensing decision. It has no dedicated calibration-curve function and no Fine-Gray regression.

## Related documentation

- `recalibration-and-transportability.md` for the same questions across sites.
- `sample-size.md` for events needed to develop or test a survival model.
- `reporting-checklists.md` for what to report.
