#!/usr/bin/env python3
"""Audit a claimed solution against the problem as the person wrote it.

The solver's status flag is never read. The script recomputes the objective,
every bound, every integrality requirement and every linear constraint from the
numbers in the problem file, reports slack and which constraints are active, and
exits 1 on any violation. Standard library only, no network.

Usage:
  python3 -I post_solve_audit.py audit problem.json
  python3 -I post_solve_audit.py selftest

Problem file (JSON):
  {
    "variables": [{"name": "x", "lower": 0, "upper": 10, "integer": false, "unit": "mL"}],
    "objective": {"sense": "max", "coefficients": {"x": 3}, "constant": 0,
                  "claimed_value": 12.0, "dual_bound": 13.5},
    "constraints": [{"name": "volume", "coefficients": {"x": 1}, "sense": "<=",
                     "rhs": 4, "unit": "mL"}],
    "solution": {"x": 4.0},
    "claimed_status": "optimal"
  }
claimed_status is printed and never used. dual_bound is optional: the best bound
the solver reported (an upper bound for max, a lower bound for min).
"""
import json
import math
import sys
import tempfile
from pathlib import Path

FEAS_TOL = 1e-6   # absolute, scaled by 1 + |rhs|
INT_TOL = 1e-6
ACTIVE_TOL = 1e-6


def _fail(msg):
    raise SystemExit(f"problem file error: {msg}")


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _need_num(x, what):
    if not _num(x):
        _fail(f"{what} must be a finite number, got {x!r}")


def _validate(problem):
    """Reject inputs the audit cannot judge honestly, before any arithmetic."""
    for key in ("variables", "objective", "constraints", "solution"):
        if key not in problem:
            _fail(f"missing '{key}'")
    seen = set()
    for v in problem["variables"]:
        if v["name"] in seen:
            _fail(f"duplicate variable name '{v['name']}'")
        seen.add(v["name"])
        for k in ("lower", "upper"):
            if v.get(k) is not None:
                _need_num(v[k], f"variable {v['name']} {k}")
    obj = problem["objective"]
    if obj.get("sense") not in ("min", "max"):
        _fail(f"objective sense must be 'min' or 'max', got {obj.get('sense')!r}")
    for k, c in obj.get("coefficients", {}).items():
        _need_num(c, f"objective coefficient for '{k}'")
    _need_num(obj.get("constant", 0), "objective constant")
    for k in ("claimed_value", "dual_bound"):
        if obj.get(k) is not None:
            _need_num(obj[k], f"objective {k}")
    cnames = set()
    for c in problem["constraints"]:
        if c["name"] in cnames:
            _fail(f"duplicate constraint name '{c['name']}'")
        cnames.add(c["name"])
        if c.get("sense") not in ("<=", ">=", "=="):
            _fail(f"constraint {c.get('name')}: sense must be <=, >= or ==")
        _need_num(c.get("rhs"), f"constraint {c['name']} rhs")
        for k, v in c["coefficients"].items():
            _need_num(v, f"constraint {c['name']} coefficient for '{k}'")


def audit(problem):
    """Return (rows, summary_lines, ok)."""
    _validate(problem)
    sol = problem["solution"]
    names = []
    rows = []
    ok = True
    for v in problem["variables"]:
        name = v["name"]
        names.append(name)
        if name not in sol:
            rows.append((name, "missing", "no value in solution", False))
            ok = False
            continue
        x = sol[name]
        if not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x):
            rows.append((name, "value", f"{x!r} is not a finite number", False))
            ok = False
            continue
        lo, hi = v.get("lower"), v.get("upper")
        unit = v.get("unit", "")
        if lo is not None and x < lo - FEAS_TOL * (1 + abs(lo)):
            rows.append((name, "lower bound", f"{x} < {lo} {unit}", False))
            ok = False
        elif hi is not None and x > hi + FEAS_TOL * (1 + abs(hi)):
            rows.append((name, "upper bound", f"{x} > {hi} {unit}", False))
            ok = False
        else:
            rows.append((name, "bounds", f"{x} within [{lo}, {hi}] {unit}".strip(), True))
        if v.get("integer"):
            if abs(x - round(x)) > INT_TOL:
                rows.append((name, "integrality", f"{x} is not an integer", False))
                ok = False
            else:
                rows.append((name, "integrality", "integer", True))
    extra = sorted(set(sol) - set(names))
    if extra:
        rows.append((",".join(extra), "unknown variable", "in solution but not in variables", False))
        ok = False

    def lin(coeffs):
        for k in coeffs:
            if k not in names:
                _fail(f"coefficient names unknown variable '{k}'")
        return sum(c * sol[k] for k, c in coeffs.items() if k in sol and isinstance(sol[k], (int, float)))

    active = []
    for c in problem["constraints"]:
        lhs = lin(c["coefficients"])
        rhs = c["rhs"]
        sense = c["sense"]
        if sense == "<=":
            slack = rhs - lhs
        elif sense == ">=":
            slack = lhs - rhs
        elif sense == "==":
            slack = -abs(lhs - rhs)
        else:
            _fail(f"constraint {c.get('name')}: sense must be <=, >= or ==")
        if not math.isfinite(slack):
            _fail(f"constraint {c.get('name')}: slack is not finite")
        good = slack >= -FEAS_TOL * (1 + abs(rhs))
        is_active = abs(slack) <= ACTIVE_TOL * (1 + abs(rhs))
        if good and is_active:
            active.append(c["name"])
        rows.append((c["name"], f"constraint {sense}", f"lhs {lhs:.8g} vs rhs {rhs} {c.get('unit', '')} (slack {slack:.3g})".replace("  ", " "), good))
        ok = ok and good

    obj = problem["objective"]
    value = lin(obj["coefficients"]) + obj.get("constant", 0)
    summary = [f"objective recomputed: {value:.10g}"]
    claimed = obj.get("claimed_value")
    if claimed is not None:
        same = abs(claimed - value) <= 1e-6 * (1 + abs(value))
        summary.append(f"objective claimed:    {claimed} ({'matches' if same else 'DOES NOT MATCH'})")
        ok = ok and same
    bound = obj.get("dual_bound")
    if bound is not None:
        gap = abs(bound - value) / (1e-10 + abs(value))
        wrong_side = (obj["sense"] == "max" and bound < value - 1e-9) or (obj["sense"] == "min" and bound > value + 1e-9)
        summary.append(f"best bound {bound}: relative gap {gap:.3g}" + ("; BOUND ON THE WRONG SIDE OF THE VALUE" if wrong_side else ""))
        ok = ok and not wrong_side
    summary.append("active constraints: " + (", ".join(active) if active else "none"))
    summary.append(f"claimed status (not used): {problem.get('claimed_status', 'none given')}")
    return rows, summary, ok


def report(problem):
    rows, summary, ok = audit(problem)
    for name, what, detail, good in rows:
        print(f"{'ok  ' if good else 'FAIL'} {name}: {what}: {detail}")
    for line in summary:
        print(line)
    print("RESULT:", "PASS" if ok else "FAIL")
    return ok


def selftest():
    base = {
        "variables": [
            {"name": "x", "lower": 0, "upper": 10, "integer": False, "unit": "mL"},
            {"name": "n", "lower": 0, "upper": 5, "integer": True},
        ],
        "objective": {"sense": "max", "coefficients": {"x": 3, "n": 2}, "constant": 0,
                      "claimed_value": 14.0, "dual_bound": 14.0},
        "constraints": [
            {"name": "volume", "coefficients": {"x": 1, "n": 1}, "sense": "<=", "rhs": 6, "unit": "mL"},
            {"name": "floor", "coefficients": {"n": 1}, "sense": ">=", "rhs": 1},
        ],
        "solution": {"x": 4.0, "n": 1},
        "claimed_status": "optimal",
    }
    # volume: 4+1 = 5 <= 6 fine; objective 12+2 = 14
    assert audit(base)[2], "good case should pass"
    cases = {
        "constraint violated while status says optimal": lambda p: p["solution"].update(x=5.5),
        "fractional integer variable": lambda p: p["solution"].update(n=1.4),
        "bound violated": lambda p: p["solution"].update(x=-0.5),
        "wrong claimed objective": lambda p: p["objective"].update(claimed_value=20.0),
        "bound on the wrong side": lambda p: p["objective"].update(dual_bound=10.0),
        "missing variable": lambda p: p["solution"].pop("n"),
    }
    # inputs the audit must refuse outright rather than judge
    refused = {
        "misspelt objective sense": lambda p: p["objective"].update(sense="maximize"),
        "missing objective sense": lambda p: p["objective"].pop("sense"),
        "NaN dual bound": lambda p: p["objective"].update(dual_bound=float("nan")),
        "infinite rhs": lambda p: p["constraints"][1].update(rhs=float("inf")),
        "NaN coefficient": lambda p: p["objective"]["coefficients"].update(x=float("nan")),
        "duplicate variable name": lambda p: p["variables"].append(dict(p["variables"][0])),
        "duplicate constraint name": lambda p: p["constraints"].append(dict(p["constraints"][0])),
        "unknown constraint sense": lambda p: p["constraints"][0].update(sense="<"),
    }
    import copy
    for label, mutate in refused.items():
        p = copy.deepcopy(base)
        mutate(p)
        try:
            audit(p)
        except SystemExit:
            continue
        raise AssertionError(f"audit accepted an input it must refuse: {label}")
    for label, mutate in cases.items():
        p = copy.deepcopy(base)
        mutate(p)
        _, _, ok = audit(p)
        assert not ok, f"audit passed a bad input: {label}"
    # a file round trip
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "p.json"
        f.write_text(json.dumps(base))
        assert audit(json.loads(f.read_text()))[2]
    print("selftest: 16 checks passed")


def main(argv):
    if len(argv) == 2 and argv[1] == "selftest":
        selftest()
        return 0
    if len(argv) == 3 and argv[1] == "audit":
        with open(argv[2], encoding="utf-8") as fh:
            return 0 if report(json.load(fh)) else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
