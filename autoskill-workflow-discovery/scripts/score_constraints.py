#!/usr/bin/env python3
"""Rank the steps of a workflow by how likely each one limits the work's rate.

    python3 -I score_constraints.py --input steps.json

The file holds a JSON list of steps. Each step has a name and 0 to 3 scores:
throughput_sensitivity, wait_before, downstream_starvation, capacity_gap and
annoyance. It may also say policy_gate or necessary_condition (true or false).

The score is 3 x throughput_sensitivity + 2 x wait_before
+ 2 x downstream_starvation + 1 x capacity_gap. Annoyance is recorded and kept
out of the score. The verdict is one of:

    insufficient_data   fewer than 3 steps, or no candidate step with any evidence
    ambiguous           the top two candidates are within 3 points of each other,
                        or the top candidate would not raise the rate if it were
                        faster (throughput_sensitivity below 2)
    constraint_found    one candidate stands clear of the rest

A step marked policy_gate or necessary_condition is scored and shown but is never
a candidate: a compliance, privacy, security or safety gate is not shortened to
raise the rate. Such steps are listed under "exempt".

The script reads only the file named, prints JSON and never uses the network.
"""
import argparse
import json
import sys

FIELDS = ("throughput_sensitivity", "wait_before", "downstream_starvation", "capacity_gap", "annoyance")
WEIGHTS = {"throughput_sensitivity": 3, "wait_before": 2, "downstream_starvation": 2, "capacity_gap": 1}
MAX_STEPS = 50
MARGIN = 3


class BadInput(Exception):
    pass


def load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as error:
        raise BadInput(f"cannot read {path}: {error.strerror}") from None
    except json.JSONDecodeError as error:
        raise BadInput(f"{path} is not valid JSON: {error}") from None
    if not isinstance(data, list) or not data:
        raise BadInput("the file must hold a non-empty JSON list of steps")
    if len(data) > MAX_STEPS:
        raise BadInput(f"at most {MAX_STEPS} steps")
    steps = []
    for index, raw in enumerate(data, start=1):
        if not isinstance(raw, dict):
            raise BadInput(f"step {index} is not an object")
        name = raw.get("name")
        if not isinstance(name, str) or not name.strip() or len(name) > 120:
            raise BadInput(f"step {index} needs a name of 1 to 120 characters")
        step = {"name": name.strip()}
        for field in FIELDS:
            value = raw.get(field, 0)
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 3:
                raise BadInput(f"step {index} ({step['name']}): {field} must be a whole number from 0 to 3")
            step[field] = value
        for flag in ("policy_gate", "necessary_condition"):
            value = raw.get(flag, False)
            if not isinstance(value, bool):
                raise BadInput(f"step {index} ({step['name']}): {flag} must be true or false")
            step[flag] = value
        steps.append(step)
    return steps


def score(step):
    return sum(WEIGHTS[field] * step[field] for field in WEIGHTS)


def analyse(steps):
    ranked = sorted(steps, key=lambda s: (-score(s), s["name"]))
    rows = []
    for step in ranked:
        row = dict(step)
        row["score"] = score(step)
        row["exempt"] = step["policy_gate"] or step["necessary_condition"]
        row["annoying_but_not_binding"] = step["annoyance"] >= 2 and step["throughput_sensitivity"] <= 1
        rows.append(row)
    # A compliance, privacy, security or safety gate, or a step that must happen
    # whatever its cost, is never nominated and never to be shortened.
    candidates = [r for r in rows if not r["exempt"]]
    exempt = [r["name"] for r in rows if r["exempt"]]
    if len(steps) < 3 or not candidates or candidates[0]["score"] == 0:
        verdict = "insufficient_data"
        note = "Fewer than 3 steps, no evidence yet, or every step is a gate or a necessary condition. Walk the flow again and score more steps."
    elif candidates[0]["throughput_sensitivity"] < 2 or (
        len(candidates) > 1 and candidates[0]["score"] - candidates[1]["score"] < MARGIN
    ):
        verdict = "ambiguous"
        note = "No step stands clear. Narrow the scope or shorten the time window and score again."
    else:
        verdict = "constraint_found"
        note = "The top step limits the rate. Exploit it before building anything."
    if exempt:
        note += " Steps marked policy_gate or necessary_condition are never nominated and never shortened: plan around their wait, do not remove it."
    return {
        "verdict": verdict,
        "constraint": candidates[0]["name"] if verdict == "constraint_found" else None,
        "note": note,
        "steps": rows,
        "exempt": exempt,
        "watch_out": [r["name"] for r in rows if r["annoying_but_not_binding"]],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Rank workflow steps by how likely each is the constraint.")
    parser.add_argument("--input", required=True, help="a JSON file holding a list of steps")
    args = parser.parse_args(argv)
    try:
        steps = load(args.input)
    except BadInput as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(analyse(steps), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
