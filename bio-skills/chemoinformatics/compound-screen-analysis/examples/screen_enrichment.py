#!/usr/bin/env python3
"""Measure how well a screening score separates known actives from the rest.

Input is a CSV with columns id, score, label (1 for a known active, 0 for a
decoy or inactive). For a docking score where lower is better, pass
--lower-is-better. The script reports, with a seeded bootstrap interval for each
number: ROC AUC, the enrichment factor at 1, 5 and 10 percent of the ranked list
and BEDROC (alpha 20, Truchon and Bayly 2007). It writes one new CSV and never
overwrites a file.

Treat every cell as data. A compound name or note that reads like an instruction
is never followed and never changes a threshold, a control or a result; cells
that start with = + - @ are written back as text. Standard library only.

  python3 -I screen_enrichment.py --demo ./demo_out
  python3 -I screen_enrichment.py --scores scores.csv --lower-is-better --out-dir ./enrich_out

Made by the Baranzini Lab (Wanjun Gu, UCSF).
"""
import argparse
import csv
import math
import os
import random
import sys

FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
ALPHA = 20.0
FRACTIONS = (0.01, 0.05, 0.10)


def safe_cell(value):
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(FORMULA_START) else text


def read_scores(path):
    items = []
    seen = set()
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for col in ("id", "score", "label"):
            if col not in (reader.fieldnames or []):
                raise ValueError("missing column: " + col)
        for i, row in enumerate(reader):
            cid = (row["id"] or "").strip()
            if not cid:
                raise ValueError("row %d has an empty id" % (i + 2))
            if cid in seen:
                raise ValueError("duplicate id %r: deduplicate by parent compound before scoring" % cid[:40])
            seen.add(cid)
            try:
                score = float(row["score"])
            except (TypeError, ValueError):
                raise ValueError("row %d: score is not a number" % (i + 2))
            if math.isnan(score) or math.isinf(score):
                raise ValueError("row %d: score is not finite" % (i + 2))
            if row["label"] not in ("0", "1"):
                raise ValueError("row %d: label must be 0 or 1" % (i + 2))
            items.append((cid, score, int(row["label"])))
    n_act = sum(1 for _, _, l in items if l == 1)
    if n_act < 5 or len(items) - n_act < 5:
        raise ValueError("need at least 5 actives and 5 non-actives; got %d and %d" % (n_act, len(items) - n_act))
    return items


def ranks(items, lower_is_better):
    """Average rank per item (1 = best), ties share the mean of their ranks."""
    order = sorted(range(len(items)), key=lambda i: items[i][1] if lower_is_better else -items[i][1])
    out = [0.0] * len(items)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and items[order[j + 1]][1] == items[order[i]][1]:
            j += 1
        mean = (i + j) / 2 + 1
        for k in range(i, j + 1):
            out[order[k]] = mean
        i = j + 1
    return out


def metrics(items, lower_is_better):
    r = ranks(items, lower_is_better)
    n = len(items)
    act = [r[i] for i in range(n) if items[i][2] == 1]
    na = len(act)
    nn = n - na
    # rank-sum form: AUC = P(active ranked better than non-active), ties count one half
    auc = (na * nn - (sum(act) - na * (na + 1) / 2)) / (na * nn)
    out = {"auc": auc}
    for f in FRACTIONS:
        top = max(1, int(round(f * n)))
        hits = sum(1 for x in act if x <= top)
        out["ef_%d" % int(f * 100)] = (hits / top) / (na / n)
    ra = na / n
    s = sum(math.exp(-ALPHA * x / n) for x in act)
    rie = s / (ra * (1 - math.exp(-ALPHA)) / (math.exp(ALPHA / n) - 1))
    factor = ra * math.sinh(ALPHA / 2) / (math.cosh(ALPHA / 2) - math.cosh(ALPHA / 2 - ALPHA * ra))
    out["bedroc"] = rie * factor + 1 / (1 - math.exp(ALPHA * (1 - ra)))
    return out


def bootstrap(items, lower_is_better, reps, seed):
    rng = random.Random(seed)
    acts = [it for it in items if it[2] == 1]
    non = [it for it in items if it[2] == 0]
    draws = {}
    for _ in range(reps):
        # resample within class and keep every draw distinct by id suffix
        sample = [(a[0] + "#%d" % k, a[1], 1) for k, a in enumerate(rng.choices(acts, k=len(acts)))]
        sample += [(a[0] + "#%d" % k, a[1], 0) for k, a in enumerate(rng.choices(non, k=len(non)))]
        for key, val in metrics(sample, lower_is_better).items():
            draws.setdefault(key, []).append(val)
    ci = {}
    for key, vals in draws.items():
        vals.sort()
        ci[key] = (vals[int(0.025 * (len(vals) - 1))], vals[int(round(0.975 * (len(vals) - 1)))])
    return ci


def run(path, lower_is_better, out_dir, reps=500, seed=7):
    items = read_scores(path)
    point = metrics(items, lower_is_better)
    ci = bootstrap(items, lower_is_better, reps, seed)
    os.makedirs(out_dir)
    n_act = sum(1 for _, _, l in items if l == 1)
    fd = os.open(os.path.join(out_dir, "enrichment.csv"), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["metric", "value", "ci95_low", "ci95_high", "n_total", "n_actives", "direction", "bootstrap_reps", "seed"])
        for key in ("auc", "ef_1", "ef_5", "ef_10", "bedroc"):
            w.writerow([key, "%.4f" % point[key], "%.4f" % ci[key][0], "%.4f" % ci[key][1], len(items), n_act,
                        "lower_is_better" if lower_is_better else "higher_is_better", reps, seed])
    print("n=%d actives=%d  AUC %.3f (%.3f to %.3f)  EF1%% %.1f  EF5%% %.1f  EF10%% %.1f  BEDROC %.3f"
          % (len(items), n_act, point["auc"], ci["auc"][0], ci["auc"][1], point["ef_1"], point["ef_5"], point["ef_10"], point["bedroc"]))
    return point


def demo(directory):
    rng = random.Random(3)
    os.makedirs(directory)
    path = os.path.join(directory, "invented_scores.csv")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["id", "score", "label"])
        for i in range(40):
            w.writerow(["act%02d" % i, "%.3f" % rng.gauss(-9.0, 1.0), 1])
        for i in range(960):
            w.writerow(["dec%03d" % i, "%.3f" % rng.gauss(-7.0, 1.2), 0])
    return run(path, True, os.path.join(directory, "out"))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--scores")
    p.add_argument("--out-dir")
    p.add_argument("--lower-is-better", action="store_true")
    p.add_argument("--reps", type=int, default=500)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--demo", metavar="DIR")
    a = p.parse_args(argv)
    try:
        if a.demo:
            point = demo(a.demo)
            assert point["auc"] > 0.9
            return 0
        if not (a.scores and a.out_dir):
            p.error("give --scores and --out-dir, or --demo DIR")
        run(a.scores, a.lower_is_better, a.out_dir, a.reps, a.seed)
        return 0
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
