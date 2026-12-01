# Intervals and calibration

A forecast interval is a promise about how often the actual will land inside it. This page covers how intervals are produced and how to check the promise.

## Where intervals come from

1. **Model-based.** ETS and ARIMA give analytic intervals that assume the model is right and the errors are independent and normal. They are usually too narrow, because they leave out parameter and model uncertainty.
2. **Quantile models.** Fit separate quantile outputs (gradient boosting with a quantile loss, neural models trained on pinball loss, a foundation model's quantile heads). Quantiles can cross; sort them or fix the crossing and say so. A monotone set of quantiles is not a calibrated one.
3. **Simulation or bootstrap.** Resample residuals or simulate sample paths. Residual bootstrap needs residuals that are close to independent; block bootstrap if they are not.
4. **Conformal.** Take the model's past out-of-sample errors and use their empirical quantile as the interval half-width. It does not need the model to be right, only that future errors behave like the calibration errors.

## Split conformal, as implemented in `scripts/backtest.py`

For each horizon step j, collect the absolute errors of earlier origins at that step. For a nominal level 1 - alpha with n calibration errors, the half-width is the ceil((n + 1)(1 - alpha))-th smallest error (Lei et al., 2018). With too few errors the rank exceeds n and the half-width is infinite, so the script reports no interval rather than a made-up one: for alpha = 0.2 at least 4 finished origins are needed, for alpha = 0.1 at least 9.

The rule that makes it valid for time series is **calibration on finished origins only**. At an origin, use errors from earlier origins whose whole test window ended before this origin (`finished_errors`). An error that was not yet observable cannot calibrate that origin.

Be honest about what it guarantees. Conformal coverage assumes the calibration errors and the new error are exchangeable. A time series with drift, a regime change, a trend in volatility or strongly dependent errors breaks that, and the achieved coverage can be well off nominal. Overlapping origins make the calibration errors dependent too. Treat the guarantee as approximate and measure coverage.

Methods built for the time-series case:

- **Adaptive conformal inference** (Gibbs and Candes, 2021) adjusts the working alpha after each hit or miss so that long-run coverage tracks the target even under drift.
- **EnbPI** (Xu and Xie, 2021) builds intervals from an ensemble's leave-one-out residuals without requiring exchangeability.
- **Weighted conformal** puts more weight on recent errors when volatility moves.

Use one of these when the plain version under-covers in the check below, and name the method and its settings.

## Symmetric or asymmetric

A half-width added both sides assumes symmetric errors. For a target with a hard floor (counts, concentrations) this gives negative lower limits; clip them to the bound, which only helps coverage, and report that you did. For skewed targets use conformalised quantile regression or log-transform the target, conformalise, and transform back.

## Checking calibration

For each origin and horizon step, record whether the actual fell inside the interval. Then:

- **Marginal coverage** by horizon step. 80 percent intervals should cover about 80 percent at every step, not 80 percent on average with 95 percent at step 1 and 60 percent at step 12.
- **Coverage over time.** Plot hits against origin date, or compute rolling coverage. A run of misses points to a regime change, not bad luck.
- **Conditional checks.** Coverage by season, level of the series and volatility bucket. Marginal calibration can hide a model that is wildly wrong in winter.
- **Probability integral transform or rank histogram** for sample-based forecasts. A U shape means the forecast is too narrow; a hump means too wide.
- **Sharpness.** Mean width at equal coverage. Between two calibrated forecasts, the narrower one is better; the interval score and CRPS combine both.

How many origins? Coverage judged on 13 independent hits has a standard error near 11 percentage points even when the intervals are perfect, and overlapping origins make it worse. Say how many origins and windows the coverage rests on, and do not call 0.75 against a nominal 0.8 a failure or a pass without it.

## Wording in reports

Write "nominal 80 percent interval" until coverage has been checked on data like the deployment data. Write "outside the 10th to 90th percentile band" rather than "90 percent confident of an anomaly". An 80 percent interval excludes about one ordinary observation in five, so a point outside it is weak evidence of anything unusual; alarms need their own validation against false-alarm cost.
