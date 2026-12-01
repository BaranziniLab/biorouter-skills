# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Shared model library and numerical helpers for the mechanistic-dynamic-modeling scripts.

Written for Biorouter. Every model here is a plain function of (t, y, params), so a script
can integrate it, check it, fit it or perturb it without importing anything else.

Contract shared by the scripts in this folder:

* data goes to stdout, findings and notes go to stderr;
* exit status is 0 when nothing was flagged, 1 when at least one finding was raised, and 2
  for unusable input;
* every random draw comes from numpy's `SeedSequence`, spawned from one master seed that
  is printed, so a run can be repeated.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))  # so `python3 -I` finds this module

import json
import math
import sys

import numpy as np
from scipy.integrate import solve_ivp

EXIT_OK, EXIT_FINDINGS, EXIT_BAD_INPUT = 0, 1, 2


class BadInput(Exception):
    """Raised for input the script cannot use; the script exits with status 2."""


def finish(findings: list[str]) -> int:
    for f in findings:
        print(f"FINDING: {f}", file=sys.stderr)
    return EXIT_FINDINGS if findings else EXIT_OK


def read_json_object(text: str) -> dict:
    """Parse a JSON object and refuse a repeated key, so a setting is never dropped silently."""

    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise BadInput(f"duplicate JSON key: {k}")
            out[k] = v
        return out

    try:
        value = json.loads(text, object_pairs_hook=pairs)
    except json.JSONDecodeError as exc:
        raise BadInput(f"not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise BadInput("expected a JSON object")
    return value


def positive(name: str, value, *, allow_zero: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise BadInput(f"{name} must be a finite number")
    if value < 0 or (value == 0 and not allow_zero):
        raise BadInput(f"{name} must be {'non-negative' if allow_zero else 'positive'}")
    return float(value)


# ---------------------------------------------------------------- model library

def first_order(t, y, p):
    """A -> B with rate constant k (per time). y = [A, B]."""
    a, b = y
    r = p["k"] * a
    return [-r, r]


def sir(t, y, p):
    """Closed SIR in proportions or counts. y = [S, I, R]; p: beta, gamma. Total N = S+I+R."""
    s, i, r = y
    n = s + i + r
    c = p.get("contact_scale", 1.0)
    inf = c * p["beta"] * s * i / n
    rec = p["gamma"] * i
    return [-inf, inf - rec, rec]


def seir(t, y, p):
    """Closed SEIR. y = [S, E, I, R]; p: beta, sigma (1/latent period), gamma."""
    s, e, i, r = y
    n = s + e + i + r
    c = p.get("contact_scale", 1.0)
    inf = c * p["beta"] * s * i / n
    return [-inf, inf - p["sigma"] * e, p["sigma"] * e - p["gamma"] * i, p["gamma"] * i]


def lotka_volterra(t, y, p):
    """Predator-prey. y = [prey, predator]; p: alpha, beta, delta, gamma."""
    x, z = y
    return [p["alpha"] * x - p["beta"] * x * z, p["delta"] * x * z - p["gamma"] * z]


def robertson(t, y, p):
    """The classic stiff chemical kinetics problem; y sums to 1."""
    a, b, c = y
    r1, r2, r3 = p["k1"] * a, p["k2"] * b * c, p["k3"] * b * b
    return [-r1 + r2, r1 - r2 - r3, r3]


MODELS = {
    # name: (function, state names, parameter names, conserved total as a weight vector or None)
    "first_order": (first_order, ["A", "B"], ["k"], [1, 1]),
    "sir": (sir, ["S", "I", "R"], ["beta", "gamma"], [1, 1, 1]),
    "seir": (seir, ["S", "E", "I", "R"], ["beta", "sigma", "gamma"], [1, 1, 1, 1]),
    "lotka_volterra": (lotka_volterra, ["prey", "predator"], ["alpha", "beta", "delta", "gamma"], None),
    "robertson": (robertson, ["A", "B", "C"], ["k1", "k2", "k3"], [1, 1, 1]),
}


def model_from_spec(spec: dict):
    """Return (function, names, params, y0, weights) after checking a JSON spec."""
    name = spec.get("model")
    if name not in MODELS:
        raise BadInput(f"model must be one of {sorted(MODELS)}")
    fn, names, pnames, weights = MODELS[name]
    params = spec.get("params")
    if not isinstance(params, dict) or set(params) != set(pnames):
        raise BadInput(f"params for {name} must be exactly {pnames}")
    params = {k: positive(f"params.{k}", v, allow_zero=True) for k, v in params.items()}
    y0 = spec.get("y0")
    if not isinstance(y0, list) or len(y0) != len(names):
        raise BadInput(f"y0 for {name} must list {names}")
    y0 = [positive(f"y0[{i}]", v, allow_zero=True) for i, v in enumerate(y0)]
    return fn, names, params, y0, weights


def integrate(fn, params, y0, t_end, *, method="LSODA", rtol=1e-8, atol=1e-10, n_points=201,
              max_step=np.inf):
    """Integrate and return a SciPy solution sampled on a uniform grid; raises on failure."""
    t_eval = np.linspace(0.0, t_end, n_points)
    sol = solve_ivp(lambda t, y: fn(t, y, params), (0.0, t_end), y0, method=method,
                    t_eval=t_eval, rtol=rtol, atol=atol, max_step=max_step)
    if not sol.success:
        raise RuntimeError(f"{method} failed: {sol.message}")
    return sol


def seeds(master: int, n: int):
    """n independent generators derived from one recorded master seed."""
    return [np.random.default_rng(s) for s in np.random.SeedSequence(master).spawn(n)]
