#!/usr/bin/env python3
"""Paired comparison of two skills, prompts or models on the same benchmark tasks.

Standard library only. Two variants are run on the same tasks, so the data are
pairs and the unit is the task. A task may have several runs per variant; the
runs are averaged within the task first, so the repeated runs of one task never
count as extra evidence about the variants.

Input: two JSON files, each {"task_id": score} or {"task_id": [score, ...]}.
Scores are the 0 to 3 rubric, or 0/1 for pass or fail.

Output (JSON): number of pairs, mean score of each variant, mean paired
difference, a bootstrap percentile interval for it (seeded), the exact two-sided
sign test on the non-tied pairs, an exact paired sign-flip permutation test
(Monte Carlo when there are more than 16 pairs), the standardized paired effect
dz, and McNemar's exact test when every score is 0 or 1. With few tasks the
intervals are wide: that is the result, not a bug.

Run:
  python3 -I paired_stats.py A.json B.json [--resamples 10000] [--seed 1]
"""

import argparse
import itertools
import json
import math
import random
import sys


def mean(xs):
    return sum(xs) / len(xs)


def task_scores(d):
    out = {}
    for k, v in d.items():
        vals = v if isinstance(v, list) else [v]
        if not vals or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in vals):
            raise ValueError(f"task {k!r} needs numeric scores")
        out[k] = mean(vals)
    return out


def sign_test(diffs):
    """Exact two-sided binomial test on the signs of the non-zero differences."""
    pos = sum(d > 0 for d in diffs)
    neg = sum(d < 0 for d in diffs)
    n = pos + neg
    if n == 0:
        return {"n_nonzero": 0, "a_better": 0, "b_better": 0, "p": 1.0}
    k = min(pos, neg)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return {"n_nonzero": n, "a_better": pos, "b_better": neg, "p": min(1.0, 2 * tail)}


def sign_flip_test(diffs, rng, monte_carlo=20000, exact_limit=16):
    """Paired permutation test: under no difference, each pair's sign is arbitrary."""
    obs = abs(sum(diffs))
    n = len(diffs)
    eps = 1e-12
    if n <= exact_limit:
        total = 2 ** n
        hits = sum(1 for signs in itertools.product((1, -1), repeat=n)
                   if abs(sum(s * d for s, d in zip(signs, diffs))) >= obs - eps)
        return {"p": hits / total, "method": f"exact, {total} sign patterns"}
    hits = 0
    for _ in range(monte_carlo):
        s = sum(d if rng.random() < 0.5 else -d for d in diffs)
        if abs(s) >= obs - eps:
            hits += 1
    return {"p": (hits + 1) / (monte_carlo + 1), "method": f"Monte Carlo, {monte_carlo} draws"}


def bootstrap_interval(diffs, rng, resamples=10000, level=0.95):
    n = len(diffs)
    means = sorted(mean([diffs[rng.randrange(n)] for _ in range(n)]) for _ in range(resamples))
    lo = means[int((1 - level) / 2 * resamples)]
    hi = means[min(resamples - 1, int((1 + level) / 2 * resamples))]
    return lo, hi


def compare(a, b, resamples=10000, seed=1):
    sa, sb = task_scores(a), task_scores(b)
    tasks = sorted(set(sa) & set(sb))
    if len(tasks) < 2:
        raise ValueError("need at least two tasks scored by both variants")
    only = sorted(set(sa) ^ set(sb))
    xa, xb = [sa[t] for t in tasks], [sb[t] for t in tasks]
    diffs = [p - q for p, q in zip(xa, xb)]
    rng = random.Random(seed)
    lo, hi = bootstrap_interval(diffs, rng, resamples)
    sd = math.sqrt(sum((d - mean(diffs)) ** 2 for d in diffs) / (len(diffs) - 1))
    out = {
        "pairs": len(tasks),
        "tasks_in_only_one_file": only,
        "mean_a": round(mean(xa), 4), "mean_b": round(mean(xb), 4),
        "mean_difference_a_minus_b": round(mean(diffs), 4),
        "bootstrap_95_interval": [round(lo, 4), round(hi, 4)],
        "sign_test": sign_test(diffs),
        "sign_flip_test": sign_flip_test(diffs, rng),
        "dz": round(mean(diffs) / sd, 4) if sd > 0 else None,
    }
    if all(x in (0, 1) for x in xa + xb):
        b01 = sum(1 for p, q in zip(xa, xb) if p == 1 and q == 0)
        c10 = sum(1 for p, q in zip(xa, xb) if p == 0 and q == 1)
        out["mcnemar_exact"] = {"a_only_passes": b01, "b_only_passes": c10, **{
            k: v for k, v in sign_test([1] * b01 + [-1] * c10).items() if k == "p"}}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--resamples", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    with open(args.a) as fa, open(args.b) as fb:
        result = compare(json.load(fa), json.load(fb), args.resamples, args.seed)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
