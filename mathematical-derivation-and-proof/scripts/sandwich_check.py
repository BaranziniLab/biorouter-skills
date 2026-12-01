#!/usr/bin/env python3
"""Check a derived sandwich variance against a simulation, on invented data.

This is the shape of the simulation hand-off in new-estimator theory: a
derivation says the slope of an ordinary least squares fit has asymptotic
variance Q^-1 E[e^2 x x'] Q^-1 when the errors are heteroskedastic, and the
naive formula sigma^2 Q^-1 is wrong. The script draws data from a known model
with a known seed, and compares, for the slope:

  - the Monte Carlo variance of the estimate over many replications,
  - the mean of the sandwich variance estimate (the derived formula),
  - the mean of the naive variance estimate (the formula that ignores the
    heteroskedasticity), and
  - the coverage of the nominal 95 percent Wald interval built from each.

Standard library only; no files, no network. Run with
`python3 -I sandwich_check.py`. It takes a few seconds and prints a table.
Change N, REPS or SEED on the command line: `python3 -I sandwich_check.py 200 2000 20261201`.
"""

import math
import random
import sys

N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
REPS = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 20261201
B0, B1 = 1.0, 2.0  # the true intercept and slope of the invented model


def one_replication(rng):
    x = [rng.uniform(0.0, 2.0) for _ in range(N)]
    # error standard deviation grows with x: heteroskedastic by design
    y = [B0 + B1 * xi + rng.gauss(0.0, 0.1 + 0.9 * xi ** 2) for xi in x]
    xbar = sum(x) / N
    ybar = sum(y) / N
    sxx = sum((xi - xbar) ** 2 for xi in x)
    b1 = sum((xi - xbar) * (yi - ybar) for xi, yi in zip(x, y)) / sxx
    b0 = ybar - b1 * xbar
    resid = [yi - b0 - b1 * xi for xi, yi in zip(x, y)]
    # Sandwich (HC0) for the slope: sum (x_i - xbar)^2 e_i^2 / sxx^2.
    v_sand = sum(((xi - xbar) ** 2) * (ei ** 2) for xi, ei in zip(x, resid)) / sxx ** 2
    # Naive: s^2 / sxx with s^2 the residual variance.
    s2 = sum(ei ** 2 for ei in resid) / (N - 2)
    v_naive = s2 / sxx
    return b1, v_sand, v_naive


def main():
    rng = random.Random(SEED)
    est, vs, vn = [], [], []
    cover_s = cover_n = 0
    for _ in range(REPS):
        b1, v_sand, v_naive = one_replication(rng)
        est.append(b1)
        vs.append(v_sand)
        vn.append(v_naive)
        cover_s += abs(b1 - B1) <= 1.96 * math.sqrt(v_sand)
        cover_n += abs(b1 - B1) <= 1.96 * math.sqrt(v_naive)
    mean_est = sum(est) / REPS
    mc_var = sum((e - mean_est) ** 2 for e in est) / (REPS - 1)
    mc_se_of_var = mc_var * math.sqrt(2.0 / (REPS - 1))  # normal-theory Monte Carlo error
    print(f"n = {N}, replications = {REPS}, seed = {SEED}, true slope = {B1}")
    print(f"mean estimate           {mean_est:.4f}")
    print(f"Monte Carlo variance    {mc_var:.5f}   (about +/- {mc_se_of_var:.5f})")
    print(f"mean sandwich variance  {sum(vs) / REPS:.5f}   coverage {cover_s / REPS:.3f}")
    print(f"mean naive variance     {sum(vn) / REPS:.5f}   coverage {cover_n / REPS:.3f}")
    ratio = (sum(vs) / REPS) / mc_var
    print(f"sandwich / Monte Carlo  {ratio:.3f}   (1 means the derived formula matches)")


if __name__ == "__main__":
    main()
