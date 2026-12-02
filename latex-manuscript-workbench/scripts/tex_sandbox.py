#!/usr/bin/env python3
"""Run TeX, latexdiff or Typst inside an operating system sandbox, or not at all.

Part of the latex-manuscript-workbench skill. Standard library only. Makes no
network call of its own.

Why this exists: a paper's source is untrusted input to a program that can read
files (\\input, \\openin), write files (\\openout, \\write18) and, with shell
escape, run commands. The TeX flag -no-shell-escape closes the last one only.
openin_any=p (kpathsea's paranoid setting) does not stop a read on macOS, and a
document can still \\input a private file into the PDF. So the real boundary is
the sandbox: no network, writes only inside the project's build folder and a
private scratch folder, and no reads of the person's home folder except the
project itself.

Commands
  build   latexmk (pdflatex, xelatex or lualatex) or typst compile, sandboxed
  exec    any other tool (latexdiff, bibtex) under the same sandbox
  profile print the macOS sandbox profile or Linux bwrap command, run nothing
  --self-test

Exit codes: 0 success, 1 the tool failed, 2 bad usage, 3 NOT_RUN (no sandbox
is available on this machine, so nothing was run; this is deliberate: the
script fails closed instead of running unsandboxed).
"""
import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile

ENGINES = {"pdflatex": "-pdf", "xelatex": "-xelatex", "lualatex": "-lualatex"}
SAFE_PATH = re.compile(r'^[^"\\\x00-\x1f]+$')


def slurp(path, mode="r", **kw):
    with open(path, mode, **kw) as fh:
        return fh.read()


class NotRun(Exception):
    """The sandbox is not available; nothing was started."""


def real(path):
    return os.path.realpath(os.path.abspath(path))


def check_path(path):
    if not SAFE_PATH.match(path):
        raise SystemExit("refusing a path with a quote, backslash or control character: %r" % path)
    return path


def home_roots():
    roots = ["/Users", "/home", "/root", "/Volumes", "/mnt", "/media"]
    return [r for r in roots if os.path.isdir(r) or r in ("/Users", "/Volumes")]


def macos_profile(project, writable, readable, scratch):
    """SBPL profile. Later rules win, so the denies come first and the allows after."""
    p = ["(version 1)", "(allow default)", "(deny network*)", "(deny file-write*)"]
    allow_w = [project] + list(writable) + [scratch]
    p.append("(allow file-write* %s (literal \"/dev/null\") (literal \"/dev/tty\") (literal \"/dev/dtracehelper\"))"
             % " ".join('(subpath "%s")' % check_path(d) for d in allow_w))
    # No reads of any home folder, volume or system configuration, except what is named below.
    deny_r = home_roots() + ["/private/etc", "/private/var/root", "/private/var/db"]
    p.append("(deny file-read* %s)" % " ".join('(subpath "%s")' % d for d in deny_r))
    allow_r = [project] + list(writable) + list(readable) + [scratch]
    p.append("(allow file-read* %s)" % " ".join('(subpath "%s")' % check_path(d) for d in allow_r))
    return "\n".join(p) + "\n"


def linux_command(project, writable, readable, scratch, cmd):
    bwrap = shutil.which("bwrap")
    if not bwrap:
        raise NotRun("bwrap (bubblewrap) is not installed; no sandbox available on this Linux machine")
    args = [bwrap, "--unshare-net", "--unshare-pid", "--die-with-parent", "--ro-bind", "/usr", "/usr",
            "--ro-bind-try", "/bin", "/bin", "--ro-bind-try", "/lib", "/lib", "--ro-bind-try", "/lib64", "/lib64",
            "--ro-bind-try", "/opt", "/opt", "--ro-bind-try", "/usr/local", "/usr/local",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
    for d in readable:
        args += ["--ro-bind", d, d]
    for d in [project] + list(writable) + [scratch]:
        args += ["--bind", d, d]
    args += ["--chdir", project, "--"]
    return args + cmd


def wrap(project, writable, readable, scratch, cmd, profile_file=None):
    system = platform.system()
    if system == "Darwin":
        exe = shutil.which("sandbox-exec") or "/usr/bin/sandbox-exec"
        if not os.path.exists(exe):
            raise NotRun("sandbox-exec is missing on this Mac")
        return [exe, "-f", profile_file] + cmd
    if system == "Linux":
        return linux_command(project, writable, readable, scratch, cmd)
    raise NotRun("no sandbox is implemented for %s; run the build in a Linux or macOS container instead" % system)


def clean_env(scratch):
    keep = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TZ") if k in os.environ}
    keep.update({
        "HOME": scratch,
        "TEXMFVAR": os.path.join(scratch, "texmf-var"),
        "TEXMFCACHE": os.path.join(scratch, "texmf-var"),
        "TEXMFCONFIG": os.path.join(scratch, "texmf-config"),
        "TMPDIR": scratch,
        # Belt and braces for TeX: the flag below is the one that counts.
        "shell_escape": "f",
        "openout_any": "p",
        "openin_any": "p",
        # latex and friends must not reach for a package manager
        "TEXMF_AUTO_INSTALL": "0",
    })
    return keep


def prepare(args):
    project = real(args.project)
    if not os.path.isdir(project):
        raise SystemExit("project folder not found: %s" % project)
    writable = [real(w) for w in (args.writable or [])]
    readable = [real(r) for r in (args.read_dir or [])]
    for d in writable:
        os.makedirs(d, exist_ok=True)
    scratch = tempfile.mkdtemp(prefix="tex-sandbox-")
    scratch = real(scratch)
    profile_file = None
    if platform.system() == "Darwin":
        fd, profile_file = tempfile.mkstemp(prefix="tex-profile-", suffix=".sb", dir=scratch)
        with os.fdopen(fd, "w") as fh:
            fh.write(macos_profile(project, writable, readable, scratch))
    return project, writable, readable, scratch, profile_file


def build_command(args, project, outdir):
    main = args.main
    if args.engine == "typst":
        typst = shutil.which("typst")
        if not typst and not args.dry_run:
            raise NotRun("typst is not installed")
        pdf = os.path.join(outdir, os.path.splitext(os.path.basename(main))[0] + ".pdf")
        return [typst or "typst", "compile", "--root", project, main, pdf]
    latexmk = shutil.which("latexmk")
    if not latexmk and not args.dry_run:
        raise NotRun("latexmk is not installed")
    cmd = [latexmk or "latexmk", ENGINES[args.engine], "-no-shell-escape", "-interaction=nonstopmode",
           "-halt-on-error", "-file-line-error", "-outdir=" + outdir, main]
    return cmd


def run(args):
    project, writable, readable, scratch, profile_file = prepare(args)
    try:
        if args.command == "build":
            outdir = real(args.outdir) if args.outdir else os.path.join(project, "build")
            os.makedirs(outdir, exist_ok=True)
            writable = writable + [outdir]
            if profile_file:  # rewrite with the build folder writable
                with open(profile_file, "w") as fh:
                    fh.write(macos_profile(project, writable, readable, scratch))
            cmd = build_command(args, project, outdir)
        else:
            cmd = list(args.cmd)
            if cmd and cmd[0] == "--":
                cmd = cmd[1:]
            if not cmd:
                raise SystemExit("exec needs a command after --")
        full = wrap(project, writable, readable, scratch, cmd, profile_file)
        if args.dry_run:
            print("sandboxed command:", " ".join(full))
            if profile_file:
                print("--- profile ---")
                print(slurp(profile_file))
            return 0
        env = clean_env(scratch)
        os.makedirs(env["TEXMFVAR"], exist_ok=True)
        try:
            proc = subprocess.run(full, cwd=project, env=env, timeout=args.timeout,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except subprocess.TimeoutExpired:
            print("TIMEOUT after %s seconds" % args.timeout)
            return 1
        sys.stdout.write(proc.stdout.decode("utf-8", "replace")[-20000:])
        return 0 if proc.returncode == 0 else 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def self_test():
    failures = []
    if platform.system() == "Darwin":
        prof = macos_profile("/p/proj", ["/p/proj/build"], [], "/p/scratch")
        for needle in ("(deny network*)", "(deny file-write*)", '(subpath "/Users")', '(subpath "/p/proj/build")'):
            if needle not in prof:
                failures.append("profile lacks " + needle)
        if prof.index("(deny file-read*") > prof.index("(allow file-read*"):
            failures.append("allow must come after deny")
    try:
        check_path('/a"b')
        failures.append("quote not refused")
    except SystemExit:
        pass
    env = clean_env("/s")
    if env.get("shell_escape") != "f" or env["HOME"] != "/s":
        failures.append("environment wrong")
    if "-no-shell-escape" not in build_command(argparse.Namespace(engine="pdflatex", main="m.tex", dry_run=True), "/p", "/p/build"):
        failures.append("flag missing")
    print("self-test: %s" % ("FAIL " + "; ".join(failures) if failures else "ok"))
    return 1 if failures else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="command")
    for name in ("build", "exec", "profile"):
        sp = sub.add_parser(name)
        sp.add_argument("--project", required=True, help="the paper's folder; the only place besides the build folder it may read or write")
        sp.add_argument("--writable", action="append", help="extra folder the tool may write (repeatable)")
        sp.add_argument("--read-dir", action="append", help="extra folder the tool may read (repeatable), for example the old version for latexdiff")
        sp.add_argument("--timeout", type=int, default=600)
        sp.add_argument("--dry-run", action="store_true")
        if name == "build":
            sp.add_argument("--main", required=True, help="main .tex or .typ, relative to the project")
            sp.add_argument("--engine", choices=list(ENGINES) + ["typst"], default="pdflatex")
            sp.add_argument("--outdir", help="build folder (default <project>/build)")
        else:
            sp.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.command:
        ap.print_usage()
        return 2
    if args.command == "profile":
        args.dry_run = True
        args.cmd = ["true"]
        args.command = "exec"
    try:
        return run(args)
    except NotRun as e:
        print("NOT_RUN: %s" % e)
        return 3


if __name__ == "__main__":
    sys.exit(main())
