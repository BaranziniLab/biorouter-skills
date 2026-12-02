#!/usr/bin/env python3
"""Calibration of predicted risks for a binary outcome, with the recalibration ladder.

Reads a CSV with an outcome column (0 or 1) and a predicted-risk column
(probabilities strictly between 0 and 1), and reports:

  observed / expected (O:E) ratio
  calibration-in-the-large: the intercept with the slope fixed at 1
  calibration slope and intercept: logistic regression of the outcome on logit(p)
  Brier score before and after recalibration-in-the-large and after logistic recalibration

It uses only the standard library, makes no network calls and reads one local
file. The recalibrated Brier scores are APPARENT (fitted and scored on the same
rows); they show what the update would do, not what it would achieve in new
patients. Fit an update on one site's data and score it on later or other data.

Usage:
  python3 calibration_check.py --input preds.csv --outcome y --pred p
  python3 calibration_check.py --selftest
"""
import argparse
import csv
import json
import math
import random
import sys


def logit(p):
    return math.log(p / (1.0 - p))


def expit(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def fit_logistic(x, y, offset=None, fit_slope=True, iters=50):
    """Newton-Raphson for y ~ a + b*x (+ offset). Returns (a, b). Pure Python, small n."""
    n = len(y)
    off = offset if offset is not None else [0.0] * n
    a, b = 0.0, 0.0
    for _ in range(iters):
        g0 = g1 = h00 = h01 = h11 = 0.0
        for i in range(n):
            eta = off[i] + a + (b * x[i] if fit_slope else 0.0)
            p = expit(eta)
            r = y[i] - p
            w = p * (1.0 - p)
            g0 += r
            h00 += w
            if fit_slope:
                g1 += r * x[i]
                h01 += w * x[i]
                h11 += w * x[i] * x[i]
        if fit_slope:
            det = h00 * h11 - h01 * h01
            if det <= 1e-12:
                raise ValueError("calibration model is not identifiable (predictions nearly constant)")
            da = (h11 * g0 - h01 * g1) / det
            db = (h00 * g1 - h01 * g0) / det
        else:
            if h00 <= 1e-12:
                raise ValueError("no information in the predictions")
            da, db = g0 / h00, 0.0
        a, b = a + da, b + db
        if abs(da) + abs(db) < 1e-10:
            break
    return a, (b if fit_slope else 1.0)


def brier(y, p):
    return sum((pi - yi) ** 2 for pi, yi in zip(p, y)) / len(y)


def check(y, p):
    if len(y) != len(p) or len(y) < 20:
        raise ValueError("need at least 20 rows with equal-length outcome and prediction columns")
    if any(v not in (0, 1) for v in y):
        raise ValueError("outcome must be 0 or 1")
    if sum(y) == 0 or sum(y) == len(y):
        raise ValueError("outcome has only one class")
    if any(not (0.0 < v < 1.0) for v in p):
        raise ValueError("predictions must be probabilities strictly between 0 and 1")
    lp = [logit(v) for v in p]
    citl, _ = fit_logistic(lp, y, offset=lp, fit_slope=False)
    a, b = fit_logistic(lp, y)
    p_citl = [expit(l + citl) for l in lp]
    p_logit = [expit(a + b * l) for l in lp]
    return {
        "n": len(y),
        "events": sum(y),
        "observed_over_expected": round(sum(y) / sum(p), 4),
        "calibration_in_the_large": round(citl, 4),
        "calibration_intercept": round(a, 4),
        "calibration_slope": round(b, 4),
        "brier_as_given": round(brier(y, p), 5),
        "brier_after_intercept_update_apparent": round(brier(y, p_citl), 5),
        "brier_after_logistic_update_apparent": round(brier(y, p_logit), 5),
        "reading": "slope below 1 means predictions are too extreme (overfit or a weaker "
                   "relationship at this site); intercept above 0 with slope near 1 means "
                   "risks are too low across the board. Judge with confidence intervals and a "
                   "calibration plot, not these numbers alone.",
    }


def read_csv(path, outcome, pred):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    missing = [c for c in (outcome, pred) if rows and c not in rows[0]]
    if missing:
        raise ValueError("columns not found: %s" % ", ".join(missing))
    y, p = [], []
    for r in rows:
        if r[outcome] == "" or r[pred] == "":
            continue
        y.append(int(float(r[outcome])))
        p.append(float(r[pred]))
    return y, p


def simulate(n, intercept_shift, slope_factor, seed):
    """Invented data: a model whose risks are too extreme and too low at the new site."""
    rng = random.Random(seed)
    y, p = [], []
    for _ in range(n):
        x = rng.gauss(0, 1.2)
        lp_model = -1.0 + 1.0 * x
        true_lp = -1.0 + intercept_shift + slope_factor * x
        y.append(1 if rng.random() < expit(true_lp) else 0)
        p.append(expit(lp_model))
    return y, p


def selftest():
    # A site where the model is well calibrated: slope near 1, intercept near 0.
    y, p = simulate(4000, 0.0, 1.0, 11)
    good = check(y, p)
    assert abs(good["calibration_slope"] - 1.0) < 0.12, good
    assert abs(good["calibration_in_the_large"]) < 0.12, good
    # A site with a weaker relationship (true slope 0.6) and higher risk (+0.5).
    y, p = simulate(4000, 0.5, 0.6, 12)
    shifted = check(y, p)
    assert 0.45 < shifted["calibration_slope"] < 0.75, shifted
    assert shifted["calibration_in_the_large"] > 0.2, shifted
    assert shifted["observed_over_expected"] > 1.1, shifted
    assert shifted["brier_after_logistic_update_apparent"] < shifted["brier_as_given"], shifted
    print("calibration_check selftest ok: well-calibrated slope %.2f; shifted slope %.2f, O:E %.2f"
          % (good["calibration_slope"], shifted["calibration_slope"], shifted["observed_over_expected"]))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--input")
    ap.add_argument("--outcome", default="y")
    ap.add_argument("--pred", default="p")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.selftest:
            return selftest()
        if not args.input:
            ap.error("--input is required unless --selftest")
        y, p = read_csv(args.input, args.outcome, args.pred)
        print(json.dumps(check(y, p), indent=2))
    except (ValueError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
