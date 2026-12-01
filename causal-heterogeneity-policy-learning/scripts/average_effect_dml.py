#!/usr/bin/env python3
"""Average-effect estimators for a binary or continuous treatment with many controls.

Three estimators and one self-check, on arrays you supply:

  pds_lasso      post-double-selection lasso (Belloni, Chernozhukov and Hansen, 2014)
  dml_plr        cross-fitted double machine learning, partially linear model
  linear_check   DML with linear nuisance models must equal OLS with all controls

Run it with no arguments to see all three on invented data:

  python3 -I average_effect_dml.py

Adapted from the pds_lasso and dml_crossfit functions in James-Traina/compound-science
(MIT, Copyright (c) 2026 James Traina; see ../LICENSE-UPSTREAM).

Requires numpy, scikit-learn and statsmodels. The data in the demo are simulated;
nothing is read from disk or the network.
"""
import numpy as np
import statsmodels.api as sm
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LassoCV, LinearRegression
from sklearn.model_selection import GroupKFold, KFold


def pds_lasso(y, d, x, cv=5, seed=0):
    """Lasso y on x and d on x, keep the union of selected controls, then OLS.

    Cross-validated lasso is used here for convenience. It is tuned for prediction,
    so for formal inference prefer a theory-based penalty (R `hdm::rlassoEffect`).
    """
    sel_y = np.flatnonzero(LassoCV(cv=cv, random_state=seed).fit(x, y).coef_)
    sel_d = np.flatnonzero(LassoCV(cv=cv, random_state=seed).fit(x, d).coef_)
    keep = np.union1d(sel_y, sel_d)
    design = np.column_stack([d, x[:, keep]]) if keep.size else d.reshape(-1, 1)
    fit = sm.OLS(y, sm.add_constant(design)).fit(cov_type="HC3")
    lo, hi = fit.conf_int()[1]
    return {"theta": fit.params[1], "se": fit.bse[1], "ci": (lo, hi),
            "n_from_y": sel_y.size, "n_from_d": sel_d.size, "n_union": keep.size}


def dml_plr(y, d, x, make_learner=None, folds=5, seed=0, groups=None):
    """Cross-fitted partialling out for Y = theta*D + g(X) + e.

    Every residual comes from a model that never saw that row. Pass `groups`
    (patient, site, family) to keep each group inside one fold.
    """
    if make_learner is None:
        make_learner = lambda: RandomForestRegressor(n_estimators=200, min_samples_leaf=5,
                                                     random_state=seed, n_jobs=1)
    n = len(y)
    res_y, res_d = np.zeros(n), np.zeros(n)
    splitter = GroupKFold(n_splits=folds) if groups is not None else KFold(folds, shuffle=True, random_state=seed)
    split = splitter.split(x, groups=groups) if groups is not None else splitter.split(x)
    r2 = {"y": [], "d": []}
    for train, test in split:
        for target, out, key in ((y, res_y, "y"), (d, res_d, "d")):
            pred = make_learner().fit(x[train], target[train]).predict(x[test])
            out[test] = target[test] - pred
            ss_tot = np.sum((target[test] - target[test].mean()) ** 2)
            r2[key].append(1 - np.sum(out[test] ** 2) / ss_tot)
    theta = res_d @ res_y / (res_d @ res_d)
    psi = res_d * (res_y - theta * res_d)
    se = np.sqrt(np.mean(psi ** 2) / np.mean(res_d ** 2) ** 2 / n)
    return {"theta": theta, "se": se, "ci": (theta - 1.96 * se, theta + 1.96 * se),
            "oof_r2_y": float(np.mean(r2["y"])), "oof_r2_d": float(np.mean(r2["d"]))}


def linear_check(y, d, x, folds=5, seed=0):
    """DML with OLS nuisances is the Frisch-Waugh-Lovell estimate, so it must match
    OLS of y on d and all controls up to cross-fitting noise. A gap that is small next to the standard error is cross-fitting
    noise; one well beyond it points to a bug."""
    dml = dml_plr(y, d, x, make_learner=LinearRegression, folds=folds, seed=seed)["theta"]
    ols = sm.OLS(y, sm.add_constant(np.column_stack([d, x]))).fit().params[1]
    return {"dml_linear": dml, "ols_all_controls": ols, "gap": abs(dml - ols)}


def _demo():
    rng = np.random.default_rng(7)
    n, p, theta = 1500, 60, 1.0
    x = rng.normal(size=(n, p))
    d = 0.8 * x[:, 0] + 0.5 * x[:, 1] + rng.normal(size=n)
    y = theta * d + 1.2 * x[:, 0] - 0.7 * x[:, 2] + np.sin(x[:, 3]) + rng.normal(size=n)
    print(f"true effect {theta}, n={n}, controls={p}")
    for name, out in (("PDS-lasso", pds_lasso(y, d, x)), ("DML (forest nuisances)", dml_plr(y, d, x))):
        print(name, {k: (tuple(round(float(a), 3) for a in v) if isinstance(v, tuple)
                         else v if isinstance(v, int) else round(float(v), 3)) for k, v in out.items()})
    print("linear check", {k: round(float(v), 4) for k, v in linear_check(y, d, x).items()})


if __name__ == "__main__":
    _demo()
