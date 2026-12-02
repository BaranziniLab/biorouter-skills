#!/usr/bin/env python3
"""Guards for syncing a paper with an Overleaf project through its git bridge.

Part of the latex-manuscript-workbench skill. Standard library plus the git program.

The person keeps the token. This script never asks for it, never reads a credential
store and never prints one. It makes no network call except the one `git push` of the
push command, which runs only after the person has confirmed the exact change.

Commands
  scan CLONE_OR_PROJECT [--history]      look for an Overleaf token (olp_ followed by 20 or more
                                         letters and digits) or a password inside a remote URL, in the
                                         working tree, .git/config and, with --history, every commit
  status LOCAL CLONE                     files that differ between the working copy and the clone
  plan LOCAL CLONE [--delete]            say what a sync would copy, change and delete; print PLAN_ID
  apply LOCAL CLONE --confirm PLAN_ID [--delete] [-m MESSAGE]
                                         copy exactly that plan into the clone and commit it; no push
  push-plan CLONE                        say what a push would send; print PUSH_ID
  push CLONE --confirm PUSH_ID           run `git push` (never forced) only if the change is still
                                         the one that was confirmed
  install-hook CLONE                     write a pre-commit hook that refuses a token in a commit
  --self-test

Exit codes: 0 ok, 1 a problem was found or a check refused, 2 bad usage.
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

TOKEN = re.compile(r"olp_[A-Za-z0-9]{20,}")
URL_SECRET = re.compile(r"https?://[^/\s:@]+:[^/\s@]+@")
JUNK_SUFFIX = (".aux", ".log", ".bbl", ".blg", ".fls", ".fdb_latexmk", ".out", ".toc", ".synctex.gz", ".DS_Store", ".lof", ".lot", ".nav", ".snm", ".vrb")
JUNK_DIRS = {".git", "build", "__pycache__", "node_modules"}
HOOK = """#!/bin/sh
# Written by latex-manuscript-workbench overleaf_guard.py install-hook. Refuses a commit that adds an Overleaf token.
if git diff --cached -U0 | grep -E '^\\+.*olp_[A-Za-z0-9]{20,}' >/dev/null 2>&1; then
  echo "refusing to commit: an Overleaf token pattern is in the staged changes" >&2
  exit 1
fi
exit 0
"""


def spit(path, data):
    with open(path, "w") as fh:
        fh.write(data)


def slurp(path, mode="r", **kw):
    with open(path, mode, **kw) as fh:
        return fh.read()


def git(cwd, *args, check=False):
    p = subprocess.run(["git", "-C", cwd] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true"))
    if check and p.returncode != 0:
        raise SystemExit("git %s failed: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()[:200]))
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def files(root):
    out = {}
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if x not in JUNK_DIRS]
        for f in fs:
            if f.endswith(JUNK_SUFFIX) or f in (".DS_Store",):
                continue
            p = os.path.join(d, f)
            if os.path.islink(p):
                continue
            out[os.path.relpath(p, root)] = hashlib.sha256(slurp(p, "rb")).hexdigest()
    return out


def mask(s):
    return re.sub(r"(olp_[A-Za-z0-9]{4})[A-Za-z0-9]+", r"\1...", s)


def scan(path, history):
    problems = []
    for d, dirs, fs in os.walk(path):
        dirs[:] = [x for x in dirs if x not in ("node_modules",)]
        if ".git" in dirs:
            cfg = os.path.join(d, ".git", "config")
            if os.path.isfile(cfg):
                text = slurp(cfg, errors="replace")
                if TOKEN.search(text) or URL_SECRET.search(text):
                    problems.append("%s: a remote URL carries a credential" % os.path.relpath(cfg, path))
            dirs.remove(".git")
        for f in fs:
            p = os.path.join(d, f)
            try:
                if os.path.getsize(p) > 5_000_000:
                    continue
                text = slurp(p, "rb").decode("utf-8", "replace")
            except OSError:
                continue
            m = TOKEN.search(text)
            if m:
                problems.append("%s: Overleaf token pattern %s" % (os.path.relpath(p, path), mask(m.group(0))))
    if history and os.path.isdir(os.path.join(path, ".git")):
        rc, out, _ = git(path, "log", "-p", "--all")
        for m in TOKEN.finditer(out):
            problems.append("git history holds a token pattern %s; revoke the token at your Overleaf account settings" % mask(m.group(0)))
            break
    return problems


def diff_sets(local, clone):
    a, b = files(local), files(clone)
    new = sorted(set(a) - set(b))
    gone = sorted(set(b) - set(a))
    changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    return new, changed, gone, a


def plan_id(new, changed, gone, a, delete):
    h = hashlib.sha256()
    for k in new:
        h.update(("A %s %s\n" % (k, a[k])).encode())
    for k in changed:
        h.update(("M %s %s\n" % (k, a[k])).encode())
    if delete:
        for k in gone:
            h.update(("D %s\n" % k).encode())
    return h.hexdigest()[:16]


def show_plan(local, clone, delete):
    new, changed, gone, a = diff_sets(local, clone)
    for k in new:
        print("add     %s" % k)
    for k in changed:
        print("change  %s" % k)
    for k in gone:
        print("%s %s" % ("delete " if delete else "keep   ", k))
    pid = plan_id(new, changed, gone, a, delete)
    print("plan: %d add, %d change, %d %s" % (len(new), len(changed), len(gone), "delete" if delete else "left alone"))
    print("PLAN_ID %s" % pid)
    return new, changed, gone, a, pid


def cmd_apply(local, clone, confirm, delete, message):
    new, changed, gone, a, pid = show_plan(local, clone, delete)
    if confirm != pid:
        print("refused: --confirm %r is not the id of this plan; the files changed since you confirmed, or the id is wrong. Show the person the plan again." % confirm)
        return 1
    if scan(local, False):
        print("refused: the working copy holds a token pattern; run scan")
        return 1
    for k in new + changed:
        dst = os.path.join(clone, k)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(local, k), dst)
    if delete:
        for k in gone:
            os.remove(os.path.join(clone, k))
    git(clone, "add", "-A", check=True)
    rc, out, _ = git(clone, "diff", "--cached", "--stat")
    if not out.strip():
        print("nothing to commit")
        return 0
    git(clone, "commit", "-m", message or "Sync from the local working copy", check=True)
    print("committed in the clone; nothing was pushed. Next: push-plan")
    return 0


def ahead_summary(clone):
    rc, branch, _ = git(clone, "rev-parse", "--abbrev-ref", "HEAD")
    branch = branch.strip()
    rc, up, _ = git(clone, "rev-parse", "--abbrev-ref", "@{upstream}")
    if rc != 0:
        raise SystemExit("this clone has no upstream branch; set one with git branch --set-upstream-to")
    up = up.strip()
    rc, stat, _ = git(clone, "diff", "--stat", up + "..HEAD")
    rc, diff, _ = git(clone, "diff", up + "..HEAD")
    rc, behind, _ = git(clone, "rev-list", "--count", "HEAD.." + up)
    rc, ahead, _ = git(clone, "rev-list", "--count", up + "..HEAD")
    pid = hashlib.sha256((branch + up + diff).encode()).hexdigest()[:16]
    return branch, up, stat, int(ahead.strip() or 0), int(behind.strip() or 0), pid


def cmd_push_plan(clone):
    branch, up, stat, ahead, behind, pid = ahead_summary(clone)
    print("branch %s -> %s: %d commit(s) ahead, %d behind (as of the last fetch; this command does not fetch)" % (branch, up, ahead, behind))
    print(stat.rstrip() or "(no file changes)")
    if behind:
        print("the remote is ahead: pull with --ff-only and look at the other side's changes first")
    print("PUSH_ID %s" % pid)
    return 0


def cmd_push(clone, confirm):
    branch, up, stat, ahead, behind, pid = ahead_summary(clone)
    if confirm != pid:
        print("refused: --confirm %r is not the id of the change now waiting to be pushed. Show the person the push plan again." % confirm)
        return 1
    if behind:
        print("refused: the remote is ahead of this clone; pull with --ff-only first. This script never forces a push.")
        return 1
    if ahead == 0:
        print("nothing to push")
        return 0
    problems = scan(clone, False)
    rc, remotes, _ = git(clone, "remote", "-v")
    if TOKEN.search(remotes) or URL_SECRET.search(remotes):
        problems.append("a remote URL carries a credential")
    if problems:
        print("refused: " + "; ".join(problems))
        return 1
    remote = up.split("/")[0]
    rc, out, err = git(clone, "push", remote, "HEAD:" + up.split("/", 1)[1])
    sys.stdout.write(mask(out + err))
    return 0 if rc == 0 else 1


def self_test():
    fails = []
    tok = "olp_" + "a" * 24
    with tempfile.TemporaryDirectory() as d:
        local, clone, bare = (os.path.join(d, n) for n in ("local", "clone", "bare.git"))
        os.makedirs(local)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "master", bare], check=True)
        subprocess.run(["git", "clone", "-q", bare, clone], check=True, stderr=subprocess.DEVNULL)
        for c in (("user.email", "t@example.org"), ("user.name", "T")):
            git(clone, "config", *c)
        spit(os.path.join(local, "main.tex"), "a\n")
        spit(os.path.join(local, "main.aux"), "junk\n")
        n, c, g, a = diff_sets(local, clone)
        if n != ["main.tex"]:
            fails.append("junk file was not ignored")
        pid = plan_id(n, c, g, a, False)
        if cmd_apply(local, clone, "wrong", False, None) == 0:
            fails.append("a wrong plan id was accepted")
        if cmd_apply(local, clone, pid, False, "first") != 0:
            fails.append("the right plan id was refused")
        git(clone, "push", "-q", "-u", "origin", "HEAD:master")
        spit(os.path.join(local, "main.tex"), "b\n")
        n, c, g, a = diff_sets(local, clone)
        pid = plan_id(n, c, g, a, False)
        cmd_apply(local, clone, pid, False, "second")
        _, _, _, ahead, behind, push_id = ahead_summary(clone)
        if ahead != 1:
            fails.append("expected one commit ahead, got %d" % ahead)
        if cmd_push(clone, "0000") == 0:
            fails.append("a wrong push id was accepted")
        spit(os.path.join(local, "main.tex"), tok + "\n")
        if not scan(local, False):
            fails.append("token not found")
        if cmd_push(clone, push_id) != 0:
            fails.append("the confirmed push was refused")
        rc, out, _ = git(bare, "log", "--oneline", "master")
        if len(out.strip().split("\n")) != 2:
            fails.append("remote does not hold two commits")
    print("self-test: %s" % ("FAIL " + "; ".join(fails) if fails else "ok"))
    return 1 if fails else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Overleaf sync guards")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("scan"); s.add_argument("path"); s.add_argument("--history", action="store_true")
    s = sub.add_parser("status"); s.add_argument("local"); s.add_argument("clone")
    s = sub.add_parser("plan"); s.add_argument("local"); s.add_argument("clone"); s.add_argument("--delete", action="store_true")
    s = sub.add_parser("apply"); s.add_argument("local"); s.add_argument("clone"); s.add_argument("--confirm", required=True)
    s.add_argument("--delete", action="store_true"); s.add_argument("-m", "--message")
    s = sub.add_parser("push-plan"); s.add_argument("clone")
    s = sub.add_parser("push"); s.add_argument("clone"); s.add_argument("--confirm", required=True)
    s = sub.add_parser("install-hook"); s.add_argument("clone")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.cmd == "scan":
        pr = scan(args.path, args.history)
        for p in pr:
            print("FOUND " + p)
        print("scan: %s" % ("%d problem(s)" % len(pr) if pr else "clean for the places listed (working tree, .git/config%s)" % (", history" if args.history else "")))
        return 1 if pr else 0
    if args.cmd == "status":
        new, changed, gone, _ = diff_sets(args.local, args.clone)
        for k in new: print("only in local      %s" % k)
        for k in gone: print("only in clone      %s" % k)
        for k in changed: print("differs            %s" % k)
        print("status: %s" % ("in step" if not (new or changed or gone) else "different"))
        return 0
    if args.cmd == "plan":
        show_plan(args.local, args.clone, args.delete)
        return 0
    if args.cmd == "apply":
        return cmd_apply(args.local, args.clone, args.confirm, args.delete, args.message)
    if args.cmd == "push-plan":
        return cmd_push_plan(args.clone)
    if args.cmd == "push":
        return cmd_push(args.clone, args.confirm)
    if args.cmd == "install-hook":
        hook = os.path.join(args.clone, ".git", "hooks", "pre-commit")
        if os.path.exists(hook):
            print("refused: %s already exists" % hook)
            return 1
        spit(hook, HOOK)
        os.chmod(hook, 0o755)
        print("wrote " + hook)
        return 0
    ap.print_usage()
    return 2


if __name__ == "__main__":
    sys.exit(main())
