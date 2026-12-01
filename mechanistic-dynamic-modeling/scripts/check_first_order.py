# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Compare a kinetic_experiment.py output folder with the closed-form first-order answer.

Written for Biorouter. For A -> B with rate constant k and A(0) = a0, B(0) = 0, the closed
form is A(t) = a0 exp(-k t) and B(t) = a0 - A(t) (constant volume, concentrations). Run the
helper on assets/first-order.ant, then:

    python3 -I check_first_order.py kinetic-reference --k 0.2 --k-scenario double_k=0.4 --a0 1

It reads <scenario>.csv files (header: time,[A],[B]) and reports the largest absolute
difference per scenario. Exit status 1 when any difference exceeds --tol (default 1e-6),
2 for unusable input. Independent of the Tellurium stack: only numpy is needed.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import csv
import sys

import numpy as np

import _dyn
from _dyn import BadInput


def read_curve(path: _Path):
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    if not rows or [c.strip() for c in rows[0]] != ["time", "[A]", "[B]"]:
        raise BadInput(f"{path.name}: header must be time,[A],[B]")
    try:
        data = np.array([[float(v) for v in r] for r in rows[1:]])
    except ValueError as exc:
        raise BadInput(f"{path.name}: non-numeric value") from exc
    if data.ndim != 2 or data.shape[0] < 2 or data.shape[1] != 3 or not np.isfinite(data).all():
        raise BadInput(f"{path.name}: need at least two finite rows of three columns")
    return data


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("folder", type=_Path)
    p.add_argument("--k", type=float, required=True, help="rate constant of the baseline scenario")
    p.add_argument("--a0", type=float, default=1.0)
    p.add_argument("--k-scenario", action="append", default=[], metavar="NAME=K",
                   help="rate constant of another scenario (repeatable)")
    p.add_argument("--tol", type=float, default=1e-6)
    args = p.parse_args(argv)
    try:
        ks = {"baseline": args.k}
        for item in args.k_scenario:
            name, _, val = item.partition("=")
            if not name or not val:
                raise BadInput("--k-scenario needs NAME=K")
            ks[name] = float(val)
        findings = []
        for name, k in ks.items():
            f = args.folder / f"{name}.csv"
            if not f.is_file():
                raise BadInput(f"missing {f}")
            d = read_curve(f)
            a = args.a0 * np.exp(-k * d[:, 0])
            err = max(float(np.abs(d[:, 1] - a).max()), float(np.abs(d[:, 2] - (args.a0 - a)).max()))
            print(f"{name}\tk={k:g}\tmax abs difference {err:.3e}")
            if err > args.tol:
                findings.append(f"{name}: differs from the closed form by {err:.3e} (> {args.tol:g})")
    except (BadInput, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _dyn.EXIT_BAD_INPUT
    return _dyn.finish(findings)


if __name__ == "__main__":
    sys.exit(main())
