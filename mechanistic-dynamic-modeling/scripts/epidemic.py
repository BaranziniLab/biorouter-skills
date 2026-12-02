# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Compartmental epidemic helpers: R0 from a next-generation matrix, and SIR/SEIR runs.

Written for Biorouter.

    python3 -I epidemic.py r0 ngm.json          # F and V given directly
    python3 -I epidemic.py r0 groups.json       # age or group structure from a contact matrix
    python3 -I epidemic.py simulate run.json    # SEIR (SIR when sigma is omitted), optional intervention
    python3 -I epidemic.py simulate run.json --series > series.tsv

ngm.json:    {"F": [[...]], "V": [[...]]}  (infected-compartment rows and columns)
groups.json: {"N": [..], "contacts": [[..]], "susceptibility": [..], "infectiousness": [..],
              "gamma": [..]}   contacts[i][j] is the contacts per unit time of ONE person of
              group i with people of group j; the matrices are built as
              F[i][j] = u_i * contacts[i][j] * v_j * N_i / N_j and V = diag(gamma), so that
              one group gives R0 = u * c * v / gamma.
run.json:    {"params": {"beta": .., "gamma": .., "sigma": ..}, "N": .., "I0": .., "t_end": ..,
              "intervention": {"t_on": .., "t_off": .., "reduction": 0..1}}   (intervention optional)

The simulate command also solves the final-size relation ln(S0/Sinf) = R0 (N - Sinf) / N
independently and reports how far the run is from it (no intervention, no waning).
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import json
import sys

import numpy as np
from scipy.optimize import brentq

import _dyn
from _dyn import BadInput


def matrix(name: str, value, shape=None) -> np.ndarray:
    try:
        m = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise BadInput(f"{name} must be a numeric matrix") from exc
    if m.ndim != 2 or m.shape[0] != m.shape[1] or m.size == 0:
        raise BadInput(f"{name} must be a non-empty square matrix")
    if not np.isfinite(m).all():
        raise BadInput(f"{name} holds NaN or infinite values")
    if shape is not None and m.shape != shape:
        raise BadInput(f"{name} must be {shape[0]} by {shape[1]}")
    return m


def vector(name: str, value, n: int, *, positive: bool) -> np.ndarray:
    try:
        v = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise BadInput(f"{name} must be a numeric list") from exc
    if v.shape != (n,) or not np.isfinite(v).all():
        raise BadInput(f"{name} must list {n} finite numbers")
    if (v < 0).any() or (positive and (v <= 0).any()):
        raise BadInput(f"{name} must be {'positive' if positive else 'non-negative'}")
    return v


def ngm_r0(F: np.ndarray, V: np.ndarray) -> tuple[float, np.ndarray, list[str]]:
    """Spectral radius of K = F V^-1, with checks on F and V."""
    findings: list[str] = []
    if (F < 0).any():
        findings.append("F has a negative entry; new infections cannot be negative")
    off = V - np.diag(np.diag(V))
    if (np.diag(V) <= 0).any() or (off > 1e-12).any():
        findings.append("V is not a transition matrix (positive diagonal, non-positive off-diagonal)")
    if np.linalg.cond(V) > 1e12:
        raise BadInput("V is singular; every infected compartment needs a way out")
    K = F @ np.linalg.inv(V)
    ev = np.linalg.eigvals(K)
    rho = float(np.max(np.abs(ev)))
    dom = ev[np.argmax(np.abs(ev))]
    if abs(dom.imag) > 1e-9 * max(1.0, abs(dom.real)):
        findings.append("the dominant eigenvalue is complex; check F and V")
    return rho, K, findings


def groups_to_fv(spec: dict) -> tuple[np.ndarray, np.ndarray]:
    N = np.asarray(spec["N"], dtype=float)
    n = N.size
    if N.ndim != 1 or n == 0 or (N <= 0).any():
        raise BadInput("N must list positive group sizes")
    C = matrix("contacts", spec["contacts"], (n, n))
    if (C < 0).any():
        raise BadInput("contacts must be non-negative")
    u = vector("susceptibility", spec["susceptibility"], n, positive=False)
    v = vector("infectiousness", spec["infectiousness"], n, positive=False)
    g = vector("gamma", spec["gamma"], n, positive=True)
    F = u[:, None] * C * v[None, :] * N[:, None] / N[None, :]
    return F, np.diag(g)


def cmd_r0(args) -> int:
    spec = _dyn.read_json_object(args.file.read_text(encoding="utf-8"))
    if "F" in spec and "V" in spec:
        F = matrix("F", spec["F"])
        V = matrix("V", spec["V"], F.shape)
    elif "contacts" in spec:
        missing = {"N", "contacts", "susceptibility", "infectiousness", "gamma"} - set(spec)
        if missing:
            raise BadInput(f"missing {sorted(missing)}")
        F, V = groups_to_fv(spec)
    else:
        raise BadInput("give either F and V, or the group form (N, contacts, ...)")
    rho, K, findings = ngm_r0(F, V)
    print(json.dumps({"R0": rho, "next_generation_matrix": K.tolist()}, indent=2))
    if rho < 1:
        print("note: R0 below 1; an introduction is expected to die out in a deterministic model",
              file=sys.stderr)
    return _dyn.finish(findings)


def simulate(spec: dict) -> dict:
    params = spec.get("params")
    if not isinstance(params, dict) or not {"beta", "gamma"} <= set(params):
        raise BadInput("params needs beta and gamma (and sigma for SEIR)")
    allowed = {"beta", "gamma", "sigma"}
    if set(params) - allowed:
        raise BadInput(f"params may hold only {sorted(allowed)}")
    beta = _dyn.positive("beta", params["beta"])
    gamma = _dyn.positive("gamma", params["gamma"])
    has_e = "sigma" in params
    sigma = _dyn.positive("sigma", params["sigma"]) if has_e else None
    N = _dyn.positive("N", spec.get("N"))
    I0 = _dyn.positive("I0", spec.get("I0"))
    if I0 >= N:
        raise BadInput("I0 must be smaller than N")
    t_end = _dyn.positive("t_end", spec.get("t_end"))
    iv = spec.get("intervention")
    segments = [(0.0, t_end, 1.0)]
    if iv is not None:
        t_on = _dyn.positive("intervention.t_on", iv.get("t_on"), allow_zero=True)
        t_off = _dyn.positive("intervention.t_off", iv.get("t_off"))
        red = _dyn.positive("intervention.reduction", iv.get("reduction"), allow_zero=True)
        if not (t_on < t_off) or red > 1:
            raise BadInput("intervention needs t_on < t_off and a reduction between 0 and 1")
        cuts = [0.0, min(t_on, t_end), min(t_off, t_end), t_end]
        scales = [1.0, red, 1.0]
        segments = [(a, b, c) for a, b, c in zip(cuts[:-1], cuts[1:], scales) if b > a]
    fn, y = (_dyn.seir, [N - I0, 0.0, I0, 0.0]) if has_e else (_dyn.sir, [N - I0, I0, 0.0])
    t_all, y_all = [], []
    for a, b, scale in segments:
        p = {"beta": beta, "gamma": gamma, "contact_scale": scale}
        if has_e:
            p["sigma"] = sigma
        n_pts = max(2, int(round(400 * (b - a) / t_end)) + 1)
        sol = _dyn.integrate(fn, p, y, b - a, rtol=1e-9, atol=1e-11, n_points=n_pts)
        t_all.append(sol.t + a)
        y_all.append(sol.y)
        y = list(sol.y[:, -1])
    t = np.concatenate(t_all)
    Y = np.concatenate(y_all, axis=1)
    inf_row = 2 if has_e else 1
    I = Y[inf_row]
    r0 = beta / gamma
    out = {"R0": r0, "peak_infectious": float(I.max()), "time_of_peak": float(t[I.argmax()]),
           "final_susceptible": float(Y[0, -1]), "final_attack_fraction": float(1 - Y[0, -1] / N),
           "infectious_at_end": float(I[-1]), "total_residual": float(np.abs(Y.sum(axis=0) - N).max()),
           "_t": t, "_Y": Y, "_labels": ["S", "E", "I", "R"] if has_e else ["S", "I", "R"]}
    if iv is None:
        s0 = N - I0
        f = lambda s: np.log(s0 / s) - r0 * (N - s) / N
        lo, hi = 1e-12 * N, s0
        if r0 > 1 and f(lo) > 0 > f(s0 * (1 - 1e-9)):
            s_inf = brentq(f, lo, s0 * (1 - 1e-9), xtol=1e-12 * N, rtol=1e-14)
            out["final_size_relation_S_inf"] = float(s_inf)
            out["final_size_relation_gap"] = float(abs(Y[0, -1] - s_inf) / N)
    return out


def cmd_simulate(args) -> int:
    spec = _dyn.read_json_object(args.file.read_text(encoding="utf-8"))
    out = simulate(spec)
    findings: list[str] = []
    if out["total_residual"] > 1e-6 * spec["N"]:
        findings.append("the population total is not conserved")
    if out["infectious_at_end"] > 1e-3 * spec["N"]:
        findings.append("the epidemic is still running at t_end; extend it before reading final size or "
                        "attack fraction")
    if out.get("final_size_relation_gap", 0) > 1e-4 and out["infectious_at_end"] <= 1e-3 * spec["N"]:
        findings.append(f"the run is {out['final_size_relation_gap']:.2e} of N away from the "
                        "final-size relation")
    if args.series:
        print("t\t" + "\t".join(out["_labels"]))
        for k in range(out["_t"].size):
            print(f"{out['_t'][k]:.6g}\t" + "\t".join(f"{v:.8g}" for v in out["_Y"][:, k]))
    else:
        print(json.dumps({k: v for k, v in out.items() if not k.startswith("_")}, indent=2))
    return _dyn.finish(findings)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("r0")
    a.add_argument("file", type=_Path)
    b = sub.add_parser("simulate")
    b.add_argument("file", type=_Path)
    b.add_argument("--series", action="store_true", help="print the time series as TSV")
    args = p.parse_args(argv)
    try:
        return cmd_r0(args) if args.cmd == "r0" else cmd_simulate(args)
    except (BadInput, OSError, KeyError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _dyn.EXIT_BAD_INPUT


if __name__ == "__main__":
    sys.exit(main())
