#!/usr/bin/env python3
"""A run ledger for an experiment campaign: one JSON line per run.

    campaign_ledger.py add LEDGER --id R001 --milestone M1 --block B1 --system baseline --seed 0 \
        --config cfg.json --commit abc1234 --env-key key --command "python train.py --seed 0" \
        --result results/R001.json --verdict positive --eval-type real_gt
    campaign_ledger.py validate LEDGER      # recheck every line and every file hash
    campaign_ledger.py summary LEDGER       # counts by system and verdict, seeds per system

Paths in a record are stored as given and read relative to the folder holding the ledger.
A failed run needs --error and no result. Standard library only.
Exit: 0 ok, 1 validation problems, 2 invalid input.
"""
import argparse
import hashlib
import json
import os
import re
import sys

VERDICTS = ("positive", "negative", "null", "inconclusive", "failed")
EVAL_TYPES = ("real_gt", "synthetic_proxy", "self_supervised_proxy", "simulation_only", "human_eval")
FIELDS = ("id", "milestone", "block", "system", "seed", "config", "config_sha256", "commit",
          "env_key", "command", "result", "result_sha256", "verdict", "eval_type", "error")
# Command text that must not be recorded: a leaked credential or an unsafe habit.
UNSAFE = [
    (re.compile(r"StrictHostKeyChecking[ =]+no", re.I), "StrictHostKeyChecking=no"),
    (re.compile(r"\bgit\s+add\s+(-A|--all|\.)(\s|$)"), "git add of everything"),
    (re.compile(r"(?<![\w-])(--?(password|passwd|token|api[-_]?key|secret)(\s|=)(?!\$)\S+)", re.I), "a credential on the command line"),
    (re.compile(r"\b(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,})"), "a key-shaped string"),
    (re.compile(r"\b[A-Z][A-Z0-9_]*(KEY|TOKEN|SECRET|PASSWORD)=(?!\$)\S+"), "a credential in an environment assignment"),
]


class Invalid(Exception):
    pass


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_command(text):
    for pattern, what in UNSAFE:
        if pattern.search(text):
            raise Invalid(f"command contains {what}; remove it before recording")


def read_ledger(path):
    records = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except ValueError as exc:
                raise Invalid(f"line {n}: not JSON ({exc})")
            if not isinstance(rec, dict):
                raise Invalid(f"line {n}: not an object")
            records.append((n, rec))
    return records


def check_record(rec, base):
    """Return a list of problems with one record. base is the ledger's folder."""
    problems = []
    for f in ("id", "milestone", "block", "system", "commit", "env_key", "command", "verdict", "eval_type"):
        if not isinstance(rec.get(f), str) or not rec[f].strip():
            problems.append(f"{f} is required")
    if not isinstance(rec.get("seed"), int) or isinstance(rec.get("seed"), bool):
        problems.append("seed must be an integer")
    if isinstance(rec.get("verdict"), str) and rec["verdict"] not in VERDICTS:
        problems.append(f"verdict must be one of {VERDICTS}")
    if isinstance(rec.get("eval_type"), str) and rec["eval_type"] not in EVAL_TYPES:
        problems.append(f"eval_type must be one of {EVAL_TYPES}")
    if isinstance(rec.get("command"), str):
        try:
            check_command(rec["command"])
        except Invalid as exc:
            problems.append(str(exc))
    if rec.get("verdict") == "failed":
        if not isinstance(rec.get("error"), str) or not rec["error"].strip():
            problems.append("a failed run needs error")
        if rec.get("result"):
            problems.append("a failed run must not carry a result; a failure is not a number")
    else:
        if not rec.get("result"):
            problems.append("result is required unless the run failed")
    for name in ("config", "result"):
        rel = rec.get(name)
        if rel:
            if not isinstance(rel, str) or os.path.isabs(rel) or ".." in rel.replace("\\", "/").split("/"):
                problems.append(f"{name} must be a path inside the ledger's folder")
                continue
            full = os.path.join(base, rel)
            if not os.path.isfile(full):
                problems.append(f"{name} file is missing: {rel}")
            elif rec.get(f"{name}_sha256") != sha256_of(full):
                problems.append(f"{name} file {rel} has changed since the run was recorded")
    unknown = sorted(set(rec) - set(FIELDS))
    if unknown:
        problems.append(f"unknown fields: {unknown}")
    return problems


def cmd_add(a):
    base = os.path.dirname(os.path.abspath(a.ledger))
    rec = {
        "id": a.id, "milestone": a.milestone, "block": a.block, "system": a.system, "seed": a.seed,
        "config": a.config, "config_sha256": None, "commit": a.commit, "env_key": a.env_key,
        "command": a.command, "result": a.result, "result_sha256": None, "verdict": a.verdict,
        "eval_type": a.eval_type, "error": a.error,
    }
    for name in ("config", "result"):
        rel = rec[name]
        if rel and not os.path.isabs(rel) and ".." not in rel.replace("\\", "/").split("/"):
            full = os.path.join(base, rel)
            if not os.path.isfile(full):
                raise Invalid(f"{name} file not found: {rel}")
            rec[f"{name}_sha256"] = sha256_of(full)
    problems = check_record(rec, base)
    if problems:
        raise Invalid("; ".join(problems))
    if os.path.exists(a.ledger):
        for _, old in read_ledger(a.ledger):
            if old.get("id") == a.id:
                if old == rec:
                    print(json.dumps({"status": "already recorded", "id": a.id}))
                    return 0
                raise Invalid(f"run id {a.id} already exists with different content")
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(a.ledger, flags, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")
    print(json.dumps({"status": "recorded", "id": a.id}))
    return 0


def cmd_validate(a):
    base = os.path.dirname(os.path.abspath(a.ledger))
    seen, problems = {}, []
    records = read_ledger(a.ledger)
    for n, rec in records:
        for p in check_record(rec, base):
            problems.append(f"line {n} ({rec.get('id')}): {p}")
        rid = rec.get("id")
        if rid in seen:
            problems.append(f"line {n}: duplicate id {rid} (first on line {seen[rid]})")
        else:
            seen[rid] = n
    print(json.dumps({"ok": not problems, "runs": len(records), "problems": problems}, indent=2))
    return 0 if not problems else 1


def cmd_summary(a):
    records = [r for _, r in read_ledger(a.ledger)]
    by = {}
    for r in records:
        s = by.setdefault(r.get("system"), {"runs": 0, "verdicts": {}, "seeds": set(), "failed": 0})
        s["runs"] += 1
        s["verdicts"][r.get("verdict")] = s["verdicts"].get(r.get("verdict"), 0) + 1
        if isinstance(r.get("seed"), int):
            s["seeds"].add(r["seed"])
        if r.get("verdict") == "failed":
            s["failed"] += 1
    out = {k: {"runs": v["runs"], "verdicts": v["verdicts"], "seeds": sorted(v["seeds"]), "failed": v["failed"]}
           for k, v in sorted(by.items(), key=lambda kv: str(kv[0]))}
    print(json.dumps({"runs": len(records), "failed": sum(v["failed"] for v in by.values()), "systems": out}, indent=2))
    return 0


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add")
    add.add_argument("ledger")
    for f in ("id", "milestone", "block", "system", "commit", "env-key", "command", "verdict", "eval-type"):
        add.add_argument(f"--{f}", required=True)
    add.add_argument("--seed", type=int, required=True)
    add.add_argument("--config")
    add.add_argument("--result")
    add.add_argument("--error")
    for name in ("validate", "summary"):
        sub.add_parser(name).add_argument("ledger")
    a = p.parse_args(argv[1:])
    try:
        return {"add": cmd_add, "validate": cmd_validate, "summary": cmd_summary}[a.cmd](a)
    except Invalid as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"cannot read or write: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
