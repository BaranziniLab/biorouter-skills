#!/usr/bin/env python3
"""Check agreed stop rules against a progress log. Read-only: it never stops anything.

    stop_rules.py rules.json progress.jsonl

rules.json:
    {"agreed_by_person": true,
     "run": "R014",
     "rules": [
       {"id": "finite-loss", "type": "nonfinite", "field": "loss"},
       {"id": "plateau", "type": "no_improvement", "field": "val_loss", "direction": "min",
        "window": 5, "min_delta": 0.001},
       {"id": "time", "type": "max_elapsed_hours", "field": "elapsed_hours", "limit": 8},
       {"id": "budget", "type": "max_value", "field": "gpu_hours_used", "limit": 40},
       {"id": "floor", "type": "min_value", "field": "val_acc", "limit": 0.5, "after_step": 1000}
     ]}

progress.jsonl: one JSON object per line, in time order, for example
    {"step": 100, "loss": 1.2, "val_loss": 1.1, "elapsed_hours": 0.4, "gpu_hours_used": 0.4}

Rules apply only if "agreed_by_person" is true: write the rules, show them, and set that field
after the person says yes. The script reports "continue", "stop_and_ask" or "unchecked". What to do
about a triggered rule is for the person to decide, or for a cancel they agreed in advance for
exactly that job and rule. Standard library only.
A rule that finds no value for its field (often a misspelled field name) is not a pass: the run is
"unchecked". The one allowed gap is a rule with after_step whose step has not been reached yet,
reported as "pending".
Exit: 0 continue, 3 a rule triggered, 4 a rule could not be checked (no data), 2 invalid input or
rules not agreed.
"""
import json
import math
import sys

TYPES = {"nonfinite", "no_improvement", "max_elapsed_hours", "max_value", "min_value"}


class Invalid(Exception):
    pass


def load_rules(path):
    with open(path, encoding="utf-8") as fh:
        spec = json.load(fh)
    if not isinstance(spec, dict) or not isinstance(spec.get("rules"), list) or not spec["rules"]:
        raise Invalid("rules file needs a non-empty 'rules' list")
    if spec.get("agreed_by_person") is not True:
        raise Invalid("the rules are not marked agreed_by_person: true; get the person's yes first")
    seen = set()
    for r in spec["rules"]:
        if not isinstance(r, dict) or r.get("type") not in TYPES:
            raise Invalid(f"each rule needs a type from {sorted(TYPES)}")
        if not isinstance(r.get("id"), str) or not r["id"] or r["id"] in seen:
            raise Invalid("each rule needs a unique string id")
        seen.add(r["id"])
        if not isinstance(r.get("field"), str) or not r["field"]:
            raise Invalid(f"rule {r['id']}: field is required")
        if r["type"] in ("max_elapsed_hours", "max_value", "min_value"):
            if not isinstance(r.get("limit"), (int, float)) or isinstance(r.get("limit"), bool):
                raise Invalid(f"rule {r['id']}: limit must be a number")
        if r["type"] == "no_improvement":
            if r.get("direction") not in ("min", "max"):
                raise Invalid(f"rule {r['id']}: direction must be 'min' or 'max'")
            if not isinstance(r.get("window"), int) or r["window"] < 1:
                raise Invalid(f"rule {r['id']}: window must be an integer of 1 or more")
            if not isinstance(r.get("min_delta", 0), (int, float)) or r.get("min_delta", 0) < 0:
                raise Invalid(f"rule {r['id']}: min_delta must be 0 or more")
    return spec


def load_progress(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if line.strip():
                try:
                    row = json.loads(line)
                except ValueError as exc:
                    raise Invalid(f"progress line {n}: not JSON ({exc})")
                if not isinstance(row, dict):
                    raise Invalid(f"progress line {n}: not an object")
                rows.append(row)
    if not rows:
        raise Invalid("progress log is empty")
    return rows


def numbers(rows, field, after_step=None):
    out = []
    for r in rows:
        if after_step is not None and not (isinstance(r.get("step"), (int, float)) and r["step"] >= after_step):
            continue
        v = r.get(field)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out.append(float(v))
        elif v is not None and field in r:
            out.append(float("nan"))  # present but not a number counts as non-finite
    return out


def evaluate(rule, rows):
    t, f = rule["type"], rule["field"]
    after = rule.get("after_step")
    vals = numbers(rows, f, after)
    if not vals:
        if after is not None and not any(
                isinstance(r.get("step"), (int, float)) and not isinstance(r.get("step"), bool)
                and r["step"] >= after for r in rows):
            return {"id": rule["id"], "status": "pending", "detail": f"step {after:g} not reached yet"}
        return {"id": rule["id"], "status": "no_data", "detail": f"no values for {f}"}
    last = vals[-1]
    if t == "nonfinite":
        bad = [i for i, v in enumerate(vals) if not math.isfinite(v)]
        return {"id": rule["id"], "status": "triggered" if bad else "ok",
                "detail": f"{len(bad)} non-finite value(s) of {f}" if bad else f"{len(vals)} values finite"}
    if not math.isfinite(last):
        return {"id": rule["id"], "status": "triggered", "detail": f"latest {f} is not finite"}
    if t == "max_elapsed_hours" or t == "max_value":
        hit = last > rule["limit"]
        return {"id": rule["id"], "status": "triggered" if hit else "ok", "detail": f"{f} = {last:g}, limit {rule['limit']:g}"}
    if t == "min_value":
        hit = last < rule["limit"]
        return {"id": rule["id"], "status": "triggered" if hit else "ok", "detail": f"{f} = {last:g}, floor {rule['limit']:g}"}
    # no_improvement: compare the best of the last `window` values with the best before them
    w, delta = rule["window"], float(rule.get("min_delta", 0))
    if len(vals) <= w:
        return {"id": rule["id"], "status": "ok", "detail": f"only {len(vals)} values; need more than {w}"}
    before, recent = vals[:-w], vals[-w:]
    if rule["direction"] == "min":
        improved = min(recent) < min(before) - delta
    else:
        improved = max(recent) > max(before) + delta
    return {"id": rule["id"], "status": "ok" if improved else "triggered",
            "detail": f"best of last {w} values {'improved on' if improved else 'did not improve on'} the best before by at least {delta:g}"}


def main(argv):
    if len(argv) != 3:
        print("usage: stop_rules.py rules.json progress.jsonl", file=sys.stderr)
        return 2
    try:
        spec = load_rules(argv[1])
        rows = load_progress(argv[2])
    except (Invalid, OSError, ValueError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2
    results = [evaluate(r, rows) for r in spec["rules"]]
    triggered = [r["id"] for r in results if r["status"] == "triggered"]
    no_data = [r["id"] for r in results if r["status"] == "no_data"]
    action = "stop_and_ask" if triggered else ("unchecked" if no_data else "continue")
    print(json.dumps({
        "run": spec.get("run"),
        "action": action,
        "triggered": triggered,
        "no_data": no_data,
        "pending": [r["id"] for r in results if r["status"] == "pending"],
        "rules": results,
        "note": "this script reports only; it does not stop or cancel anything",
    }, indent=2))
    return 3 if triggered else (4 if no_data else 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
