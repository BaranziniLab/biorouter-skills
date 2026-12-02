#!/usr/bin/env python3
"""Intervals, paired tests and noise floors for evaluation results (stdlib only).

Made by the Baranzini Lab (Wanjun Gu, UCSF).

  python3 -I eval_stats.py interval 41 50            # Wilson and Clopper-Pearson for 41 of 50
  python3 -I eval_stats.py mcnemar 12 3              # exact paired test, b and c discordant counts
  python3 -I eval_stats.py floor 25 2                # noise floor for n cases and R repeats
  python3 -I eval_stats.py paired a.json b.json      # two {case_id: 0 or 1} files, shared items only
  python3 -I eval_stats.py kappa labels.json key.json

No network, no subprocess, no file is written.
"""

import argparse
import json
import math
import random
import sys

Z95 = 1.959963984540054


def wilson(k, n, z=Z95):
    """Wilson score interval for k successes of n (95 percent by default)."""
    if n <= 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def _binom_cdf(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p), summed in log space."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    total = 0.0
    for i in range(k + 1):
        logterm = (math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                   + i * math.log(p) + (n - i) * math.log1p(-p))
        total += math.exp(logterm)
    return min(1.0, total)


def clopper_pearson(k, n, alpha=0.05):
    """Exact interval by bisection on the binomial tail."""
    if n <= 0:
        return (float("nan"), float("nan"))

    def solve(target, upper_tail):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            mid = (lo + hi) / 2
            if upper_tail:
                value = 1.0 - _binom_cdf(k - 1, n, mid)  # P(X >= k)
                if value < target:
                    lo = mid
                else:
                    hi = mid
            else:
                value = _binom_cdf(k, n, mid)  # P(X <= k)
                if value > target:
                    lo = mid
                else:
                    hi = mid
        return (lo + hi) / 2

    low = 0.0 if k == 0 else solve(alpha / 2, True)
    high = 1.0 if k == n else solve(alpha / 2, False)
    return (low, high)


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p from the discordant counts b (A only) and c (B only)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2.0 * _binom_cdf(k, n, 0.5))


def noise_floor(n_cases, repeats=1, p=0.5):
    """Half-width of a 95 percent interval on ONE pass rate, from case sampling.

    Repeats of the same case do not add independent cases, so they do not shrink this term:
    it depends on n_cases only. Repeats reduce only within-case decoding noise, which is a
    separate and usually smaller part. The repeats argument is accepted and ignored here.
    """
    return Z95 * math.sqrt(p * (1 - p) / n_cases)


def paired_floor(n_cases, discordance=0.3):
    """Half-width of a 95 percent interval on the DIFFERENCE of two pass rates over the same cases.

    discordance is the share of cases where the two systems disagree (one passes, one fails).
    The per-case difference has variance about equal to that share, so the half-width is
    1.96 * sqrt(discordance / n). Use the observed share from a pilot when you have one.
    """
    return Z95 * math.sqrt(discordance / n_cases)


def paired_bootstrap(a, b, draws=5000, seed=0):
    """Bootstrap interval for mean(a) - mean(b) over shared items, resampling items."""
    ids = sorted(set(a) & set(b))
    if not ids:
        raise ValueError("no shared items")
    rng = random.Random(seed)
    diffs = [a[i] - b[i] for i in ids]
    means = []
    for _ in range(draws):
        sample = [diffs[rng.randrange(len(diffs))] for _ in diffs]
        means.append(sum(sample) / len(sample))
    means.sort()
    return (means[int(0.025 * draws)], means[int(0.975 * draws) - 1])


def cohen_kappa(x, y):
    """Cohen's kappa for two label lists of equal length."""
    if len(x) != len(y) or not x:
        raise ValueError("label lists must be non-empty and of equal length")
    n = len(x)
    agree = sum(1 for a, b in zip(x, y) if a == b) / n
    labels = set(x) | set(y)
    expected = sum((x.count(l) / n) * (y.count(l) / n) for l in labels)
    if expected >= 1.0:
        return 1.0 if agree == 1.0 else 0.0
    return (agree - expected) / (1 - expected)


def holm(pvalues):
    """Holm step-down adjusted p-values, in the input order."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted = [0.0] * len(pvalues)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(pvalues) - rank) * pvalues[i])
        adjusted[i] = min(1.0, running)
    return adjusted


def compare(a, b):
    ids = sorted(set(a) & set(b))
    only_a = sum(1 for i in ids if a[i] and not b[i])
    only_b = sum(1 for i in ids if b[i] and not a[i])
    return {
        "shared_items": len(ids),
        "a_pass": sum(1 for i in ids if a[i]),
        "b_pass": sum(1 for i in ids if b[i]),
        "a_only": only_a,
        "b_only": only_b,
        "mcnemar_exact_p": mcnemar_exact(only_a, only_b),
        "difference_bootstrap_95": paired_bootstrap(a, b),
    }


def _load_scores(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    return {str(k): int(bool(v)) for k, v in data.items()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("interval"); p.add_argument("k", type=int); p.add_argument("n", type=int)
    p = sub.add_parser("mcnemar"); p.add_argument("b", type=int); p.add_argument("c", type=int)
    p = sub.add_parser("floor"); p.add_argument("cases", type=int); p.add_argument("repeats", type=int)
    p = sub.add_parser("paired"); p.add_argument("a"); p.add_argument("b")
    p = sub.add_parser("kappa"); p.add_argument("labels"); p.add_argument("key")
    args = parser.parse_args(argv)
    if args.cmd == "interval":
        if not 0 <= args.k <= args.n or args.n <= 0:
            parser.error("need 0 <= k <= n and n > 0")
        out = {"k": args.k, "n": args.n, "rate": args.k / args.n,
               "wilson_95": wilson(args.k, args.n), "clopper_pearson_95": clopper_pearson(args.k, args.n)}
    elif args.cmd == "mcnemar":
        out = {"b": args.b, "c": args.c, "p_two_sided_exact": mcnemar_exact(args.b, args.c)}
    elif args.cmd == "floor":
        out = {"cases": args.cases, "repeats": args.repeats,
               "single_rate_half_width_at_p50": noise_floor(args.cases, args.repeats),
               "paired_difference_half_width_at_30pct_discordance": paired_floor(args.cases, 0.3),
               "note": "repeats do not shrink either figure; only more cases do"}
    elif args.cmd == "paired":
        out = compare(_load_scores(args.a), _load_scores(args.b))
    else:
        with open(args.labels, encoding="utf-8") as h1, open(args.key, encoding="utf-8") as h2:
            lab, key = json.load(h1), json.load(h2)
        ids = sorted(set(lab) & set(key))
        out = {"shared_items": len(ids), "kappa": cohen_kappa([lab[i] for i in ids], [key[i] for i in ids])}
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
