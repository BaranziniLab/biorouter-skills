#!/usr/bin/env python3
"""A small three-state Markov cohort model with discounting, half-cycle
correction, one-way sensitivity analysis, probabilistic sensitivity analysis
(PSA), the cost-effectiveness acceptability curve and the expected value of
perfect information. Standard library only, so it runs anywhere.

It is a teaching template and a cross-check for a model built in another tool.
Copy it, rename the states and parameters for the real problem, and keep the
checks (`selftest`) passing. The numbers in assets/example_model.json are
invented.

    python3 -I scripts/markov_cohort_psa.py selftest
    python3 -I scripts/markov_cohort_psa.py run   assets/example_model.json
    python3 -I scripts/markov_cohort_psa.py dsa   assets/example_model.json
    python3 -I scripts/markov_cohort_psa.py psa   assets/example_model.json --draws 2000 --seed 7

Model shape. States are Well, Sick and Dead. A strategy changes the rate of
Well to Sick by a hazard ratio and adds a drug cost. Rates are
annual, and so are all state costs and utilities, including cost_drug_per_year:
each is a value per year of time spent in the state, multiplied by the cycle
length (in years) when it is accrued. cost_treatment_start is a one-off amount. A rate becomes a probability for one cycle with p = 1 - exp(-r * t);
a probability is never divided by the number of cycles.
"""
import argparse
import json
import math
import os
import random
import sys

STATES = ("well", "sick", "dead")


def rate_to_prob(rate, t):
    """Probability of at least one event in time t under a constant rate."""
    return 1.0 - math.exp(-rate * t)


def prob_to_rate(p, t):
    """Constant rate that gives probability p over time t."""
    if not 0.0 <= p < 1.0:
        raise ValueError("probability must be in [0, 1) to become a rate")
    return -math.log(1.0 - p) / t


def rescale_prob(p, t_from, t_to):
    """Convert a probability over t_from to one over t_to, via the rate."""
    return rate_to_prob(prob_to_rate(p, t_from), t_to)


def transition_matrix(par, strategy, cycle_len):
    """Rows are the state now, columns the state next cycle."""
    hr = par["hr_treatment"] if strategy == "treatment" else 1.0
    r_ws = par["rate_well_sick"] * hr
    r_wd = par["rate_death_background"]
    r_sd = par["rate_death_background"] * par["rr_death_sick"]
    # Competing risks from Well: split the total event probability by rate share.
    tot_w = r_ws + r_wd
    p_w_any = rate_to_prob(tot_w, cycle_len)
    if tot_w > 0:
        p_ws = p_w_any * r_ws / tot_w
        p_wd = p_w_any * r_wd / tot_w
    else:  # no event can happen from Well
        p_ws = p_wd = 0.0
    p_sd = rate_to_prob(r_sd, cycle_len)
    return [
        [1 - p_ws - p_wd, p_ws, p_wd],
        [0.0, 1 - p_sd, p_sd],
        [0.0, 0.0, 1.0],
    ]


def run_strategy(par, strategy, horizon_years, cycle_len, disc_cost, disc_eff,
                 half_cycle=True):
    """Return (total discounted cost, total discounted QALYs, trace)."""
    n_cycles = int(round(horizon_years / cycle_len))
    P = transition_matrix(par, strategy, cycle_len)
    state = [1.0, 0.0, 0.0]
    trace = [state[:]]
    for _ in range(n_cycles):
        state = [sum(state[i] * P[i][j] for i in range(3)) for j in range(3)]
        trace.append(state[:])
    drug = par["cost_drug_per_year"] if strategy == "treatment" else 0.0
    cost_by_state = [par["cost_well"] + drug, par["cost_sick"] + drug, 0.0]
    util_by_state = [par["utility_well"], par["utility_sick"], 0.0]
    cost = qaly = 0.0
    for c in range(n_cycles + 1):
        if half_cycle:
            # Trapezoid: the first and last memberships count half.
            w = 0.5 if c in (0, n_cycles) else 1.0
        else:
            w = 1.0
        if not half_cycle and c == n_cycles:
            continue  # Without correction the cohort at the end earns nothing.
        t_years = c * cycle_len
        dc = 1.0 / (1.0 + disc_cost) ** t_years
        de = 1.0 / (1.0 + disc_eff) ** t_years
        cost += w * dc * cycle_len * sum(trace[c][s] * cost_by_state[s] for s in range(3))
        qaly += w * de * cycle_len * sum(trace[c][s] * util_by_state[s] for s in range(3))
    # The one-off drug start-up cost applies to everyone who starts treatment.
    if strategy == "treatment":
        cost += par.get("cost_treatment_start", 0.0)
    return cost, qaly, trace


def evaluate(par, cfg):
    h, cl = cfg["horizon_years"], cfg["cycle_length_years"]
    out = {}
    for s in ("standard", "treatment"):
        c, q, _ = run_strategy(par, s, h, cl, cfg["discount_cost"], cfg["discount_effect"])
        out[s] = (c, q)
    return out


def summarize(par, cfg, wtp):
    r = evaluate(par, cfg)
    dc = r["treatment"][0] - r["standard"][0]
    de = r["treatment"][1] - r["standard"][1]
    nmb = {k: wtp * v[1] - v[0] for k, v in r.items()}
    if de > 0 and dc <= 0:
        verdict = "treatment dominates (cheaper and more effective)"
    elif de <= 0 and dc >= 0:
        verdict = "treatment is dominated (costlier and no more effective)"
    elif de > 0:
        verdict = "ICER %.0f per QALY" % (dc / de)
    else:
        verdict = "treatment is cheaper and less effective: compare ICER with the threshold from the other side"
    return r, dc, de, nmb, verdict


# ---- parameter distributions -------------------------------------------------

def draw_param(spec, rng):
    kind = spec["dist"]
    if kind == "fixed":
        return spec["mean"]
    m, se = spec["mean"], spec["se"]
    if kind == "beta":  # method of moments, for probabilities and utilities in (0, 1)
        var = se * se
        common = m * (1 - m) / var - 1
        if common <= 0:
            raise ValueError("beta needs se^2 < mean*(1-mean)")
        return rng.betavariate(m * common, (1 - m) * common)
    if kind == "gamma":  # positive, right-skewed: costs
        shape = (m / se) ** 2
        return rng.gammavariate(shape, m / shape if shape else m)
    if kind == "lognormal":  # ratios such as hazard ratios; mean and se on the natural scale
        s2 = math.log(1 + (se / m) ** 2)
        return rng.lognormvariate(math.log(m) - s2 / 2, math.sqrt(s2))
    raise ValueError("unknown distribution " + kind)


def draw_all(specs, rng):
    return {k: draw_param(v, rng) for k, v in specs.items()}


def means(specs):
    return {k: v["mean"] for k, v in specs.items()}


# ---- commands ----------------------------------------------------------------

def cmd_run(cfg):
    par = means(cfg["parameters"])
    r, dc, de, nmb, verdict = summarize(par, cfg, cfg["wtp_per_qaly"])
    print("Base case (means), horizon %s years, cycle %s year" % (cfg["horizon_years"], cfg["cycle_length_years"]))
    for s in r:
        print("  %-10s cost %10.0f   QALYs %7.3f   NMB %10.0f" % (s, r[s][0], r[s][1], nmb[s]))
    print("  incremental cost %.0f, incremental QALYs %.3f, %s" % (dc, de, verdict))


def cmd_dsa(cfg):
    base = means(cfg["parameters"])
    wtp = cfg["wtp_per_qaly"]
    inmb0 = summarize(base, cfg, wtp)[3]
    rows = []
    for k, spec in cfg["parameters"].items():
        if spec["dist"] == "fixed" or "low" not in spec:
            continue
        vals = []
        for v in (spec["low"], spec["high"]):
            par = dict(base)
            par[k] = v
            nm = summarize(par, cfg, wtp)[3]
            vals.append(nm["treatment"] - nm["standard"])
        rows.append((k, vals[0], vals[1]))
    rows.sort(key=lambda x: -abs(x[2] - x[1]))
    print("One-way sensitivity: incremental net monetary benefit at %d per QALY" % wtp)
    print("Base INMB %.0f. Parameters are listed by the width of their swing." % (inmb0["treatment"] - inmb0["standard"]))
    for k, lo, hi in rows:
        print("  %-24s low %10.0f   high %10.0f   swing %10.0f" % (k, lo, hi, abs(hi - lo)))


def psa_draws(cfg, n, seed):
    rng = random.Random(seed)
    specs = cfg["parameters"]
    out = []
    for _ in range(n):
        par = draw_all(specs, rng)
        out.append((par, evaluate(par, cfg)))
    return out


def evpi(draws, wtp):
    nb = [{s: wtp * q - c for s, (c, q) in r.items()} for _, r in draws]
    n = len(nb)
    mean = {s: sum(x[s] for x in nb) / n for s in nb[0]}
    best_now = max(mean.values())
    perfect = sum(max(x.values()) for x in nb) / n
    return perfect - best_now


def evppi_binned(draws, wtp, key, groups=20):
    """A rough single-parameter EVPPI by grouping draws on the parameter.
    It is biased upward when groups are small; use a regression method
    (see references/value-of-information.md) for a reported figure."""
    ordered = sorted(draws, key=lambda d: d[0][key])
    size = len(ordered) // groups
    tot, overall = 0.0, {}
    n_used = 0
    for g in range(groups):
        chunk = ordered[g * size:(g + 1) * size]
        nb = [{s: wtp * q - c for s, (c, q) in r.items()} for _, r in chunk]
        m = {s: sum(x[s] for x in nb) / len(nb) for s in nb[0]}
        tot += max(m.values()) * len(chunk)
        for s, v in m.items():
            overall[s] = overall.get(s, 0.0) + v * len(chunk)
        n_used += len(chunk)
    return tot / n_used - max(v / n_used for v in overall.values())


def cmd_psa(cfg, n, seed):
    draws = psa_draws(cfg, n, seed)
    wtp = cfg["wtp_per_qaly"]
    dcs = [r["treatment"][0] - r["standard"][0] for _, r in draws]
    des = [r["treatment"][1] - r["standard"][1] for _, r in draws]
    print("PSA with %d draws, seed %d" % (n, seed))
    print("  mean incremental cost %.0f, mean incremental QALYs %.3f" % (sum(dcs) / n, sum(des) / n))
    quad = [0, 0, 0, 0]  # NE, NW, SE, SW of the plane
    for dc, de in zip(dcs, des):
        quad[(0 if de > 0 else 1) + (0 if dc > 0 else 2)] += 1
    print("  plane: more effective and costlier %.1f%%, less effective and costlier %.1f%%, "
          "more effective and cheaper %.1f%%, less effective and cheaper %.1f%%"
          % tuple(100.0 * q / n for q in quad))
    print("  CEAC (probability treatment has the higher net benefit):")
    for lam in cfg["ceac_thresholds"]:
        p = sum(1 for dc, de in zip(dcs, des) if lam * de - dc > 0) / n
        print("    threshold %7d: %.3f" % (lam, p))
    print("  EVPI per person at %d per QALY: %.1f" % (wtp, evpi(draws, wtp)))
    print("  Rough single-parameter EVPPI (binned, upward-biased):")
    for k, spec in cfg["parameters"].items():
        if spec["dist"] != "fixed":
            print("    %-24s %.1f" % (k, evppi_binned(draws, wtp, k)))
    # Convergence: running mean of incremental NMB at three sample sizes.
    inmb = [wtp * de - dc for dc, de in zip(dcs, des)]
    for frac in (0.25, 0.5, 1.0):
        m = int(n * frac)
        print("  running mean INMB over first %5d draws: %.1f" % (m, sum(inmb[:m]) / m))


def cmd_selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("ok   " if cond else "FAIL ") + name)
        ok = ok and cond

    # Rate and probability conversion round trip, and the wrong shortcut differs.
    p = 0.2
    check("rate round trip", abs(rate_to_prob(prob_to_rate(p, 1.0), 1.0) - p) < 1e-12)
    check("monthly rescale is not p/12", abs(rescale_prob(p, 1.0, 1 / 12) - p / 12) > 1e-3)
    check("rescale to the same time is identity", abs(rescale_prob(p, 1.0, 1.0) - p) < 1e-12)
    # Closed form: one absorbing death state, no costs, no discounting.
    # Expected life years over a long horizon approach 1 / rate.
    par = {"rate_well_sick": 0.0, "rate_death_background": 0.1, "rr_death_sick": 1.0,
           "hr_treatment": 1.0, "cost_well": 0.0, "cost_sick": 0.0, "cost_drug_per_year": 0.0,
           "utility_well": 1.0, "utility_sick": 1.0}
    _, ly, _ = run_strategy(par, "standard", 200, 0.1, 0.0, 0.0)
    check("life years close to 1/rate (10.0)", abs(ly - 10.0) < 0.02)
    # Rows of the matrix sum to one.
    par2 = {"rate_well_sick": 0.2, "rate_death_background": 0.02, "rr_death_sick": 4.0, "hr_treatment": 0.6}
    check("matrix rows sum to 1", all(abs(sum(row) - 1) < 1e-12 for row in transition_matrix(par2, "treatment", 0.25)))
    # Discounting lowers totals, half-cycle correction changes them.
    par3 = dict(par, rate_well_sick=0.1, cost_well=100.0, cost_sick=500.0, utility_sick=0.6)
    c0, q0, _ = run_strategy(par3, "standard", 20, 1.0, 0.0, 0.0)
    c1, q1, _ = run_strategy(par3, "standard", 20, 1.0, 0.035, 0.035)
    check("discounting lowers cost and QALYs", c1 < c0 and q1 < q0)
    c2, q2, _ = run_strategy(par3, "standard", 20, 1.0, 0.0, 0.0, half_cycle=False)
    check("half-cycle correction changes the totals", abs(q2 - q0) > 0.01)
    # A better treatment at zero price cannot lose QALYs.
    par4 = dict(par3, hr_treatment=0.5)
    _, qs, _ = run_strategy(par4, "standard", 20, 1.0, 0.0, 0.0)
    _, qt, _ = run_strategy(par4, "treatment", 20, 1.0, 0.0, 0.0)
    check("hazard ratio below 1 adds QALYs", qt > qs)
    # Annual costs: one well state, no death, no discounting, no half-cycle. The
    # drug costs 1000 per year, so 5 years cost 5000 whatever the cycle length.
    par5 = {"rate_well_sick": 0.0, "rate_death_background": 0.0, "rr_death_sick": 1.0,
            "hr_treatment": 1.0, "cost_well": 0.0, "cost_sick": 0.0,
            "cost_drug_per_year": 1000.0, "utility_well": 1.0, "utility_sick": 1.0}
    for cl in (1.0, 0.25, 1 / 12):
        c5, _, _ = run_strategy(par5, "treatment", 5, cl, 0.0, 0.0, half_cycle=False)
        check("drug cost is per year at cycle length %.3f (5000)" % cl, abs(c5 - 5000.0) < 1e-6)
    # Same seed, same PSA draws.
    here = os.path.dirname(os.path.abspath(__file__))
    example = os.path.join(here, "..", "assets", "example_model.json")
    if os.path.exists(example):
        with open(example) as fh:
            cfg = json.load(fh)
        a = psa_draws(cfg, 50, 3)[7][0]["cost_sick"]
        b = psa_draws(cfg, 50, 3)[7][0]["cost_sick"]
        check("PSA is reproducible with a seed", a == b)
    print("selftest " + ("passed" if ok else "FAILED"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["selftest", "run", "dsa", "psa"])
    ap.add_argument("config", nargs="?")
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    if a.command == "selftest":
        return cmd_selftest()
    if not a.config:
        ap.error("the %s command needs a model JSON file" % a.command)
    with open(a.config) as fh:
        cfg = json.load(fh)
    {"run": lambda: cmd_run(cfg), "dsa": lambda: cmd_dsa(cfg),
     "psa": lambda: cmd_psa(cfg, a.draws, a.seed)}[a.command]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
