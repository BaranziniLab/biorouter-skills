---
name: general-time-series-forecasting
description: "Plan, run and review forecasting of non-omics time series: sensors, operations, demand, finance, weather, clinical vitals. Covers rolling-origin backtests with explicit cutoffs, scaled and probabilistic scores (MASE, sMAPE, pinball loss, CRPS, interval score), conformal and quantile intervals, hierarchical reconciliation (MinT), intermittent demand, physical bounds and extrapolation warnings, and the code and weight licences of statsforecast, neuralforecast, sktime, darts, aeon and foundation models such as TimesFM. Use whenever a forecast, a backtest or a forecast interval has to be defended."
user-invocable: true
license: Apache-2.0 AND BSD-3-Clause
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (Apache-2.0, BSD-3-Clause)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# General Time-Series Forecasting

A forecast is a claim about data nobody has seen yet. This skill turns that claim into something you can test: a fixed set of cutoffs, a baseline that has to be beaten, scores that say what kind of error was made, and intervals whose coverage was measured instead of assumed.

## When to use it

Use it for forecasting outside omics: sensor streams, operations and demand, finance, weather, utilisation, vital-sign trends, panels of related series and hierarchies of series. It also applies when someone hands over a forecast, or a forecast interval, and asks whether to trust it.

Route elsewhere when the question is different:

- `temporal-genomics`: time courses and trajectories in omics data.
- `econometrics-toolkit`: causal and structural time-series econometrics, unit roots, cointegration, VAR identification, event studies.
- `scientific-machine-learning`: physics-informed or neural surrogate models of a dynamical system.
- `neurophysiology-analysis`: spikes, ECG, EDA and other biosignals, where the task is analysis of a recording rather than forecasting.
- `clinical-decision-support-review` and `clinical-ai-modeling`: a forecast that would change what happens to a patient. This skill gives the evaluation machinery; those decide whether the use is acceptable.

## Order of work

1. **Frame the forecast.** Target, units, cadence, horizon, who acts on it and what a wrong forecast costs. Entity structure (one series, a panel, a hierarchy). Covariates and when each becomes known. Physical limits of the target (a count cannot be negative, a share cannot pass 1, a tank cannot overflow). Required output: point, quantiles, scenarios or probabilities.
2. **Check the data grid.** Run `scripts/check_grid.py` on a CSV. A sorted, unique, regular time axis is a precondition for every method here. Never `dropna()` through an interior gap: that quietly changes the spacing. Decide how missing values are handled, and fit that rule inside each training window only.
3. **Fix the evaluation before choosing models.** Choose the cutoffs, horizon and metrics first, and keep a final untouched period. Details in `references/backtesting-and-metrics.md`.
4. **Run the baselines.** `scripts/backtest.py` scores naive, seasonal naive, drift and seasonal mean over the cutoffs and builds conformal intervals. A candidate that does not beat seasonal naive on the same cutoffs has not earned its complexity.
5. **Fit candidates** from the families below, one origin at a time, with every transformation fitted on that origin's training slice.
6. **Score, then calibrate.** Report error by horizon, a scaled score, a probabilistic score if intervals are given, and measured coverage. See `references/intervals-and-calibration.md`.
7. **Check the forecast against reality.** Bounds, extrapolation and scale: `references/bounds-and-extrapolation.md`.
8. **Report the licences** of every package, checkpoint and dataset: `references/libraries-and-model-licences.md`.

## Model routing

| Situation | Start with | Notes |
|---|---|---|
| One seasonal series, few years | seasonal naive, ETS, ARIMA | statsforecast or statsmodels; always beat seasonal naive first |
| Many related series, enough history | gradient boosting on lags, or a global neural model | neuralforecast, darts, sktime |
| Series that are sums of other series | any base model, then reconcile | `references/hierarchical-and-intermittent.md` |
| Mostly zeros (spare parts, rare events) | Croston, SBA, TSB, or a count model | scored with RMSSE or pinball, not MAE |
| Very short or new series | pretrained foundation model as a candidate, with a naive baseline | `references/foundation-models.md`; check the weight licence first |
| Time-series classification, clustering, anomaly or similarity search, not forecasting | aeon or sktime | `references/aeon.md` |
| The question is "what if we intervene" | a causal method, not a forecaster | `econometrics-toolkit`, `causal-identification-gates` |

## Gates a forecast must pass before it is reported

1. Time-ordered evaluation only; every origin printed. No random folds.
2. No leakage: covariates known at the origin, scalers, imputers, feature selection and target encodings fitted on the training slice of that origin.
3. A simple baseline scored on the same origins, same horizon.
4. Error reported by horizon step, not only pooled.
5. A scaled error (MASE or RMSSE) next to any percentage error; sMAPE or MAPE alone is not enough for series that can reach zero.
6. If intervals are stated: their measured coverage over the origins and their width, labelled nominal until calibrated on relevant data.
7. Bounds and extrapolation checked, and the forecast clipped or the model changed where a bound is physical.
8. Timestamps carry a timezone and calendar decision (daylight saving, holidays, month ends).
9. Licence of every model and weight file stated, and compatible with the intended use.

## Output shape

Return the forecast framing, the cutoffs, the baseline and candidate table, error by horizon, interval coverage and width, bound and extrapolation notes, what the forecast cannot say, the licence notes, and the exact commands or code needed to rerun it.

## Files

- `references/backtesting-and-metrics.md`: rolling origins, MASE, RMSSE, sMAPE, pinball, CRPS, interval score; how to aggregate.
- `references/intervals-and-calibration.md`: quantile and conformal intervals, adaptive methods, calibration checks.
- `references/hierarchical-and-intermittent.md`: reconciliation with OLS, structural weights and MinT; Croston, SBA and TSB; demand classes.
- `references/bounds-and-extrapolation.md`: physical and logical bounds, transformations, extrapolation warnings.
- `references/foundation-models.md`: pretrained forecasters, the TimesFM workflow, 2.5 and 3.0 and what each licence allows.
- `references/aeon.md`: aeon for forecasting and the other time-series tasks, with its experimental-module caveat.
- `references/libraries-and-model-licences.md`: statsforecast, neuralforecast, sktime, darts, aeon and others, with code and weight licence notes.
- `scripts/check_grid.py`, `scripts/backtest.py`, `scripts/tsmetrics.py`, `scripts/reconcile.py`, `scripts/intermittent.py`, `scripts/test_forecasting.py`: standard-library and NumPy tools, checked on invented data with `python3 -I scripts/test_forecasting.py`.
