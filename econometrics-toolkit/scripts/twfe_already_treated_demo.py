#!/usr/bin/env python3
"""Show why plain two-way fixed effects misleads under staggered adoption.

Standard library plus NumPy only, invented data, no network. The panel is
built from known potential outcomes, so the true average effect on the
treated is known exactly and every estimator can be checked against it.

Design: units adopt at one of two dates (an early and a late cohort), and
optionally some units never adopt. The effect of treatment grows with the time
since adoption, which is the case where already-treated units make bad
controls for the units that adopt later.

Estimators compared:
  twfe     one coefficient on a treated indicator with unit and time effects
  impute   fit unit and time effects on untreated cells only, then average
           observed minus imputed outcome over treated cells (the idea behind
           the imputation estimators; it never uses a treated cell as a control)
  clean    mean change from the year before adoption to the last common year,
           treated cohort against units still untreated in that last year

Run:  python3 -I twfe_already_treated_demo.py [--never-treated N] [--seed S]
"""

import argparse
import json

import numpy as np


def build_panel(n_per_cohort=40, n_never=0, periods=10, early=3, late=6,
                growth=1.0, base=1.0, noise=0.0, seed=1):
    """Return arrays for a balanced panel with known potential outcomes."""
    rng = np.random.default_rng(seed)
    cohorts = ([early] * n_per_cohort + [late] * n_per_cohort + [10**6] * n_never)
    cohorts = np.array(cohorts)
    n = len(cohorts)
    unit_fe = rng.normal(0, 1, n)
    time_fe = np.linspace(0, 1.5, periods)
    unit = np.repeat(np.arange(n), periods)
    time = np.tile(np.arange(periods), n)
    g = cohorts[unit]
    treated = (time >= g).astype(float)
    event = np.where(treated == 1, time - g, 0)
    effect = treated * (base + growth * event)
    y0 = unit_fe[unit] + time_fe[time] + rng.normal(0, noise, n * periods)
    y = y0 + effect
    return dict(unit=unit, time=time, g=g, treated=treated, y=y, y0=y0,
                effect=effect, n=n, periods=periods)


def two_way_demean(x, unit, time):
    """Residual of x on unit and time effects for a balanced panel."""
    x = np.asarray(x, dtype=float)
    return x - pd_mean(x, unit) - pd_mean(x, time) + x.mean()


def pd_mean(x, key):
    sums = np.bincount(key, weights=x)
    counts = np.bincount(key)
    return (sums / counts)[key]


def twfe(panel):
    d = two_way_demean(panel["treated"], panel["unit"], panel["time"])
    y = two_way_demean(panel["y"], panel["unit"], panel["time"])
    beta = float(d @ y / (d @ d))
    treated = panel["treated"] == 1
    weights = d[treated] / d[treated].sum()
    return beta, weights


def impute(panel):
    """Imputation estimate over the treated cells it can identify.

    A period with no untreated unit has no identified time effect, so treated
    cells in such periods are left out (here, every period from the last
    adoption date on when nobody is never-treated). Returns the estimate and a
    mask of the treated cells it averaged over.
    """
    untreated = panel["treated"] == 0
    n, periods = panel["n"], panel["periods"]
    unit_d = np.eye(n)[panel["unit"]]
    time_d = np.eye(periods)[panel["time"]][:, 1:]
    x = np.hstack([unit_d, time_d])
    coef, *_ = np.linalg.lstsq(x[untreated], panel["y"][untreated], rcond=None)
    y0_hat = x @ coef
    has_untreated = np.bincount(panel["time"], weights=untreated.astype(float),
                                minlength=periods) > 0
    use = (~untreated) & has_untreated[panel["time"]]
    return float(np.mean(panel["y"][use] - y0_hat[use])), use


def clean_two_by_two(panel, early, late, periods):
    """Early cohort versus units untreated in the last pre-late year."""
    y = panel["y"].reshape(panel["n"], periods)
    g = panel["g"].reshape(panel["n"], periods)[:, 0]
    pre, post = early - 1, late - 1
    treated = g == early
    control = g > post
    change = y[:, post] - y[:, pre]
    return float(change[treated].mean() - change[control].mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--never-treated", type=int, default=0)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    early, late, periods = 3, 6, 10
    panel = build_panel(n_never=args.never_treated, seed=args.seed,
                        early=early, late=late, periods=periods)
    treated = panel["treated"] == 1
    truth = float(panel["effect"][treated].mean())
    beta, w = twfe(panel)
    est, use = impute(panel)
    out = {
        "true_average_effect_on_treated_cells": round(truth, 4),
        "twfe": round(beta, 4),
        "impute": round(est, 4),
        "true_effect_on_the_cells_impute_averages": round(
            float(panel["effect"][use].mean()), 4),
        "clean_early_vs_not_yet_treated": round(
            clean_two_by_two(panel, early, late, periods), 4),
        "true_effect_for_that_clean_comparison": round(1.0 + 1.0 * (late - 1 - early), 4),
        "share_of_treated_cells_with_negative_twfe_weight": round(
            float((w < 0).mean()), 4),
        "most_negative_twfe_weight": round(float(w.min()), 5),
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
