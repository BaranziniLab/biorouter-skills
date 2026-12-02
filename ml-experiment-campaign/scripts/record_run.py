#!/usr/bin/env python3
"""Record one inspected, approved command. This helper is not a sandbox.

    record_run.py --output NEWDIR [--root DIR] [--cwd DIR] [--timeout SECONDS]
                  [--max-log-mb N] [--pass-env NAME ...] -- COMMAND [ARGS ...]

Adapted from the run recorder in glebis/claude-skills research-to-integration (MIT). It runs the
argument list without a shell, in its own process group, with a timeout, and writes stdout.log,
stderr.log (each capped) and run.json into a new folder. Differences from the original:

  * SIGTERM, SIGHUP and SIGINT stop the whole process group, and after every exit the group is
    swept; a survivor is killed and recorded.
  * HOME, the XDG folders and the temporary folders point inside the run folder. Only a basic
    set of variables is passed on, plus those named with --pass-env; values are never logged.
  * The first word of the command is resolved to a path and recorded as resolved. The working
    folder is recorded relative to --root. Batch files (.bat, .cmd) are refused.
  * It prints only the run folder and the status.

A child that starts its own session escapes the process group and is not stopped.
It does not judge a command, restrict files or the network, or sanitise output. Read the command
first, and never put a secret in its arguments. Exit: the command's code (0 to 255), 124 on
timeout, 130 or 143 on a signal, 127 when it could not start, 2 on invalid input.
"""
import argparse
import json
import math
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import threading
import time

BASE_ENV = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "SYSTEMROOT", "WINDIR", "SSL_CERT_FILE", "SSL_CERT_DIR")
REFUSED_SUFFIXES = (".bat", ".cmd")
SECRET_PATTERNS = [
    re.compile(r"(?<![\w-])--?(password|passwd|token|api[-_]?key|secret)(\s|=)", re.I),
    re.compile(r"(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,})"),
    re.compile(r"StrictHostKeyChecking[ =]+no", re.I),
]
GRACE_SECONDS = 3.0


class Interrupted(Exception):
    def __init__(self, signum):
        super().__init__(signum)
        self.signum = signum


def private_file(path):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    return os.fdopen(os.open(path, flags, 0o600), "wb")


def drain(stream, sink, cap, state):
    """Copy a pipe to a file, keeping at most cap bytes; keep reading so the child never blocks."""
    written = 0
    with sink:
        while True:
            chunk = stream.read(65536)
            if not chunk:
                break
            room = cap - written
            if room > 0:
                sink.write(chunk[:room])
                written += min(len(chunk), room)
            if len(chunk) > room:
                state["truncated"] = True
    state["bytes"] = written


def group_alive(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def stop_group(proc, sig=signal.SIGTERM):
    """Ask the group to stop, wait briefly, then kill it. Returns True if anything had to be killed."""
    if os.name != "posix":
        proc.kill()
        proc.wait()
        return False
    pgid = proc.pid
    try:
        os.killpg(pgid, sig)
    except ProcessLookupError:
        return False
    deadline = time.monotonic() + GRACE_SECONDS
    while time.monotonic() < deadline and (proc.poll() is None or group_alive(pgid)):
        time.sleep(0.05)
    killed = False
    if group_alive(pgid):
        try:
            os.killpg(pgid, signal.SIGKILL)
            killed = True
        except ProcessLookupError:
            pass
    proc.wait()
    return killed


def sweep_after_exit(proc):
    """The leader has exited. Kill and report any process left in its group."""
    if os.name != "posix":
        return False
    pgid = proc.pid
    if not group_alive(pgid):
        return False
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        return False
    return True


def resolve_argv0(argv0, env):
    if os.sep in argv0 or (os.altsep and os.altsep in argv0):
        path = os.path.abspath(argv0)
        return path if os.path.isfile(path) and os.access(path, os.X_OK) else None
    return shutil.which(argv0, path=env.get("PATH"))


def relative_to(root, path):
    try:
        rel = os.path.relpath(path, root)
    except ValueError:
        return "(outside root)"
    return "(outside root)" if rel.startswith("..") else rel


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", required=True, help="new run folder; must not exist")
    parser.add_argument("--root", default=os.getcwd(), help="folder the working directory is recorded relative to")
    parser.add_argument("--cwd", default=None, help="working folder for the command (default: --root)")
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument("--max-log-mb", type=float, default=10)
    parser.add_argument("--pass-env", action="append", default=[], metavar="NAME",
                        help="pass one environment variable on; its value is never logged")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv[1:])
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("give a command after --")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("timeout must be a finite positive number")
    if not math.isfinite(args.max_log_mb) or args.max_log_mb <= 0:
        parser.error("max-log-mb must be a finite positive number")
    root = os.path.abspath(args.root)
    cwd = os.path.abspath(args.cwd or root)
    if not os.path.isdir(cwd):
        parser.error("the working folder must exist")
    for name in args.pass_env:
        if not name.isidentifier() or name not in os.environ:
            parser.error("each --pass-env must name a variable that is set")
    if command[0].lower().endswith(REFUSED_SUFFIXES):
        parser.error("batch files are refused: run the interpreter on a script instead")
    joined = " ".join(command)
    for pattern in SECRET_PATTERNS:
        if pattern.search(joined):
            parser.error("the command looks like it carries a secret or an unsafe option; remove it")

    out = os.path.abspath(args.output)
    os.makedirs(out, mode=0o700, exist_ok=False)
    sandbox = {k: os.path.join(out, k) for k in ("home", "tmp", "cache", "config", "data")}
    for path in sandbox.values():
        os.makedirs(path, mode=0o700)
    child_env = {n: os.environ[n] for n in (*BASE_ENV, *args.pass_env) if n in os.environ}
    child_env.update({
        "HOME": sandbox["home"], "USERPROFILE": sandbox["home"],
        "XDG_CACHE_HOME": sandbox["cache"], "XDG_CONFIG_HOME": sandbox["config"], "XDG_DATA_HOME": sandbox["data"],
        "TMPDIR": sandbox["tmp"], "TMP": sandbox["tmp"], "TEMP": sandbox["tmp"],
    })

    resolved = resolve_argv0(command[0], child_env)
    start, clock = time.time(), time.monotonic()
    status, code, error, sig, survivors = "not_started", None, None, None, False
    cap = int(args.max_log_mb * 1024 * 1024)
    states = {"stdout": {"truncated": False, "bytes": 0}, "stderr": {"truncated": False, "bytes": 0}}

    if resolved is None:
        status, code, error = "launch_failed", 127, "command not found or not executable"
    elif resolved.lower().endswith(REFUSED_SUFFIXES):
        status, code, error = "launch_failed", 127, "batch files are refused"
    else:
        def handler(signum, _frame):
            raise Interrupted(signum)

        old = {}
        for name in ("SIGTERM", "SIGHUP", "SIGINT"):
            if hasattr(signal, name):
                old[getattr(signal, name)] = signal.signal(getattr(signal, name), handler)
        proc, threads = None, []
        try:
            try:
                proc = subprocess.Popen([resolved, *command[1:]], cwd=cwd, shell=False, env=child_env,
                                        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        close_fds=True, start_new_session=(os.name == "posix"))
                for key, stream in (("stdout", proc.stdout), ("stderr", proc.stderr)):
                    t = threading.Thread(target=drain, args=(stream, private_file(os.path.join(out, f"{key}.log")),
                                                             cap, states[key]), daemon=True)
                    t.start()
                    threads.append(t)
                try:
                    code = proc.wait(timeout=args.timeout)
                    status = "completed" if code == 0 else "failed"
                except subprocess.TimeoutExpired:
                    survivors = stop_group(proc)
                    status, code = "timed_out", 124
                except Interrupted as exc:
                    survivors = stop_group(proc)
                    sig = signal.Signals(exc.signum).name
                    status, code = "interrupted", 128 + exc.signum
                if proc.poll() is not None:
                    survivors = sweep_after_exit(proc) or survivors
            except OSError as exc:
                status, code, error = "launch_failed", 127, str(exc)
            except Interrupted as exc:
                if proc is not None:
                    survivors = stop_group(proc)
                sig = signal.Signals(exc.signum).name
                status, code = "interrupted", 128 + exc.signum
        finally:
            for t in threads:
                t.join(timeout=5)
            for signum, previous in old.items():
                signal.signal(signum, previous)
    for key in ("stdout", "stderr"):
        path = os.path.join(out, f"{key}.log")
        if not os.path.exists(path):
            private_file(path).close()

    report = {
        "command": command, "resolved_argv0": resolved, "cwd": relative_to(root, cwd),
        "started_unix": start, "elapsed_seconds": round(time.monotonic() - clock, 6),
        "timeout_seconds": args.timeout, "execution_status": status, "exit_code": code, "signal": sig,
        "error": error, "survivors_killed": survivors, "quality_status": "not_evaluated",
        "platform": platform.platform(), "python": sys.version.split()[0],
        "environment_names": sorted(child_env), "logs": ["stdout.log", "stderr.log"],
        "log_cap_bytes": cap,
        "stdout_truncated": states["stdout"]["truncated"], "stderr_truncated": states["stderr"]["truncated"],
    }
    with private_file(os.path.join(out, "run.json")) as fh:
        fh.write((json.dumps(report, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({"run_dir": out, "execution_status": status}))
    return code if code is not None and 0 <= code <= 255 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
