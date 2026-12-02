# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Global sensitivity analysis without SALib: Sobol indices (Saltelli sampling, Jansen total
effect) and Morris screening, plus a self-test against functions with known answers.

Written for Biorouter. SALib is the usual tool and the skill says to use it where it is
installed; this module is a dependency-free cross-check and a way to split design from
evaluation, so an expensive model can be run elsewhere, under its own approvals.

    python3 -I sensitivity.py design spec.json design.csv      # writes the parameter sets to run
    #   ... run your model on every row of design.csv, write one output per row to out.csv (column y) ...
    python3 -I sensitivity.py analyse spec.json out.csv         # Sobol indices with bootstrap intervals
    python3 -I sensitivity.py selftest ishigami                 # known answer; ishigami|sobol_g|sir_attack
    python3 -I sensitivity.py selftest ishigami --method morris

spec.json: {"bounds": {"x1": [low, high], ...}, "log": ["names sampled on a log scale"],
            "n": 1024, "seed": 1, "bootstrap": 300}
Design rows are blocks of n: A, then B, then AB_1 ... AB_d (A with column i taken from B).
n should be a power of two (scrambled Sobol points); the total number of runs is n (d + 2).

Reading the output: S1 is the share of output variance explained by the parameter alone, ST
includes every interaction it takes part in. ST much larger than S1 means interactions. An
interval wider than about 0.1 on an index you want to rank says the run count is too small;
double n and see whether the ranking moves (that is the convergence check).
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import csv
import json
import math
import sys

import numpy as np
from scipy.optimize import brentq
from scipy.stats import qmc

import _dyn
from _dyn import BadInput


# ----------------------------------------------------------------- sampling and estimators

def parse_spec(spec: dict):
    b = spec.get("bounds")
    if not isinstance(b, dict) or not b:
        raise BadInput("bounds must name each parameter with [low, high]")
    names = list(b)
    lo, hi = np.empty(len(names)), np.empty(len(names))
    logs = set(spec.get("log", []))
    if logs - set(names):
        raise BadInput(f"log names unknown parameters: {sorted(logs - set(names))}")
    for i, n in enumerate(names):
        v = b[n]
        if (not isinstance(v, list) or len(v) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in v)
                or not v[0] < v[1] or not all(math.isfinite(x) for x in v)):
            raise BadInput(f"bounds.{n} must be [low, high] with low < high")
        if n in logs and v[0] <= 0:
            raise BadInput(f"bounds.{n}: a log-scale parameter needs low > 0")
        lo[i], hi[i] = (math.log(v[0]), math.log(v[1])) if n in logs else (v[0], v[1])
    n = int(_dyn.positive("n", spec.get("n", 1024)))
    seed = spec.get("seed")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise BadInput("seed must be a non-negative integer")
    boot = int(_dyn.positive("bootstrap", spec.get("bootstrap", 300), allow_zero=True))
    return names, lo, hi, [n_ in logs for n_ in names], n, seed, boot


def to_parameters(U, lo, hi, is_log):
    X = lo + U * (hi - lo)
    return np.where(np.array(is_log), np.exp(X), X)


def sobol_design(d: int, n: int, seed: int):
    """Unit-cube design: rows A (n), B (n), AB_1 ... AB_d (n each)."""
    base = qmc.Sobol(d=2 * d, scramble=True, seed=seed).random(n)
    A, B = base[:, :d], base[:, d:]
    blocks = [A, B]
    for i in range(d):
        ab = A.copy()
        ab[:, i] = B[:, i]
        blocks.append(ab)
    return np.vstack(blocks)


def sobol_indices(y: np.ndarray, d: int, n: int, n_boot: int, seed: int):
    """S1 (Saltelli 2010) and ST (Jansen) for y laid out as the design above, with bootstrap intervals."""
    if y.size != n * (d + 2):
        raise BadInput(f"expected {n * (d + 2)} outputs (n={n}, d={d}), got {y.size}")
    if not np.isfinite(y).all():
        raise BadInput("outputs hold NaN or infinite values; remove or explain failed runs, do not drop them silently")
    fA, fB = y[:n], y[n:2 * n]
    fAB = y[2 * n:].reshape(d, n)

    def est(idx):
        a, b, ab = fA[idx], fB[idx], fAB[:, idx]
        var = np.var(np.concatenate([a, b]), ddof=1)
        if var <= 0:
            raise BadInput("the output does not vary across the design; there is nothing to apportion")
        s1 = np.mean(b * (ab - a), axis=1) / var
        st = 0.5 * np.mean((a - ab) ** 2, axis=1) / var
        return s1, st

    s1, st = est(np.arange(n))
    rng = np.random.default_rng(seed)
    if n_boot:
        draws = np.array([np.concatenate(est(rng.integers(0, n, n))) for _ in range(n_boot)])
        lo, hi = np.percentile(draws, [2.5, 97.5], axis=0)
        ci = {"s1": (lo[:d], hi[:d]), "st": (lo[d:], hi[d:])}
    else:
        ci = None
    return s1, st, ci


def morris_design(d: int, r: int, levels: int, rng):
    """r Morris trajectories on a `levels`-point grid; returns (X, order) with X of shape (r (d+1), d)."""
    delta = levels / (2.0 * (levels - 1))
    grid = np.arange(0, levels // 2 + (levels % 2)) / (levels - 1)  # starts that leave room for +delta
    grid = grid[grid + delta <= 1 + 1e-12]
    rows, orders = [], []
    for _ in range(r):
        x = rng.choice(grid, d)
        order = rng.permutation(d)
        traj = [x.copy()]
        for i in order:
            step = delta if x[i] + delta <= 1 + 1e-12 else -delta
            x = x.copy()
            x[i] += step
            traj.append(x)
        rows.extend(traj)
        orders.append(order)
    return np.array(rows), np.array(orders), delta


def morris_effects(X: np.ndarray, y: np.ndarray, orders: np.ndarray, delta: float):
    r, d = orders.shape
    EE = np.zeros((r, d))
    for k in range(r):
        xs, ys = X[k * (d + 1):(k + 1) * (d + 1)], y[k * (d + 1):(k + 1) * (d + 1)]
        for step, i in enumerate(orders[k]):
            EE[k, i] = (ys[step + 1] - ys[step]) / (xs[step + 1, i] - xs[step, i])
    return {"mu": EE.mean(axis=0), "mu_star": np.abs(EE).mean(axis=0), "sigma": EE.std(axis=0, ddof=1)}


# ----------------------------------------------------------------- built-in test functions

def ishigami(X, a=7.0, b=0.1):
    return np.sin(X[:, 0]) + a * np.sin(X[:, 1]) ** 2 + b * X[:, 2] ** 4 * np.sin(X[:, 0])


def sobol_g(X, a=(0.0, 1.0, 4.5, 9.0, 99.0)):
    a = np.asarray(a)
    return np.prod((np.abs(4 * X - 2) + a) / (1 + a), axis=1)


def sir_attack(X):
    """Final attack fraction of an SIR epidemic from the final-size relation; columns beta, gamma."""
    out = np.zeros(len(X))
    for k, (beta, gamma) in enumerate(X):
        r0 = beta / gamma
        if r0 <= 1:
            continue
        out[k] = brentq(lambda z: z - (1 - math.exp(-r0 * z)), 1e-9, 1.0 - 1e-12, xtol=1e-13)
    return out


SELFTESTS = {
    "ishigami": (ishigami, {"names": ["x1", "x2", "x3"], "lo": [-math.pi] * 3, "hi": [math.pi] * 3,
                            "log": [False] * 3, "s1": [0.3139, 0.4424, 0.0], "st": [0.5576, 0.4424, 0.2437]}),
    "sobol_g": (sobol_g, {"names": [f"x{i}" for i in range(1, 6)], "lo": [0.0] * 5, "hi": [1.0] * 5,
                          "log": [False] * 5, "s1": None, "st": None}),
    "sir_attack": (sir_attack, {"names": ["beta", "gamma"], "lo": [0.05, 0.05], "hi": [0.6, 0.2],
                                "log": [False, False], "s1": None, "st": None}),
}


def sobol_g_truth(a=(0.0, 1.0, 4.5, 9.0, 99.0)):
    a = np.asarray(a)
    v = 1.0 / (3.0 * (1 + a) ** 2)
    V = np.prod(1 + v) - 1
    return v / V, (v * np.prod(1 + v)[None] / (1 + v)) / V  # S1_i and ST_i


def selftest(name: str, method: str, n: int, seed: int):
    fn, info = SELFTESTS[name]
    d = len(info["names"])
    lo, hi, log = np.array(info["lo"]), np.array(info["hi"]), info["log"]
    truth_s1, truth_st = info["s1"], info["st"]
    if name == "sobol_g":
        truth_s1, truth_st = sobol_g_truth()
    findings: list[str] = []
    if method == "sobol":
        U = sobol_design(d, n, seed)
        y = fn(to_parameters(U, lo, hi, log))
        s1, st, ci = sobol_indices(y, d, n, 200, seed)
        res = {"method": "sobol", "n": n, "runs": int(y.size), "parameters": info["names"],
               "s1": s1.tolist(), "st": st.tolist(),
               "s1_ci95": [ci["s1"][0].tolist(), ci["s1"][1].tolist()],
               "st_ci95": [ci["st"][0].tolist(), ci["st"][1].tolist()], "sum_s1": float(s1.sum())}
        if truth_s1 is not None:
            res["known_s1"], res["known_st"] = list(map(float, truth_s1)), list(map(float, truth_st))
            worst = max(float(np.abs(s1 - truth_s1).max()), float(np.abs(st - truth_st).max()))
            res["largest_error_against_known"] = worst
            if worst > 0.05:
                findings.append(f"an index is {worst:.3f} from its known value; the estimator or n is wrong")
    else:
        rng = np.random.default_rng(seed)
        X, orders, delta = morris_design(d, max(10, n // 64), 4, rng)
        y = fn(to_parameters(X, lo, hi, log))
        eff = morris_effects(X, y, orders, delta)
        res = {"method": "morris", "trajectories": int(orders.shape[0]), "runs": int(y.size),
               "parameters": info["names"], "mu_star": eff["mu_star"].tolist(), "sigma": eff["sigma"].tolist(),
               "mu": eff["mu"].tolist()}
    return res, findings


def read_outputs(path: _Path) -> np.ndarray:
    ys = []
    with path.open(newline="", encoding="utf-8") as fh:
        rdr = csv.DictReader(fh)
        if rdr.fieldnames is None or "y" not in [c.strip() for c in rdr.fieldnames]:
            raise BadInput("the outputs CSV needs a column named y")
        for i, row in enumerate(rdr, start=2):
            try:
                ys.append(float(row["y"]))
            except (TypeError, ValueError) as exc:
                raise BadInput(f"line {i}: y is not a number (a failed run must be reported, not left blank)") from exc
    return np.asarray(ys)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    d_ = sub.add_parser("design")
    d_.add_argument("spec", type=_Path)
    d_.add_argument("out", type=_Path)
    a_ = sub.add_parser("analyse")
    a_.add_argument("spec", type=_Path)
    a_.add_argument("outputs", type=_Path)
    s_ = sub.add_parser("selftest")
    s_.add_argument("name", choices=sorted(SELFTESTS))
    s_.add_argument("--method", choices=["sobol", "morris"], default="sobol")
    s_.add_argument("--n", type=int, default=4096)
    s_.add_argument("--seed", type=int, default=1)
    args = p.parse_args(argv)
    findings: list[str] = []
    try:
        if args.cmd == "selftest":
            res, findings = selftest(args.name, args.method, args.n, args.seed)
            print(json.dumps(res, indent=2))
            return _dyn.finish(findings)
        spec = _dyn.read_json_object(args.spec.read_text(encoding="utf-8"))
        names, lo, hi, is_log, n, seed, boot = parse_spec(spec)
        d = len(names)
        if n & (n - 1):
            findings.append(f"n={n} is not a power of two; scrambled Sobol points lose their balance")
        if args.cmd == "design":
            if args.out.exists():
                raise BadInput(f"refusing to overwrite {args.out}")
            X = to_parameters(sobol_design(d, n, seed), lo, hi, is_log)
            with args.out.open("w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(names)
                w.writerows(X.tolist())
            print(f"wrote {X.shape[0]} rows ({n} x ({d} + 2)); run the model on every row, in order",
                  file=sys.stderr)
            return _dyn.finish(findings)
        y = read_outputs(args.outputs)
        s1, st, ci = sobol_indices(y, d, n, boot, seed)
        rows = []
        for i, nme in enumerate(names):
            row = {"parameter": nme, "S1": float(s1[i]), "ST": float(st[i])}
            if ci:
                row.update({"S1_ci95": [float(ci["s1"][0][i]), float(ci["s1"][1][i])],
                            "ST_ci95": [float(ci["st"][0][i]), float(ci["st"][1][i])]})
                if ci["st"][1][i] - ci["st"][0][i] > 0.2:
                    findings.append(f"{nme}: the ST interval is wider than 0.2; raise n and repeat")
            rows.append(row)
        print(json.dumps({"n": n, "runs": int(y.size), "sum_S1": float(s1.sum()), "indices": rows}, indent=2))
        if s1.sum() > 1.1:
            findings.append("the first-order indices sum to more than 1.1; the estimate is noisy or the output is not "
                            "a deterministic function of the parameters")
        return _dyn.finish(findings)
    except (BadInput, OSError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _dyn.EXIT_BAD_INPUT


if __name__ == "__main__":
    sys.exit(main())
