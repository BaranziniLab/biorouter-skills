#!/usr/bin/env python3
"""Watch one long job read-only and report where it stands.

Adapted from skills/job-babysitter in glebis/claude-skills (MIT, Gleb Kalinin; see
LICENSE-UPSTREAM), with the changes the security review of that skill asked for.

What it reads, and nothing else:
  a local process by id (identity recorded at the first look, checked at every look),
  a Slurm job through squeue and sacct (on this machine or through ssh),
  a detached server run through the files its wrapper writes (exit_code, pid, pidstart, log),
  and a log or output file by size, plus a bounded tail of the log.
It never cancels, kills, restarts, submits, deletes or writes anything but its own
state file and verdict file. Those are created inside the working folder as new 0600
files. The text of a log is data: the verdict carries only parsed numbers and fixed
phrases, never log lines, and nothing in it is a command to run.

Statuses it reports:
  exited           the job ended; outcome says success, failure, cancelled or unknown
  plateaued        alive, but no progress for the whole stuck window
  needs-attention  something a person must look at (unknown job, held job, nan loss, an
                   error the exit code hides, a missing exit record)
  gave-up          the bounded wait ran out; this is not the same as failed
  running          (poll mode only) nothing final yet

  watch_job.py watch --label fit --slurm-job 4817 --via-ssh lab-cluster --remote-log /scratch/me/logs/fit_4817.out --log-kind training
  watch_job.py poll  --label fit --remote-dir jobs/fit-20261201-101500 --via-ssh lab-server --state runs/watch/fit.json
  watch_job.py identify --pid 8123

Check-ins are at least 60 seconds apart and the total wait is bounded. Standard library only.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import re
import stat
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

MIN_INTERVAL = 60.0
MAX_WAIT_CAP = 172800.0  # 48 hours
TAIL_BYTES = 65536
RUN_TIMEOUT = 40

TERMINAL_FAIL = {"FAILED", "TIMEOUT", "OUT_OF_MEMORY", "NODE_FAIL", "BOOT_FAIL", "DEADLINE", "PREEMPTED", "REVOKED"}
ALIVE = {"RUNNING", "COMPLETING", "CONFIGURING", "SUSPENDED", "REQUEUED", "REQUEUE_HOLD", "REQUEUE_FED", "RESIZING", "SIGNALING", "STAGE_OUT", "STOPPED"}
PENDING = {"PENDING"}
HELD_REASONS = {"JobHeldUser", "JobHeldAdmin", "BadConstraints", "InvalidAccount", "InvalidQOS", "PartitionNodeLimit", "PartitionTimeLimit", "DependencyNeverSatisfied"}

NEXT = {  # fixed text; never built from a log, a file or scheduler output
    "exited-success": "Run the output check for this kind of job, fetch the outputs, then record the run.",
    "exited-failure": "Read the job's own error log (a bounded tail), say what failed, and propose a fix. Do not resubmit without the person's yes.",
    "exited-cancelled": "Someone or something cancelled it. Ask the person before any rerun.",
    "exited-unknown": "The exit status was not observable. Check the outputs and the scheduler record before calling it a success.",
    "plateaued": "Look read-only first: the log tail, the scheduler state, disk and GPU use. Stopping anything is the person's decision, one exact id.",
    "needs-attention": "Say what the watcher saw, run the read-only checks in references/long-job-monitoring.md, and ask the person. Do not resubmit.",
    "gave-up": "The wait ran out; the job may still be fine. Offer to check again or to watch longer.",
}


# ---------- parsing (pure) ----------

def clean_token(text: str, limit: int = 40) -> str:
    return re.sub(r"[^A-Za-z0-9_.:+|-]", "", str(text))[:limit]


def parse_squeue(text: str) -> list[dict]:
    """Rows of `squeue -h -o "%T|%r"`: [{"state", "reason"}]."""
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        state, _, reason = line.partition("|")
        rows.append({"state": clean_token(state.strip().upper()), "reason": clean_token(reason.strip())})
    return rows


def parse_sacct(text: str) -> list[dict]:
    """Rows of `sacct -X -n -P -o JobID,State,ExitCode`: [{"job", "state", "exit"}]."""
    rows = []
    for line in text.splitlines():
        parts = line.strip().split("|")
        if len(parts) < 3 or not parts[0]:
            continue
        state = parts[1].strip().split()[0].upper() if parts[1].strip() else ""
        rows.append({"job": clean_token(parts[0]), "state": clean_token(state), "exit": clean_token(parts[2].strip())})
    return rows


def classify_slurm(sq: list[dict], sa: list[dict]) -> dict:
    """phase: pending, running, terminal, unknown. Reads queue rows first, then accounting."""
    if sq:
        states = {r["state"] for r in sq}
        if states & ALIVE:
            return {"phase": "running", "detail": sorted(states & ALIVE)[0]}
        if states & PENDING:
            reasons = {r["reason"] for r in sq if r["state"] in PENDING}
            held = sorted(reasons & HELD_REASONS)
            return {"phase": "pending", "detail": "PENDING", "reason": ",".join(sorted(reasons))[:60], "flag": held[0] if held else None}
        return {"phase": "unknown", "detail": sorted(states)[0] if states else ""}
    if not sa:
        return {"phase": "unknown", "detail": "not in squeue, no accounting row"}
    states = {r["state"] for r in sa}
    if states & (ALIVE | PENDING):
        return {"phase": "running", "detail": sorted(states & (ALIVE | PENDING))[0]}
    bad = states & TERMINAL_FAIL
    cancelled = {s for s in states if s.startswith("CANCELLED")}
    codes = {r["exit"] for r in sa}
    if bad:
        return {"phase": "terminal", "outcome": "failure", "detail": sorted(bad)[0], "exit_code": sorted(codes)[0]}
    if cancelled:
        return {"phase": "terminal", "outcome": "cancelled", "detail": "CANCELLED", "exit_code": sorted(codes)[0]}
    if states == {"COMPLETED"} and codes <= {"0:0"}:
        return {"phase": "terminal", "outcome": "success", "detail": "COMPLETED", "exit_code": "0:0"}
    if "COMPLETED" in states and not (states - {"COMPLETED"}):
        return {"phase": "terminal", "outcome": "failure", "detail": "COMPLETED", "exit_code": sorted(codes - {"0:0"})[0]}
    return {"phase": "unknown", "detail": sorted(states)[0] if states else ""}


def parse_log(kind: str, text: str) -> dict:
    """Parsed facts from a bounded log tail: progress, marker (finished or error), nan."""
    out: dict = {"progress": None, "marker": None, "nan": False}
    if kind == "training":
        hits = re.findall(r"(?i)\b(?:step|iter(?:ation)?|epoch)s?\s*[:=#\[]?\s*(\d{1,12})", text)
        if hits:
            out["progress"] = int(hits[-1])
        if re.search(r"(?i)\bloss\b[^\n]{0,24}?\b(nan|-?inf)\b", text):
            out["nan"] = True
    elif kind == "snakemake":
        hits = re.findall(r"(\d+) of (\d+) steps \((\d+)%\) done", text)
        if hits:
            done, total, _ = hits[-1]
            out["progress"] = int(done)
            if done == total:
                out["marker"] = "finished"
        if "Nothing to be done" in text:
            out["marker"] = "finished"
        if re.search(r"Error in rule|Exiting because a job execution failed|WorkflowError", text):
            out["marker"] = "error"
    elif kind == "nextflow":
        ids = re.findall(r"\[([0-9a-f]{2}/[0-9a-f]{6})\]", text)
        if ids:
            out["progress"] = ids[-1]
        if re.search(r"Error executing process|Pipeline completed with errors|Execution aborted", text):
            out["marker"] = "error"
        elif re.search(r"Execution complete -- Goodbye|Pipeline completed successfully", text):
            out["marker"] = "finished"
    return out


# ---------- observation ----------

class Runner:
    """Runs one argv with no shell and a timeout. Tests replace it."""

    def run(self, argv: list[str]) -> tuple[int, str]:
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=RUN_TIMEOUT, stdin=subprocess.DEVNULL)
        except (subprocess.TimeoutExpired, OSError) as e:
            return 255, f"{type(e).__name__}"
        return p.returncode, p.stdout


def remote(argv: list[str], alias: str, ssh_config: str | None) -> list[str]:
    """One read-only command on another host: the argv is quoted into a single sh -c line."""
    return c.ssh_prefix(alias, ssh_config) + [" ".join(c.quote(a) for a in argv)]


def remote_shell(script: str, alias: str, ssh_config: str | None) -> list[str]:
    return c.ssh_prefix(alias, ssh_config) + [" ".join(c.quote(a) for a in ["sh", "-c", script])]


def squeue_argv(job_id: str) -> list[str]:
    return ["squeue", "-h", "-j", job_id, "-o", "%T|%r"]


def sacct_argv(job_id: str) -> list[str]:
    return ["sacct", "-j", job_id, "-X", "-n", "-P", "-o", "JobID,State,ExitCode"]


def remote_status_script(remote_dir: str) -> str:
    d = c.quote(remote_dir)
    return (
        f'd={d}; '
        'if [ -s "$d/exit_code" ]; then echo "EXIT $(cat "$d/exit_code")"; '
        'elif [ -s "$d/pid" ]; then p=$(cat "$d/pid"); '
        's=$(ps -o lstart= -p "$p" 2>/dev/null | sed "s/^ *//"); w=$(cat "$d/pidstart" 2>/dev/null); '
        'if [ -n "$s" ] && [ "$s" = "$w" ]; then echo RUNNING; else echo GONE; fi; '
        'else echo NOPID; fi; '
        'if [ -f "$d/log" ]; then echo "LOGSIZE $(wc -c < "$d/log" | tr -d " ")"; fi'
    )


def remote_tail_script(path: str) -> str:
    f = c.quote(path)
    return f'f={f}; echo "SIZE $(wc -c < "$f" | tr -d " ")"; tail -c {TAIL_BYTES} "$f"'


def local_identity(runner: Runner, pid: int) -> dict | None:
    rc, out = runner.run(["ps", "-o", "user=", "-o", "stat=", "-o", "lstart=", "-o", "args=", "-p", str(pid)])
    line = out.strip()
    if rc != 0 or not line:
        return None
    parts = line.split(None, 7)
    if len(parts) < 7:
        return None
    return {"user": parts[0], "stat": parts[1], "start": " ".join(parts[2:7]), "command": parts[7] if len(parts) > 7 else ""}


def tail_local(path: str) -> tuple[int | None, str]:
    try:
        st = os.stat(path)
        if not stat.S_ISREG(st.st_mode):
            return None, ""
        with open(path, "rb") as f:
            f.seek(max(0, st.st_size - TAIL_BYTES))
            return st.st_size, f.read().decode("utf-8", errors="replace")
    except OSError:
        return None, ""


class Observer:
    def __init__(self, cfg: dict, runner: Runner | None = None):
        self.cfg = cfg
        self.runner = runner or Runner()
        self.identity: dict | None = cfg.get("identity")

    def observe(self) -> dict:
        cfg = self.cfg
        obs: dict = {"phase": "unknown", "detail": "", "log_size": None, "file_size": None, "progress": None, "marker": None, "nan": False}
        via = cfg.get("via_ssh")
        if cfg.get("slurm_job"):
            jid = cfg["slurm_job"]
            argv_q = squeue_argv(jid)
            argv_a = sacct_argv(jid)
            if via:
                argv_q, argv_a = remote(argv_q, via, cfg.get("ssh_config")), remote(argv_a, via, cfg.get("ssh_config"))
            rc, out = self.runner.run(argv_q)
            if rc == 255:
                obs.update(phase="unknown", detail="could not reach the host or run squeue")
            else:
                # squeue answers an error for a job it has already forgotten, so that reads as an empty queue
                sq = parse_squeue(out) if rc == 0 else []
                sa: list[dict] = []
                if not sq:
                    rc2, out2 = self.runner.run(argv_a)
                    sa = parse_sacct(out2) if rc2 == 0 else []
                obs.update(classify_slurm(sq, sa))
        elif cfg.get("remote_dir"):
            rc, out = self.runner.run(remote_shell(remote_status_script(cfg["remote_dir"]), via, cfg.get("ssh_config")))
            if rc != 0:
                obs.update(phase="unknown", detail="ssh failed")
            else:
                self._remote_status(out, obs)
        elif cfg.get("pid"):
            ident = local_identity(self.runner, cfg["pid"])
            if self.identity is None:
                if ident is None:
                    obs.update(phase="unknown", detail="no such process")
                elif ident["user"] != getpass.getuser():
                    obs.update(phase="unknown", detail="process belongs to another user", refused=True)
                else:
                    self.identity = ident
            if self.identity is not None:
                same = (ident is not None and not ident["stat"].startswith("Z")
                        and ident["start"] == self.identity["start"] and ident["command"] == self.identity["command"])
                if same:
                    obs.update(phase="running", detail="alive")
                else:
                    obs.update(phase="terminal", outcome="unknown", detail="process ended" if ident is None else "process id was reused")
        else:
            obs.update(phase="running", detail="log only")

        # corroborating signals
        if cfg.get("remote_log") and via:
            rc, out = self.runner.run(remote_shell(remote_tail_script(cfg["remote_log"]), via, cfg.get("ssh_config")))
            if rc == 0 and out.startswith("SIZE "):
                head, _, body = out.partition("\n")
                tok = head.split()[1] if len(head.split()) > 1 else ""
                if tok.isdigit():
                    obs["log_size"] = int(tok)
                    self._apply_log(body, obs)
        if cfg.get("log"):
            size, text = tail_local(cfg["log"])
            if size is not None:
                obs["log_size"] = size
                self._apply_log(text, obs)
        if cfg.get("output_file"):
            try:
                obs["file_size"] = os.path.getsize(cfg["output_file"])
            except OSError:
                pass
        # log-only target: a finished or error marker ends it
        if obs["detail"] == "log only" and obs["marker"] in ("finished", "error"):
            obs.update(phase="terminal", outcome="success" if obs["marker"] == "finished" else "failure", detail="log marker")
        return obs

    def _apply_log(self, text: str, obs: dict) -> None:
        parsed = parse_log(self.cfg.get("log_kind", "generic"), text)
        obs["progress"] = parsed["progress"]
        obs["marker"] = parsed["marker"]
        obs["nan"] = parsed["nan"]

    @staticmethod
    def _remote_status(out: str, obs: dict) -> None:
        for line in out.splitlines():
            if line.startswith("LOGSIZE "):
                tok = line.split()[1]
                if tok.isdigit():
                    obs["log_size"] = int(tok)
            elif line.startswith("EXIT "):
                tok = line.split()[1] if len(line.split()) > 1 else ""
                code = tok if re.fullmatch(r"\d{1,3}", tok) else "?"
                obs.update(phase="terminal", outcome="success" if code == "0" else "failure", exit_code=code, detail="exit_code file")
            elif line.strip() == "RUNNING":
                obs.update(phase="running", detail="alive")
            elif line.strip() == "GONE":
                obs.update(phase="terminal", outcome="unknown", detail="process gone, no exit_code file", missing_exit=True)
            elif line.strip() == "NOPID":
                obs.update(phase="unknown", detail="no pid file in the run folder")


# ---------- decision ----------

def new_state(cfg: dict, now: float) -> dict:
    return {"version": 1, "started": now, "polls": 0, "last_poll": None, "last_activity": now, "no_activity_polls": 0,
            "prev": {"log_size": None, "file_size": None, "progress": None}, "identity": cfg.get("identity")}


def step(state: dict, obs: dict, cfg: dict, now: float) -> dict:
    """Fold one observation into the state and return {"status": ..., ...}."""
    state["polls"] += 1
    state["last_poll"] = now
    elapsed = now - state["started"]
    prev = state["prev"]
    activity = False
    rotated = False
    signals = False
    ls, fs, pg = obs.get("log_size"), obs.get("file_size"), obs.get("progress")
    if ls is not None:
        signals = True
        if prev["log_size"] is not None:
            if ls < prev["log_size"]:
                rotated = True
                activity = True
            elif ls - prev["log_size"] >= 1:
                activity = True
    if fs is not None:
        signals = True
        if prev["file_size"] is not None:
            if fs < prev["file_size"]:
                rotated = True
                activity = True
            elif fs - prev["file_size"] >= cfg["plateau_bytes"]:
                activity = True
    if pg is not None:
        signals = True
        if prev["progress"] is not None and pg != prev["progress"]:
            activity = True
    prev.update(log_size=ls, file_size=fs, progress=pg)
    if obs.get("phase") != "running":
        activity = True  # a queued or unreadable job is not stalled; the window starts when it runs
    if activity:
        state["last_activity"] = now
        state["no_activity_polls"] = 0
    elif state["polls"] > 1:
        state["no_activity_polls"] += 1
    stalled = now - state["last_activity"]

    base = {
        "label": c.slug(cfg.get("label", "job")),
        "elapsed_seconds": round(elapsed, 1),
        "polls": state["polls"],
        "state": obs.get("detail", ""),
        "progress": pg if isinstance(pg, int) or (isinstance(pg, str) and re.fullmatch(r"[0-9a-f/]{1,16}", pg)) else None,
        "rotated_or_truncated": rotated,
        "progress_signal": signals,
    }

    def done(status: str, reason: str, nxt: str, **extra) -> dict:
        d = dict(base)
        d.update(status=status, reason=reason, suggested_next=NEXT[nxt])
        d.update(extra)
        return d

    phase = obs.get("phase")
    if obs.get("nan"):
        return done("needs-attention", "the training log shows a loss of nan or inf", "needs-attention")
    if phase == "terminal":
        outcome = obs.get("outcome", "unknown")
        if obs.get("missing_exit"):
            return done("needs-attention", "the process is gone and the run folder has no exit_code file; it may have been killed", "needs-attention", outcome="unknown")
        if outcome == "success" and obs.get("marker") == "error":
            return done("needs-attention", "the exit status says success but the log reports an error", "needs-attention", outcome="unknown")
        nxt = {"success": "exited-success", "failure": "exited-failure", "cancelled": "exited-cancelled"}.get(outcome, "exited-unknown")
        return done("exited", f"the job ended: {obs.get('detail', '')}", nxt, outcome=outcome, exit_code=obs.get("exit_code"))
    if phase == "unknown":
        if obs.get("refused"):
            return done("needs-attention", "that process belongs to another user and is not watched", "needs-attention")
        return done("needs-attention", f"the job state could not be read ({obs.get('detail', '')}); it is not assumed finished or failed, and it is not resubmitted", "needs-attention")
    if phase == "pending" and obs.get("flag"):
        return done("needs-attention", f"the job is waiting with reason {obs['flag']}, which will not clear by itself", "needs-attention")
    if obs.get("marker") == "error" and phase == "running" and cfg.get("log_kind") in ("snakemake", "nextflow"):
        return done("needs-attention", "the workflow log reports an error while it is still running", "needs-attention")
    if elapsed >= cfg["max_wait"]:
        return done("gave-up", f"the bounded wait of {int(cfg['max_wait'])} s ran out without a final state", "gave-up")
    if phase == "running" and signals and state["no_activity_polls"] >= cfg["plateau_polls"] and stalled >= cfg["stuck_after"]:
        return done("plateaued", f"no progress for {int(stalled)} s over {state['no_activity_polls']} check-ins while the job is alive", "plateaued", stalled_seconds=round(stalled, 1))
    d = dict(base)
    d.update(status="running", reason="not final yet" + ("" if phase != "pending" else "; waiting in the queue"), stalled_seconds=round(stalled, 1))
    return d


# ---------- output ----------

def write_verdict(path: str | None, verdict: dict) -> bool:
    text = json.dumps(verdict, indent=2, sort_keys=True)
    ok = True
    if path:
        try:
            c.write_private(path, text + "\n")
        except (OSError, c.Refusal) as e:
            ok = False
            verdict = dict(verdict, verdict_file_error=type(e).__name__)
            text = json.dumps(verdict, indent=2, sort_keys=True)
    sys.stdout.write(text + "\n")
    sys.stdout.flush()
    return ok


def exit_code_for(verdict: dict) -> int:
    if verdict["status"] == "running":
        return 0
    return 0 if verdict["status"] == "exited" and verdict.get("outcome") == "success" else 1


# ---------- commands ----------

def build_cfg(a: argparse.Namespace) -> dict:
    targets = [x for x in (a.pid, a.slurm_job, a.remote_dir) if x]
    if len(targets) > 1:
        raise c.Refusal("name one target: --pid, --slurm-job or --remote-dir")
    if not (targets or a.log or a.output_file):
        raise c.Refusal("name a target or a --log or --output-file to watch")
    if a.slurm_job and not c.valid_job_id(a.slurm_job):
        raise c.Refusal("--slurm-job must be one exact job id")
    if a.remote_dir:
        if not a.via_ssh:
            raise c.Refusal("--remote-dir needs --via-ssh")
        if not c.valid_remote_path(a.remote_dir):
            raise c.Refusal("--remote-dir has characters outside letters, digits and . _ + - /, or a '..'")
    if a.remote_log:
        if not a.via_ssh:
            raise c.Refusal("--remote-log needs --via-ssh")
        if not c.valid_remote_path(a.remote_log):
            raise c.Refusal("--remote-log has characters outside letters, digits and . _ + - /, or a '..'")
    if a.remote_dir and not a.remote_log and a.log_kind != "generic":
        a.remote_log = a.remote_dir.rstrip("/") + "/log"
    if a.via_ssh and not c.valid_alias(a.via_ssh):
        raise c.Refusal("--via-ssh must be a plain host alias")
    if a.interval < MIN_INTERVAL:
        raise c.Refusal(f"--interval must be at least {int(MIN_INTERVAL)} seconds; a tighter loop is not a check-in")
    if not (0 < a.max_wait <= MAX_WAIT_CAP):
        raise c.Refusal(f"--max-wait must be between 1 and {int(MAX_WAIT_CAP)} seconds")
    if a.max_interval < a.interval:
        raise c.Refusal("--max-interval must not be below --interval")
    return {
        "label": a.label, "pid": a.pid, "slurm_job": a.slurm_job, "remote_dir": a.remote_dir, "via_ssh": a.via_ssh,
        "ssh_config": a.ssh_config, "log": a.log, "remote_log": a.remote_log, "log_kind": a.log_kind,
        "output_file": a.output_file, "interval": a.interval, "max_interval": a.max_interval,
        "plateau_polls": a.plateau_polls, "plateau_bytes": a.plateau_bytes, "stuck_after": a.stuck_after,
        "max_wait": a.max_wait,
    }


def run_watch(cfg: dict, verdict_out: str | None, runner: Runner | None = None, clock=time.time, sleep=time.sleep) -> int:
    obsr = Observer(cfg, runner)
    state = new_state(cfg, clock())
    interval = cfg["interval"]
    while True:
        obs = obsr.observe()
        state["identity"] = obsr.identity
        verdict = step(state, obs, cfg, clock())
        if verdict["status"] != "running":
            ok = write_verdict(verdict_out, verdict)
            return 3 if not ok else exit_code_for(verdict)
        sys.stdout.write(json.dumps({"hb": {k: verdict[k] for k in ("polls", "elapsed_seconds", "state", "progress", "stalled_seconds")}}) + "\n")
        sys.stdout.flush()
        sleep(interval)
        if state["polls"] >= cfg["plateau_polls"]:
            interval = min(interval * 1.5, cfg["max_interval"])


def run_poll(cfg: dict, state_path: str, verdict_out: str | None, runner: Runner | None = None, clock=time.time) -> int:
    now = clock()
    try:
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)
        if not isinstance(state, dict) or state.get("version") != 1:
            raise ValueError
    except FileNotFoundError:
        state = new_state(cfg, now)
    except (ValueError, OSError):
        raise c.Refusal(f"{state_path} is not a state file this script wrote; it is left alone")
    if state.get("last_poll") is not None and now - state["last_poll"] < MIN_INTERVAL:
        wait = int(MIN_INTERVAL - (now - state["last_poll"])) + 1
        sys.stdout.write(json.dumps({"status": "too-soon", "reason": f"check-ins are at least {int(MIN_INTERVAL)} s apart; try again in {wait} s"}) + "\n")
        return 4
    cfg = dict(cfg, identity=state.get("identity"))
    obsr = Observer(cfg, runner)
    obs = obsr.observe()
    state["identity"] = obsr.identity
    verdict = step(state, obs, cfg, now)
    try:
        c.write_private(state_path, json.dumps(state, sort_keys=True))
    except (OSError, c.Refusal) as e:
        verdict["state_file_error"] = type(e).__name__
    ok = write_verdict(verdict_out, verdict)
    return 3 if not ok else exit_code_for(verdict)


def cmd_identify(a: argparse.Namespace) -> int:
    ident = local_identity(Runner(), a.pid)
    if ident is None:
        print(json.dumps({"pid": a.pid, "found": False}))
        return 1
    mine = ident["user"] == getpass.getuser()
    print(json.dumps({"pid": a.pid, "found": True, "user": ident["user"], "yours": mine, "started": ident["start"], "command": c.redact(ident["command"])}, indent=2))
    return 0 if mine else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Watch one long job read-only.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--label", default="job", help="a short name; shown as a slug")
        sp.add_argument("--pid", type=int, help="a local process of yours")
        sp.add_argument("--slurm-job", help="one exact Slurm job id, or an array element such as 4817_3")
        sp.add_argument("--remote-dir", help="run folder of a detached server run (needs --via-ssh)")
        sp.add_argument("--via-ssh", help="host alias for read-only commands on another machine")
        sp.add_argument("--ssh-config", help="an ssh config file to pass with -F")
        sp.add_argument("--log", help="a local log file: size and a bounded tail are read")
        sp.add_argument("--remote-log", help="a log path on the --via-ssh host: a bounded tail is read")
        sp.add_argument("--log-kind", choices=["generic", "training", "nextflow", "snakemake"], default="generic")
        sp.add_argument("--output-file", help="a local file whose growth shows progress")
        sp.add_argument("--interval", type=float, default=MIN_INTERVAL, help="seconds between check-ins, at least 60")
        sp.add_argument("--max-interval", type=float, default=300.0)
        sp.add_argument("--plateau-polls", type=int, default=4)
        sp.add_argument("--plateau-bytes", type=int, default=4096)
        sp.add_argument("--stuck-after", type=float, default=300.0)
        sp.add_argument("--max-wait", type=float, default=3600.0, help=f"bounded total wait in seconds, at most {int(MAX_WAIT_CAP)}")
        sp.add_argument("--verdict-out", help="write the verdict here: a new 0600 file inside the working folder")

    w = sub.add_parser("watch", help="check in until a final status, then exit"); common(w)
    q = sub.add_parser("poll", help="one check-in, with state kept in a file"); common(q); q.add_argument("--state", required=True)
    i = sub.add_parser("identify", help="show user, start time and command of a local process"); i.add_argument("--pid", type=int, required=True)
    return p


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        if a.cmd == "identify":
            return cmd_identify(a)
        cfg = build_cfg(a)
        if a.cmd == "watch":
            return run_watch(cfg, a.verdict_out)
        return run_poll(cfg, a.state, a.verdict_out)
    except c.Refusal as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        sys.stderr.write("watcher interrupted\n")
        return 130


if __name__ == "__main__":
    sys.exit(main())
