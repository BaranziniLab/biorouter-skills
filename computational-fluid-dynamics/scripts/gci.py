#!/usr/bin/env python3
"""Grid convergence index for three systematically refined grids (Celik et al., 2008).

    python3 gci.py --phi 2.005 2.02 2.08 --h 0.1 0.2 0.4          # fine, medium, coarse
    python3 gci.py --phi ... --cells 8e6 1e6 1.25e5 --dim 3 --volume 1.0

Follows the procedure of Celik, Ghia, Roache, Freitas, Coleman and Raad, "Procedure for
Estimation and Reporting of Uncertainty Due to Discretization in CFD Applications",
J. Fluids Eng. 130(7), 078001 (2008). Index 1 is the finest grid, 3 the coarsest:
    r21 = h2/h1, r32 = h3/h2, e21 = phi2 - phi1, e32 = phi3 - phi2, s = sign(e32/e21)
    p   = |ln|e32/e21| + q(p)| / ln(r21),   q(p) = ln((r21^p - s) / (r32^p - s))
    phi_ext = (r21^p phi1 - phi2) / (r21^p - 1)
    GCI_fine = Fs * |(phi1 - phi2)/phi1| / (r21^p - 1),  Fs = 1.25 for three grids.
Monotone convergence is e32/e21 > 0. A negative ratio is oscillatory convergence: the
procedure then gives an order but not a trustworthy index, and the script says so.
The tool never runs a solver; phi is one number per grid (a force, a drag coefficient, a
profile value at a fixed point) taken from your own runs.
"""
from __future__ import annotations

import argparse
import json
import math
import sys


def representative_size(total_measure: float, cells: float, dim: int = 3) -> float:
    """h = (V / N)^(1/3) in 3-D, (A / N)^(1/2) in 2-D, from the domain volume or area and the cell count."""
    if total_measure <= 0 or cells <= 0 or dim not in (1, 2, 3):
        raise ValueError("need positive measure and cell count, and dim 1, 2 or 3")
    return (total_measure / cells) ** (1.0 / dim)


def apparent_order(e21: float, e32: float, r21: float, r32: float, iterations: int = 500, tol: float = 1e-10):
    """Solve the order p by damped fixed-point iteration. Returns (p, converged)."""
    ratio = e32 / e21
    s = 1.0 if ratio > 0 else -1.0
    if abs(r21 - r32) < 1e-12:
        return abs(math.log(abs(ratio))) / math.log(r21), True      # q = 0 when the ratios are equal
    p = 1.0
    for _ in range(iterations):
        q = math.log((r21 ** p - s) / (r32 ** p - s))
        new = abs(math.log(abs(ratio)) + q) / math.log(r21)
        if abs(new - p) < tol:
            return new, True
        p = 0.5 * p + 0.5 * new
    return p, False


def gci_three_grid(phi1: float, phi2: float, phi3: float, h1: float, h2: float, h3: float, fs: float = 1.25,
                   formal_order: float | None = None) -> dict:
    """phi1, h1: finest; phi3, h3: coarsest. Requires h1 < h2 < h3."""
    if not (0 < h1 < h2 < h3):
        raise ValueError("grid sizes must satisfy 0 < h1 < h2 < h3 (finest first)")
    r21, r32 = h2 / h1, h3 / h2
    if min(r21, r32) < 1.3:
        warn_ratio = f"refinement ratio {min(r21, r32):.3f} is below 1.3; differences may be lost in iterative and round-off error"
    else:
        warn_ratio = None
    e21, e32 = phi2 - phi1, phi3 - phi2
    out = {"r21": r21, "r32": r32, "e21": e21, "e32": e32, "warnings": [], "status": "ok"}
    if warn_ratio:
        out["warnings"].append(warn_ratio)
    if e21 == 0 or e32 == 0:
        out["status"] = "undefined"
        out["warnings"].append("two grids gave identical values (or one difference is zero): the order cannot be computed; "
                               "the result may be grid independent to the printed digits, or the quantity may be insensitive to the grid")
        return out
    ratio = e32 / e21
    out["convergence"] = "monotone" if ratio > 0 else "oscillatory"
    p, ok = apparent_order(e21, e32, r21, r32)
    out["p"] = p
    if not ok:
        out["status"] = "not_converged"
        out["warnings"].append("the order iteration did not converge; report the three values and their spread instead")
        return out
    if ratio < 0:
        out["status"] = "oscillatory"
        out["warnings"].append("oscillatory convergence: the grid-convergence index is not reliable; add a finer or coarser grid, "
                               "or report the largest difference between solutions as the bound")
    if formal_order is not None and abs(p - formal_order) > 0.5 * formal_order:
        out["warnings"].append(f"observed order {p:.2f} differs from the formal order {formal_order} by more than half of it; "
                               "the grids may not be in the asymptotic range")
    if p < 0.5:
        out["warnings"].append("observed order below 0.5: the solutions are barely converging with refinement")
    a21 = r21 ** p - 1.0
    a32 = r32 ** p - 1.0
    out["phi_ext21"] = (r21 ** p * phi1 - phi2) / a21
    out["phi_ext32"] = (r32 ** p * phi2 - phi3) / a32
    out["e_a21"] = abs((phi1 - phi2) / phi1) if phi1 != 0 else abs(phi1 - phi2)
    out["e_a32"] = abs((phi2 - phi3) / phi2) if phi2 != 0 else abs(phi2 - phi3)
    out["e_ext21"] = abs((out["phi_ext21"] - phi1) / out["phi_ext21"]) if out["phi_ext21"] != 0 else abs(out["phi_ext21"] - phi1)
    out["gci_fine21"] = fs * out["e_a21"] / a21
    out["gci_coarse32"] = fs * out["e_a32"] / a32
    # asymptotic-range check: GCI32 / (r21^p * GCI21) should be close to 1
    out["asymptotic_ratio"] = out["gci_coarse32"] / (r21 ** p * out["gci_fine21"]) if out["gci_fine21"] else float("nan")
    if not (0.9 <= out["asymptotic_ratio"] <= 1.1):
        out["warnings"].append(f"asymptotic-range check {out['asymptotic_ratio']:.2f} is outside 0.9 to 1.1: the grids may be outside the asymptotic range")
    out["fs"] = fs
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phi", nargs=3, type=float, required=True, metavar=("FINE", "MEDIUM", "COARSE"))
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--h", nargs=3, type=float, metavar=("FINE", "MEDIUM", "COARSE"))
    g.add_argument("--cells", nargs=3, type=float, metavar=("FINE", "MEDIUM", "COARSE"))
    ap.add_argument("--dim", type=int, default=3)
    ap.add_argument("--volume", type=float, default=1.0, help="domain volume (3-D) or area (2-D) for --cells")
    ap.add_argument("--fs", type=float, default=1.25)
    ap.add_argument("--formal-order", type=float)
    a = ap.parse_args(argv)
    try:
        h = a.h or [representative_size(a.volume, n, a.dim) for n in a.cells]
        res = gci_three_grid(*a.phi, *h, fs=a.fs, formal_order=a.formal_order)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2))
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
