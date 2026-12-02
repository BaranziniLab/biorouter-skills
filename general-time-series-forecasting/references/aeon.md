# aeon: forecasting and the other time-series tasks

> This page rewrites, in Biorouter's words, parts of the K-Dense `aeon` skill (BSD-3-Clause, reviewed there against aeon 1.6.0). The aeon calls below were not run in the Biorouter build of this page (aeon is not installed in the build environment); they follow the upstream review and should be run against the version you pin.

aeon is a scikit-learn-style toolkit for time-series machine learning. Besides forecasting it covers classification, regression, clustering, anomaly detection, segmentation, similarity search, distances and transformations, with a shared estimator interface for series of equal or unequal length, univariate or multivariate.

## Stability

Upstream treats **forecasting, anomaly detection, segmentation, similarity search and visualisation** as experimental: interfaces may change between minor releases. Classification, regression, clustering, distances and transformations are the stable modules. Pin the version (`aeon==1.6.0` was the reviewed release; Python 3.11 to 3.14), install only the extras an estimator needs (it lists them in its `python_dependencies` tag), and note that its deep learners use TensorFlow, not PyTorch.

## Forecasting

- The forecasting module uses array-native estimators, not sktime's `fh` and `ForecastingHorizon`. Do not carry sktime code over unchanged.
- Families: naive (`last`, `mean`, `seasonal_last`, `drift`), regression-based windowed forecasters, statistical (ARIMA, ETS, Theta, threshold autoregression), and deep forecasters. Check each estimator's capability tags before giving it multivariate data or exogenous variables.
- **A horizon is a single step ahead, not a path.** For estimators that take `horizon`, `predict(history)` returns one value h steps past the history. `horizon=3` does not give three values. Use `iterative_forecast(y, steps)` for a recursive path (it fits internally, so do not rely on a pre-fitted model) or `direct_forecast` for separate per-horizon models. Recursive paths accumulate error; direct models cost more fits.
- **Exogenous variables.** The ARIMA implementation aligns covariates with the target at the same time index, so predicting needs the future covariate rows. Keep the observed history in the `predict` call; passing held-out target values as history leaks the future. Use covariates known at the origin or model their uncertainty separately.
- Evaluate with the rolling origins and metrics of `references/backtesting-and-metrics.md`; compare with naive and seasonal naive on the same cutoffs; align arrays yourself, then score with `scripts/tsmetrics.py` or scikit-learn's metrics. Never shuffle overlapping windows.

## When aeon is the better tool

- Classifying whole series (ROCKET-family classifiers are a fast, accurate default to try first; interval- and dictionary-based and shapelet methods when interpretability matters; k-nearest-neighbour with a dynamic-time-warping distance for small sets).
- Regression from a series to a continuous value, and clustering with elastic distances.
- Subsequence tasks: matrix profile motifs and discords (needs `stumpy`), and similarity search.
- Distances and transformations as building blocks (dynamic time warping and its variants, feature extraction such as catch22).

For these jobs there is no forecast to back-test, but the evaluation rules carry over: split by subject or by time, never by random row when a person or machine contributes many series, and report the baseline.

## What not to over-read

Reference catalogues of methods are selections, not complete lists. Benchmark datasets on remote archives and TensorFlow training examples were illustrative upstream and not executed in its review. Range-based anomaly metrics depended on a package whose NumPy limit conflicted with aeon 1.6 at the time; use the AUC-style metrics or a separately validated environment.
