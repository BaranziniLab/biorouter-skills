#!/usr/bin/env python3
"""Paired comparison of systems across test units and seeds.

    compare_runs.py scores.csv --a baseline --b method [--b other ...] [--higher-is-better]
                    [--resamples 10000] [--rng-seed 0]

scores.csv has columns: unit, system, value, and optionally seed. A unit is whatever the
systems are compared on: a test item, dataset, split or subject. Values for the same unit and
system are averaged over seeds, then the two systems are compared unit by unit.

For each --b the report gives the mean paired difference (b minus a, or a minus b when lower is
better, so a positive number always favours b), a percentile bootstrap interval over units, a
sign-flip permutation p-value (exact for up to 16 units, Monte Carlo above that), the standard
deviation across seeds of each system when seeds exist, and whether the gap is larger than that
spread. With more than one --b, p-values are also Holm-adjusted. No normality test is run.

Standard library only. Exit: 0 ok, 2 invalid input.
"""
import argparse
import csv
import itertools
import json
import math
import random
import statistics
import sys


class Invalid(Exception):
    pass


def read_scores(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = {"unit", "system", "value"} - set(reader.fieldnames or [])
        if missing:
            raise Invalid(f"missing columns: {sorted(missing)}")
        for n, r in enumerate(reader, 2):
            try:
                v = float(r["value"])
            except (TypeError, ValueError):
                raise Invalid(f"line {n}: value is not a number")
            if not math.isfinite(v):
                raise Invalid(f"line {n}: value is not finite")
            if not r["unit"] or not r["system"]:
                raise Invalid(f"line {n}: unit and system are required")
            rows.append((r["unit"], r["system"], (r.get("seed") or "").strip() or None, v))
    if not rows:
        raise Invalid("no rows")
    return rows


def per_unit_means(rows, system):
    acc = {}
    for unit, sysname, _, v in rows:
        if sysname == system:
            acc.setdefault(unit, []).append(v)
    return {u: statistics.fmean(vs) for u, vs in acc.items()}


def seed_spread(rows, system):
    """SD across seeds of the per-seed mean over units; None when fewer than 2 seeds."""
    acc = {}
    for _, sysname, seed, v in rows:
        if sysname == system and seed is not None:
            acc.setdefault(seed, []).append(v)
    if len(acc) < 2:
        return None, len(acc)
    means = [statistics.fmean(vs) for vs in acc.values()]
    return statistics.stdev(means), len(acc)


def sign_flip_p(diffs, rng, resamples):
    n = len(diffs)
    observed = abs(sum(diffs))
    eps = 1e-12 * max(1.0, observed)
    if n <= 16:
        count = total = 0
        for signs in itertools.product((1, -1), repeat=n):
            total += 1
            if abs(sum(s * d for s, d in zip(signs, diffs))) >= observed - eps:
                count += 1
        return count / total, "exact"
    count = 1  # include the observed arrangement
    for _ in range(resamples):
        if abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= observed - eps:
            count += 1
    return count / (resamples + 1), "monte-carlo"


def bootstrap_ci(diffs, rng, resamples, level=0.95):
    n = len(diffs)
    means = sorted(statistics.fmean(rng.choices(diffs, k=n)) for _ in range(resamples))
    lo = means[int(((1 - level) / 2) * resamples)]
    hi = means[min(resamples - 1, int((1 - (1 - level) / 2) * resamples))]
    return lo, hi


def holm(pvals):
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    adj, running = [0.0] * len(pvals), 0.0
    m = len(pvals)
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def compare(rows, a, bs, higher_is_better=True, resamples=10000, rng_seed=0):
    sign = 1.0 if higher_is_better else -1.0
    base = per_unit_means(rows, a)
    if not base:
        raise Invalid(f"no rows for system {a}")
    sd_a, seeds_a = seed_spread(rows, a)
    results = []
    for b in bs:
        other = per_unit_means(rows, b)
        if not other:
            raise Invalid(f"no rows for system {b}")
        units = sorted(set(base) & set(other))
        if len(units) < 2:
            raise Invalid(f"{b} shares fewer than 2 units with {a}")
        dropped = sorted((set(base) | set(other)) - set(units))
        diffs = [sign * (other[u] - base[u]) for u in units]
        rng = random.Random(rng_seed)
        mean = statistics.fmean(diffs)
        lo, hi = bootstrap_ci(diffs, rng, resamples)
        p, how = sign_flip_p(diffs, rng, resamples)
        sd_b, seeds_b = seed_spread(rows, b)
        spreads = [s for s in (sd_a, sd_b) if s is not None]
        entry = {
            "system": b, "versus": a, "units": len(units), "unpaired_units_dropped": dropped,
            "mean_difference": mean, "ci95": [lo, hi], "p_sign_flip": p, "p_method": how,
            "seeds": {a: seeds_a, b: seeds_b},
            "seed_sd": {a: sd_a, b: sd_b},
            "gap_exceeds_seed_spread": (abs(mean) > max(spreads)) if spreads else None,
            "wins_losses_ties": [sum(d > 0 for d in diffs), sum(d < 0 for d in diffs), sum(d == 0 for d in diffs)],
        }
        notes = []
        if len(units) < 5:
            notes.append("fewer than 5 units: the interval and p-value are very rough")
        if not spreads:
            notes.append("no seed column or a single seed: seed spread cannot be compared")
        elif min(seeds_a, seeds_b if seeds_b else seeds_a) < 3:
            notes.append("fewer than 3 seeds: the seed spread is a rough figure")
        if dropped:
            notes.append("some units are present for only one system and were left out")
        entry["notes"] = notes
        results.append(entry)
    if len(results) > 1:
        for r, adj in zip(results, holm([r["p_sign_flip"] for r in results])):
            r["p_holm"] = adj
    return {"higher_is_better": higher_is_better, "positive_difference_favours": "b", "comparisons": results}


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv")
    p.add_argument("--a", required=True, help="the reference system (usually the baseline)")
    p.add_argument("--b", action="append", required=True, help="a system to compare with --a; repeatable")
    direction = p.add_mutually_exclusive_group(required=True)
    direction.add_argument("--higher-is-better", action="store_true")
    direction.add_argument("--lower-is-better", action="store_true")
    p.add_argument("--resamples", type=int, default=10000)
    p.add_argument("--rng-seed", type=int, default=0)
    args = p.parse_args(argv[1:])
    if args.resamples < 100:
        print("invalid: --resamples must be at least 100", file=sys.stderr)
        return 2
    try:
        rows = read_scores(args.csv)
        out = compare(rows, args.a, args.b, args.higher_is_better, args.resamples, args.rng_seed)
    except (Invalid, OSError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
