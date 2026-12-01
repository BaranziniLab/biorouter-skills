#!/usr/bin/env python3
"""Forecast accuracy and probabilistic scores, NumPy only.

Every function takes plain arrays, states what it does with zeros and
non-finite values, and returns a float (or NaN when the score is undefined).
Nothing here fits a model. Run the checks with test_forecasting.py.
"""
from __future__ import annotations

import math

import numpy as np


def _arr(x, name):
    a = np.asarray(x, dtype=float)
    if a.ndim == 0:
        a = a.reshape(1)
    if not np.all(np.isfinite(a)):
        raise ValueError(f"{name} contains non-finite values; impute or drop them explicitly before scoring")
    return a


def _same(a, f):
    a, f = _arr(a, "actual"), _arr(f, "forecast")
    if a.shape != f.shape:
        raise ValueError(f"actual {a.shape} and forecast {f.shape} differ in shape")
    return a, f


def mae(actual, forecast):
    a, f = _same(actual, forecast)
    return float(np.mean(np.abs(a - f)))


def rmse(actual, forecast):
    a, f = _same(actual, forecast)
    return float(math.sqrt(np.mean((a - f) ** 2)))


def scale_mae(train, m=1):
    """Mean absolute m-step seasonal-naive error in the training data (the MASE denominator)."""
    t = _arr(train, "train")
    if m < 1 or len(t) <= m:
        raise ValueError("need m >= 1 and more than m training observations")
    return float(np.mean(np.abs(t[m:] - t[:-m])))


def mase(actual, forecast, train, m=1):
    """Mean absolute scaled error (Hyndman and Koehler, 2006).

    Scaled by the in-sample seasonal-naive error with period m. Returns NaN when
    that scale is zero (a constant training series): report that, do not divide.
    A value below 1 beats the in-sample naive method; it says nothing about the
    out-of-sample naive method, so compare against a baseline run on the same origins.
    """
    s = scale_mae(train, m)
    if s == 0.0:
        return float("nan")
    return mae(actual, forecast) / s


def rmsse(actual, forecast, train, m=1):
    """Root mean squared scaled error (the M5 accuracy scale), NaN when the scale is zero."""
    t = _arr(train, "train")
    if len(t) <= m:
        raise ValueError("need more than m training observations")
    denom = float(np.mean((t[m:] - t[:-m]) ** 2))
    if denom == 0.0:
        return float("nan")
    a, f = _same(actual, forecast)
    return float(math.sqrt(np.mean((a - f) ** 2) / denom))


def smape(actual, forecast):
    """Symmetric MAPE in percent, 2|a-f| / (|a|+|f|), range 0 to 200.

    A term with a = f = 0 counts as 0. The score is not symmetric in the sense of
    penalising over- and under-forecasts equally (an under-forecast costs more), and it
    is unstable near zero actuals; prefer MASE or RMSSE when the series can reach zero.
    """
    a, f = _same(actual, forecast)
    den = np.abs(a) + np.abs(f)
    terms = np.where(den == 0.0, 0.0, 2.0 * np.abs(a - f) / np.where(den == 0.0, 1.0, den))
    return float(100.0 * np.mean(terms))


def pinball(actual, quantile_forecast, tau):
    """Pinball (quantile) loss for one level tau in (0, 1), averaged over observations."""
    if not 0.0 < tau < 1.0:
        raise ValueError("tau must be strictly between 0 and 1")
    a, q = _same(actual, quantile_forecast)
    d = a - q
    return float(np.mean(np.maximum(tau * d, (tau - 1.0) * d)))


def mean_pinball(actual, quantile_forecasts, taus):
    """Average pinball loss over several levels. quantile_forecasts has shape (len(taus), n)."""
    qf = np.asarray(quantile_forecasts, dtype=float)
    taus = list(taus)
    if qf.shape[0] != len(taus):
        raise ValueError("first axis of quantile_forecasts must match taus")
    return float(np.mean([pinball(actual, qf[i], t) for i, t in enumerate(taus)]))


def crps_from_quantiles(actual, quantile_forecasts, taus):
    """Approximate CRPS from a grid of predictive quantiles: 2 * mean pinball over the levels.

    The identity CRPS = 2 * integral of the pinball loss over tau in (0, 1) holds exactly.
    A finite grid approximates it and, if it stops short of the tails (say at 0.1 and 0.9),
    understates the score. Use a grid from 0.05 or finer to 0.95 or finer, and say which.
    """
    return 2.0 * mean_pinball(actual, quantile_forecasts, taus)


def crps_ensemble(actual, samples):
    """CRPS of one predictive sample (the empirical distribution) against one observation.

    CRPS = E|X - y| - 0.5 E|X - X'|, computed over all ordered pairs, which is the
    standard (not the fair, n/(n-1)-corrected) estimator. samples: 1-D array.
    """
    x = np.sort(_arr(samples, "samples").ravel())
    y = float(np.asarray(actual, dtype=float))
    n = len(x)
    term1 = float(np.mean(np.abs(x - y)))
    # sum of |x_i - x_j| over all pairs from the sorted sample, in O(n log n)
    idx = np.arange(1, n + 1)
    pair_sum = float(np.sum((2 * idx - n - 1) * x))
    term2 = pair_sum / (n * n)  # 0.5 * (2 * pair_sum) / n^2
    return term1 - term2


def interval_score(actual, lower, upper, alpha):
    """Winkler/interval score for a central (1 - alpha) interval; lower is better.

    width + (2/alpha) * (shortfall below lower) + (2/alpha) * (excess above upper).
    """
    a = _arr(actual, "actual")
    lo, hi = _arr(lower, "lower"), _arr(upper, "upper")
    if not (a.shape == lo.shape == hi.shape):
        raise ValueError("actual, lower and upper must share a shape")
    if np.any(hi < lo):
        raise ValueError("upper below lower")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be strictly between 0 and 1")
    pen = (2.0 / alpha) * (np.maximum(lo - a, 0.0) + np.maximum(a - hi, 0.0))
    return float(np.mean((hi - lo) + pen))


def coverage(actual, lower, upper):
    """Share of actuals inside [lower, upper]. Compare with the nominal level over many origins."""
    a = _arr(actual, "actual")
    lo, hi = _arr(lower, "lower"), _arr(upper, "upper")
    return float(np.mean((a >= lo) & (a <= hi)))


def mean_width(lower, upper):
    return float(np.mean(_arr(upper, "upper") - _arr(lower, "lower")))
