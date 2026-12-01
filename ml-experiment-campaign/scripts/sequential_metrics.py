#!/usr/bin/env python3
"""Metrics for a model trained in stages, from an accuracy matrix.

    sequential_metrics.py matrix.json

matrix.json:
    {"R": [[0.80, 0.30, 0.25],      # R[i][j]: score on task j after stage i (one row per stage)
           [0.70, 0.85, 0.35],
           [0.65, 0.80, 0.88]],
     "baseline": [0.20, 0.25, 0.22],   # optional: score on each task before any stage
     "solo": [0.82, 0.86, 0.90]}       # optional: score of a model trained on that task alone

Stage i trains on task i, so the matrix is square. Scores must be ones where higher is better;
turn an error rate into accuracy (1 minus error) first. Prints the final average, forgetting,
backward transfer, and, when the optional lists are given, forward transfer and the plasticity
gap. Standard library only. Exit: 0 ok, 2 invalid input.
"""
import json
import math
import sys


class Invalid(Exception):
    pass


def check(spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("R"), list):
        raise Invalid("need an object with a matrix 'R'")
    R = spec["R"]
    t = len(R)
    if t < 2:
        raise Invalid("need at least 2 stages")
    for row in R:
        if not isinstance(row, list) or len(row) != t:
            raise Invalid("R must be square: one row per stage, one column per task")
        for v in row:
            if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
                raise Invalid("R must hold finite numbers")
    for name in ("baseline", "solo"):
        v = spec.get(name)
        if v is not None and (not isinstance(v, list) or len(v) != t
                              or any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) for x in v)):
            raise Invalid(f"{name} must be a list of {t} finite numbers")
    return R


def metrics(spec):
    R = check(spec)
    t = len(R)
    final = R[t - 1]
    out = {"stages": t, "final_average": sum(final) / t}
    # forgetting: best earlier score on a task minus its final score, averaged over tasks before the last
    forgets = [max(R[l][j] for l in range(j, t - 1)) - final[j] for j in range(t - 1)]
    out["forgetting_per_task"] = forgets
    out["average_forgetting"] = sum(forgets) / (t - 1)
    bwt = [final[j] - R[j][j] for j in range(t - 1)]
    out["backward_transfer"] = sum(bwt) / (t - 1)
    base = spec.get("baseline")
    if base is not None:
        fwt = [R[j - 1][j] - base[j] for j in range(1, t)]
        out["forward_transfer"] = sum(fwt) / (t - 1)
    solo = spec.get("solo")
    if solo is not None:
        gap = [R[j][j] - solo[j] for j in range(t)]
        out["plasticity_gap_per_task"] = gap
        out["average_plasticity_gap"] = sum(gap) / t
    out["note"] = ("forgetting is positive when an earlier task's score fell; backward transfer is negative "
                   "when it fell; the plasticity gap is negative when a task scored below its solo reference")
    return out


def main(argv):
    if len(argv) != 2:
        print("usage: sequential_metrics.py matrix.json", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as fh:
            spec = json.load(fh)
        print(json.dumps(metrics(spec), indent=2))
    except (Invalid, OSError, ValueError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
