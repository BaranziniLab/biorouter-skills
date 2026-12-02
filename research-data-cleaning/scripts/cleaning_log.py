#!/usr/bin/env python3
"""Append-only cleaning log with row counts before and after every step.

The log is a JSON Lines file. Each line carries a sequence number and the SHA-256 of the
previous line, so a line that was edited, removed or reordered breaks the chain and
`verify` says where. The module appends only; nothing here rewrites or truncates a log.

  python3 cleaning_log.py decide --log run.jsonl --id D1 --text "Drop rows with age under 18" \
        --alternatives "keep and flag" --rationale "protocol section 4.2"
  python3 cleaning_log.py flow   --log run.jsonl     # CONSORT-style exclusion table (Markdown)
  python3 cleaning_log.py verify --log run.jsonl

The log path must sit inside --root (default: the current folder; write --root before the
subcommand if you change it).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import CliError, checked_output_path, clean_label  # noqa: E402

GENESIS = "0" * 64


def _digest(line):
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


class CleaningLog:
    def __init__(self, path):
        self.path = path
        self.entries = []
        self._last = GENESIS
        if os.path.exists(path):
            self.entries = read_log(path)
            with open(path, "r", encoding="utf-8") as handle:
                lines = [ln for ln in handle.read().split("\n") if ln]
            self._last = _digest(lines[-1]) if lines else GENESIS

    def append(self, kind, **fields):
        entry = {"seq": len(self.entries) + 1, "prev": self._last, "kind": kind,
                 "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        entry.update(fields)
        line = json.dumps(entry, sort_keys=True, ensure_ascii=True)
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
        self.entries.append(entry)
        self._last = _digest(line)
        return entry

    def last_count(self):
        for entry in reversed(self.entries):
            if "n_after" in entry:
                return entry["n_after"]
        return None

    def step(self, label, n_before, n_after, kind="exclusion", reason="", decision=None, **extra):
        """Record a step that changes or keeps the row count. n_before must continue the last step."""
        prior = self.last_count()
        if prior is not None and prior != n_before:
            raise CliError("Refused: step '%s' starts at N=%d but the previous step ended at N=%d." % (clean_label(label), n_before, prior))
        if n_after > n_before or n_after < 0:
            raise CliError("Refused: step '%s' cannot raise N from %d to %d." % (clean_label(label), n_before, n_after))
        return self.append(kind, label=label, n_before=n_before, n_after=n_after, removed=n_before - n_after,
                           reason=reason, decision=decision, **extra)

    def decide(self, decision_id, text, alternatives="", rationale=""):
        return self.append("decision", id=decision_id, text=text, alternatives=alternatives, rationale=rationale)


def read_log(path):
    entries, prev = [], GENESIS
    with open(path, "r", encoding="utf-8") as handle:
        for number, line in enumerate((ln for ln in handle.read().split("\n") if ln), start=1):
            try:
                entry = json.loads(line)
            except ValueError:
                raise CliError("The log is broken at line %d: not valid JSON." % number)
            if entry.get("seq") != number or entry.get("prev") != prev:
                raise CliError("The log is broken at line %d: the chain does not continue (a line was edited, removed or reordered)." % number)
            entries.append(entry)
            prev = _digest(line)
    return entries


def flow_table(entries):
    steps = [e for e in entries if "n_before" in e]
    if not steps:
        return "No steps recorded.\n"
    start = steps[0]["n_before"]
    rows = ["| Step | Criterion | N before | N removed | % of start removed | N after |", "|---|---|---|---|---|---|"]
    for i, e in enumerate(steps, start=1):
        pct = (100.0 * e["removed"] / start) if start else 0.0
        rows.append("| %d | %s | %d | %d | %.1f%% | %d |" % (i, str(e["label"]).replace("|", "/"), e["n_before"], e["removed"], pct, e["n_after"]))
    final = steps[-1]["n_after"]
    total = start - final
    rows.append("| **Total** | | **%d** | **%d** | **%.1f%%** | **%d** |" % (start, total, (100.0 * total / start) if start else 0.0, final))
    return "\n".join(rows) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Append-only cleaning log.")
    p.add_argument("--root", default=".", help="the log must sit inside this folder")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("decide")
    d.add_argument("--log", required=True)
    d.add_argument("--id", required=True)
    d.add_argument("--text", required=True)
    d.add_argument("--alternatives", default="")
    d.add_argument("--rationale", default="")
    for name in ("flow", "verify"):
        s = sub.add_parser(name)
        s.add_argument("--log", required=True)
    args = p.parse_args(argv)
    try:
        args.log = checked_output_path(args.log, args.root)
        if args.cmd == "decide":
            CleaningLog(args.log).decide(args.id, args.text, args.alternatives, args.rationale)
            print("decision %s recorded" % clean_label(args.id))
        elif args.cmd == "flow":
            sys.stdout.write(flow_table(read_log(args.log)))
        else:
            entries = read_log(args.log)
            print("log intact: %d entries" % len(entries))
    except CliError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
