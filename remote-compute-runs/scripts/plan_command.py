#!/usr/bin/env python3
"""Print the exact command for a step that changes a machine, and run nothing.

Cancelling a job or stopping a process is a step the person approves one command at
a time. This script builds that one command from an exact id, refuses every wider form,
and prints it with its effect. The agent shows the output, waits for a yes, and only
then runs the printed argv itself.

  plan_command.py scancel --job-id 4817 [--host lab-cluster]
  plan_command.py stop-process --pid 8123 [--host lab-server]

What it refuses: a user, a job name, a partition, a wildcard, a list, a range, a
signal choice, a process name, a process that belongs to another user, and pid 1.
There is no pkill form and no "all my jobs" form. The ask-first rule for these
steps comes from the N10 review of glebis/claude-skills job-babysitter (MIT).
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402


def with_host(argv: list[str], host: str | None) -> list[str]:
    if not host:
        return argv
    # the remote side is one fixed, quoted command line made of validated pieces
    return c.ssh_prefix(host) + [" ".join(c.quote(a) for a in argv)]


def plan_scancel(job_id: str, host: str | None) -> dict:
    if not c.valid_job_id(job_id):
        raise c.Refusal(
            f"{job_id!r} is not one exact job id. Only digits (and an array element such as 4817_3) are accepted; "
            "a user, a name, a wildcard, a list or a range is refused. Name the job id."
        )
    if int(job_id.split("_")[0]) == 0:
        raise c.Refusal("job id 0 is not a job")
    argv = with_host(["scancel", job_id], host)
    whole_array = "_" not in job_id
    return {
        "argv": argv,
        "display": " ".join(c.quote(a) for a in argv),
        "effect": f"cancels scheduler job {job_id}" + (
            " (if it is an array, every task of it)" if whole_array else " (that array task only)"),
        "needs_approval": True,
        "before_running": "read the job with squeue -j and sacct -j first, and confirm it is the person's job and the intended one",
    }


def process_identity(pid: int) -> dict:
    out = subprocess.run(["ps", "-o", "user=,lstart=,args=", "-p", str(pid)], capture_output=True, text=True, timeout=10)
    line = out.stdout.strip()
    if out.returncode != 0 or not line:
        raise c.Refusal(f"no process {pid} is running here")
    user, _, rest = line.partition(" ")
    return {"pid": pid, "user": user, "started_and_command": " ".join(rest.split())}


def plan_stop_process(pid_text: str, host: str | None) -> dict:
    if not pid_text.isdigit() or int(pid_text) <= 1:
        raise c.Refusal("give one exact process id greater than 1. A process name, a pattern and a signal choice are refused")
    pid = int(pid_text)
    if pid in (os.getpid(), os.getppid()):
        raise c.Refusal("that is this script or its parent")
    plan: dict = {"needs_approval": True}
    if host:
        ident = with_host(["ps", "-o", "user=,lstart=,args=", "-p", str(pid)], host)
        plan["first_show_the_person"] = {
            "argv": ident, "display": " ".join(c.quote(a) for a in ident),
            "why": "read-only; shows the user, start time and command of the process on the server before any stop",
        }
        plan["refuse_if"] = "the user shown is not the person's own login on that host, or the start time or command is not the recorded run"
    else:
        ident = process_identity(pid)
        if ident["user"] != getpass.getuser():
            raise c.Refusal(f"process {pid} belongs to {ident['user']}, not to you. It is not stopped from here")
        plan["identity"] = ident
    argv = with_host(["kill", "-TERM", str(pid)], host)
    plan.update({
        "argv": argv,
        "display": " ".join(c.quote(a) for a in argv),
        "effect": f"asks process {pid} to terminate (SIGTERM). It does not touch its children or other processes",
    })
    return plan


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Plan one exact cancel or stop. Runs nothing.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scancel"); s.add_argument("--job-id", required=True); s.add_argument("--host")
    s = sub.add_parser("stop-process"); s.add_argument("--pid", required=True); s.add_argument("--host")
    a = p.parse_args(argv)
    try:
        if a.host and not c.valid_alias(a.host):
            raise c.Refusal("--host is not a plain host alias")
        plan = plan_scancel(a.job_id, a.host) if a.cmd == "scancel" else plan_stop_process(a.pid, a.host)
    except c.Refusal as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(json.dumps(plan, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
