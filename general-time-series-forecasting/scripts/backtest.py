#!/usr/bin/env python3
"""Rolling-origin backtest of baseline forecasters, with conformal intervals and bound checks.

    python3 backtest.py data.csv --value-col y --season 12 --horizon 12 --initial 60 --step 6
    python3 backtest.py --selftest          # synthetic series, no files needed

The cutoffs are explicit: origin k means the model sees values[:k] and is scored on
values[k : k + horizon]. They are printed, so a reader can check that no origin looks
at the future. The baselines are naive, seasonal naive, drift and a seasonal mean.
They are the yardstick any candidate model has to beat on these same origins; to
score your own model, import `rolling_origins` and `score_origin` from this file.

Interval method: split conformal, per horizon step, calibrated only on origins whose
whole test window had finished before the current origin, so calibration never uses
the future. Coverage is reported against the nominal level; it is a check, not a
guarantee, because errors from overlapping origins are dependent and the series may drift.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tsmetrics as tm  # noqa: E402


def rolling_origins(n: int, initial: int, horizon: int, step: int = 1, window: int | None = None):
    """Explicit cutoffs as a list of (train_start, origin). window=None expands; an int slides.

    Raises when there is no room for one full test window, rather than returning nothing.
    """
    if min(initial, horizon, step) < 1:
        raise ValueError("initial, horizon and step must be positive")
    if initial + horizon > n:
        raise ValueError(f"series of {n} points cannot hold an initial window of {initial} and a horizon of {horizon}")
    out = []
    origin = initial
    while origin + horizon <= n:
        start = 0 if window is None else max(0, origin - window)
        out.append((start, origin))
        origin += step
    return out


def f_naive(train, h, m):
    return np.repeat(train[-1], h)


def f_seasonal_naive(train, h, m):
    if m <= 1 or len(train) < m:
        return f_naive(train, h, m)
    return np.array([train[-m + (i % m)] for i in range(h)])


def f_drift(train, h, m):
    if len(train) < 2:
        return f_naive(train, h, m)
    slope = (train[-1] - train[0]) / (len(train) - 1)
    return train[-1] + slope * np.arange(1, h + 1)


def f_seasonal_mean(train, h, m):
    """Mean of each seasonal phase over the whole training window (needs two full cycles)."""
    if m <= 1 or len(train) < 2 * m:
        return np.repeat(np.mean(train), h)
    prof = np.array([np.mean(train[p::m]) for p in range(m)])
    return np.array([prof[(len(train) + i) % m] for i in range(h)])


MODELS = {"naive": f_naive, "seasonal_naive": f_seasonal_naive, "drift": f_drift, "seasonal_mean": f_seasonal_mean}


def conformal_halfwidth(abs_errors, alpha: float) -> float:
    """Split-conformal half-width: the ceil((n+1)(1-alpha))-th smallest absolute error.

    Needs n >= ceil(1/alpha) - 1 calibration errors for a finite answer; otherwise inf.
    """
    e = np.sort(np.asarray(abs_errors, dtype=float))
    n = len(e)
    k = math.ceil((n + 1) * (1 - alpha))
    return float("inf") if k > n else float(e[k - 1])


def halfwidths_by_step(abs_errors, alpha):
    """Conformal half-width for each horizon step from a (n_origins, horizon) array of absolute errors."""
    cal = np.asarray(abs_errors, dtype=float)
    return np.array([conformal_halfwidth(cal[:, j], alpha) for j in range(cal.shape[1])])


def finished_errors(stash, origin, horizon):
    """Signed errors of earlier origins whose whole test window ended before `origin`: the only calibration data allowed."""
    return [e for (o, e) in stash if o + horizon <= origin]


def score_origin(values, origin, horizon, season, model, window=None):
    train = values[(0 if window is None else max(0, origin - window)):origin]
    pred = MODELS[model](train, horizon, season)
    return pred, values[origin:origin + horizon]


def run(values, season, horizon, initial, step, alpha=0.2, window=None, lower=None, upper=None):
    values = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(values)):
        raise ValueError("non-finite values in the series; handle them before the backtest")
    origins = rolling_origins(len(values), initial, horizon, step, window)
    report = {"cutoffs": [o for _, o in origins], "horizon": horizon, "season": season, "alpha": alpha, "models": {}}
    for model in MODELS:
        errs, point_rows, cov_hits, widths, iscores = [], [], [], [], []
        last_hw = None
        stash = []  # (origin, signed errors per step) of finished origins
        for start, origin in origins:
            pred, act = score_origin(values, origin, horizon, season, model, window)
            train = values[start:origin]
            m = max(season, 1)
            if len(train) > m:
                point_rows.append({
                    "mase": tm.mase(act, pred, train, m), "smape": tm.smape(act, pred), "rmse": tm.rmse(act, pred),
                    "mae": tm.mae(act, pred), "by_h": np.abs(act - pred),
                })
            # calibration: finished origins only (their last target index is < this origin)
            done = finished_errors(stash, origin, horizon)
            if done:
                cal = np.abs(np.vstack(done))  # (n_cal, horizon)
                hw = halfwidths_by_step(cal, alpha)
                if np.all(np.isfinite(hw)):
                    lo, hi = pred - hw, pred + hw
                    if lower is not None:
                        lo = np.maximum(lo, lower)
                    if upper is not None:
                        hi = np.minimum(hi, upper)
                    last_hw = hw
                    cov_hits.append(tm.coverage(act, lo, hi))
                    widths.append(tm.mean_width(lo, hi))
                    iscores.append(tm.interval_score(act, lo, hi, alpha))
            stash.append((origin, act - pred))
        if not point_rows:
            continue
        by_h = np.mean(np.vstack([r["by_h"] for r in point_rows]), axis=0)
        entry = {
            "origins": len(point_rows),
            "mase": _nanmean([r["mase"] for r in point_rows]),
            "smape_percent": float(np.mean([r["smape"] for r in point_rows])),
            "rmse": float(np.mean([r["rmse"] for r in point_rows])),
            "mae_by_horizon": [round(float(x), 6) for x in by_h],
        }
        if cov_hits:
            entry["conformal"] = {
                "origins_with_calibration": len(cov_hits), "nominal": 1 - alpha,
                "mean_coverage": float(np.mean(cov_hits)), "mean_width": float(np.mean(widths)),
                "mean_interval_score": float(np.mean(iscores)),
                "halfwidth_by_step_at_last_origin": [round(float(x), 6) for x in last_hw],
            }
        report["models"][model] = entry
    report["bound_warnings"] = bound_warnings(values, lower, upper, horizon)
    return report


def _nanmean(xs):
    xs = [x for x in xs if x == x]
    return float(np.mean(xs)) if xs else float("nan")


def bound_warnings(values, lower, upper, horizon, range_factor=0.5):
    """Plain-language flags. Thresholds are heuristics, stated here so they can be changed."""
    v = np.asarray(values, dtype=float)
    out = []
    if lower is not None and np.any(v < lower):
        out.append(f"{int(np.sum(v < lower))} observation(s) fall below the declared lower bound {lower}; check units or the bound")
    if upper is not None and np.any(v > upper):
        out.append(f"{int(np.sum(v > upper))} observation(s) exceed the declared upper bound {upper}; check units or the bound")
    if horizon > len(v) / 2:
        out.append(f"horizon {horizon} is more than half of the {len(v)} observations; the forecast is mostly extrapolation")
    out.append(f"heuristic: treat a forecast outside [min - {range_factor}*range, max + {range_factor}*range] of the history as extrapolation and say so")
    return out


def extrapolation_flags(train, forecast, lower=None, upper=None, range_factor=0.5):
    """Indices of forecast steps outside the history's range widened by range_factor, or outside declared bounds."""
    t = np.asarray(train, dtype=float)
    f = np.asarray(forecast, dtype=float)
    rng = float(t.max() - t.min())
    lo, hi = t.min() - range_factor * rng, t.max() + range_factor * rng
    flags = (f < lo) | (f > hi)
    if lower is not None:
        flags |= f < lower
    if upper is not None:
        flags |= f > upper
    return [int(i) for i in np.flatnonzero(flags)]


def read_series(path, value_col):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if not rows or value_col not in rows[0]:
        raise ValueError(f"column {value_col!r} not found")
    return np.array([float(r[value_col]) for r in rows])


def synthetic(n=144, season=12, seed=7):
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    return 50 + 0.15 * t + 8 * np.sin(2 * np.pi * t / season) + rng.normal(0, 1.5, n)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--value-col")
    ap.add_argument("--season", type=int, default=1)
    ap.add_argument("--horizon", type=int, default=12)
    ap.add_argument("--initial", type=int, default=60)
    ap.add_argument("--step", type=int, default=6)
    ap.add_argument("--window", type=int, help="slide a fixed training window instead of expanding")
    ap.add_argument("--alpha", type=float, default=0.2, help="1 - nominal coverage (0.2 gives 80 percent)")
    ap.add_argument("--lower", type=float, help="hard physical lower bound, e.g. 0 for counts")
    ap.add_argument("--upper", type=float)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.selftest:
            values, a.season = synthetic(), 12
        else:
            if not a.csv or not a.value_col:
                ap.error("give a CSV and --value-col, or --selftest")
            values = read_series(a.csv, a.value_col)
        rep = run(values, a.season, a.horizon, a.initial, a.step, a.alpha, a.window, a.lower, a.upper)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
