# Backtesting and metrics

## Rolling-origin evaluation

A rolling-origin backtest repeats the real forecasting task: stand at an origin, use only what was known then, forecast the next H steps, score them against what happened, and move the origin forward.

- **Write the cutoffs down.** `scripts/backtest.py` prints them (`rolling_origins`). Origin k means the model sees `values[:k]` and is scored on `values[k:k+H]`. A reader should be able to check by eye that no test window overlaps a training slice.
- **Choose before tuning.** Pick the first origin, step, horizon and metrics before any model comparison. Keep a final period that no tuning decision touched, and score it once.
- **Expanding or sliding window.** Expanding uses all history and is the default. A sliding window of fixed length is the right choice when old data stops being relevant (a sensor was replaced, a policy changed); say which one and why.
- **Step.** A step of 1 gives the most origins and the most overlap. Overlapping test windows make errors dependent, so a plain standard error across origins is too small. Prefer a step of about the horizon for confidence statements, or use a block bootstrap over origins.
- **Refit rule.** Say whether each origin refits from scratch, updates, or reuses parameters. Refitting every origin is the honest default; a model fitted once on all data and then "backtested" has seen the future.
- **Preprocessing inside the loop.** Scalers, differencing constants, imputation, outlier clipping, feature selection and hyperparameter search happen on the origin's training slice only. Hyperparameter search needs its own inner time-ordered validation, nested inside the outer origins.
- **Gaps and delays.** If the data arrives late (a lab result is final days after the event), the training slice at an origin must exclude values that were not yet available then. Backtest on the data as it looked at the time, not as it looks now, when revisions exist.
- **Covariates.** Use only covariates known at the origin. A future-known covariate (a holiday calendar, a planned price) must be known in the real deployment too; a weather forecast is a forecast, not an observation, and its error belongs in the evaluation.

## Point-forecast metrics

Let a_t be the actual, f_t the forecast, and the training slice be y_1 to y_n.

| Metric | Formula | Use | Watch for |
|---|---|---|---|
| MAE | mean abs(a - f) | one series, in the series' units | not comparable across series with different scales |
| RMSE | sqrt of mean (a - f)^2 | when large errors matter more | dominated by outliers; targets the mean, not the median |
| MASE | MAE divided by the mean abs m-step change in the training slice | comparing across series and with the naive method (Hyndman and Koehler, 2006) | undefined for a constant training slice (the script returns NaN, report that) |
| RMSSE | sqrt of (mean sq error divided by mean sq m-step change in training) | the M5 competition accuracy scale; suits intermittent series | same zero-scale case |
| sMAPE | 100 * mean of 2 abs(a - f) / (abs(a) + abs(f)) | a unit-free percentage when actuals are well away from zero | range 0 to 200; punishes under-forecasts more than over-forecasts; unstable near zero |
| MAPE | 100 * mean of abs(a - f) / abs(a) | avoid | infinite or huge at zero actuals; favours low forecasts |

Notes that save arguments later:

- A MASE below 1 means better than the in-sample m-step naive error. It does not mean better than the out-of-sample naive forecast, which is why the baseline is scored on the same origins anyway.
- For counts with many zeros, the MAE-optimal point forecast is the median, which is zero. Do not use MAE or MASE to choose between intermittent-demand methods; use RMSSE or a quantile score.
- Percentage errors cannot be averaged across series with a zero actual without a stated rule. Scaled errors can.
- Bias (mean of a - f) should be reported next to MAE. A model with zero bias and a large MAE and a model with a small MAE and a large bias fail differently.

## Aggregation: say what is averaged

Pooled points, series-weighted means and origin-weighted means are different quantities. Report the origin count, the number of scored points, and the aggregation. For several series, report the median across series next to the mean, since a few bad series dominate a mean. Always keep the per-horizon table: error normally grows with the horizon, and a model can win at step 1 and lose at step 12.

## Probabilistic metrics

| Metric | Definition | Reading |
|---|---|---|
| Pinball loss at level tau | mean of max(tau * (a - q), (tau - 1) * (a - q)) | the proper score for one quantile forecast q; at tau = 0.5 it is half the MAE |
| Mean pinball (weighted quantile loss) | average of pinball over a grid of levels | summary of a quantile forecast |
| CRPS | 2 times the integral of pinball loss over tau from 0 to 1 | one number for the whole predictive distribution; in the units of the target; reduces to MAE for a point forecast |
| Interval score (Winkler) | width + (2 / alpha) * miss distance | rewards narrow intervals that still cover; lower is better |
| Coverage and mean width | share of actuals inside the interval, average width | coverage must be judged against the nominal level over many origins |

How to compute CRPS in practice:

- From a **quantile grid**: `tsmetrics.crps_from_quantiles(actual, quantile_forecasts, taus)` is twice the mean pinball loss. The exact identity needs every level; a coarse grid or one that stops at 0.1 and 0.9 understates the score. Say which grid was used.
- From **samples**: `tsmetrics.crps_ensemble(actual, samples)` uses the empirical distribution of the draws (the standard estimator, not the fair one). Use at least a few hundred draws.
- For a **normal** forecast with mean mu and standard deviation sigma there is a closed form; the test file checks the quantile route against it.

Do not report a probabilistic score without a point or interval baseline on the same origins. A climatological or empirical-quantile forecast makes a good baseline for CRPS.

## Reporting checklist

Origins and their dates; horizon; refit rule; the baseline table; per-horizon error; one scaled and one probabilistic score where intervals exist; coverage against nominal; bias; what was held out untouched, and its single score.
