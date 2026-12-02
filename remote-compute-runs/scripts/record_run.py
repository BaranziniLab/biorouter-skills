#!/usr/bin/env python3
"""Write and check the run ledger, runs/remote-runs.jsonl.

Adapted from record_run.py in ai4s-research/open-science (MIT; see LICENSE-UPSTREAM).
A run on another machine leaves nothing on this one except what was fetched, so the
ledger is written by this script from the files on disk, never by hand: every code
file and output is hashed from the bytes in the workspace, an output path can be
recorded once, and each record carries the hash of the line before it, so an edited
or removed line shows up in `check`. That chain is tamper evident, not tamper proof:
anyone who can write the file can rewrite all of it.

  record_run.py record --surface ssh --command "bash run.sh" --status ok \
      --host lab-server --code run.sh --output results/fit/20261201-101500-4242/out.csv \
      --env-file results/fit/20261201-101500-4242/env.txt
  record_run.py check            # verify the ledger and the files it names
  record_run.py show             # one line per run

Standard library only. It reads the files you name and makes no network calls.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

SCHEMA = "remote-run/1"
LEDGER = os.path.join("runs", "remote-runs.jsonl")
ENV_DIR = os.path.join("runs", "env")
FREEZE_MARKER = "--- pip freeze ---"
SURFACES = ("ssh", "slurm")
STATUSES = ("ok", "failed", "cancelled", "unknown")
REQUIRED = ("schema", "runId", "ts", "command", "surface", "status", "code", "outputs", "prev")


def artifact(path: str, problems: list[str], what: str) -> dict:
    rel = c.relative_workspace_path(path)
    full = os.path.join(os.getcwd(), rel)
    if os.path.islink(full):
        raise c.Refusal(f"{path}: a link is not recorded; record the file it points to")
    if not os.path.isfile(full):
        raise c.Refusal(f"{path}: {what} not found in the workspace. Fetch it first; nothing is recorded for a file that is not here")
    digest, size = c.sha256_file(full)
    rec = {"path": rel, "size": size}
    if digest is not None:
        rec["sha256"] = digest
    else:
        rec["hash_skipped"] = "file is over the hash cap; size only"
    if size == 0:
        problems.append(f"{rel} is empty")
    return rec


def read_env(path: str) -> dict | None:
    """Parse an environment manifest (see templates/env-manifest.sh) into an env object."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    python = platform = None
    freeze: list[str] = []
    in_freeze = False
    for raw in lines:
        s = raw.strip()
        if s == FREEZE_MARKER:
            in_freeze = True
            continue
        if in_freeze:
            if s and "==" in s and not s.startswith("#"):
                freeze.append(s)
            continue
        if s.startswith("Python "):
            python = s.split(None, 1)[1].strip()
        elif s.upper().startswith("PLATFORM="):
            platform = s.split("=", 1)[1].strip().lower()
    env: dict = {"platform": platform or "unknown"}
    if python:
        env["python"] = python
    if freeze:
        text = "\n".join(freeze) + "\n"
        digest = hashlib.sha256(text.encode()).hexdigest()[:24]
        lock = os.path.join(ENV_DIR, f"{digest}.txt")
        if not os.path.exists(lock):
            c.write_private(lock, text)
        env["packages"] = {"count": len(freeze), "sha256": digest, "file": lock.replace(os.sep, "/")}
    return env


def last_line_hash(path: str) -> str | None:
    last = None
    try:
        with open(path, "rb") as f:
            for raw in f:
                if raw.strip():
                    last = raw.rstrip(b"\n")
    except FileNotFoundError:
        return None
    return hashlib.sha256(last).hexdigest() if last is not None else None


def recorded_output_owner(records: list[dict], path: str) -> str | None:
    for rec in records:
        for out in rec.get("outputs") or []:
            if out.get("path") == path:
                return rec.get("runId", "an earlier run")
    return None


def cmd_record(args: argparse.Namespace) -> int:
    ledger = args.ledger
    problems: list[str] = []
    try:
        if not c.inside(os.getcwd(), os.path.dirname(os.path.abspath(ledger))):
            raise c.Refusal("the ledger must sit inside the workspace")
        code = [artifact(p, problems, "code file") for p in args.code]
        outputs = [artifact(p, problems, "output") for p in args.output]
        if args.key and not c.valid_key(args.key):
            raise c.Refusal("--key is not a plain idempotency key")
        if args.job_id is not None and not c.valid_job_id(args.job_id):
            raise c.Refusal("--job-id is not a plain scheduler job id")
        records, _ = c.read_jsonl(ledger)
        for out in outputs:
            owner = recorded_output_owner(records, out["path"])
            if owner:
                raise c.Refusal(
                    f"{out['path']} was already recorded by {owner}. Fetch this run into a new "
                    "results/<job>/<stamp>-<id>/ folder and record those paths"
                )
        if len({o["path"] for o in outputs}) != len(outputs):
            raise c.Refusal("an output path is listed twice")
        env = None
        if args.env_file:
            env = read_env(args.env_file)
            if env is None:
                raise c.Refusal(f"{args.env_file}: environment manifest not readable")
    except c.Refusal as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    rec: dict = {
        "schema": SCHEMA,
        "runId": "run_" + hashlib.sha256(f"{time.time_ns()}:{args.command}".encode()).hexdigest()[:16],
        "ts": ts,
        "command": c.redact(args.command),
        "surface": args.surface,
        "status": args.status,
        "code": code,
        "outputs": outputs,
        "prev": last_line_hash(ledger),
    }
    if env:
        rec["env"] = env
    for key, val in (
        ("host", args.host),
        ("jobId", args.job_id),
        ("idempotencyKey", args.key),
        ("schedulerState", args.state),
        ("exitCode", args.exit_code),
        ("hardware", args.hardware),
        ("wallSeconds", args.wall_seconds),
        ("note", c.redact(args.note) if args.note else None),
    ):
        if val is not None:
            rec[key] = val
    c.append_line(ledger, json.dumps(rec, sort_keys=True, separators=(",", ":")))
    print(f"recorded {rec['runId']} ({args.status}) in {ledger}", file=sys.stderr)
    if not code:
        problems.append("no --code: the code that ran is not pinned")
    if not outputs:
        problems.append("no --output: the run left no traceable artifact")
    if not env and args.surface == "ssh":
        problems.append("no --env-file: the software environment on the server is not pinned")
    for p in problems:
        print(f"warning: {p}", file=sys.stderr)
    print(rec["runId"])
    return 0


def check_ledger(ledger: str, verify_files: bool = True) -> list[dict]:
    """Return findings, each {"line": n, "kind": ..., "message": ...}. Empty means clean."""
    findings: list[dict] = []

    def add(line, kind, message):
        findings.append({"line": line, "kind": kind, "message": message})

    try:
        with open(ledger, "rb") as f:
            raw_lines = [ln.rstrip(b"\n") for ln in f if ln.strip()]
    except FileNotFoundError:
        return [{"line": 0, "kind": "missing", "message": f"{ledger} does not exist"}]
    prev = None
    seen_outputs: dict[str, str] = {}
    for n, raw in enumerate(raw_lines, 1):
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError:
            add(n, "not-json", "line is not valid JSON")
            prev = hashlib.sha256(raw).hexdigest()
            continue
        if not isinstance(rec, dict):
            add(n, "not-object", "line is not a JSON object")
            prev = hashlib.sha256(raw).hexdigest()
            continue
        missing = [k for k in REQUIRED if k not in rec]
        if missing:
            add(n, "fields", "missing " + ", ".join(missing))
        if rec.get("schema") != SCHEMA:
            add(n, "schema", f"schema is {rec.get('schema')!r}, expected {SCHEMA!r}")
        if rec.get("prev") != prev:
            add(n, "chain", "prev does not match the line before: a line was edited, removed or reordered")
        if rec.get("surface") not in SURFACES:
            add(n, "surface", f"surface {rec.get('surface')!r} is not one of {', '.join(SURFACES)}")
        if rec.get("status") not in STATUSES:
            add(n, "status", f"status {rec.get('status')!r} is not one of {', '.join(STATUSES)}")
        for group in ("code", "outputs"):
            for item in rec.get(group) or []:
                p = item.get("path", "")
                if not isinstance(p, str) or os.path.isabs(p) or ".." in p.split("/"):
                    add(n, "path", f"{group} path {p!r} is not a relative workspace path")
                    continue
                if group == "outputs":
                    if p in seen_outputs:
                        add(n, "reused-output", f"{p} is also recorded by {seen_outputs[p]}")
                    seen_outputs[p] = rec.get("runId", f"line {n}")
                if verify_files:
                    if not os.path.isfile(p):
                        add(n, "file-missing", f"{p} is not in the workspace")
                    elif "sha256" in item:
                        digest, _ = c.sha256_file(p)
                        if digest != item["sha256"]:
                            add(n, "file-changed", f"{p} no longer matches its recorded hash")
        prev = hashlib.sha256(raw).hexdigest()
    return findings


def cmd_check(args: argparse.Namespace) -> int:
    findings = check_ledger(args.ledger, verify_files=not args.no_files)
    print(json.dumps({"ledger": args.ledger, "ok": not findings, "findings": findings}, indent=2))
    return 0 if not findings else 1


def cmd_show(args: argparse.Namespace) -> int:
    records, problems = c.read_jsonl(args.ledger)
    for rec in records:
        print(
            f"{rec.get('ts', '?')}  {rec.get('runId', '?')}  {rec.get('surface', '?')}  "
            f"{rec.get('status', '?')}  job={rec.get('jobId', '-')}  host={rec.get('host', '-')}  "
            f"outputs={len(rec.get('outputs') or [])}"
        )
    for p in problems:
        print(f"problem: {p}", file=sys.stderr)
    return 1 if problems else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Write and check the remote run ledger.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--ledger", default=LEDGER, help=f"ledger path inside the workspace (default {LEDGER})")

    r = sub.add_parser("record", help="append one run to the ledger")
    common(r)
    r.add_argument("--surface", required=True, choices=SURFACES)
    r.add_argument("--command", required=True, help="the exact command the person approved, with no secrets in it")
    r.add_argument("--status", default="ok", choices=STATUSES)
    r.add_argument("--host", help="host alias the run executed on")
    r.add_argument("--job-id", dest="job_id", help="scheduler job id")
    r.add_argument("--key", help="idempotency key from job_records.py")
    r.add_argument("--state", help="final scheduler state from sacct, for example COMPLETED")
    r.add_argument("--exit-code", dest="exit_code", help="exit code as the scheduler or exit_code file reports it")
    r.add_argument("--hardware", help="what the job used, for example '16 CPU cores, 64 GB' (not what the machine has)")
    r.add_argument("--wall-seconds", dest="wall_seconds", type=int)
    r.add_argument("--code", action="append", default=[], help="a script that ran, one per file, repeatable")
    r.add_argument("--output", action="append", default=[], help="a fetched output file, one per file, repeatable")
    r.add_argument("--env-file", dest="env_file", help="fetched environment manifest")
    r.add_argument("--note", help="one short plain sentence")
    r.set_defaults(fn=cmd_record)

    k = sub.add_parser("check", help="verify the chain, the schema and the hashes of the files named")
    common(k)
    k.add_argument("--no-files", action="store_true", help="skip re-hashing the files")
    k.set_defaults(fn=cmd_check)

    s = sub.add_parser("show", help="one line per recorded run")
    common(s)
    s.set_defaults(fn=cmd_show)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except c.Refusal as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
