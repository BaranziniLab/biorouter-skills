#!/usr/bin/env python3
"""Append-only run log with a hash chain. Standard library only.

  python3 -I run_log.py append <log> --command CMD --exit N [--seed S]
        [--input FILE ...] [--root DIR] [--count STEP:BEFORE:AFTER ...]
        [--invalidates RUN_ID:REASON ...] [--env TEXT]
  python3 -I run_log.py check <log> [--root DIR]

Each line is one JSON object. `prev` is the SHA-256 of the previous line's
exact bytes. `check` verifies the links in the retained log and compares
recorded input hashes with the files as they are now. Detecting a missing
suffix or a fully recomputed chain requires comparing the final line's hash
with a trusted hash saved separately.
"""
import argparse
import datetime
import hashlib
import json
import os
import secrets
import sys

GENESIS = "0" * 64


def sha(b):
    return hashlib.sha256(b).hexdigest()


def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_lines(path):
    if not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        data = f.read()
    return [l for l in data.split(b"\n") if l.strip()]


def inside(root, p):
    rp = os.path.realpath(os.path.join(root, p))
    return rp == root or rp.startswith(root + os.sep), rp


def cmd_append(a):
    root = os.path.realpath(a.root)
    lines = read_lines(a.log)
    prev = sha(lines[-1]) if lines else GENESIS
    inputs = {}
    for p in a.input or []:
        ok, rp = inside(root, p)
        if not ok or os.path.islink(os.path.join(root, p)) or not os.path.isfile(rp):
            print("refused or missing input: %s" % p, file=sys.stderr)
            return 2
        inputs[os.path.relpath(rp, root)] = file_sha(rp)
    counts = []
    for c in a.count or []:
        try:
            step, before, after = c.rsplit(":", 2)
            counts.append({"step": step, "before": int(before), "after": int(after)})
        except ValueError:
            print("bad --count (want STEP:BEFORE:AFTER): %s" % c, file=sys.stderr)
            return 2
    inval = []
    for i in a.invalidates or []:
        rid, _, why = i.partition(":")
        inval.append({"run_id": rid, "reason": why})
    entry = {
        "time": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run_id": secrets.token_hex(4),
        "command": a.command,
        "exit": a.exit,
        "seed": a.seed,
        "env": a.env,
        "inputs": inputs,
        "counts": counts,
        "invalidates": inval,
        "prev": prev,
    }
    line = json.dumps(entry, sort_keys=True, separators=(",", ":")).encode()
    d = os.path.dirname(os.path.abspath(a.log))
    os.makedirs(d, exist_ok=True)
    needs_newline = False
    if lines:
        with open(a.log, "rb") as f:
            f.seek(-1, os.SEEK_END)
            needs_newline = f.read(1) != b"\n"
    with open(a.log, "ab") as f:  # append only
        if needs_newline:
            f.write(b"\n")
        f.write(line + b"\n")
    print(entry["run_id"])
    return 0


def cmd_check(a):
    root = os.path.realpath(a.root)
    lines = read_lines(a.log)
    problems = []
    if not lines:
        print("log is empty or missing: %s" % a.log, file=sys.stderr)
        return 2
    prev = GENESIS
    last_time = ""
    seen = set()
    latest_inputs = {}
    for n, raw in enumerate(lines, 1):
        try:
            e = json.loads(raw)
        except ValueError:
            problems.append("line %d: not JSON" % n)
            prev = sha(raw)
            continue
        if e.get("prev") != prev:
            problems.append("line %d: chain broken (an earlier line was edited, removed or reordered)" % n)
        t = str(e.get("time", ""))
        if t < last_time:
            problems.append("line %d: time goes backwards" % n)
        last_time = max(last_time, t)
        rid = e.get("run_id")
        if not rid or rid in seen:
            problems.append("line %d: missing or repeated run_id" % n)
        seen.add(rid)
        for k in ("command", "exit", "inputs"):
            if k not in e:
                problems.append("line %d: missing field %s" % (n, k))
        for inv in e.get("invalidates", []) or []:
            if inv.get("run_id") not in seen:
                problems.append("line %d: invalidates unknown run %s" % (n, inv.get("run_id")))
        for c in e.get("counts", []) or []:
            if isinstance(c.get("after"), int) and isinstance(c.get("before"), int) and c["after"] > c["before"]:
                problems.append("line %d: step %s grew from %d to %d rows (a join that duplicated keys?)" % (n, c.get("step"), c["before"], c["after"]))
        latest_inputs = e.get("inputs", {}) or latest_inputs
        prev = sha(raw)
    changed = []
    for rel, h in sorted(latest_inputs.items()):
        ok, rp = inside(root, rel)
        if not ok or not os.path.isfile(rp):
            changed.append("%s: missing now" % rel)
        elif file_sha(rp) != h:
            changed.append("%s: changed since the last logged run; outputs that depend on it need a rerun" % rel)
    for p in problems:
        print("log: " + p)
    for c in changed:
        print("input: " + c)
    print("%d line(s), %d log problem(s), %d input change(s)" % (len(lines), len(problems), len(changed)))
    return 1 if problems or changed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("append")
    p.add_argument("log")
    p.add_argument("--command", required=True)
    p.add_argument("--exit", type=int, required=True)
    p.add_argument("--seed")
    p.add_argument("--env")
    p.add_argument("--input", action="append")
    p.add_argument("--root", default=".")
    p.add_argument("--count", action="append")
    p.add_argument("--invalidates", action="append")
    c = sub.add_parser("check")
    c.add_argument("log")
    c.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    return cmd_append(a) if a.cmd == "append" else cmd_check(a)


if __name__ == "__main__":
    sys.exit(main())
