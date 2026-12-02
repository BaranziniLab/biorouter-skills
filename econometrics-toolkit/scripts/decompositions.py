#!/usr/bin/env python3
"""Gap decompositions for disparities work: Oaxaca-Blinder, Kitagawa, Gelbach.

Standard library plus NumPy only. Each function is exact: its parts add up to
the quantity it splits, which the self-test (`--selftest`) checks on invented
data. These are accounting identities. They describe how a gap or a coefficient
change is distributed; they do not say what caused it.

Import the functions, or run:
  python3 -I decompositions.py --selftest
"""

import argparse
import json

import numpy as np


def ols(y, x):
    """Coefficients of y on x (x already holds a constant column)."""
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    return coef


def oaxaca_blinder(y_a, x_a, y_b, x_b, reference="pooled_with_group"):
    """Split mean(y_a) - mean(y_b) into explained and unexplained parts.

    x_a and x_b hold a constant column and the covariates, in the same order.
    reference:
      "a" or "b"             the named group's coefficients are the benchmark
      "pooled"               pooled regression without a group indicator
      "pooled_with_group"    pooled regression that includes a group indicator
                             (the indicator's coefficient is left out of beta*)
    Returns a dict with the gap, the two-fold split (explained, unexplained) and
    the three-fold split (endowments, coefficients, interaction).
    """
    beta_a, beta_b = ols(y_a, x_a), ols(y_b, x_b)
    xbar_a, xbar_b = x_a.mean(axis=0), x_b.mean(axis=0)
    if reference == "a":
        star = beta_a
    elif reference == "b":
        star = beta_b
    elif reference == "pooled":
        star = ols(np.concatenate([y_a, y_b]), np.vstack([x_a, x_b]))
    elif reference == "pooled_with_group":
        group = np.concatenate([np.ones(len(y_a)), np.zeros(len(y_b))])
        pooled = np.column_stack([np.vstack([x_a, x_b]), group])
        star = ols(np.concatenate([y_a, y_b]), pooled)[:-1]
    else:
        raise ValueError("reference must be a, b, pooled or pooled_with_group")
    gap = float(y_a.mean() - y_b.mean())
    explained = float((xbar_a - xbar_b) @ star)
    unexplained = float(xbar_a @ (beta_a - star) + xbar_b @ (star - beta_b))
    # Fitted means equal observed means in a regression with a constant, so the
    # two parts add up to the gap for any benchmark vector beta*.
    endowments = float((xbar_a - xbar_b) @ beta_b)
    coefficients = float(xbar_b @ (beta_a - beta_b))
    interaction = float((xbar_a - xbar_b) @ (beta_a - beta_b))
    return {
        "gap": gap,
        "explained": explained,
        "unexplained": unexplained,
        "endowments": endowments,
        "coefficients": coefficients,
        "interaction": interaction,
    }


def kitagawa(rate_a, share_a, rate_b, share_b):
    """Symmetric Kitagawa split of a difference in overall rates.

    rate_x[c] is the rate in category c for group x and share_x[c] the group's
    share of its population in category c (shares sum to 1). Returns the gap
    in overall rates, the composition part and the rate part, by category.
    """
    rate_a, share_a = np.asarray(rate_a, float), np.asarray(share_a, float)
    rate_b, share_b = np.asarray(rate_b, float), np.asarray(share_b, float)
    mean_rate = (rate_a + rate_b) / 2
    mean_share = (share_a + share_b) / 2
    composition = (share_a - share_b) * mean_rate
    rate = mean_share * (rate_a - rate_b)
    gap = float(share_a @ rate_a - share_b @ rate_b)
    return {
        "gap": gap,
        "composition": float(composition.sum()),
        "rate": float(rate.sum()),
        "composition_by_category": composition.tolist(),
        "rate_by_category": rate.tolist(),
    }


def gelbach(y, x_base, x_added):
    """Gelbach (2016) decomposition of the change in base coefficients.

    x_base holds the constant and the base covariates; x_added the covariates
    added in the full model. For each added covariate k, the contribution to the
    change in each base coefficient is Gamma_k * beta_full_k, where Gamma_k
    comes from regressing added covariate k on the base covariates. The
    contributions add up exactly to beta_base - beta_full (base part), and the
    result does not depend on the order in which covariates are added.
    """
    k_base = x_base.shape[1]
    beta_base = ols(y, x_base)
    full = np.hstack([x_base, x_added])
    beta_full = ols(y, full)
    gamma = np.linalg.lstsq(x_base, x_added, rcond=None)[0]  # k_base x k_added
    contrib = gamma * beta_full[k_base:]                      # k_base x k_added
    return {
        "beta_base": beta_base.tolist(),
        "beta_full_base_part": beta_full[:k_base].tolist(),
        "change": (beta_base - beta_full[:k_base]).tolist(),
        "contribution_by_added_covariate": contrib.tolist(),
        "contribution_sum": contrib.sum(axis=1).tolist(),
    }


def selftest():
    rng = np.random.default_rng(11)
    n_a, n_b = 400, 600
    edu_a = rng.normal(13, 2, n_a)
    edu_b = rng.normal(12, 2, n_b)
    exp_a = rng.normal(10, 4, n_a)
    exp_b = rng.normal(11, 4, n_b)
    x_a = np.column_stack([np.ones(n_a), edu_a, exp_a])
    x_b = np.column_stack([np.ones(n_b), edu_b, exp_b])
    y_a = x_a @ np.array([1.0, 0.10, 0.03]) + rng.normal(0, 0.5, n_a)
    y_b = x_b @ np.array([0.8, 0.08, 0.03]) + rng.normal(0, 0.5, n_b)
    checks = {}
    for ref in ("a", "b", "pooled", "pooled_with_group"):
        r = oaxaca_blinder(y_a, x_a, y_b, x_b, reference=ref)
        checks[f"oaxaca_two_fold_{ref}"] = abs(r["explained"] + r["unexplained"] - r["gap"]) < 1e-9
        three = r["endowments"] + r["coefficients"] + r["interaction"]
        checks[f"oaxaca_three_fold_{ref}"] = abs(three - r["gap"]) < 1e-9
    k = kitagawa([0.10, 0.30, 0.50], [0.5, 0.3, 0.2], [0.08, 0.25, 0.45], [0.2, 0.3, 0.5])
    checks["kitagawa"] = abs(k["composition"] + k["rate"] - k["gap"]) < 1e-12
    x1 = np.column_stack([np.ones(500), rng.normal(0, 1, 500)])
    z = np.column_stack([0.6 * x1[:, 1] + rng.normal(0, 1, 500), rng.normal(0, 1, 500)])
    y = x1 @ np.array([0.5, 1.0]) + z @ np.array([0.7, -0.4]) + rng.normal(0, 1, 500)
    g = gelbach(y, x1, z)
    checks["gelbach_adds_up"] = bool(
        np.allclose(g["contribution_sum"], g["change"], atol=1e-9))
    order = gelbach(y, x1, z[:, ::-1])
    checks["gelbach_order_invariant"] = bool(
        np.allclose(order["contribution_sum"], g["contribution_sum"], atol=1e-9))
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if not args.selftest:
        ap.print_help()
        return 2
    checks = selftest()
    print(json.dumps(checks, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
