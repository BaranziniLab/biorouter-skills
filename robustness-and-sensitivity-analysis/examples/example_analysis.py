#!/usr/bin/env python3
"""Invented-data example for the specification contract. Not a real analysis.

Simulates a small cohort (known true effect 0.30, one measured confounder, one
outlier cluster), then estimates the exposure effect under the parameters in the
specification: whether to adjust for the confounder, whether to trim the outliers,
and which outcome window to use. Standard library only.

    python3 example_analysis.py --spec spec.json --output result.json
"""
import argparse
import json
import math
import random
import statistics


def simulate(seed, n=600):
    rng = random.Random(seed)
    rows = []
    for _ in range(n):
        c = rng.gauss(0, 1)
        e = 1 if rng.random() < 1 / (1 + math.exp(-0.8 * c)) else 0
        y = 0.30 * e + 0.50 * c + rng.gauss(0, 1)
        if rng.random() < 0.02:
            y += 8.0
        rows.append((e, c, y))
    return rows


def ols_exposure(rows, adjust):
    """Exposure coefficient and its standard error, with or without the confounder."""
    if not adjust:
        y1 = [y for e, c, y in rows if e == 1]
        y0 = [y for e, c, y in rows if e == 0]
        est = statistics.mean(y1) - statistics.mean(y0)
        se = math.sqrt(statistics.variance(y1) / len(y1) + statistics.variance(y0) / len(y0))
        return est, se
    n = len(rows)
    ex, cx, yv = [r[0] for r in rows], [r[1] for r in rows], [r[2] for r in rows]
    me, mc, my = sum(ex) / n, sum(cx) / n, sum(yv) / n
    see = sum((e - me) ** 2 for e in ex)
    scc = sum((c - mc) ** 2 for c in cx)
    sec = sum((e - me) * (c - mc) for e, c in zip(ex, cx))
    sey = sum((e - me) * (y - my) for e, y in zip(ex, yv))
    scy = sum((c - mc) * (y - my) for c, y in zip(cx, yv))
    det = see * scc - sec ** 2
    b_e = (sey * scc - scy * sec) / det
    b_c = (scy * see - sey * sec) / det
    a = my - b_e * me - b_c * mc
    resid = [y - a - b_e * e - b_c * c for e, c, y in rows]
    s2 = sum(r * r for r in resid) / (n - 3)
    return b_e, math.sqrt(s2 * scc / det)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    p = spec["parameters"]
    rows = simulate(spec["seed"])
    if p.get("trim_outliers"):
        rows = [r for r in rows if abs(r[2]) < 5]
    est, se = ols_exposure(rows, bool(p.get("adjust_confounder", True)))
    qc, note = "pass", "invented data"
    if p.get("force_failure"):
        qc, note = "fail", "forced failure to show it stays in the table"
    out = {"schemaVersion": 1, "metric": spec["metric"], "unit": spec["unit"], "qc": qc, "notes": note,
           "sampleSize": len(rows)}
    if qc != "fail":
        out.update(estimate=est, interval={"low": est - 1.96 * se, "high": est + 1.96 * se, "level": 0.95})
    json.dump(out, open(a.output, "w"), indent=2)


if __name__ == "__main__":
    main()
