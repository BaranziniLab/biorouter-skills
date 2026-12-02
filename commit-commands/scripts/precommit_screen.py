#!/usr/bin/env python3
"""precommit_screen.py: stop a commit that would carry data, credentials or bulky files.

Run it as:  python3 -I precommit_screen.py [options]   (from inside the repository)

It looks only at what is staged: the staged paths, their sizes in the index and,
for notebooks, the staged JSON. It never prints file contents, only the path,
the category and a short reason. It runs git plumbing with a fixed argument
list, no shell, a scrubbed environment and no hooks, external diff or text
conversion. Standard library only, no network.

Checks, each a hit that stops the commit:
  large-file          a staged file over --max-bytes (default 5,000,000)
  data-extension      a data or archive type (tables, arrays, sequencing, imaging, databases)
  large-table         a .csv, .tsv or .json over --table-bytes (default 100,000)
  data-path           a folder named like raw, private or patient data
  notebook-outputs    a notebook with stored cell outputs
  credential-file     a file named like a credential, key or environment file
  secret-scan         findings from check_secrets.py --staged --include-source (needs --secrets-script):
                      credential-style files in full, other text files for known token shapes only

Exit status: 0 clean, 1 at least one hit, 2 bad usage or git unreadable,
3 the screen was incomplete (the secret scan did not run and was not waived
with --no-secret-scan).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "1.0.0"

DATA_EXTENSIONS = {
    ".xlsx", ".xls", ".xlsm", ".parquet", ".feather", ".arrow", ".rds", ".rdata", ".rda", ".sav", ".dta",
    ".sas7bdat", ".h5", ".hdf5", ".h5ad", ".loom", ".zarr", ".npy", ".npz", ".pkl", ".pickle", ".joblib",
    ".mat", ".sqlite", ".sqlite3", ".db", ".mdb", ".accdb", ".vcf", ".bcf", ".bam", ".cram", ".sam",
    ".fastq", ".fq", ".fast5", ".pod5", ".mzml", ".raw", ".dcm", ".nii", ".mgz", ".edf", ".zip", ".7z",
    ".tar", ".tgz", ".gz", ".bz2", ".xz", ".rar", ".dmp", ".bak", ".dump", ".parq",
}
TABLE_EXTENSIONS = {".csv", ".tsv", ".json", ".jsonl", ".txt", ".tab"}
DATA_PATH_SEQUENCES = [
    ("data", "raw"), ("data", "private"), ("data", "restricted"), ("data", "phi"), ("data", "identified"),
    ("raw",), ("raw_data",), ("rawdata",), ("phi",), ("pii",), ("patient",), ("patients",),
    ("participants",), ("clinical_data",), ("ehr",), ("restricted",), ("identified",),
]
CREDENTIAL_NAME_RE = re.compile(
    r"^(\.env(\..+)?|.*\.env|\.envrc|\.renviron|\.netrc|_netrc|\.npmrc|\.pypirc|\.git-credentials|\.pgpass|"
    r"credentials?(\.[a-z0-9]+)?|secrets?(\.[a-z0-9]+)?|.*[-_]credentials?\.[a-z0-9]+|.*[-_]secrets?\.[a-z0-9]+|"
    r"service[-_]?account.*\.json|client_secret.*\.json|id_(rsa|dsa|ecdsa|ed25519)(\.pem)?|"
    r".*\.(pem|key|ppk|p8|p12|pfx|jks|keystore|kdbx))$", re.I)
EXAMPLE_MARKERS = (".example", ".sample", ".template", ".dist", ".tpl", ".tmpl", "-example", "_example")

GIT_TIMEOUT = 120
HARD = [
    "-c", "core.fsmonitor=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.pager=cat",
    "-c", "core.alternateRefsCommand=", "-c", "core.sshCommand=false", "-c", "protocol.allow=never",
    "-c", "diff.external=", "-c", "gc.auto=0", "-c", "core.attributesFile=" + os.devnull,
    "-c", "core.excludesFile=" + os.devnull,
]


class Fail(Exception):
    pass


def safe(text: str, limit: int = 120) -> str:
    out = "".join(ch if ch.isprintable() else "?" for ch in text)
    return out if len(out) <= limit else out[: limit - 3] + "..."


def git_env(tmp: str) -> dict:
    env = {"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_CONFIG_SYSTEM": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
           "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1",
           "GIT_ASKPASS": "false", "GIT_PAGER": "cat", "GIT_EXTERNAL_DIFF": "", "HOME": tmp, "XDG_CONFIG_HOME": tmp}
    for k in ("SYSTEMROOT", "TEMP", "TMP"):
        if k in os.environ:
            env[k] = os.environ[k]
    return env


class Repo:
    def __init__(self, tmp: str, start: str) -> None:
        exe = shutil.which("git")
        if not exe:
            raise Fail("git is not installed")
        self.exe, self.env = exe, git_env(tmp)
        self.cwd = start
        top = self.run(["rev-parse", "--show-toplevel"]).decode("utf-8", "replace").strip()
        if not top:
            raise Fail("not inside a git repository")
        self.cwd = top

    def run(self, args: list, stdin: bytes | None = None) -> bytes:
        cmd = [self.exe, "--no-pager", *HARD, *args]
        try:
            p = subprocess.run(cmd, input=stdin, capture_output=True, env=self.env, cwd=self.cwd,
                               timeout=GIT_TIMEOUT, shell=False, check=False)
        except (subprocess.TimeoutExpired, OSError):
            raise Fail("git did not run or took too long")
        if p.returncode != 0:
            raise Fail("git could not read the index (is this a repository?)")
        return p.stdout


def staged_files(repo: Repo) -> list:
    """(path, mode) for each added, copied, modified or renamed staged path."""
    out = repo.run(["diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR", "--no-ext-diff", "--no-textconv"])
    return [p for p in out.decode("utf-8", "replace").split("\0") if p]


def sizes_and_types(repo: Repo, paths: list) -> dict:
    specs = [":" + p for p in paths if "\n" not in p]
    if not specs:
        return {}
    out = repo.run(["cat-file", "--batch-check"], stdin=("\n".join(specs) + "\n").encode()).decode("utf-8", "replace").splitlines()
    result = {}
    for spec, line in zip(specs, out):
        parts = line.split()
        if len(parts) == 3 and parts[2].isdigit():
            result[spec[1:]] = (parts[1], int(parts[2]))
    return result


def notebook_has_outputs(repo: Repo, path: str, size: int, limit: int) -> bool | None:
    """True when a staged notebook stores outputs, None when it could not be judged."""
    if size > limit:
        return None
    raw = repo.run(["cat-file", "blob", ":" + path])
    try:
        nb = json.loads(raw.decode("utf-8", "replace"))
    except ValueError:
        return None
    cells = nb.get("cells") if isinstance(nb, dict) else None
    if not isinstance(cells, list):
        return None
    return any(isinstance(c, dict) and c.get("outputs") for c in cells)


def path_hit(path: str) -> bool:
    parts = [p.lower() for p in path.split("/")[:-1]]
    for seq in DATA_PATH_SEQUENCES:
        n = len(seq)
        for i in range(len(parts) - n + 1):
            if tuple(parts[i:i + n]) == seq:
                return True
    return False


def screen(repo: Repo, a) -> list:
    paths = staged_files(repo)
    info = sizes_and_types(repo, paths)
    allowed = {x.strip("/") for x in a.allow}
    hits = []

    def hit(category: str, path: str, reason: str) -> None:
        if path not in allowed:
            hits.append((category, path, reason))

    for path in paths:
        if "\n" in path:
            hit("data-path", path, "a path with a newline cannot be screened")
            continue
        name = path.rsplit("/", 1)[-1]
        ext = os.path.splitext(name)[1].lower()
        if name.lower().endswith((".tar.gz", ".tar.bz2", ".tar.xz")):
            ext = ".tar"
        typ, size = info.get(path, ("blob", 0))
        if typ == "commit":
            continue  # a submodule pointer
        if size > a.max_bytes:
            hit("large-file", path, f"{size} bytes, over {a.max_bytes}")
        if ext in DATA_EXTENSIONS:
            hit("data-extension", path, f"{ext} is a data or archive type")
        elif ext in TABLE_EXTENSIONS and size > a.table_bytes:
            hit("large-table", path, f"{size} bytes, over {a.table_bytes}")
        if path_hit(path):
            hit("data-path", path, "a folder named like raw, private or patient data")
        if ext == ".ipynb":
            res = notebook_has_outputs(repo, path, size, a.max_bytes)
            if res is None:
                hit("notebook-outputs", path, "the notebook could not be read, so its outputs are unknown")
            elif res:
                hit("notebook-outputs", path, "stored cell outputs; clear them first (an nbstripout filter does this on every commit)")
        low = name.lower()
        if CREDENTIAL_NAME_RE.match(name) and not any(m in low for m in EXAMPLE_MARKERS):
            hit("credential-file", path, "named like a credential, key or environment file")
    return hits


GAP_IGNORED = ("binary file (not read as text)",)


def run_secret_scan(script: str, cwd: str) -> tuple:
    """Run check_secrets.py on every staged file. Returns (status, hit count, files read, gaps).

    gaps maps a reason to a count for staged files the scan did not read. A binary
    file is reported but does not make the scan incomplete; any other gap does.
    Output is not relayed beyond those counts."""
    p = Path(script)
    if not p.is_file():
        return "missing", 0, 0, {}
    try:
        r = subprocess.run([sys.executable, "-I", str(p), "--staged", "--include-source", "--fail-on", "medium", "--json", cwd],
                           capture_output=True, text=True, timeout=300, shell=False, check=False,
                           env={"PATH": os.environ.get("PATH", os.defpath), "HOME": os.environ.get("HOME", "")})
    except (subprocess.TimeoutExpired, OSError):
        return "failed", 0, 0, {}
    if r.returncode not in (0, 1):
        return "failed", 0, 0, {}
    try:
        doc = json.loads(r.stdout)
    except ValueError:
        return "failed", 0, 0, {}
    gaps = {k: v.get("count", 0) for k, v in (doc.get("not_inspected") or {}).items()}
    read = int(doc.get("inspected_files") or 0)
    if r.returncode == 1:
        return "hits", len(doc.get("findings", [])), read, gaps
    if any(k not in GAP_IGNORED for k in gaps):
        return "incomplete", 0, read, gaps
    return "clean", 0, read, gaps


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(prog="precommit_screen.py", description="Screen the staged files before a commit. Never prints contents.")
    ap.add_argument("--max-bytes", type=int, default=5_000_000)
    ap.add_argument("--table-bytes", type=int, default=100_000)
    ap.add_argument("--allow", action="append", default=[], help="a staged path the person has confirmed is safe (exact path, repeatable)")
    ap.add_argument("--secrets-script", help="path to check_secrets.py of the repo-sensitive-data-hygiene skill")
    ap.add_argument("--no-secret-scan", action="store_true", help="the person waived the secret scan for this commit")
    ap.add_argument("--version", action="version", version=VERSION)
    a = ap.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="precommit-screen-") as tmp:
        try:
            repo = Repo(tmp, os.getcwd())
            hits = screen(repo, a)
        except Fail as e:
            print(f"cannot screen: {e}", file=sys.stderr)
            return 2
        scan_status, read, gaps = "waived", 0, {}
        if not a.no_secret_scan:
            scan_status, n, read, gaps = run_secret_scan(a.secrets_script, repo.cwd) if a.secrets_script else ("not run", 0, 0, {})
            if scan_status == "hits":
                hits.append(("secret-scan", "(see check_secrets.py)", f"{n} likely secret(s) in staged files; run check_secrets.py --staged to see where"))
    for category, path, reason in hits:
        print(f"STOP {category}: {safe(path)} ({reason})")
    detail = ""
    if scan_status in ("clean", "hits", "incomplete"):
        detail = f" ({read} staged file(s) read"
        if gaps:
            detail += "; not read: " + ", ".join(f"{k} x{v}" for k, v in sorted(gaps.items()))
        detail += "; source files are checked for known token shapes only, not for passwords in code)"
    print(f"secret scan: {scan_status}{detail}")
    if hits:
        print("Stop here. Unstage or fix each hit, or confirm a specific path with the person and pass --allow <path>.")
        return 1
    if scan_status in ("not run", "missing", "failed", "incomplete"):
        print("The file screen is clean but the secret scan did not complete. Run check_secrets.py --staged, or get the person's waiver.")
        return 3
    print("Clean: nothing staged matched the screen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
