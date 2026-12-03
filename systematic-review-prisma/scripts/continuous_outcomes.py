#!/usr/bin/env python3
"""Helpers for continuous outcomes in a meta-analysis. Standard library only.

Every result is an approximation that you record with its method and inputs.
Prefer the values a trial reports over anything recovered here.

  sd-from-se   --se S --n N
  sd-from-ci   --lower L --upper U --n N [--level 0.95]
  mean-sd-from-median-iqr  --median M --q1 A --q3 B --n N     (Wan et al. 2014 style estimate)
  change-sd    --sd-pre A --sd-post B --r R                    (SD of the change score)
  design-effect --cluster-size M --icc RHO [--n N]
"""
import argparse
import math
import sys
from statistics import NormalDist

T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262,
        10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110,
        18: 2.101, 19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060,
        26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042}


def t_quantile(p, df):
    """Two-sided critical value for central probability p (for example 0.95)."""
    if df < 1:
        raise ValueError("degrees of freedom must be at least 1")
    if p == 0.95 and df <= 30:
        return T975[df]
    z = NormalDist().inv_cdf(0.5 + p / 2)
    if df < 5:
        raise ValueError("use the 0.95 level for fewer than 5 degrees of freedom")
    return (z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2)
            + (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z) / (384 * df ** 3))


def sd_from_se(se, n):
    if n < 2 or se < 0:
        raise ValueError("need n of at least 2 and a non-negative SE")
    return se * math.sqrt(n)


def sd_from_ci(lower, upper, n, level=0.95):
    if upper < lower:
        raise ValueError("upper bound is below lower bound")
    if n < 2:
        raise ValueError("need n of at least 2")
    crit = t_quantile(level, n - 1)
    return math.sqrt(n) * (upper - lower) / (2 * crit)


def mean_sd_from_median_iqr(median, q1, q3, n):
    if not (q1 <= median <= q3):
        raise ValueError("need q1 <= median <= q3")
    if n < 5:
        raise ValueError("the estimate is not defensible below n = 5")
    mean = (q1 + median + q3) / 3
    sd = (q3 - q1) / (2 * NormalDist().inv_cdf((0.75 * n - 0.125) / (n + 0.25)))
    return mean, sd


def change_sd(sd_pre, sd_post, r):
    if not -1 <= r <= 1:
        raise ValueError("r must be between -1 and 1")
    v = sd_pre ** 2 + sd_post ** 2 - 2 * r * sd_pre * sd_post
    if v < 0:
        raise ValueError("these inputs give a negative variance")
    return math.sqrt(v)


def design_effect(cluster_size, icc, n=None):
    if cluster_size < 1 or not 0 <= icc <= 1:
        raise ValueError("cluster size must be at least 1 and the ICC between 0 and 1")
    de = 1 + (cluster_size - 1) * icc
    return de, (None if n is None else n / de)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("sd-from-se"); a.add_argument("--se", type=float, required=True); a.add_argument("--n", type=int, required=True)
    b = sub.add_parser("sd-from-ci")
    for k in ("lower", "upper"):
        b.add_argument("--" + k, type=float, required=True)
    b.add_argument("--n", type=int, required=True); b.add_argument("--level", type=float, default=0.95)
    c = sub.add_parser("mean-sd-from-median-iqr")
    for k in ("median", "q1", "q3"):
        c.add_argument("--" + k, type=float, required=True)
    c.add_argument("--n", type=int, required=True)
    d = sub.add_parser("change-sd")
    d.add_argument("--sd-pre", type=float, required=True); d.add_argument("--sd-post", type=float, required=True); d.add_argument("--r", type=float, required=True)
    e = sub.add_parser("design-effect")
    e.add_argument("--cluster-size", type=float, required=True); e.add_argument("--icc", type=float, required=True); e.add_argument("--n", type=float)
    x = ap.parse_args(argv)
    try:
        if x.cmd == "sd-from-se":
            print(f"SD = {sd_from_se(x.se, x.n):.4f}")
        elif x.cmd == "sd-from-ci":
            print(f"SD = {sd_from_ci(x.lower, x.upper, x.n, x.level):.4f}  (t critical value with {x.n - 1} df)")
        elif x.cmd == "mean-sd-from-median-iqr":
            m, s = mean_sd_from_median_iqr(x.median, x.q1, x.q3, x.n)
            print(f"mean ~ {m:.4f}, SD ~ {s:.4f}  (assumes an approximately normal outcome; mark as estimated)")
        elif x.cmd == "change-sd":
            print(f"SD of change = {change_sd(x.sd_pre, x.sd_post, x.r):.4f}  (r = {x.r}; repeat with other values of r and report the spread)")
        else:
            de, eff = design_effect(x.cluster_size, x.icc, x.n)
            print(f"design effect = {de:.4f}" + ("" if eff is None else f"; effective n = {eff:.2f}"))
    except ValueError as err:
        print("ERROR: " + str(err), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
