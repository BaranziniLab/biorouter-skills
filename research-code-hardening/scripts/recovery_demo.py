#!/usr/bin/env python3
"""Recovery and coverage on invented data, with only the standard library.

    python3 recovery_demo.py [--n 10] [--reps 20000] [--seed 7] [--mean 3.0] [--sd 2.0]

Simulates `reps` samples of size `n` from a normal distribution with a known mean,
builds a 95 percent interval for the mean two ways (a normal quantile, 1.96, and the
Student t quantile) and reports bias, coverage and interval width, each with its
Monte Carlo standard error. Each replication draws from its own generator, derived from
the root seed, so the study can be rerun replication by replication.

Exit status: 0 when the t interval's coverage is within four Monte Carlo standard errors
of 0.95 and its bias is within four Monte Carlo standard errors of zero; 1 when not;
2 for an unsupported sample size. Written for Biorouter as a worked example of
references/recovery-and-coverage.md.
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import sys

# Two-sided 95 percent Student t quantiles, df = n - 1, from standard tables.
T975 = {5: 2.7764, 10: 2.2622, 20: 2.0930, 30: 2.0452, 100: 1.9842}
Z975 = 1.959964


def replicate(root_seed: int, i: int, n: int, mean: float, sd: float) -> tuple[float, float]:
    """One replication: the sample mean and the sample standard deviation."""
    rng = random.Random(f"{root_seed}:{i}")  # a separate stream per replication
    x = [rng.gauss(mean, sd) for _ in range(n)]
    return statistics.fmean(x), statistics.stdev(x)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--n", type=int, default=10, help=f"sample size, one of {sorted(T975)}")
    ap.add_argument("--reps", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--mean", type=float, default=3.0, help="the true mean")
    ap.add_argument("--sd", type=float, default=2.0, help="the true standard deviation")
    a = ap.parse_args()
    if a.n not in T975:
        print(f"n must be one of {sorted(T975)}", file=sys.stderr)
        return 2
    if a.reps < 100:
        print("reps must be at least 100", file=sys.stderr)
        return 2

    est, hit_z, hit_t, width_z, width_t = [], 0, 0, [], []
    for i in range(a.reps):
        m, s = replicate(a.seed, i, a.n, a.mean, a.sd)
        est.append(m)
        se = s / math.sqrt(a.n)
        hit_z += (m - Z975 * se) <= a.mean <= (m + Z975 * se)
        hit_t += (m - T975[a.n] * se) <= a.mean <= (m + T975[a.n] * se)
        width_z.append(2 * Z975 * se)
        width_t.append(2 * T975[a.n] * se)

    bias = statistics.fmean(est) - a.mean
    bias_mcse = statistics.stdev(est) / math.sqrt(a.reps)
    cov_z, cov_t = hit_z / a.reps, hit_t / a.reps
    mcse = lambda p: math.sqrt(p * (1 - p) / a.reps)  # noqa: E731
    print(f"truth: mean {a.mean}, sd {a.sd}; n {a.n}; {a.reps} replications; seed {a.seed}")
    print(f"bias of the sample mean   {bias:+.4f}  (Monte Carlo SE {bias_mcse:.4f})")
    print(f"normal-quantile interval  coverage {cov_z:.4f}  (MCSE {mcse(cov_z):.4f})  mean width {statistics.fmean(width_z):.3f}")
    print(f"t-quantile interval       coverage {cov_t:.4f}  (MCSE {mcse(cov_t):.4f})  mean width {statistics.fmean(width_t):.3f}")

    ok = abs(cov_t - 0.95) <= 4 * mcse(0.95) and abs(bias) <= 4 * bias_mcse
    print("t interval: " + ("coverage and bias are within four Monte Carlo errors of nominal" if ok else "FAILS the recovery check"))
    if cov_z < 0.95 - 4 * mcse(0.95):
        print("normal-quantile interval: undercovers at this sample size, as expected")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
