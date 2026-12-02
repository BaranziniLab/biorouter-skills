"""Design-of-experiments (DOE) matrices as labeled, decoded pandas DataFrames.

Adapted for Biorouter from K-Dense Inc.'s Scientific Agent Skills
(skills/experimental-design/scripts/doe_designs.py at c21d13b3, MIT; see
LICENSE-UPSTREAM). Changes: seeds default to secrets.randbits; the generator
string for fractional designs is checked before it reaches pydoe; designs are
written only as new files with a seed sidecar; the demo prints counts, never
rows; a plain command line replaces the old __main__ demo.

pydoe returns designs in *coded* units (-1/+1, or 0..k-1). Researchers want the
design in *real* factor units (temperature in C, concentration in mM) with named
columns, randomized run order, and a clear sense of what each design is for. This
module wraps pydoe 1.5.0 to do exactly that.

A `factors` spec maps factor names to their real-world levels:
  - two-level / continuous:  {"temp": (20, 60), "conc": (1, 10)}   # (low, high)
  - multi-level categorical:  {"catalyst": ["A", "B", "C"]}

Functions:
  full_factorial          every combination of given levels (cost grows fast)
  two_level_factorial     2^k full factorial (screening + interactions)
  fractional_factorial    2^(k-p) fraction (screening many factors cheaply)
  plackett_burman         very economical main-effects-only screening
  central_composite       response-surface design (curvature / optimization)
  box_behnken             response-surface design, no extreme corners
  latin_hypercube         space-filling sample for simulation / computer experiments

Each returns a DataFrame in real units; pass randomize=True to also get a
randomized 'run_order' (default except for Latin hypercube).
Requires: pydoe, numpy, pandas.
"""

from __future__ import annotations

import argparse
import json
import operator
import os
import re
import secrets
import sys

import numpy as np
import pandas as pd

# pydoe ships pydoe.utils.build_regression_matrix, which calls eval() on a
# string it builds. Nothing here imports pydoe.utils, and none of this module's
# inputs may ever reach it. Only the functions named in each wrapper are used.

_GENERATOR_TOKEN = re.compile(r"^[a-zA-Z]{1,26}$")


def _resolve_seed(seed):
    """None draws a fresh 64-bit seed from the operating system's generator."""
    if seed is None:
        return secrets.randbits(64)
    try:
        value = operator.index(seed)
    except TypeError:
        raise ValueError("seed must be None or a non-negative integer") from None
    if isinstance(seed, (bool, np.bool_)) or value < 0:
        raise ValueError("seed must be None or a non-negative integer")
    return value


def _check_generator(generator):
    """Accept only pydoe's Yates notation: space-separated letter tokens.

    Anything else (digits, operators, brackets, quotes, underscores) is refused
    before the string is handed to pydoe, so a model- or user-written string
    can never be anything but letters and spaces.
    """
    if not isinstance(generator, str) or len(generator) > 200:
        raise ValueError("generator must be a short string such as 'a b c abc'")
    tokens = generator.split()
    if not tokens or len(tokens) > 26 or not all(_GENERATOR_TOKEN.match(t) for t in tokens):
        raise ValueError("generator must be 1 to 26 space-separated tokens of letters only, e.g. 'a b c abc'")
    return " ".join(tokens)


def _factor_names(factors):
    if not factors or "run_order" in factors:
        raise ValueError("provide at least one factor; 'run_order' is reserved")
    return list(factors)


def _ranges(factors):
    """Reject malformed ranges rather than silently discarding a third level."""
    _factor_names(factors)
    out = {}
    for name, levels in factors.items():
        try:
            values = np.asarray(levels, dtype=float)
            valid = (values.shape == (2,) and np.isfinite(values).all()
                     and values[0] < values[1])
        except (TypeError, ValueError, OverflowError):
            valid = False
        if not valid:
            raise ValueError(f"{name!r} needs exactly two finite numeric levels, low < high")
        out[name] = tuple(values)
    return out


def _decode_two_level(coded, factors):
    """Map a -1/+1 coded matrix to real (low/high) units per factor."""
    names = list(factors)
    out = {}
    for j, name in enumerate(names):
        lvl = factors[name]
        low, high = lvl[0], lvl[1]
        mid, half = (high + low) / 2.0, (high - low) / 2.0
        out[name] = mid + coded[:, j] * half
    return pd.DataFrame(out)


def _randomize(df, randomize, seed):
    """Add a randomized run_order. The seed used is kept in df.attrs["seed"]."""
    seed = _resolve_seed(seed)
    if not randomize:
        out = df.reset_index(drop=True)
    else:
        rng = np.random.default_rng(seed)
        order = rng.permutation(len(df)) + 1
        out = df.copy()
        out.insert(0, "run_order", order)
        out = out.sort_values("run_order").reset_index(drop=True)
    out.attrs["seed"] = seed
    return out


def full_factorial(factors, randomize=True, seed=None):
    """Every combination of the listed levels.

    factors values are explicit level lists, e.g.
      {"temp": [20, 40, 60], "catalyst": ["A", "B"]}  -> 3*2 = 6 runs.
    Runs = product of level counts, so this explodes quickly with many factors.
    """
    from pydoe import fullfact
    names = _factor_names(factors)
    levels = [list(factors[n]) for n in names]
    if any(not level or pd.Series(level, dtype=object).isna().any()
           or not pd.Series(level, dtype=object).is_unique for level in levels):
        raise ValueError("each factor needs nonempty, non-missing, distinct levels")
    counts = [len(l) for l in levels]
    coded = fullfact(counts).astype(int)
    data = {n: [levels[j][coded[i, j]] for i in range(len(coded))]
            for j, n in enumerate(names)}
    return _randomize(pd.DataFrame(data), randomize, seed)


def two_level_factorial(factors, randomize=True, seed=None):
    """Full 2^k factorial: all main effects and all interactions, estimable.

    Each factor needs a (low, high) pair. Use for k up to ~5; beyond that the
    run count (2^k) gets expensive - switch to fractional_factorial or
    plackett_burman for screening.
    """
    from pydoe import ff2n
    factors = _ranges(factors)
    coded = ff2n(len(factors))
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def fractional_factorial(factors, generator, randomize=True, seed=None):
    """2^(k-p) fractional factorial from a generator string.

    `generator` is pydoe's Yates notation, e.g. for 4 factors in 8 runs:
    "a b c abc" (I=ABCD, resolution IV). Each token defines a column; multi-letter tokens
    alias a factor with an interaction (this is the tradeoff - fewer runs, some
    effects confounded). Choose a higher-resolution generator if you need to
    separate main effects from two-factor interactions.
    """
    from pydoe import fracfact
    factors = _ranges(factors)
    coded = fracfact(_check_generator(generator))
    if coded.shape[1] != len(factors):
        raise ValueError(f"generator defines {coded.shape[1]} factors but "
                         f"{len(factors)} were named")
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def plackett_burman(factors, randomize=True, seed=None):
    """Plackett-Burman screening design: main effects only, very few runs.

    The target run count is the next multiple of 4 above k. pydoe 1.5.0 supports
    counts of form 2^a, 12*2^a, or 20*2^a; other targets (e.g. 28 runs for k=25)
    raise ValueError. Interactions can confound main effects; inspect aliasing.
    """
    from pydoe import pbdesign
    factors = _ranges(factors)
    coded = pbdesign(len(factors))
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def central_composite(factors, center=(0, 1), alpha="orthogonal",
                      face="circumscribed", randomize=True, seed=None):
    """Central composite design (CCD) for response-surface / optimization work.

    Adds axial ("star") points and center points to a 2^k factorial so you can fit
    a quadratic model and locate an optimum. With face='circumscribed' the axial
    points sit OUTSIDE the (low, high) box (so real levels exceed your stated
    range); use face='inscribed' or 'faced' to keep everything within range.
    `center` = (n center pts in factorial block, n in axial block). The default
    supplies just one center run, so it does not estimate pure error. Add true
    replicate runs when required. Output is globally shuffled: it does not
    retain block membership for an experiment run in separate batches.
    """
    from pydoe import ccdesign
    factors = _ranges(factors)
    coded = ccdesign(len(factors), center=center, alpha=alpha, face=face)
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def box_behnken(factors, center=1, randomize=True, seed=None):
    """Box-Behnken response-surface design (needs >= 3 factors).

    Like a CCD it fits a quadratic, but it never uses the extreme corner
    combinations (all-low or all-high), which is useful when those corners are
    unsafe or infeasible. Compare actual run counts; it is not always smaller.
    The default one center run does not supply pure-error replication.
    """
    from pydoe import bbdesign
    factors = _ranges(factors)
    if len(factors) < 3:
        raise ValueError("box_behnken requires at least 3 factors")
    coded = bbdesign(len(factors), center=center)
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def latin_hypercube(factors, n_samples, criterion="maximin", seed=None,
                    randomize=False):
    """Space-filling Latin hypercube sample over continuous factor ranges.

    For computer experiments / simulations where you want even coverage of a
    high-dimensional space with relatively few points. Each factor needs a
    (low, high) range. `criterion`: 'maximin' spreads points apart;
    'center'/'centermaximin'/'correlation' are alternatives.
    """
    from pydoe import lhs
    factors = _ranges(factors)
    try:
        n_samples = operator.index(n_samples)
    except TypeError:
        raise ValueError("n_samples must be a positive integer") from None
    if n_samples < 1:
        raise ValueError("n_samples must be a positive integer")
    # pydoe draws from its own default_rng, so seeding numpy's global RNG has
    # no effect -- the seed has to be handed to lhs itself.
    names = list(factors)
    seed = _resolve_seed(seed)
    unit = lhs(  # in [0,1]
        len(names), samples=n_samples, criterion=criterion, seed=seed
    )
    out = {}
    for j, n in enumerate(names):
        low, high = factors[n][0], factors[n][1]
        out[n] = low + unit[:, j] * (high - low)
    df = pd.DataFrame(out)
    return _randomize(df, randomize, seed)


_BUILDERS = {
    "full_factorial": lambda a: full_factorial(a["factors"], seed=a.get("seed")),
    "two_level_factorial": lambda a: two_level_factorial(a["factors"], seed=a.get("seed")),
    "fractional_factorial": lambda a: fractional_factorial(a["factors"], a["generator"], seed=a.get("seed")),
    "plackett_burman": lambda a: plackett_burman(a["factors"], seed=a.get("seed")),
    "central_composite": lambda a: central_composite(
        a["factors"], center=tuple(a.get("center", (0, 1))), alpha=a.get("alpha", "orthogonal"),
        face=a.get("face", "circumscribed"), seed=a.get("seed")),
    "box_behnken": lambda a: box_behnken(a["factors"], center=a.get("center", 1), seed=a.get("seed")),
    "latin_hypercube": lambda a: latin_hypercube(a["factors"], a["n_samples"],
                                                 criterion=a.get("criterion", "maximin"), seed=a.get("seed")),
}


def write_design(df, path, kind="design", arguments=None):
    """Write the design as a NEW csv plus <path>.meta.json holding the seed.

    Refuses to overwrite either file. Both are created owner-only (0600): the
    seed regenerates the whole run order, so treat it like the schedule itself.
    """
    meta_path = str(path) + ".meta.json"
    meta = {
        "kind": kind,
        "seed": df.attrs.get("seed"),
        "arguments": arguments or {},
        "rows": int(len(df)),
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    try:
        import pydoe
        meta["pydoe"] = getattr(pydoe, "__version__", "unknown")
    except ImportError:
        meta["pydoe"] = None
    if os.path.exists(path) or os.path.exists(meta_path):
        raise FileExistsError(f"{path} or {meta_path} already exists; choose a new name")
    for target, writer in ((path, lambda f: df.to_csv(f, index=False)),
                           (meta_path, lambda f: json.dump(meta, f, indent=2))):
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", newline="") as f:
            writer(f)
    return meta_path


def _demo():
    """Run every wrapper on invented factors and print counts only."""
    f2 = {"temp": (20, 60), "conc": (1, 10), "ph": (6, 8)}
    f4 = {name: (-1, 1) for name in "ABCD"}
    f5 = {f"x{i}": (0, 1) for i in range(1, 6)}
    checks = {
        "two_level_factorial (3 factors)": len(two_level_factorial(f2)),
        "fractional_factorial 2^(4-1)": len(fractional_factorial(f4, "a b c abc")),
        "plackett_burman (5 factors)": len(plackett_burman(f5)),
        "central_composite (2 factors)": len(central_composite({"temp": (20, 60), "conc": (1, 10)})),
        "box_behnken (3 factors)": len(box_behnken(f2)),
        "latin_hypercube (8 samples)": len(latin_hypercube(f2, 8)),
        "full_factorial (3 x 2 levels)": len(full_factorial({"t": [20, 40, 60], "c": ["A", "B"]})),
    }
    for name, n in checks.items():
        print(f"{name}: {n} runs")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build a DOE matrix in real units; writes new files only.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run every wrapper on invented factors and print run counts")
    mk = sub.add_parser("make", help="build a design from a JSON spec and write it to a new csv")
    mk.add_argument("--spec", required=True, help='JSON file: {"kind": "...", "factors": {...}, ...}')
    mk.add_argument("--out", required=True, help="new csv path; a seed sidecar <out>.meta.json is written beside it")
    args = ap.parse_args(argv)
    if args.cmd == "demo":
        _demo()
        return 0
    with open(args.spec) as f:
        spec = json.load(f)
    kind = spec.get("kind")
    if kind not in _BUILDERS:
        print(f"error: kind must be one of {sorted(_BUILDERS)}", file=sys.stderr)
        return 2
    try:
        df = _BUILDERS[kind](spec)
        meta = write_design(df, args.out, kind=kind, arguments={k: v for k, v in spec.items() if k != "seed"})
    except (ValueError, KeyError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {len(df)} runs to {args.out}; seed and versions in {meta} (the rows are not printed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
