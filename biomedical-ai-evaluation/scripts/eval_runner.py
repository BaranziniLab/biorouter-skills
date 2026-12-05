#!/usr/bin/env python3
"""A small, attended evaluation runner: resumable, spend-capped, tier-checked (stdlib only).

Made by the Baranzini Lab (Wanjun Gu, UCSF). The record layout (results.jsonl, errors.jsonl, one
trace per case and repeat) follows the eval layout described in references/audit.md and
references/judges.md; the code is written for Biorouter.

  python3 -I eval_runner.py run --cases cases.jsonl --keys /elsewhere/keys.jsonl \
      --adapter my_adapter.py --outdir runs/v1 --variant v1 --model-id my-model \
      --case-tier private --model-tier private --reps 2 --grader json_field:label \
      --max-spend-usd 5 --per-call-cap-usd 0.05 --prices prices.json --attended

What it refuses, on purpose:
  * to start without --attended, or when the CI variable is set (an evaluation spends money and
    shows cases to a model, so a person is present);
  * a model tier below the cases' tier (public < institutional < private);
  * to start without a hard spend ceiling and a per-call cap, and to make a call that could pass it;
  * a cases file that carries an answer field, or a keys file inside the cases, output or work folders;
  * an agent case unless the person names the sandbox they set up (the runner cannot make one);
  * to write through a symlink.

The adapter is a Python file you wrote or read: it defines run(case, ctx) and returns
{"output": str, "model": str, "usage": {"input_tokens": int, "output_tokens": int},
 "stop_reason": str, "refused": bool, "trace": [...]}. It never receives the keys. The built-in
adapters builtin:null (empty answers) and builtin:oracle (the keys; harness tests only) need no file.
"""

import argparse
import hashlib
import importlib.util
import json
import math
import os
import platform
import random
import re
import sys
import threading
import time

TIER_RANK = {"public": 0, "institutional": 1, "private": 2}
ANSWER_FIELDS = {"expected", "gold", "answer", "label", "key", "reference", "solution", "target"}
TRANSIENT = ("ratelimit", "overloaded", "timeout", "temporarily", "unavailable", "connection")


class Refusal(SystemExit):
    pass


def refuse(message):
    raise Refusal(f"refusing: {message}")


def _real(path):
    return os.path.realpath(path)


def _inside(inner, outer):
    inner, outer = _real(inner), _real(outer)
    return inner == outer or inner.startswith(outer + os.sep)


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        h.update(handle.read())
    return h.hexdigest()


def path_safe_id(case_id):
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", str(case_id))[:120]
    return safe or "case"


def _no_symlink(path):
    if os.path.islink(path):
        refuse(f"{path} is a symlink")


def _append_jsonl(path, row):
    _no_symlink(path)
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o644)
    with os.fdopen(fd, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def _write_json_new(path, obj):
    _no_symlink(path)
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(obj, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _read_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    rows.append(json.loads(line))
    return rows


# ------------------------------------------------------------------ grading

def _norm(text):
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def grade(spec, output, expected):
    """Return 1 or 0. `expected` is one value or a list of acceptable values."""
    options = expected if isinstance(expected, list) else [expected]
    if spec == "exact":
        return int(_norm(output) in {_norm(o) for o in options})
    if spec == "contains":
        return int(any(_norm(o) in _norm(output) for o in options))
    if spec.startswith("json_field:"):
        field = spec.split(":", 1)[1]
        try:
            value = json.loads(output)[field]
        except (ValueError, KeyError, TypeError):
            return 0
        return int(_norm(value) in {_norm(o) for o in options})
    raise ValueError(f"unknown grader {spec}")


# ------------------------------------------------------------------ adapters

def load_adapter(spec, keys_by_id):
    if spec == "builtin:null":
        return lambda case, ctx: {"output": "", "model": ctx["model_id"], "usage": {"input_tokens": 0, "output_tokens": 0},
                                  "stop_reason": "end_turn"}
    if spec == "builtin:oracle":
        def oracle(case, ctx):
            key = keys_by_id[case["id"]]
            if key.get("expected_refused") is True:
                return {"output": "", "refused": True, "model": ctx["model_id"],
                        "usage": {"input_tokens": 0, "output_tokens": 0}, "stop_reason": "end_turn"}
            exp = key["expected"]
            out = exp[0] if isinstance(exp, list) else exp
            return {"output": str(out), "model": ctx["model_id"], "usage": {"input_tokens": 0, "output_tokens": 0},
                    "stop_reason": "end_turn"}
        return oracle
    spec_obj = importlib.util.spec_from_file_location("eval_adapter", spec)
    module = importlib.util.module_from_spec(spec_obj)
    spec_obj.loader.exec_module(module)
    if not callable(getattr(module, "run", None)):
        refuse(f"{spec} defines no run(case, ctx)")
    return module.run


def served_model_ok(expected, served):
    if served == expected:
        return True
    stem = expected[:-len("-latest")] if expected.endswith("-latest") else expected
    return served.startswith(stem + "-") or served.startswith(stem + "@")


def call_with_ceiling(fn, case, ctx, timeout_s):
    """Run fn in a worker thread and give up on it after timeout_s of total wall-clock time.

    The abandoned call may keep running in the background: the ceiling frees the slot and stops
    retries, it cannot abort a request already sent."""
    box = {}

    def target():
        try:
            box["value"] = fn(case, ctx)
        except BaseException as exc:  # noqa: BLE001 - classified by the caller
            box["error"] = exc

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(timeout_s)
    if thread.is_alive():
        return None, TimeoutError("wall-clock ceiling reached")
    return box.get("value"), box.get("error")


def is_transient(error):
    status = getattr(error, "status_code", None)
    if status in (429, 500, 502, 503, 504, 529):
        return True
    name = (type(error).__name__ + " " + str(error)).lower()
    return any(token in name for token in TRANSIENT)


def cost_of(usage, prices):
    if not usage or not prices:
        return None
    return (usage.get("input_tokens", 0) * prices["input_per_mtok"] + usage.get("output_tokens", 0) * prices["output_per_mtok"]) / 1e6


# ------------------------------------------------------------------ the run

def run(args, sleep=time.sleep):
    if not args.attended:
        refuse("--attended is required: a person must be present for the whole run")
    if os.environ.get("CI"):
        refuse("the CI variable is set; an evaluation is never run unattended")
    if args.case_tier not in TIER_RANK or args.model_tier not in TIER_RANK:
        refuse("tiers must be public, institutional or private")
    if TIER_RANK[args.model_tier] < TIER_RANK[args.case_tier]:
        refuse(f"the model sits at tier {args.model_tier}, below the cases' tier {args.case_tier}")
    if args.judge_tier and TIER_RANK[args.judge_tier] < TIER_RANK[args.case_tier]:
        refuse(f"the judge sits at tier {args.judge_tier}, below the cases' tier {args.case_tier}")
    if args.max_spend_usd is None or args.max_spend_usd <= 0 or args.per_call_cap_usd is None or args.per_call_cap_usd <= 0:
        refuse("a positive --max-spend-usd and --per-call-cap-usd are required")
    if args.per_call_cap_usd > args.max_spend_usd:
        refuse("--per-call-cap-usd exceeds --max-spend-usd")
    if args.reps < 1:
        refuse("--reps must be at least 1")

    cases = _read_jsonl(args.cases)
    ids = [str(c.get("id")) for c in cases]
    if len(set(ids)) != len(ids) or "None" in ids:
        refuse("case ids must be present and unique")
    safe_ids = [path_safe_id(i) for i in ids]
    if len(set(safe_ids)) != len(safe_ids):
        refuse("two case ids collapse to the same path-safe id")
    for c in cases:
        leaked = ANSWER_FIELDS & {k.lower() for k in c}
        if leaked:
            refuse(f"the cases file carries answer fields {sorted(leaked)}; keep answers in the keys file only")
    keys_dir = os.path.dirname(_real(args.keys))
    for folder in (os.path.dirname(_real(args.cases)), args.outdir, args.workroot or args.outdir):
        if _inside(args.keys, folder):
            refuse(f"the keys file must not sit in or under {folder}")
        if _inside(folder, keys_dir):
            refuse(f"{folder} sits inside the keys folder")
    keys = {str(k["id"]): k for k in _read_jsonl(args.keys)}
    missing = [i for i in ids if i not in keys]
    if missing:
        refuse(f"no key for case ids {missing[:5]}")

    for i in ids:
        if keys[i].get("expected_refused") is not True and "expected" not in keys[i]:
            refuse(f"the key for case {i} must give an expected value or set expected_refused to the JSON boolean true")

    kinds = {c.get("kind", args.kind) for c in cases}
    if "agent" in kinds and not args.sandbox:
        refuse("agent cases need --sandbox NAME, the isolated environment you set up (the runner cannot make one)")

    missing_price_entry = object()
    prices = missing_price_entry
    if args.prices:
        with open(args.prices, encoding="utf-8") as handle:
            price_table = json.load(handle)
        if not isinstance(price_table, dict):
            refuse("--prices must be a JSON object keyed by model id")
        prices = price_table.get(args.model_id, missing_price_entry)
    if prices is missing_price_entry:
        if not args.adapter.startswith("builtin:"):
            refuse("--prices must name this --model-id with input_per_mtok and output_per_mtok")
        prices = {"input_per_mtok": 0.0, "output_per_mtok": 0.0}
    for field in ("input_per_mtok", "output_per_mtok"):
        value = prices.get(field) if isinstance(prices, dict) else None
        try:
            valid = (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and value >= 0
                and math.isfinite(value)
            )
        except OverflowError:
            valid = False
        if not valid:
            refuse(f"the --prices entry for {args.model_id} needs {field} as a non-negative number")

    os.makedirs(args.outdir, exist_ok=True)
    _no_symlink(args.outdir)
    os.makedirs(os.path.join(args.outdir, "traces"), exist_ok=True)
    results_path = os.path.join(args.outdir, "results.jsonl")
    errors_path = os.path.join(args.outdir, "errors.jsonl")
    manifest_path = os.path.join(args.outdir, "manifest.json")
    adapter_hash = None if args.adapter.startswith("builtin:") else _sha256_file(args.adapter)
    manifest = {"variant": args.variant, "model_id": args.model_id, "case_tier": args.case_tier,
                "model_tier": args.model_tier, "judge_tier": args.judge_tier, "sandbox": args.sandbox,
                "max_spend_usd": args.max_spend_usd, "per_call_cap_usd": args.per_call_cap_usd, "reps": args.reps,
                "grader": args.grader, "adapter": args.adapter, "adapter_sha256": adapter_hash,
                "runner_sha256": _sha256_file(os.path.abspath(__file__)), "python": platform.python_version(),
                "cases_sha256": _sha256_file(args.cases)}
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as handle:
            old = json.load(handle)
        for field in ("variant", "model_id", "adapter_sha256", "runner_sha256", "cases_sha256", "grader"):
            if old.get(field) != manifest[field]:
                refuse(f"resume with a changed {field}; start a new --outdir instead")
    else:
        _write_json_new(manifest_path, manifest)

    done = {(r["case_id"], r["rep"]) for r in _read_jsonl(results_path)}
    spent = sum(r.get("cost_usd") or 0.0 for r in _read_jsonl(results_path)) + \
        sum(r.get("cost_usd") or 0.0 for r in _read_jsonl(errors_path))
    adapter = load_adapter(args.adapter, keys)
    rng = random.Random(0)
    stopped = None
    scored = attempted = 0
    for case, safe in zip(cases, safe_ids):
        for rep in range(args.reps):
            cid = str(case["id"])
            if (cid, rep) in done:
                continue
            if spent + args.per_call_cap_usd > args.max_spend_usd:
                stopped = "spend ceiling"
                break
            ctx = {"variant": args.variant, "rep": rep, "model_id": args.model_id, "sandbox": args.sandbox}
            workdir_root = None
            if case.get("kind", args.kind) == "agent":
                workdir_root = args.workroot or os.path.join(args.outdir, "work")
            retries = 0
            result = error = None
            case_cost = 0.0
            while True:
                if workdir_root is not None:
                    # Every attempt gets a folder no earlier attempt touched. On a resume after a crash or an
                    # errors.jsonl row the first folder may hold the old attempt's files, so take the next free one.
                    _no_symlink(workdir_root)
                    n = retries
                    while True:
                        suffix = "" if n == 0 else f"_retry{n}"
                        workdir = os.path.join(workdir_root, f"{safe}_rep{rep}{suffix}")
                        if not (os.path.isdir(workdir) and os.listdir(workdir)):
                            break
                        n += 1
                    os.makedirs(workdir, exist_ok=True)
                    _no_symlink(workdir)
                    if os.listdir(workdir):
                        refuse(f"the work folder {workdir} is not empty; every attempt starts clean")
                    ctx["workdir"] = workdir
                attempted += 1
                result, error = call_with_ceiling(adapter, {k: v for k, v in case.items()}, ctx, args.timeout_s)
                attempt_usage = (result or {}).get("usage") if isinstance(result, dict) else None
                attempt_cost = cost_of(attempt_usage, prices)
                if attempt_cost is None:
                    attempt_cost = args.per_call_cap_usd    # unknown usage, or a call that failed or timed out, is charged at the worst case
                case_cost += attempt_cost
                spent += attempt_cost                       # every attempt counts toward the ceiling before the next one starts
                if error is not None and is_transient(error) and not isinstance(error, TimeoutError) and retries < args.max_retries:
                    retries += 1
                    sleep(rng.uniform(0, min(60.0, args.backoff_s * (2 ** retries))))
                    if spent + args.per_call_cap_usd > args.max_spend_usd:
                        break
                    continue
                break
            usage = (result or {}).get("usage") if isinstance(result, dict) else None
            cost = case_cost
            base = {"case_id": cid, "rep": rep, "model": (result or {}).get("model") if isinstance(result, dict) else None,
                    "usage": usage, "retries": retries, "cost_usd": round(cost, 6), "variant": args.variant}
            failure = None
            if error is not None:
                failure = "timeout" if isinstance(error, TimeoutError) else ("transient_error" if is_transient(error) else "harness_error")
            elif not isinstance(result, dict) or ("output" not in result and not result.get("refused")):
                failure = "harness_error"
            elif not served_model_ok(args.model_id, str(result.get("model"))):
                failure = "model_mismatch"
            if failure:
                _append_jsonl(errors_path, dict(base, failure_class=failure, detail=str(error)[:200] if error else "bad adapter result"))
                continue
            output = str(result.get("output", ""))
            row = dict(base, tags=case.get("tags", []), stop_reason=result.get("stop_reason"))
            if keys[cid].get("expected_refused") is True:
                row["expected_refused"] = True
            if safe != cid:
                row["original_id"] = cid
            if result.get("refused"):
                row.update(status="ok", refused=True, answered=True,
                           grade=int(keys[cid].get("expected_refused") is True))
            elif not output.strip():
                row.update(status="no_answer", refused=False, answered=False, grade=None)
            else:
                g = int(keys[cid].get("expected_refused") is not True and
                        grade(args.grader, output, keys[cid]["expected"]))
                status = "truncated" if result.get("stop_reason") == "max_tokens" else "ok"
                row.update(status=status, refused=False, answered=True, grade=g)
            trace = result.get("trace") or [{"role": "user", "content": str(case.get("input", ""))}, {"role": "assistant", "content": output}]
            _write_json_new(os.path.join(args.outdir, "traces", f"{safe}_rep{rep}.json"), trace)
            _append_jsonl(results_path, row)
            scored += 1
        if stopped:
            break
    summary = {"attempted_calls": attempted, "rows_written": scored, "spent_usd": round(spent, 6), "stopped": stopped}
    print(json.dumps(summary))
    return 3 if stopped else 0


def build_parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--cases", required=True)
    r.add_argument("--keys", required=True)
    r.add_argument("--adapter", required=True)
    r.add_argument("--outdir", required=True)
    r.add_argument("--variant", required=True)
    r.add_argument("--model-id", required=True)
    r.add_argument("--case-tier", required=True)
    r.add_argument("--model-tier", required=True)
    r.add_argument("--judge-tier")
    r.add_argument("--reps", type=int, default=1)
    r.add_argument("--grader", default="exact")
    r.add_argument("--max-spend-usd", type=float)
    r.add_argument("--per-call-cap-usd", type=float)
    r.add_argument("--prices")
    r.add_argument("--timeout-s", type=float, default=120.0)
    r.add_argument("--max-retries", type=int, default=4)
    r.add_argument("--backoff-s", type=float, default=2.0)
    r.add_argument("--kind", default="single", choices=["single", "agent"])
    r.add_argument("--sandbox")
    r.add_argument("--workroot")
    r.add_argument("--attended", action="store_true")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
