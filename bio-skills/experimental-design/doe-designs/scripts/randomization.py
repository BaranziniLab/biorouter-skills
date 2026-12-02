"""Reproducible randomization / allocation schedules for experiments and trials.

Adapted for Biorouter from K-Dense Inc.'s Scientific Agent Skills
(skills/experimental-design/scripts/randomization.py at c21d13b3, MIT; see
LICENSE-UPSTREAM). Changes: seeds default to secrets.randbits and are kept in
the result's attrs; schedules are written only as new owner-only files with a
seed sidecar; the demo and the command line print counts, never schedule rows.

Randomization is what licenses causal inference: it breaks the link between
treatment assignment and any confounder, measured or not. But "I shuffled it"
is not enough - the *method* matters (simple vs. blocked vs. stratified) and the
schedule must be reproducible (seeded) and auditable. This module produces
allocation tables as pandas DataFrames, with a fixed seed so the exact schedule
can be regenerated and archived.

Functions:
  simple_randomization        independent coin-flip per unit (can yield imbalance)
  block_randomization         permuted blocks -> balance at complete-block boundaries
  stratified_block_randomization   blocks within strata -> balance per subgroup
  cluster_randomization       randomize whole clusters (sites/classes), not units
  assign_factorial_runs       randomize the RUN ORDER of a list of design rows

Requires: numpy, pandas.
"""

from __future__ import annotations

import argparse
import json
import operator
import os
import secrets
import sys

import numpy as np
import pandas as pd


def _resolve_seed(seed):
    """None draws a fresh 64-bit seed from the operating system's generator."""
    if seed is None:
        return secrets.randbits(64)
    return _count(seed, "seed")


def _count(value, name, minimum=0):
    """Validate counts before allocation; zero-sized blocks would never advance."""
    try:
        count = operator.index(value)
    except TypeError:
        raise ValueError(f"{name} must be an integer >= {minimum}") from None
    if isinstance(value, (bool, np.bool_)) or count < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return count


def _labels(values, name, unique=False, minimum=0):
    values = list(values)
    try:
        valid = (len(values) >= minimum
                 and not pd.Series(values, dtype=object).isna().any()
                 and all(isinstance(hash(value), int) for value in values))
        if unique:
            valid = valid and len(set(values)) == len(values)
    except (TypeError, ValueError):
        valid = False
    if not valid:
        raise ValueError(f"{name} must contain non-missing, hashable labels"
                         + (" that are unique" if unique else "")
                         + f" (at least {minimum})")
    return values


def _normalize_ratio(arms, ratio):
    """Turn arms + integer ratio into a block template list, e.g.
    arms=['A','B'], ratio=(2,1) -> ['A','A','B']."""
    arms = _labels(arms, "arms", unique=True, minimum=2)
    if ratio is None:
        ratio = [1] * len(arms)
    if len(ratio) != len(arms):
        raise ValueError("ratio must have one entry per arm")
    try:
        invalid = any(isinstance(r, (bool, np.bool_)) or r <= 0 or int(r) != r
                      for r in ratio)
    except (TypeError, ValueError, OverflowError):
        invalid = True
    if invalid:
        raise ValueError("ratio entries must be positive integers")
    template = []
    for arm, r in zip(arms, ratio):
        template += [arm] * int(r)
    return template


def simple_randomization(n, arms=("treatment", "control"), ratio=None, seed=None):
    """Independent random assignment per unit.

    Simplest method; with small n it can produce noticeable arm-size imbalance
    (like flipping few coins). Fine for large n. Use block_randomization when you
    need tighter control of arm counts or have sequential enrollment.
    """
    n = _count(n, "n")
    seed = _resolve_seed(seed)
    rng = np.random.default_rng(seed)
    arms = list(arms)
    template = _normalize_ratio(arms, ratio)
    probs = np.array([template.count(a) for a in arms], dtype=float)
    probs /= probs.sum()
    # Preserve labels when arms mix numeric and string values.
    labels = np.empty(len(arms), dtype=object)
    labels[:] = arms
    assign = rng.choice(labels, size=n, p=probs)
    out = pd.DataFrame({"unit_id": np.arange(1, n + 1), "arm": assign})
    out.attrs["seed"] = seed
    return out


def block_randomization(n, arms=("treatment", "control"), block_size=None,
                        ratio=None, seed=None):
    """Permuted-block randomization: exact ratio at complete-block boundaries.

    Within each block every arm appears in the specified ratio; the order inside
    a block is shuffled. block_size must be a multiple of sum(ratio). Leaving it
    None picks a small valid size. Partial blocks need not balance. This helper
    uses a fixed block size; it does not implement variable block sizes or
    allocation concealment. Keep the seed/schedule away from enrolling staff.
    """
    n = _count(n, "n")
    seed = _resolve_seed(seed)
    rng = np.random.default_rng(seed)
    arms = list(arms)
    template = _normalize_ratio(arms, ratio)
    unit = len(template)
    if block_size is None:
        block_size = unit * 2  # two of each ratio-unit per block
    block_size = _count(block_size, "block_size", minimum=1)
    if block_size % unit != 0:
        raise ValueError(f"block_size ({block_size}) must be a multiple of "
                         f"sum(ratio)={unit}")
    reps = block_size // unit

    out = []
    block_id = 0
    while len(out) < n:
        block = template * reps
        rng.shuffle(block)
        for a in block:
            out.append((len(out) + 1, block_id, a))
        block_id += 1
    df = pd.DataFrame(out[:n], columns=["unit_id", "block", "arm"])
    df.attrs["seed"] = seed
    return df


def stratified_block_randomization(strata, arms=("treatment", "control"),
                                   block_size=None, ratio=None, seed=None):
    """Block-randomize independently within each stratum.

    Use when a prognostic variable (site, sex, disease stage) must be balanced
    across arms. `strata` is a dict {stratum_label: n_in_that_stratum} or a
    sequence of stratum labels (one per unit). Sequence inputs retain their input
    order: unit_id is the original one-based position. Map real subject IDs to
    these positions before use. Dict inputs produce grouped planning schedules.
    Balance is exact only for complete blocks within each stratum.
    """
    arms = list(arms)
    _normalize_ratio(arms, ratio)
    seed = _resolve_seed(seed)
    if isinstance(strata, dict):
        _labels(strata, "strata")
        items = [(label, _count(count, "stratum count"), None)
                 for label, count in strata.items()]
    else:  # sequence of labels, with original unit identities retained
        labels = _labels(strata, "strata")
        positions = {}
        for position, label in enumerate(labels, start=1):
            positions.setdefault(label, []).append(position)
        items = [(label, len(ids), ids) for label, ids in positions.items()]

    frames = []
    next_id = 1
    for i, (label, count, ids) in enumerate(items):
        df = block_randomization(count, arms=arms, block_size=block_size,
                                 ratio=ratio, seed=seed + 1 + i)
        df["unit_id"] = ids if ids is not None else np.arange(next_id, next_id + count)
        next_id += count
        df.insert(1, "stratum", pd.Series([label] * count, dtype=object))
        frames.append(df)
    if not frames:
        return pd.DataFrame(columns=["unit_id", "stratum", "block", "arm"])
    out = pd.concat(frames, ignore_index=True)
    out = out.sort_values("unit_id").reset_index(drop=True)
    out.attrs["seed"] = seed
    return out


def cluster_randomization(clusters, arms=("treatment", "control"), ratio=None,
                          block_size=None, seed=None):
    """Randomize whole clusters (clinics, schools, litters) to arms.

    The cluster - not the individual - is the unit of randomization AND the unit
    of analysis-level independence. `clusters` is a list of cluster IDs (or an int
    count). Returns one row per cluster. Analyze with a method that accounts for
    clustering (mixed model / GEE); treating members as independent is
    pseudoreplication. Uses blocking across clusters for arm balance.
    """
    if isinstance(clusters, (int, np.integer)):
        clusters = [f"cluster_{i+1}" for i in range(_count(clusters, "clusters"))]
    clusters = _labels(clusters, "clusters", unique=True)
    df = block_randomization(len(clusters), arms=arms, ratio=ratio,
                             block_size=block_size, seed=seed)
    seed_used = df.attrs.get("seed")
    df = df.drop(columns=["unit_id"])
    df.insert(0, "cluster_id", clusters)
    df.attrs["seed"] = seed_used
    return df


def assign_factorial_runs(design_df, seed=None):
    """Randomize the execution order of a set of design runs (e.g. a DOE matrix).

    Run order matters: executing a factorial design in a systematic order
    confounds the factors with time/drift (the machine warms up, the reagent
    degrades). Randomizing run order protects against that. Returns the design
    with a 'run_order' column and rows sorted by it.
    """
    seed = _resolve_seed(seed)
    rng = np.random.default_rng(seed)
    df = design_df.copy().reset_index(drop=True)
    order = rng.permutation(len(df)) + 1
    df["run_order"] = order
    out = df.sort_values("run_order").reset_index(drop=True)
    out.attrs["seed"] = seed
    return out


def arm_balance(df, arm_col="arm", by=None):
    """Quick check: counts per arm (optionally within each stratum/block)."""
    if by:
        return df.groupby([by, arm_col]).size().unstack(fill_value=0)
    return df[arm_col].value_counts()


def write_schedule(df, path, kind="schedule", arguments=None):
    """Write the schedule as a NEW csv plus <path>.meta.json holding the seed.

    Refuses to overwrite either file and creates both owner-only (0600). The seed
    regenerates every assignment, so keep it away from the people who enroll or
    treat units until allocation is done.
    """
    meta_path = str(path) + ".meta.json"
    meta = {"kind": kind, "seed": df.attrs.get("seed"), "arguments": arguments or {},
            "rows": int(len(df)), "python": sys.version.split()[0],
            "numpy": np.__version__, "pandas": pd.__version__}
    if os.path.exists(path) or os.path.exists(meta_path):
        raise FileExistsError(f"{path} or {meta_path} already exists; choose a new name")
    for target, writer in ((path, lambda f: df.to_csv(f, index=False)),
                           (meta_path, lambda f: json.dump(meta, f, indent=2))):
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", newline="") as f:
            writer(f)
    return meta_path


_BUILDERS = {
    "simple": lambda a: simple_randomization(a["n"], arms=a.get("arms", ("treatment", "control")),
                                             ratio=a.get("ratio"), seed=a.get("seed")),
    "block": lambda a: block_randomization(a["n"], arms=a.get("arms", ("treatment", "control")),
                                           block_size=a.get("block_size"), ratio=a.get("ratio"), seed=a.get("seed")),
    "stratified": lambda a: stratified_block_randomization(a["strata"], arms=a.get("arms", ("treatment", "control")),
                                                           block_size=a.get("block_size"), ratio=a.get("ratio"),
                                                           seed=a.get("seed")),
    "cluster": lambda a: cluster_randomization(a["clusters"], arms=a.get("arms", ("treatment", "control")),
                                               ratio=a.get("ratio"), block_size=a.get("block_size"), seed=a.get("seed")),
}


def _demo():
    """Run each method on invented units and print arm counts only."""
    print("simple (n=10):", dict(arm_balance(simple_randomization(10))))
    print("permuted blocks 2:1 (n=12):", dict(arm_balance(block_randomization(12, ratio=(2, 1)))))
    d = stratified_block_randomization({"siteA": 8, "siteB": 6})
    print("stratified by site:", arm_balance(d, by="stratum").to_dict("index"))
    print("cluster (6 clinics):", dict(arm_balance(cluster_randomization(6))))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Allocation schedules; writes new files only and never prints rows.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run each method on invented units and print arm counts")
    mk = sub.add_parser("make", help="build a schedule from a JSON spec and write it to a new csv")
    mk.add_argument("--spec", required=True, help='JSON file: {"method": "block", "n": 60, "arms": [...]}')
    mk.add_argument("--out", required=True, help="new csv path; the seed goes to <out>.meta.json")
    args = ap.parse_args(argv)
    if args.cmd == "demo":
        _demo()
        return 0
    with open(args.spec) as f:
        spec = json.load(f)
    method = spec.get("method")
    if method not in _BUILDERS:
        print(f"error: method must be one of {sorted(_BUILDERS)}", file=sys.stderr)
        return 2
    try:
        df = _BUILDERS[method](spec)
        meta = write_schedule(df, args.out, kind=method, arguments={k: v for k, v in spec.items() if k != "seed"})
    except (ValueError, KeyError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {len(df)} rows to {args.out}; seed in {meta}; arm counts: {dict(arm_balance(df))} "
          "(rows are not printed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
