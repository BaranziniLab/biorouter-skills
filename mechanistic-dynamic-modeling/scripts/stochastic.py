# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Stochastic SIR and SEIR runs: Gillespie SSA, binomial tau-leaping, and a small agent-based model.

Written for Biorouter. One master seed is recorded and spawned into one independent stream
per replicate, so the same command gives the same numbers and a replicate can be rerun alone.

    python3 -I stochastic.py run.json
    python3 -I stochastic.py run.json --method tau --tau 0.1

run.json: {"params": {"beta": .., "gamma": .., "sigma": ..}, "N": 1000, "I0": 2, "t_end": 300,
           "replicates": 400, "seed": 12345, "major_fraction": 0.1}
          sigma is optional (SEIR when present). For the agent-based method also give
          "contacts_per_time" and the script sets the per-contact transmission probability to
          beta / contacts_per_time.

Methods: ssa (exact, one event at a time), tau (fixed step, each compartment's exits drawn
binomially so no count goes negative; reduce --tau until the answer stops moving), abm
(every agent is a row; random mixing, so it should agree with ssa and is a template for
structured contacts).

Reported: the share of runs that die out early (a branching process says (1/R0)^I0 for an
SIR or SEIR introduction), the share that become major outbreaks, and the final-size and peak
distribution among major outbreaks, with Wilson intervals on shares. Compare with the ODE run
of the same parameters in epidemic.py.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import json
import math
import sys

import numpy as np

import _dyn
from _dyn import BadInput


def ssa(rng, beta, gamma, sigma, N, I0, t_end):
    """Exact Gillespie run. Returns (final_attack_count, peak_I, time_of_last_event, still_running)."""
    S, E, I, R = N - I0, 0, I0, 0
    t, peak = 0.0, I0
    while t < t_end and (I > 0 or E > 0):
        inf = beta * S * I / N
        prog = sigma * E if sigma is not None else 0.0
        rec = gamma * I
        total = inf + prog + rec
        if total <= 0:
            break
        t += rng.exponential(1.0 / total)
        if t > t_end:
            t = t_end
            break
        u = rng.random() * total
        if u < inf:
            S -= 1
            if sigma is None:
                I += 1
            else:
                E += 1
        elif u < inf + prog:
            E -= 1
            I += 1
        else:
            I -= 1
            R += 1
        peak = max(peak, I)
    return N - S, peak, t, bool(I > 0 or E > 0)


def tau_leap(rng, beta, gamma, sigma, N, I0, t_end, tau):
    """Chain-binomial leap: each exit count is Binomial(count, 1 - exp(-rate tau))."""
    S, E, I = N - I0, 0, I0
    peak = I0
    t = 0.0
    while t < t_end and (I > 0 or E > 0):
        new_inf = rng.binomial(S, 1 - math.exp(-beta * I / N * tau))
        new_prog = rng.binomial(E, 1 - math.exp(-sigma * tau)) if sigma is not None else 0
        new_rec = rng.binomial(I, 1 - math.exp(-gamma * tau))
        S -= new_inf
        if sigma is None:
            I += new_inf - new_rec
        else:
            E += new_inf - new_prog
            I += new_prog - new_rec
        peak = max(peak, I)
        t += tau
    return N - S, peak, t, bool(I > 0 or E > 0)


def abm(rng, beta, gamma, sigma, N, I0, t_end, dt, contacts):
    """Agents as rows. State 0 S, 1 E, 2 I, 3 R. Each infectious agent meets Poisson(c dt)
    uniformly random others per step; a susceptible met is infected with probability beta / c."""
    q = beta / contacts
    if not 0 < q <= 1:
        raise BadInput("beta / contacts_per_time must lie in (0, 1]; raise contacts_per_time")
    state = np.zeros(N, dtype=np.int8)
    state[rng.choice(N, I0, replace=False)] = 2
    peak, t = I0, 0.0
    p_rec = 1 - math.exp(-gamma * dt)
    p_prog = 1 - math.exp(-sigma * dt) if sigma is not None else 0.0
    while t < t_end:
        infectious = np.flatnonzero(state == 2)
        exposed = np.flatnonzero(state == 1)
        if infectious.size == 0 and exposed.size == 0:
            break
        n_contacts = rng.poisson(contacts * dt, infectious.size)
        partners = rng.integers(0, N, int(n_contacts.sum()))
        hit = partners[(state[partners] == 0) & (rng.random(partners.size) < q)]
        new_inf = np.unique(hit)
        recover = infectious[rng.random(infectious.size) < p_rec]
        progress = exposed[rng.random(exposed.size) < p_prog] if sigma is not None else exposed[:0]
        state[recover] = 3
        state[progress] = 2
        state[new_inf] = 2 if sigma is None else 1
        peak = max(peak, int((state == 2).sum()))
        t += dt
    return int((state != 0).sum()), peak, t, bool(((state == 1) | (state == 2)).any())


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def run(spec: dict, method: str, tau: float) -> tuple[dict, list[str]]:
    params = spec.get("params")
    if not isinstance(params, dict) or not {"beta", "gamma"} <= set(params) or set(params) - {"beta", "gamma", "sigma"}:
        raise BadInput("params needs beta and gamma, and may add sigma")
    beta = _dyn.positive("beta", params["beta"])
    gamma = _dyn.positive("gamma", params["gamma"])
    sigma = _dyn.positive("sigma", params["sigma"]) if "sigma" in params else None
    N = int(_dyn.positive("N", spec.get("N")))
    I0 = int(_dyn.positive("I0", spec.get("I0")))
    t_end = _dyn.positive("t_end", spec.get("t_end"))
    reps = int(_dyn.positive("replicates", spec.get("replicates")))
    seed = spec.get("seed")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise BadInput("seed must be a non-negative integer, recorded so the run can be repeated")
    major = _dyn.positive("major_fraction", spec.get("major_fraction", 0.1))
    if I0 >= N:
        raise BadInput("I0 must be smaller than N")
    if N > 20000 and method == "ssa":
        raise BadInput("ssa at this N is slow; use --method tau")
    if method in ("tau", "abm") and not 0 < tau <= 1.0 / max(beta, gamma, sigma or 0.0):
        raise BadInput(f"tau must be positive and no larger than 1 / the fastest rate "
                       f"({1.0 / max(beta, gamma, sigma or 0.0):.4g})")
    contacts = _dyn.positive("contacts_per_time", spec["contacts_per_time"]) if method == "abm" else None
    findings: list[str] = []
    if reps < 100:
        findings.append(f"{reps} replicates is too few to report shares or quantiles; use at least 100 "
                        "(more for rare events)")
    rngs = _dyn.seeds(seed, reps)
    finals, peaks, running = [], [], 0
    for rng in rngs:
        if method == "ssa":
            f, pk, _, alive = ssa(rng, beta, gamma, sigma, N, I0, t_end)
        elif method == "tau":
            f, pk, _, alive = tau_leap(rng, beta, gamma, sigma, N, I0, t_end, tau)
        else:
            f, pk, _, alive = abm(rng, beta, gamma, sigma, N, I0, t_end, tau, contacts)
        finals.append(f)
        peaks.append(pk)
        running += alive
    finals, peaks = np.asarray(finals), np.asarray(peaks)
    is_major = finals >= major * N
    n_major = int(is_major.sum())
    r0 = beta / gamma
    out = {"method": method, "seed": seed, "replicates": reps, "R0": r0,
           "major_outbreak_threshold": f"{major:g} of N",
           "share_major": n_major / reps, "share_major_95": wilson(n_major, reps),
           "share_early_extinction": 1 - n_major / reps,
           "branching_process_extinction": min(1.0, (1 / r0)) ** I0 if r0 > 1 else 1.0,
           "runs_still_active_at_t_end": int(running)}
    if n_major:
        fa = finals[is_major] / N
        out["final_attack_fraction_major"] = {"mean": float(fa.mean()),
                                              "q05": float(np.quantile(fa, 0.05)),
                                              "median": float(np.median(fa)),
                                              "q95": float(np.quantile(fa, 0.95))}
        pa = peaks[is_major]
        out["peak_infectious_major"] = {"mean": float(pa.mean()), "q05": float(np.quantile(pa, 0.05)),
                                        "q95": float(np.quantile(pa, 0.95))}
    else:
        findings.append("no replicate became a major outbreak; the summary of major outbreaks is empty")
    if running:
        findings.append(f"{running} replicates were still running at t_end; extend t_end")
    lo, hi = out["share_major_95"]
    if r0 > 1 and not lo <= 1 - out["branching_process_extinction"] <= hi and reps >= 100:
        findings.append("the share of major outbreaks sits outside the interval of the branching-process "
                        "value; check the run (for tau and abm, reduce the step)")
    return out, findings


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("spec", type=_Path)
    p.add_argument("--method", choices=["ssa", "tau", "abm"], default="ssa")
    p.add_argument("--tau", type=float, default=0.05, help="step for tau and abm (time units)")
    args = p.parse_args(argv)
    try:
        spec = _dyn.read_json_object(args.spec.read_text(encoding="utf-8"))
        out, findings = run(spec, args.method, args.tau)
    except (BadInput, OSError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _dyn.EXIT_BAD_INPUT
    print(json.dumps(out, indent=2))
    return _dyn.finish(findings)


if __name__ == "__main__":
    sys.exit(main())
