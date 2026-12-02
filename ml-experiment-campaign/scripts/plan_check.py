#!/usr/bin/env python3
"""Check that an experiment plan (JSON) is complete before any GPU time is spent.

    python3 -I scripts/plan_check.py plan.json

The check is about completeness, not quality: it cannot tell a good plan from a thin one.
Prints a JSON report. Exit 0 when there are no errors, 1 when the plan has errors, 2 when
the file cannot be read.
"""
import json
import sys

EVAL_TYPES = {
    "real_gt": "full performance claims",
    "synthetic_proxy": "agrees with the proxy only",
    "self_supervised_proxy": "relative improvement only",
    "simulation_only": "in simulation only",
    "human_eval": "subject to agreement statistics",
}
BLOCK_KINDS = {"anchor", "novelty_isolation", "deletion_study", "necessity_check", "failure_analysis", "other"}
MILESTONES = ["M0", "M1", "M2", "M3"]
MAX_CLAIMS = 2


def blank(value):
    return not isinstance(value, str) or not value.strip()


def check(plan):
    errors, warnings = [], []

    def err(msg):
        errors.append(msg)

    def warn(msg):
        warnings.append(msg)

    if not isinstance(plan, dict):
        return ["the plan must be a JSON object"], [], {}

    claims = plan.get("claims")
    if not isinstance(claims, list) or not claims:
        err("claims: at least one claim is required")
        claims = []
    elif len(claims) > MAX_CLAIMS:
        err(f"claims: {len(claims)} claims; the ceiling is {MAX_CLAIMS}. Split the rest into a second campaign")
    claim_ids = set()
    for i, c in enumerate(claims):
        if not isinstance(c, dict):
            err(f"claims[{i}]: must be an object")
            continue
        cid = c.get("id")
        if blank(cid):
            err(f"claims[{i}]: id is required")
        elif cid in claim_ids:
            err(f"claims[{i}]: duplicate id {cid}")
        else:
            claim_ids.add(cid)
        for field in ("text", "minimum_evidence", "failure_reading"):
            if blank(c.get(field)):
                err(f"claim {cid or i}: {field} is required and must be written before running")

    if blank(plan.get("anti_claim")):
        err("anti_claim: name the explanation to rule out")

    blocks = plan.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        err("blocks: at least one experiment block is required")
        blocks = []
    block_ids, claims_with_block = set(), set()
    must_hours = total_hours = 0.0
    ceilings = {}
    has_refuter = False
    for i, b in enumerate(blocks):
        if not isinstance(b, dict):
            err(f"blocks[{i}]: must be an object")
            continue
        bid = b.get("id")
        if blank(bid):
            err(f"blocks[{i}]: id is required")
            bid = f"#{i}"
        elif bid in block_ids:
            err(f"block {bid}: duplicate id")
        block_ids.add(bid)
        kind = b.get("kind", "other")
        if not isinstance(kind, str) or kind not in BLOCK_KINDS:
            err(f"block {bid}: kind must be one of {sorted(BLOCK_KINDS)}")
        if not isinstance(b.get("claim"), str) or b["claim"] not in claim_ids:
            err(f"block {bid}: claim must name a claim in this plan (every experiment defends a claim)")
        else:
            claims_with_block.add(b["claim"])
        et = b.get("eval_type")
        if not isinstance(et, str) or et not in EVAL_TYPES:
            err(f"block {bid}: eval_type must be one of {sorted(EVAL_TYPES)}")
        else:
            ceilings[bid] = EVAL_TYPES[et]
            if et == "real_gt":
                gt = b.get("ground_truth_source")
                if blank(gt):
                    err(f"block {bid}: real_gt needs ground_truth_source (the dataset's own labels)")
                elif any(w in gt.lower() for w in ("model output", "predicted", "pseudo")):
                    warn(f"block {bid}: a reference built from model output is a proxy; check the eval_type")
        if blank(b.get("success_criterion")):
            err(f"block {bid}: success_criterion is required")
        if blank(b.get("failure_interpretation")):
            err(f"block {bid}: failure_interpretation is required")
        if b.get("priority") not in ("must", "nice"):
            err(f"block {bid}: priority must be 'must' or 'nice'")
        hours = b.get("gpu_hours")
        if not isinstance(hours, (int, float)) or isinstance(hours, bool) or hours < 0:
            err(f"block {bid}: gpu_hours must be a number of 0 or more")
        else:
            total_hours += hours
            if b.get("priority") == "must":
                must_hours += hours
        seeds = b.get("seeds")
        if not isinstance(seeds, int) or isinstance(seeds, bool) or seeds < 1:
            err(f"block {bid}: seeds must be an integer of 1 or more")
        elif seeds < 3 and b.get("priority") == "must" and kind != "failure_analysis":
            warn(f"block {bid}: {seeds} seed(s) on a must-run block; a gap cannot be compared with seed spread")
        if kind == "necessity_check" and blank(b.get("simpler_alternative")):
            err(f"block {bid}: a necessity check must name the strongest simpler alternative")
        if kind in ("deletion_study", "necessity_check", "novelty_isolation"):
            has_refuter = True

    for cid in sorted(claim_ids - claims_with_block):
        err(f"claim {cid}: no block tests it")
    if blocks and not has_refuter:
        warn("no novelty isolation, deletion study or necessity check: nothing can refute the anti-claim")

    ms = plan.get("milestones")
    if not isinstance(ms, list):
        err("milestones: M0 to M3 are required")
        ms = []
    ids = [m.get("id") if isinstance(m, dict) else None for m in ms]
    if ids != MILESTONES:
        err(f"milestones: must be exactly {MILESTONES} in order; found {ids}")
    for m in ms:
        if not isinstance(m, dict):
            continue
        mid = m.get("id")
        if blank(m.get("gate")):
            err(f"milestone {mid}: gate (the go or stop decision) is required")
        listed = m.get("blocks", [])
        if not isinstance(listed, list):
            err(f"milestone {mid}: blocks must be a list")
            listed = []
        for bid in listed:
            if not isinstance(bid, str) or bid not in block_ids:
                err(f"milestone {mid}: names unknown block {bid}")
        if mid == "M1":
            tol = m.get("tolerance")
            if blank(tol):
                err("milestone M1: state the tolerance for reproducing the baseline, in the metric's units")
            if blank(m.get("reference")):
                err("milestone M1: name the number the baseline is reproduced against (paper or earlier measurement)")

    budget = plan.get("budget_gpu_hours")
    if not isinstance(budget, (int, float)) or isinstance(budget, bool) or budget <= 0:
        err("budget_gpu_hours: the agreed cap must be a positive number")
    else:
        if must_hours > budget:
            err(f"budget: must-run blocks need {must_hours:g} GPU-hours; the cap is {budget:g}")
        elif total_hours > budget:
            warn(f"budget: all blocks need {total_hours:g} GPU-hours; the cap is {budget:g}. Cut nice-to-have blocks first")

    if blank(plan.get("frozen_at")):
        warn("frozen_at: record the commit or date at which the plan was frozen, before the first run")

    summary = {
        "claims": len(claims),
        "blocks": len(blocks),
        "must_run_gpu_hours": must_hours,
        "total_gpu_hours": total_hours,
        "claim_ceiling_by_block": ceilings,
    }
    return errors, warnings, summary


def main(argv):
    if len(argv) != 2:
        print("usage: plan_check.py plan.json", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as fh:
            plan = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"cannot read plan: {exc}", file=sys.stderr)
        return 2
    errors, warnings, summary = check(plan)
    print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings, "summary": summary}, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
