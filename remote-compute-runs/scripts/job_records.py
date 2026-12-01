#!/usr/bin/env python3
"""Durable job records with idempotency keys, runs/remote-jobs.jsonl.

The idea of a record written before the submit, an idempotency key, and an unknown job
that is reconciled and never resubmitted comes from the openai4s compute README (ideas
only; no code or text taken). The writer is original.

A key names one intended submission. `claim` writes the record BEFORE the submit
command runs, so there is something to find however the submit ends. Any later `claim`
for a key that already has a record is refused, whatever state it is in: a lost
connection after sbatch may mean the job is running, and sending it again can run it
twice. A job whose state is unknown is reconciled with read-only squeue and sacct
(see references/safety-and-approvals.md), never resubmitted.

  job_records.py claim --key fit-2026-12-01-a --host lab-server --command "sbatch fit.sbatch"
  job_records.py submitted --key fit-2026-12-01-a --job-id 4817
  job_records.py unknown --key fit-2026-12-01-a --note "ssh dropped after sbatch"
  job_records.py finished --key fit-2026-12-01-a --state COMPLETED
  job_records.py status --key fit-2026-12-01-a
  job_records.py list

Standard library only. No network, no scheduler call.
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

RECORDS = os.path.join("runs", "remote-jobs.jsonl")
# state after each event; a key moves forward only along these edges
TRANSITIONS = {
    None: {"claimed"},
    "claimed": {"submitted", "unknown", "abandoned"},
    "submitted": {"finished", "unknown"},
    "unknown": {"submitted", "finished", "abandoned"},
    "finished": set(),
    "abandoned": set(),
}


def fold(records: list[dict]) -> dict[str, dict]:
    """The current state of every key: {key: {"state", "jobId", "events"}}."""
    out: dict[str, dict] = {}
    for rec in records:
        key = rec.get("key")
        event = rec.get("event")
        if not key or not event:
            continue
        cur = out.setdefault(key, {"state": None, "jobId": None, "host": None, "events": 0})
        cur["state"] = event
        cur["events"] += 1
        if rec.get("jobId"):
            cur["jobId"] = rec["jobId"]
        if rec.get("host"):
            cur["host"] = rec["host"]
    return out


def emit(path: str, key: str, event: str, **fields) -> dict:
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "key": key, "event": event}
    rec.update({k: v for k, v in fields.items() if v is not None})
    c.append_line(path, json.dumps(rec, sort_keys=True, separators=(",", ":")))
    return rec


def cmd_claim(a: argparse.Namespace) -> int:
    if not c.valid_key(a.key):
        raise c.Refusal("--key must be 1 to 64 letters, digits, dot, underscore, colon or dash, starting with a letter or digit")
    if a.host and not c.valid_alias(a.host):
        raise c.Refusal("--host is not a plain host alias")
    records, _ = c.read_jsonl(a.records)
    cur = fold(records).get(a.key)
    if cur:
        print(json.dumps({
            "ok": False,
            "key": a.key,
            "state": cur["state"],
            "jobId": cur["jobId"],
            "message": (
                "this key already has a record, so nothing was claimed and nothing should be submitted. "
                "If the state is claimed or unknown, find the job with read-only squeue or sacct and then "
                "run 'submitted --job-id' or 'finished'. Use a new key only for a new, different run."
            ),
        }, indent=2))
        return 3
    cmd = c.redact(a.command)
    emit(a.records, a.key, "claimed", host=a.host,
         command=cmd, commandSha256=hashlib.sha256(a.command.encode()).hexdigest(), comment=f"br-key:{a.key}")
    print(json.dumps({"ok": True, "key": a.key, "state": "claimed",
                      "sbatchComment": f"--comment=br-key:{a.key}",
                      "next": "run the approved submit command now, then record its job id with 'submitted'"}, indent=2))
    return 0


def _need(a, event: str) -> dict | None:
    records, _ = c.read_jsonl(a.records)
    cur = fold(records).get(a.key)
    if cur is None:
        raise c.Refusal(f"{a.key}: no record. Run 'claim' before the submit command, not after")
    if event not in TRANSITIONS.get(cur["state"], set()):
        raise c.Refusal(f"{a.key}: state is {cur['state']}, which does not allow {event}")
    return cur


def cmd_submitted(a: argparse.Namespace) -> int:
    if not c.valid_job_id(a.job_id):
        raise c.Refusal("--job-id is not a plain scheduler job id")
    cur = _need(a, "submitted")
    if cur["jobId"] and cur["jobId"] != a.job_id:
        raise c.Refusal(f"{a.key} already records job {cur['jobId']}; a different id would mean a second submission")
    emit(a.records, a.key, "submitted", jobId=a.job_id)
    print(json.dumps({"ok": True, "key": a.key, "state": "submitted", "jobId": a.job_id}))
    return 0


def cmd_unknown(a: argparse.Namespace) -> int:
    _need(a, "unknown")
    emit(a.records, a.key, "unknown", note=c.redact(a.note) if a.note else None)
    print(json.dumps({"ok": True, "key": a.key, "state": "unknown",
                      "next": "reconcile with read-only squeue or sacct; do not resubmit"}))
    return 0


def cmd_finished(a: argparse.Namespace) -> int:
    _need(a, "finished")
    emit(a.records, a.key, "finished", schedulerState=a.state)
    print(json.dumps({"ok": True, "key": a.key, "state": "finished"}))
    return 0


def cmd_abandoned(a: argparse.Namespace) -> int:
    _need(a, "abandoned")
    emit(a.records, a.key, "abandoned", note=c.redact(a.note) if a.note else None)
    print(json.dumps({"ok": True, "key": a.key, "state": "abandoned",
                      "next": "the person chose not to submit; a later try needs a new key"}))
    return 0


def cmd_status(a: argparse.Namespace) -> int:
    records, problems = c.read_jsonl(a.records)
    cur = fold(records).get(a.key)
    print(json.dumps({"key": a.key, "known": cur is not None, **(cur or {}), "problems": problems}, indent=2))
    return 0 if cur else 1


def cmd_list(a: argparse.Namespace) -> int:
    records, problems = c.read_jsonl(a.records)
    for key, cur in fold(records).items():
        print(f"{key}\t{cur['state']}\tjob={cur['jobId'] or '-'}\thost={cur['host'] or '-'}")
    for p in problems:
        print(f"problem: {p}", file=sys.stderr)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Durable job records with idempotency keys.")
    p.add_argument("--records", default=RECORDS, help=f"records file inside the workspace (default {RECORDS})")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("claim"); s.add_argument("--key", required=True); s.add_argument("--host")
    s.add_argument("--command", required=True, help="the exact approved submit command, with no secrets"); s.set_defaults(fn=cmd_claim)
    s = sub.add_parser("submitted"); s.add_argument("--key", required=True); s.add_argument("--job-id", dest="job_id", required=True); s.set_defaults(fn=cmd_submitted)
    s = sub.add_parser("unknown"); s.add_argument("--key", required=True); s.add_argument("--note"); s.set_defaults(fn=cmd_unknown)
    s = sub.add_parser("finished"); s.add_argument("--key", required=True); s.add_argument("--state"); s.set_defaults(fn=cmd_finished)
    s = sub.add_parser("abandoned"); s.add_argument("--key", required=True); s.add_argument("--note"); s.set_defaults(fn=cmd_abandoned)
    s = sub.add_parser("status"); s.add_argument("--key", required=True); s.set_defaults(fn=cmd_status)
    s = sub.add_parser("list"); s.set_defaults(fn=cmd_list)
    return p


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        if not c.inside(os.getcwd(), os.path.dirname(os.path.abspath(a.records))):
            raise c.Refusal("the records file must sit inside the workspace")
        return a.fn(a)
    except c.Refusal as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
