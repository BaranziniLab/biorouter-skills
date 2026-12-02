# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Check one ODE run: tolerance convergence, solver agreement, conservation, non-negativity.

Written for Biorouter. Reads a JSON spec of one of the built-in models (see `_dyn.MODELS`),
integrates it with LSODA, Radau and BDF at three tolerance levels, and reports whether the
answer stopped moving as the tolerance tightened. A smooth curve proves nothing; the
convergence column is the evidence.

    python3 -I check_ode_run.py spec.json
    python3 -I check_ode_run.py spec.json --tol 1e-5 --format json

Spec: {"model": "sir", "params": {"beta": 0.4, "gamma": 0.1}, "y0": [990, 10, 0], "t_end": 160}
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import json
import sys

import numpy as np

import _dyn
from _dyn import BadInput

LEVELS = [(1e-6, 1e-9), (1e-9, 1e-12), (1e-11, 1e-13)]  # (rtol, atol), loose to tight
SOLVERS = ["LSODA", "Radau", "BDF"]
NFEV_CAP = 200_000


class _StopExplicit(Exception):
    pass


def scaled_difference(a: np.ndarray, b: np.ndarray) -> float:
    """Largest difference per state, divided by that state's largest magnitude in b."""
    scale = np.maximum(np.abs(b).max(axis=1), 1e-12)
    return float((np.abs(a - b).max(axis=1) / scale).max())


def run(spec: dict, tol: float) -> tuple[dict, list[str]]:
    fn, names, params, y0, weights = _dyn.model_from_spec(spec)
    t_end = _dyn.positive("t_end", spec.get("t_end"))
    findings: list[str] = []
    sols = {}
    for solver in SOLVERS:
        for level, (rtol, atol) in enumerate(LEVELS):
            try:
                sols[(solver, level)] = _dyn.integrate(fn, params, y0, t_end, method=solver,
                                                       rtol=rtol, atol=atol)
            except RuntimeError as exc:
                findings.append(str(exc))
    report: dict = {"model": spec["model"], "states": names, "t_end": t_end, "tolerance": tol,
                    "convergence": {}, "solver_agreement": None, "min_value": {}, "nfev": {}}
    if findings:
        return report, findings
    for solver in SOLVERS:
        mid, tight = sols[(solver, 1)].y, sols[(solver, 2)].y
        diff = scaled_difference(mid, tight)
        report["convergence"][solver] = diff
        if diff > tol:
            findings.append(f"{solver}: rtol 1e-9 differs from rtol 1e-11 by {diff:.2e} (> {tol:g}); "
                            "tighten tolerances or reconsider the model before interpreting it")
    ref = sols[("LSODA", 2)].y
    agree = max(scaled_difference(sols[(s, 2)].y, ref) for s in SOLVERS)
    report["solver_agreement"] = agree
    if agree > tol:
        findings.append(f"solvers disagree by {agree:.2e} at the tightest tolerance (> {tol:g})")
    if not all(np.isfinite(s.y).all() for s in sols.values()):
        findings.append("a solution holds NaN or infinite values")
    for i, n in enumerate(names):
        lowest = min(float(s.y[i].min()) for s in sols.values())
        report["min_value"][n] = lowest
        if lowest < -1e-8 * max(1.0, float(np.abs(ref[i]).max())):
            findings.append(f"state {n} goes negative ({lowest:.3e}); do not clip it, find the cause")
    if weights is not None:
        w = np.asarray(weights, dtype=float)
        total0 = float(w @ np.asarray(y0))
        worst = max(float(np.abs(w @ s.y - total0).max()) for s in sols.values()) / max(abs(total0), 1e-12)
        report["conservation_residual"] = worst
        if worst > 1e-6:
            findings.append(f"the conserved total drifts by a relative {worst:.2e}")
    # Stiffness hint: an explicit method that needs far more evaluations than an implicit one.
    # The explicit run is cut off after NFEV_CAP right-hand-side calls so a very stiff model
    # cannot keep the check busy; hitting the cap is itself the hint.
    cap = {"n": 0}

    def counted(t, y):
        cap["n"] += 1
        if cap["n"] > NFEV_CAP:
            raise _StopExplicit
        return fn(t, y, params)

    try:
        s = _dyn.solve_ivp(counted, (0.0, t_end), y0, method="RK45", rtol=1e-6, atol=1e-9)
        report["nfev"]["RK45"] = int(s.nfev) if s.success else None
    except _StopExplicit:
        report["nfev"]["RK45"] = f">{NFEV_CAP}"
    s = _dyn.solve_ivp(lambda t, y: fn(t, y, params), (0.0, t_end), y0, method="Radau",
                       rtol=1e-6, atol=1e-9)
    report["nfev"]["Radau"] = int(s.nfev) if s.success else None
    a, b = report["nfev"]["RK45"], report["nfev"]["Radau"]
    report["stiffness_hint"] = bool(b and (isinstance(a, str) or (a and a > 20 * b)))
    return report, findings


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("spec", type=_Path)
    p.add_argument("--tol", type=float, default=1e-4, help="largest accepted scaled difference")
    p.add_argument("--format", choices=["table", "json"], default="table")
    args = p.parse_args(argv)
    try:
        spec = _dyn.read_json_object(args.spec.read_text(encoding="utf-8"))
        report, findings = run(spec, args.tol)
    except (BadInput, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _dyn.EXIT_BAD_INPUT
    report["findings"] = findings
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(f"model {report['model']}, t_end {report['t_end']:g}, tolerance {args.tol:g}")
        for s, d in report["convergence"].items():
            print(f"  {s:6s} rtol 1e-9 vs 1e-11 scaled difference {d:.2e}")
        if report["solver_agreement"] is not None:
            print(f"  solver agreement (tightest) {report['solver_agreement']:.2e}")
        if "conservation_residual" in report:
            print(f"  conservation residual {report['conservation_residual']:.2e}")
        print(f"  lowest value per state {report['min_value']}")
        print(f"  function evaluations {report['nfev']}; stiffness hint {report.get('stiffness_hint')}")
    return _dyn.finish(findings)


if __name__ == "__main__":
    sys.exit(main())
