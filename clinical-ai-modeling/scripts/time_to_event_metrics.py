#!/usr/bin/env python3
"""Censoring-aware metrics for a survival risk score, with the time unit and the
score direction stated by the caller instead of guessed.

Reads a CSV with follow-up time, an event flag (1 = event, 0 = censored) and a
risk score where HIGHER MEANS EARLIER EVENT. If your model gives a predicted
survival time or a survival probability, pass --score-is survival so the sign is
flipped for you; there is no automatic detection. Reports:

  Harrell C            all comparable pairs, optionally truncated at tau
  Uno C                inverse-probability-of-censoring weighted, truncated at tau
  AUC(t)               cumulative/dynamic AUC at each horizon
  Brier(t), IBS        only when predicted survival probabilities are supplied

Censoring is assumed independent of the covariates (a Kaplan-Meier censoring
distribution is used for the weights). For a real evaluation fit that
distribution on the DEVELOPMENT data and score a separate test set, as
scikit-survival's functions do; this script uses the rows it is given for both,
which is right for a quick check and for the invented data in --selftest.

Time units: --unit-in and --unit-out convert once with fixed factors
(365.25 days per year, 30.4375 days per month). Horizons and tau are in
--unit-out. Nothing guesses a unit from the size of the numbers.

Uses only the standard library; reads one local file; no network.

Usage:
  python3 time_to_event_metrics.py --input d.csv --time t --event e --score risk \\
      --unit-in day --unit-out year --horizons 1,3,5 --tau 5
  python3 time_to_event_metrics.py --selftest
"""
import argparse
import csv
import json
import math
import random
import sys

DAYS_PER = {"day": 1.0, "week": 7.0, "month": 30.4375, "year": 365.25}


def convert_time(values, unit_in, unit_out):
    if unit_in not in DAYS_PER or unit_out not in DAYS_PER:
        raise ValueError("units must be one of %s" % ", ".join(sorted(DAYS_PER)))
    f = DAYS_PER[unit_in] / DAYS_PER[unit_out]
    return [v * f for v in values]


def km_censoring(times, events):
    """Kaplan-Meier of the censoring distribution; returns sorted (t, G(t)) steps."""
    pairs = sorted(zip(times, events))
    n_at_risk = len(pairs)
    g, steps, i = 1.0, [], 0
    while i < len(pairs):
        t = pairs[i][0]
        d = c = 0
        j = i
        while j < len(pairs) and pairs[j][0] == t:
            if pairs[j][1] == 0:
                c += 1
            else:
                d += 1
            j += 1
        if c:
            g *= 1.0 - c / n_at_risk
            steps.append((t, g))
        n_at_risk -= d + c
        i = j
    return steps


def g_at(steps, t, left=False):
    """G(t), or the left limit G(t-) when left=True."""
    g = 1.0
    for ts, gs in steps:
        if (ts < t) if left else (ts <= t):
            g = gs
        else:
            break
    return g


def prepare(times, events, score, score_is):
    if not (len(times) == len(events) == len(score)) or len(times) < 10:
        raise ValueError("need at least 10 rows and equal-length columns")
    if any(t <= 0 or not math.isfinite(t) for t in times):
        raise ValueError("follow-up times must be finite and greater than 0")
    if any(e not in (0, 1) for e in events):
        raise ValueError("event must be 0 or 1")
    if sum(events) < 2:
        raise ValueError("need at least 2 events")
    if score_is == "risk":
        return list(score)
    if score_is == "survival":
        return [-s for s in score]
    raise ValueError("--score-is must be risk or survival")


def concordance(times, events, risk, tau=None, weights=None):
    """Harrell C (weights=None) or Uno C (weights = 1/G(T_i-)^2 on the earlier subject)."""
    num = den = 0.0
    n = len(times)
    for i in range(n):
        if not events[i] or (tau is not None and times[i] >= tau):
            continue
        w = 1.0 if weights is None else weights[i]
        for j in range(n):
            # A censored subject at the same time as an event counts as surviving longer.
            if times[j] > times[i] or (times[j] == times[i] and not events[j]):
                den += w
                if risk[i] > risk[j]:
                    num += w
                elif risk[i] == risk[j]:
                    num += 0.5 * w
    if den == 0:
        raise ValueError("no comparable pairs")
    return num / den


def cumulative_dynamic_auc(times, events, risk, t, steps):
    cases = [i for i in range(len(times)) if events[i] and times[i] <= t]
    controls = [j for j in range(len(times)) if times[j] > t]
    if not cases or not controls:
        raise ValueError("horizon %g has no cases or no controls" % t)
    num = den = 0.0
    for i in cases:
        g = g_at(steps, times[i], left=True)
        if g <= 0:
            raise ValueError("censoring survival is 0 at an event time; shorten the horizon")
        w = 1.0 / g
        for j in controls:
            den += w
            if risk[i] > risk[j]:
                num += w
            elif risk[i] == risk[j]:
                num += 0.5 * w
    return num / den


def brier(times, events, surv_prob, t, steps):
    gt = g_at(steps, t)
    if gt <= 0:
        raise ValueError("censoring survival is 0 at horizon %g" % t)
    total = 0.0
    for ti, ei, s in zip(times, events, surv_prob):
        if ti <= t and ei:
            g = g_at(steps, ti, left=True)
            if g <= 0:
                raise ValueError("censoring survival is 0 at an event time")
            total += s * s / g
        elif ti > t:
            total += (1.0 - s) ** 2 / gt
    return total / len(times)


def integrated_brier(times, events, surv_by_horizon, horizons, steps):
    """Trapezoid over the supplied horizons divided by their span (the span matters)."""
    if len(horizons) < 2:
        raise ValueError("an integrated Brier score needs at least two horizons")
    b = [brier(times, events, s, t, steps) for s, t in zip(surv_by_horizon, horizons)]
    area = sum((b[k] + b[k + 1]) / 2 * (horizons[k + 1] - horizons[k]) for k in range(len(b) - 1))
    return area / (horizons[-1] - horizons[0]), b


def evaluate(times, events, score, horizons, tau=None, score_is="risk", surv_cols=None):
    risk = prepare(times, events, score, score_is)
    steps = km_censoring(times, events)
    top = max(times)
    for h in horizons:
        if h >= top:
            raise ValueError("horizon %g is not below the longest follow-up %g; "
                             "use a shorter horizon or check the time unit" % (h, top))
    if tau is not None and tau > top:
        raise ValueError("tau %g exceeds the longest follow-up %g; check the time unit" % (tau, top))
    w = []
    for t, e in zip(times, events):
        g = g_at(steps, t, left=True)
        w.append((1.0 / g) ** 2 if (e and g > 0) else 0.0)
    out = {
        "n": len(times), "events": sum(events), "censored_fraction": round(1 - sum(events) / len(times), 3),
        "harrell_c": round(concordance(times, events, risk, tau), 4),
        "uno_c": round(concordance(times, events, risk, tau, weights=w), 4),
        "tau": tau,
        "auc_at_horizon": {str(h): round(cumulative_dynamic_auc(times, events, risk, h, steps), 4) for h in horizons},
    }
    if surv_cols:
        ibs, b = integrated_brier(times, events, surv_cols, horizons, steps)
        out["brier_at_horizon"] = {str(h): round(v, 5) for h, v in zip(horizons, b)}
        out["integrated_brier"] = round(ibs, 5)
    return out


def read_csv(path, time_col, event_col, score_col, surv_names):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    need = [time_col, event_col, score_col] + list(surv_names)
    missing = [c for c in need if rows and c not in rows[0]]
    if missing:
        raise ValueError("columns not found: %s" % ", ".join(missing))
    keep = [r for r in rows if all(r[c] != "" for c in need)]
    t = [float(r[time_col]) for r in keep]
    e = [int(float(r[event_col])) for r in keep]
    s = [float(r[score_col]) for r in keep]
    sv = [[float(r[c]) for r in keep] for c in surv_names]
    return t, e, s, sv


def simulate(n, beta, rate, censor_rate, seed):
    """Invented cohort, exponential survival with hazard rate*exp(beta*x), time in YEARS."""
    rng = random.Random(seed)
    t, e, x = [], [], []
    for _ in range(n):
        xi = rng.gauss(0, 1)
        ti = rng.expovariate(rate * math.exp(beta * xi))
        ci = rng.expovariate(censor_rate)
        t.append(min(ti, ci))
        e.append(1 if ti <= ci else 0)
        x.append(xi)
    return t, e, x


def selftest():
    beta, rate = 0.8, 0.15
    t, e, x = simulate(700, beta, rate, 0.08, 5)
    ev = evaluate(t, e, x, [2.0, 4.0], tau=6.0)
    assert 0.62 < ev["harrell_c"] < 0.78, ev
    assert 0.62 < ev["uno_c"] < 0.80, ev
    assert all(0.62 < a < 0.85 for a in ev["auc_at_horizon"].values()), ev
    # Direction: a survival-time style score must be flipped, not read as risk.
    flipped = evaluate(t, e, [-v for v in x], [2.0, 4.0], tau=6.0, score_is="survival")
    assert flipped["harrell_c"] == ev["harrell_c"], (flipped, ev)
    wrong = evaluate(t, e, [-v for v in x], [2.0, 4.0], tau=6.0, score_is="risk")
    assert abs(wrong["harrell_c"] - (1 - ev["harrell_c"])) < 1e-9, wrong
    # Brier: the true model beats a covariate-free model and is judged on the same horizons.
    hs = [2.0, 4.0]
    true_s = [[math.exp(-rate * math.exp(beta * xi) * h) for xi in x] for h in hs]
    null_rate = sum(e) / sum(t)
    null_s = [[math.exp(-null_rate * h)] * len(x) for h in hs]
    ev2 = evaluate(t, e, x, hs, surv_cols=true_s)
    ev3 = evaluate(t, e, x, hs, surv_cols=null_s)
    assert ev2["integrated_brier"] < ev3["integrated_brier"], (ev2, ev3)
    # Time units: a fixed conversion round-trips, and a horizon beyond follow-up is refused.
    days = convert_time(t, "year", "day")
    back = convert_time(days, "day", "year")
    assert max(abs(a - b) for a, b in zip(back, t)) < 1e-9
    try:
        evaluate(t, e, x, [2.0, 400.0])
    except ValueError:
        pass
    else:
        raise AssertionError("a horizon beyond follow-up must be refused")
    print("time_to_event_metrics selftest ok: Harrell %.3f, Uno %.3f, IBS true %.4f vs null %.4f"
          % (ev["harrell_c"], ev["uno_c"], ev2["integrated_brier"], ev3["integrated_brier"]))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--input")
    ap.add_argument("--time", default="time")
    ap.add_argument("--event", default="event")
    ap.add_argument("--score", default="risk")
    ap.add_argument("--score-is", default="risk", choices=["risk", "survival"],
                    help="risk: higher means earlier event. survival: higher means later event.")
    ap.add_argument("--unit-in", choices=sorted(DAYS_PER))
    ap.add_argument("--unit-out", choices=sorted(DAYS_PER))
    ap.add_argument("--horizons", help="comma list, in --unit-out")
    ap.add_argument("--tau", type=float, help="truncation time for C, in --unit-out")
    ap.add_argument("--surv-cols", help="comma list of columns holding predicted survival "
                                         "probability at each horizon, in the same order")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.selftest:
            return selftest()
        if not (args.input and args.horizons and args.unit_in and args.unit_out):
            ap.error("--input, --horizons, --unit-in and --unit-out are required (units are never guessed)")
        horizons = [float(h) for h in args.horizons.split(",")]
        if sorted(horizons) != horizons or len(set(horizons)) != len(horizons):
            raise ValueError("horizons must be strictly increasing")
        names = args.surv_cols.split(",") if args.surv_cols else []
        if names and len(names) != len(horizons):
            raise ValueError("--surv-cols needs one column per horizon")
        t, e, s, sv = read_csv(args.input, args.time, args.event, args.score, names)
        t = convert_time(t, args.unit_in, args.unit_out)
        print(json.dumps(evaluate(t, e, s, horizons, args.tau, args.score_is, sv or None), indent=2))
    except (ValueError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
