#!/usr/bin/env python3
"""Check a Slurm batch script for the mistakes that cost a queue wait. Read-only.

  lint_sbatch.py job.sbatch [more.sbatch ...]      exit 1 when any error is found

Rules (the lesson of the UCSF CHPC templates, whose log paths used $USER inside an
#SBATCH line, where nothing is expanded):
  SB1  $ or backticks in an #SBATCH line: Slurm does not expand variables there; use %u, %x, %j, %A, %a
  SB2  a log path with no %j (or %A_%a for an array): every run writes over the last
  SB3  --array with no %N throttle: all tasks may start at once
  SB4  no --time: the job gets the partition default and may be killed or may wait far longer
  SB5  a log folder in the path: Slurm does not create it, so the job fails without a log
  SB6  --requeue with no trap on a signal: a requeued job restarts from zero
  SB7  a token, password or key in the script
  SB8  an #SBATCH line after the first command: Slurm ignores it
  SB9  no 'set -e' style guard: a failed step lets the script run on
Standard library only. It does not run sbatch or contact a scheduler.
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

ERRORS = {"SB1", "SB2", "SB3", "SB4", "SB7", "SB8"}


def directives(lines: list[str]) -> list[tuple[int, str]]:
    return [(n, ln.strip()[len("#SBATCH"):].strip()) for n, ln in enumerate(lines, 1) if ln.lstrip().startswith("#SBATCH")]


def option_value(body: str, name: str) -> str | None:
    m = re.match(rf"^--{name}(?:=|\s+)(\S+)", body)
    return m.group(1) if m else None


def short_option_value(body: str, letter: str) -> str | None:
    """Value of a short option: '-o file', '-o=file' or '-ofile'."""
    m = re.match(rf"^-{letter}(?:=|\s+)?(\S+)", body)
    return m.group(1) if m else None


def lint(text: str) -> list[dict]:
    lines = text.splitlines()
    found: list[dict] = []

    def add(rule, line, message):
        found.append({"rule": rule, "line": line, "severity": "error" if rule in ERRORS else "warning", "message": message})

    ds = directives(lines)
    is_array = False
    array_throttled = False
    has_time = False
    has_requeue = False
    outputs: list[tuple[int, str]] = []
    first_command = None
    for n, ln in enumerate(lines, 1):
        s = ln.strip()
        if s and not s.startswith("#") and first_command is None:
            first_command = n
    for n, body in ds:
        if "$" in body or "`" in body:
            add("SB1", n, "an #SBATCH line is read before the shell runs, so $VAR and backticks are not expanded; use %u for the user name, %x for the job name, %j for the job id")
        if first_command is not None and n > first_command:
            add("SB8", n, "this #SBATCH line comes after the first command and Slurm ignores it")
        for name in ("output", "error"):
            v = option_value(body, name) or short_option_value(body, name[0])
            if v:
                outputs.append((n, v))
        arr = option_value(body, "array") or (re.match(r"^-a\s+(\S+)", body).group(1) if re.match(r"^-a\s+(\S+)", body) else None)
        if arr:
            is_array = True
            array_throttled = "%" in arr
            if not array_throttled:
                add("SB3", n, "an array with no %N limit (for example --array=0-99%10) can start every task at once and flood the queue or the shared disk")
        if option_value(body, "time") or re.match(r"^-t\s+\S+", body):
            has_time = True
        if body.startswith("--requeue"):
            has_requeue = True
    if ds and not has_time:
        add("SB4", ds[0][0], "no --time; give the job a walltime")
    if not ds:
        add("SB4", 1, "no #SBATCH lines found")
    for n, path in outputs:
        base_ok = "%j" in path or "%J" in path or ("%A" in path and "%a" in path)
        if is_array and not ("%A" in path and "%a" in path):
            add("SB2", n, "in an array the log path needs %A_%a (array job id and task id) or tasks write over each other")
        elif not base_ok and "/dev/null" not in path:
            add("SB2", n, "the log path has no %j, so each run writes over the previous one")
        if "/" in path.replace("%", "") and not path.startswith("/dev/"):
            add("SB5", n, f"the folder in {os.path.dirname(path) or '.'} must exist before sbatch; Slurm does not create it (mkdir -p it first)")
    if has_requeue and not re.search(r"\btrap\b", text):
        add("SB6", next(n for n, b in ds if b.startswith("--requeue")), "--requeue with no trap on a signal; use --signal=B:USR1@300 and a trap that checkpoints, so a requeued job resumes")
    for n, ln in enumerate(lines, 1):
        if re.search(r"(?i)\b(?:ghp|gho|github_pat)_[A-Za-z0-9_]{16,}|\bsk-[A-Za-z0-9_-]{16,}|\bAKIA[0-9A-Z]{16}|(?:passw(?:or)?d|token|secret|api[_-]?key)\s*=\s*['\"]?[A-Za-z0-9/+_-]{8,}|BEGIN [A-Z ]*PRIVATE KEY", ln):
            add("SB7", n, "this line looks like a credential; keep secrets out of job scripts and read them from the environment on the cluster")
    if not re.search(r"^\s*set\s+-[a-zA-Z]*e", text, re.M):
        add("SB9", 1, "no 'set -e' (or set -euo pipefail); a failed step lets the script carry on and report success")
    return sorted(found, key=lambda f: (f["line"], f["rule"]))


def main(argv: list[str] | None = None) -> int:
    paths = sys.argv[1:] if argv is None else argv
    if not paths:
        print("usage: lint_sbatch.py FILE [FILE ...]", file=sys.stderr)
        return 2
    worst = 0
    report = []
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            print(f"error: {p}: {type(e).__name__}", file=sys.stderr)
            return 2
        found = lint(text)
        report.append({"file": p, "findings": found})
        if any(f["severity"] == "error" for f in found):
            worst = 1
    print(json.dumps(report, indent=2))
    return worst


if __name__ == "__main__":
    sys.exit(main())
