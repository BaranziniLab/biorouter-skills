#!/usr/bin/env python3
"""Estimate the first-cell height for a target y+ from a flat-plate or pipe skin-friction correlation.

    python3 yplus.py plate --U 1.0 --L 1.0 --nu 1e-6 --yplus 1
    python3 yplus.py pipe  --U 2.0 --D 0.05 --nu 1e-6 --yplus 30

An estimate for planning the first mesh, not a substitute for checking y+ in the finished
solution: separation, adverse pressure gradients, curvature and roughness all change the wall shear.
  plate: local Cf = (2 log10 Re_x - 0.65)^-2.3 (Schlichting, Re_x below 1e9), or the 1/7-power-law
         form Cf = 0.0576 Re_x^-0.2 (5e5 to 1e7), chosen with --correlation
  pipe : Fanning Cf = 0.079 Re_D^-0.25 (Blasius, about 4e3 to 1e5)
then tau_w = Cf * U^2 / 2 (per unit density), u_tau = sqrt(tau_w), y = y+ nu / u_tau.
The distance is from the wall to the first cell CENTRE; the first cell is twice as thick.
"""
from __future__ import annotations

import argparse
import json
import math
import sys


def skin_friction_plate(re_x: float, correlation: str = "schlichting") -> float:
    if re_x <= 0:
        raise ValueError("Reynolds number must be positive")
    if correlation == "schlichting":
        if re_x < 1e5 or re_x > 1e9:
            raise ValueError("the Schlichting correlation is for turbulent flow, about 1e5 to 1e9")
        return (2.0 * math.log10(re_x) - 0.65) ** -2.3
    if correlation == "power":
        if re_x < 5e5 or re_x > 1e7:
            raise ValueError("the 1/7 power-law correlation is stated for 5e5 to 1e7")
        return 0.0576 * re_x ** -0.2
    raise ValueError("correlation must be schlichting or power")


def skin_friction_pipe(re_d: float) -> float:
    if not 4e3 <= re_d <= 1e5:
        raise ValueError("the Blasius pipe correlation is stated for about 4e3 to 1e5")
    return 0.079 * re_d ** -0.25


def first_cell(u: float, length: float, nu: float, y_plus: float, kind: str = "plate", correlation: str = "schlichting") -> dict:
    if min(u, length, nu, y_plus) <= 0:
        raise ValueError("U, length, nu and y+ must be positive")
    re = u * length / nu
    cf = skin_friction_plate(re, correlation) if kind == "plate" else skin_friction_pipe(re)
    u_tau = u * math.sqrt(cf / 2.0)
    y_centre = y_plus * nu / u_tau
    return {"Re": re, "Cf": cf, "u_tau": u_tau, "first_cell_centre_distance": y_centre,
            "first_cell_height": 2.0 * y_centre, "target_y_plus": y_plus,
            "wall_treatment_note": wall_note(y_plus)}


def wall_note(y_plus: float) -> str:
    if y_plus <= 1.5:
        return "resolves the viscous sublayer: low-Reynolds wall treatment; use 10 to 20 or more layers inside y+ of 30 with smooth growth"
    if y_plus < 5:
        return "buffer region: avoid for most models; either refine to about 1 or coarsen into the log layer"
    if y_plus < 30:
        return "buffer region: wall functions are unreliable here; refine to about 1 or coarsen to 30 to 300"
    if y_plus <= 300:
        return "log layer: standard wall functions apply; the upper limit shrinks at low Reynolds number"
    return "above the usual log-layer range for wall functions; check the model's stated limits"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["plate", "pipe"])
    ap.add_argument("--U", type=float, required=True, help="free-stream or bulk velocity")
    ap.add_argument("--L", type=float, help="plate length from the leading edge")
    ap.add_argument("--D", type=float, help="pipe diameter")
    ap.add_argument("--nu", type=float, required=True, help="kinematic viscosity, same length and time units")
    ap.add_argument("--yplus", type=float, required=True)
    ap.add_argument("--correlation", choices=["schlichting", "power"], default="schlichting")
    a = ap.parse_args(argv)
    length = a.L if a.kind == "plate" else a.D
    if length is None:
        ap.error("plate needs --L, pipe needs --D")
    try:
        print(json.dumps(first_cell(a.U, length, a.nu, a.yplus, a.kind, a.correlation), indent=2))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
