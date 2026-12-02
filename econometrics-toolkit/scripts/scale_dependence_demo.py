#!/usr/bin/env python3
"""Show that log(1 + y) and asinh(y) coefficients depend on the unit of y.

Standard library plus NumPy only, invented data. The outcome has many zeros and
a true proportional effect of 20 percent on the mean. The same regression is run
after rescaling y by a factor, and a Poisson pseudo-maximum-likelihood fit
(iteratively reweighted least squares, written out here) is run for comparison.

Run:  python3 -I scale_dependence_demo.py
"""

import json

import numpy as np


def make_data(n=20000, effect=1.20, seed=3):
    rng = np.random.default_rng(seed)
    d = rng.integers(0, 2, n)
    mean = 2.0 * np.where(d == 1, effect, 1.0)
    # About a third zeros plus a heavy right tail, with E[y | d] = mean.
    y = rng.poisson(rng.gamma(shape=0.5, scale=mean / 0.5))
    return d.astype(float), y.astype(float)


def ols_slope(x, y):
    X = np.column_stack([np.ones(len(x)), x])
    return float(np.linalg.lstsq(X, y, rcond=None)[0][1])


def poisson_slope(x, y, iters=50):
    X = np.column_stack([np.ones(len(x)), x])
    beta = np.array([np.log(y.mean() + 1e-9), 0.0])
    for _ in range(iters):
        mu = np.exp(X @ beta)
        z = X @ beta + (y - mu) / mu
        w = mu
        beta = np.linalg.solve(X.T @ (X * w[:, None]), X.T @ (w * z))
    return float(beta[1])


def main():
    d, y = make_data()
    out = {"share_zero": round(float((y == 0).mean()), 3),
           "true_proportional_effect_log_points": round(float(np.log(1.2)), 4)}
    for scale in (1, 10, 1000):
        ys = y * scale
        out[f"log1p_coef_unit_x{scale}"] = round(ols_slope(d, np.log1p(ys)), 4)
        out[f"asinh_coef_unit_x{scale}"] = round(ols_slope(d, np.arcsinh(ys)), 4)
        out[f"poisson_coef_unit_x{scale}"] = round(poisson_slope(d, ys), 4)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
