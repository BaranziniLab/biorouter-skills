#!/usr/bin/env python3
"""check_secrets.py: look for credentials in one project folder and its git history.

Run it as:  python3 -I check_secrets.py [options] [PROJECT_ROOT]

Rules this script keeps, and the tests in ../tests pin each one:

* Standard library only. No network. It never imports or runs code from the
  project it inspects.
* It never prints a value. A finding is severity, name, file and line (or
  notebook cell), a label and the value's length, nothing else.
* It works from one project root. It refuses the home folder, any folder
  above it, root, and credential folders (.ssh, .aws, .gnupg, .config and the
  like), and a root that is itself a symlink. It follows no symlinks and opens
  only regular files.
* It caps the bytes and the files it reads, and it lists what it did not
  inspect, so a clean report never hides a gap.
* History is read through git plumbing (rev-list, cat-file, diff, ls-files)
  started from this process with a fixed argument list, no shell, a scrubbed
  environment, no user or system git configuration, no hooks, no external
  diff or text conversion, and lazy network fetches switched off.

Exit status: 0 nothing at or above --fail-on, 1 findings, 2 refused or bad
usage, 3 the run was incomplete and --strict-coverage was given.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "1.0.0"

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}

# ---------------------------------------------------------------- value rules

# (label, regex searched in a token). Every pattern is a linear scan: character
# classes with one bounded or unbounded repeat, no nested quantifiers, no
# backreferences.
VALUE_PATTERNS = [
    ("OpenAI key", re.compile(r"(?<![A-Za-z0-9_-])sk-(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("Anthropic key", re.compile(r"(?<![A-Za-z0-9_-])sk-ant-[A-Za-z0-9_-]{20,}")),
    ("GitHub token", re.compile(r"(?<![A-Za-z0-9_])(?:gh[pousr]|github_pat)_[A-Za-z0-9_]{20,}")),
    ("Slack token", re.compile(r"(?<![A-Za-z0-9-])xox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Slack webhook", re.compile(r"https://hooks\.slack\.com/services/[A-Za-z0-9/_-]{20,}")),
    ("AWS access key id", re.compile(r"(?<![A-Z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Z0-9])")),
    ("Google API key", re.compile(r"(?<![A-Za-z0-9_-])AIza[0-9A-Za-z_-]{30,}")),
    ("Stripe key", re.compile(r"(?<![A-Za-z0-9_])(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("npm token", re.compile(r"(?<![A-Za-z0-9_])npm_[A-Za-z0-9]{30,}")),
    ("PyPI token", re.compile(r"(?<![A-Za-z0-9_-])pypi-[A-Za-z0-9_-]{40,}")),
    ("Hugging Face token", re.compile(r"(?<![A-Za-z0-9_])hf_[A-Za-z0-9]{30,}")),
    ("SendGrid key", re.compile(r"(?<![A-Za-z0-9_.-])SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}")),
    ("JWT", re.compile(r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("age private key", re.compile(r"AGE-SECRET-KEY-1[0-9A-Z]{20,}")),
    ("URL with password", re.compile(r"[A-Za-z][A-Za-z0-9+.-]{1,20}://[^/\s:@\"']{1,100}:[^/\s@\"']{3,200}@")),
    ("storage account key", re.compile(r"AccountKey=[A-Za-z0-9+/=]{40,}")),
]
PRIVATE_KEY_RE = re.compile(r"-----BEGIN [A-Z0-9 ]{0,30}PRIVATE KEY-----")
BEARER_RE = re.compile(r"(?i)\bbearer\s+([A-Za-z0-9._~+/-]{20,}=*)")

NAME_HINT = re.compile(
    r"(^|_)(API_?KEY|KEY|TOKEN|SECRET|PASS(WORD|WD)?|PWD|PRIVATE|CREDENTIALS?|AUTH|DSN|"
    r"WEBHOOK|SESSION|COOKIE|SIGNING|ENCRYPTION|CLIENT_SECRET|BEARER)($|_)", re.I)
# A secret word fused to a prefix or at the end of a name (PGPASSWORD, _authToken, MYAPIKEY).
NAME_SUFFIX = re.compile(r"(PASSWORD|PASSWD|SECRET|APIKEY|ACCESSTOKEN|ACCESS_TOKEN)$|AUTH_?TOKEN", re.I)
NPMRC_RE = re.compile(r"(?i)(?:^|[:\s])(_auth|_authToken|_password)\s*=\s*[\"']?([^\"'#\s]{1,4096})")
NAME_SAFE = re.compile(
    r"^(PATH|HOME|SHELL|USER|LOGNAME|LANG|LC_.*|TERM.*|PWD|OLDPWD|SHLVL|TMPDIR|EDITOR|PAGER|"
    r"XPC_.*|SSH_AUTH_SOCK|SSH_AGENT_PID|GPG_TTY|COLORTERM|DISPLAY|WAYLAND_DISPLAY|"
    r"DBUS_SESSION_BUS_ADDRESS|.*_PATH|.*_DIR|.*_HOME|.*_SOCK|.*_PID|.*_FILE|.*_URL|.*_HOST|.*_PORT)$",
    re.I)
PLACEHOLDER = re.compile(
    r"^(|x+|\*+|changeme|change_me|example|placeholder|your[_-].*|<.*>|\$\{.*\}|\$\(.*\)|\$[A-Za-z_][A-Za-z0-9_]*|"
    r"%[A-Za-z_][A-Za-z0-9_]*%|todo|none|null|nil|false|true|0|1|dummy|test|demo.*|.*not[-_]?real.*|"
    r".*xxxx.*|\.\.\.+|redacted|\[redacted\]|secret|password|token)$", re.I)
REFERENCE_PREFIXES = ("ENC[", "op://", "vault:", "ref+", "secretref:", "aws-sm:", "gcp-sm:", "${{", "{{")

QUOTED_PAIR_RE = re.compile(r"""["']([A-Za-z_][A-Za-z0-9_.-]{0,80})["']\s*:\s*["']([^"']{0,4096})["']""")
ASSIGN_RE = re.compile(
    r"""^\s*(?:export\s+|set\s+-gx\s+|\$env:|setx\s+|Sys\.setenv\(\s*)?([A-Za-z_][A-Za-z0-9_.-]{0,80})\s*(?:=|:\s|\s)\s*["']?([^"'#\n]{0,4096})""")
TOKEN_RE = re.compile(r"[^\s\"'`,;()<>{}\[\]\\]{8,512}")

# ------------------------------------------------------------------ file rules

EXAMPLE_MARKERS = (".example", ".sample", ".template", ".dist", ".tpl", ".tmpl", "-example", "_example", ".defaults")
ENV_NAME_RE = re.compile(
    r"^(\.env(\..+)?|.*\.env|\.envrc|\.renviron(\..+)?|\.netrc|_netrc|\.npmrc|\.pypirc|\.git-credentials|"
    r"\.pgpass|\.my\.cnf|\.dockercfg|credentials?(\.[a-z0-9]+)?|secrets?(\.[a-z0-9]+)?|"
    r".*\.secrets?(\..+)?|.*[-_]credentials?\.[a-z0-9]+|.*[-_]secrets?\.[a-z0-9]+|"
    r"service[-_]?account.*\.json|.*[-_]sa[-_]key.*\.json|client_secret.*\.json)$", re.I)
KEY_FILE_RE = re.compile(
    r"^(id_(rsa|dsa|ecdsa|ed25519)(\.pem)?|.*\.(pem|key|ppk|p8|asc|gpg))$", re.I)
BINARY_KEY_RE = re.compile(r".*\.(p12|pfx|jks|keystore|kdbx)$", re.I)
HISTORY_NAMES = {
    ".bash_history", ".zsh_history", ".sh_history", ".history", ".python_history", ".rhistory",
    ".psql_history", ".mysql_history", ".node_repl_history", ".irb_history", "fish_history",
    "consolehost_history.txt", ".lesshst",
}
NOTEBOOK_RE = re.compile(r".*\.ipynb$", re.I)
PROFILE_NAMES = {".zshrc", ".zprofile", ".zshenv", ".bashrc", ".bash_profile", ".profile", "config.fish",
                 ".rprofile", "rprofile.site", ".pythonrc"}

SKIP_DIR_NAMES = {
    ".git", "node_modules", ".venv", "venv", "env", "__pycache__", ".tox", ".mypy_cache", ".pytest_cache",
    "dist", "build", ".next", ".cache", ".npm", ".cargo", "target", ".Trash", ".stversions", "Pods",
    ".ipynb_checkpoints", "renv", ".Rproj.user", "site-packages",
}
CREDENTIAL_DIR_NAMES = {
    ".ssh", ".aws", ".gnupg", ".gpg", ".kube", ".docker", ".azure", ".gcloud", ".config", ".password-store",
    "keychains", "credentials", ".cache", ".local", ".npm", ".terraform.d", ".vault-token",
}

DEFAULT_MAX_FILE_BYTES = 512_000
DEFAULT_MAX_FILES = 20_000
DEFAULT_MAX_TOTAL_BYTES = 200_000_000
DEFAULT_MAX_HISTORY_BLOBS = 5_000
DEFAULT_MAX_HISTORY_BYTES = 100_000_000
MAX_LINE_CHARS = 20_000
GIT_TIMEOUT_SECONDS = 120
MAX_GIT_OUTPUT_BYTES = 256_000_000
EXAMPLE_LIMIT = 8


class Refused(Exception):
    """The run was refused before any file was read."""


def is_example(name: str) -> bool:
    low = name.lower()
    return any(m in low for m in EXAMPLE_MARKERS)


def entropy(s: str) -> float:
    if not s:
        return 0.0
    counts: dict[str, int] = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in counts.values())


def safe_label(text: str, limit: int = 60) -> str:
    """A name or path as one printable line: control characters become '?'."""
    out = "".join(ch if ch.isprintable() else "?" for ch in text)
    return out if len(out) <= limit else out[: limit - 3] + "..."


def display_name(name: str) -> str:
    """A key or variable name for output, or a fixed marker when the name is itself
    a secret (a map keyed by token, a line that starts with one)."""
    if (PRIVATE_KEY_RE.search(name) or BEARER_RE.search(name)
            or any(rx.search(name) for _, rx in VALUE_PATTERNS)
            or (len(name) >= 24 and " " not in name and entropy(name) >= 3.5)):
        return "(name withheld)"
    return safe_label(name, 40)


def classify_value(name: str, value: str):
    """Return (severity, label) when a name and value look like a secret, else None.

    Order: the value's own shape first, then a secret-like name with length and
    entropy, then a long random-looking value. Placeholders and secret-manager
    references are never findings.
    """
    v = value.strip().strip("'\"").strip()
    if len(v) > 4096:
        v = v[:4096]
    if PLACEHOLDER.match(v) or v.startswith(REFERENCE_PREFIXES):
        return None
    for label, rx in VALUE_PATTERNS:
        if rx.search(v):
            return "high", label
    if PRIVATE_KEY_RE.search(v):
        return "high", "private key"
    bm = BEARER_RE.search(v)
    if bm and entropy(bm.group(1)) >= 3.0:
        return "high", "bearer token"
    upper = name.split(".")[-1].upper()
    if NAME_SAFE.match(upper):
        return None
    if NAME_HINT.search(upper) or NAME_SUFFIX.search(upper):
        if len(v) >= 12 and entropy(v) >= 3.0 and " " not in v:
            return "high", "secret-like name, random-looking value"
        if len(v) >= 6 and " " not in v:
            return "medium", "secret-like name"
    elif len(v) >= 32 and entropy(v) >= 4.2 and not re.search(r"[\s/]", v):
        return "low", "long random-looking value"
    return None


def scan_line(line: str, line_no: int, findings: list, seen: set) -> None:
    """Scan one line; append findings as dicts without any value text."""
    if len(line) > MAX_LINE_CHARS:
        line = line[:MAX_LINE_CHARS]
    commented = line.lstrip().startswith(("#", "// ", ";"))
    if PRIVATE_KEY_RE.search(line):
        add(findings, seen, line_no, "(PEM block)", "high", "private key", 0)
        return
    # A commented-out line is still in the file: it gets the token-shape checks,
    # but not the name-based guesses, which would flag ordinary comments.
    if not commented:
        pairs = [(m.group(1), m.group(2)) for m in QUOTED_PAIR_RE.finditer(line)]
        if not pairs:
            m = ASSIGN_RE.match(line)
            if m:
                pairs = [(m.group(1), m.group(2))]
        pairs += [(m.group(1), m.group(2)) for m in NPMRC_RE.finditer(line)]
        for name, value in pairs:
            c = classify_value(name, value)
            if c:
                add(findings, seen, line_no, name, c[0], c[1], len(value.strip().strip("'\"")))
    if any(k[0] == line_no for k in seen):
        return
    for tok in TOKEN_RE.findall(line):
        for piece in {tok, tok.split("=", 1)[-1], tok.split(":", 1)[-1]}:
            if len(piece) < 12:
                continue
            for label, rx in VALUE_PATTERNS:
                if rx.search(piece) and not PLACEHOLDER.match(piece):
                    add(findings, seen, line_no, "(token in text)", "high", label, len(piece))
                    break
    bm = BEARER_RE.search(line)
    if bm and entropy(bm.group(1)) >= 3.0 and not PLACEHOLDER.match(bm.group(1)) \
            and not any(k[0] == line_no for k in seen):
        add(findings, seen, line_no, "(authorization header)", "high", "bearer token", len(bm.group(1)))


def add(findings: list, seen: set, line_no, name: str, severity: str, label: str, length: int) -> None:
    key = (line_no, name, label)
    if key in seen:
        return
    seen.add(key)
    findings.append({"line": line_no, "name": display_name(name), "severity": severity,
                     "label": label, "length": length})


def scan_text(text: str) -> list:
    findings: list = []
    seen: set = set()
    for i, line in enumerate(text.splitlines(), 1):
        scan_line(line, i, findings, seen)
    return findings


def _password_finding(line_no, name: str, value: str):
    """One finding for a password a file format keeps in a fixed place, or None."""
    v = value.strip()
    if PLACEHOLDER.match(v) or v.startswith(REFERENCE_PREFIXES):
        return None
    c = classify_value(name, v)
    if c is None and v:
        c = ("medium", "password in a credentials file")
    if c is None:
        return None
    return {"line": line_no, "name": display_name(name), "severity": c[0], "label": c[1], "length": len(v)}


def netrc_findings(text: str) -> list:
    """A .netrc is a stream of keyword and value words, on one line or many.
    The word after 'password' is the secret, whatever 'machine' or 'default' says."""
    out: list = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        words = line[:MAX_LINE_CHARS].split()
        for i, w in enumerate(words[:-1]):
            if w.lower() in ("password", "passwd"):
                f = _password_finding(line_no, "password", words[i + 1])
                if f:
                    out.append(f)
    return out


def pgpass_findings(text: str) -> list:
    """A .pgpass line is host:port:database:user:password, with \\ and \: as escapes."""
    out: list = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields, cur, esc = [], [], False
        for ch in line[:MAX_LINE_CHARS].rstrip("\r"):
            if esc:
                cur.append(ch)
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == ":":
                fields.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
        fields.append("".join(cur))
        if len(fields) >= 5:
            f = _password_finding(line_no, "password", fields[4])
            if f:
                out.append(f)
    return out


def notebook_findings(raw: bytes) -> list | None:
    """Scan a notebook's cell sources and text outputs. None when it is not JSON."""
    try:
        nb = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError:
        return None
    cells = nb.get("cells") if isinstance(nb, dict) else None
    if not isinstance(cells, list):
        return None
    findings: list = []
    for ci, cell in enumerate(cells, 1):
        if not isinstance(cell, dict):
            continue
        chunks = [("source", cell.get("source"))]
        for out in cell.get("outputs") or []:
            if not isinstance(out, dict):
                continue
            chunks.append(("output", out.get("text")))
            chunks.append(("output", "\n".join(str(x) for x in out.get("traceback") or [])))
            data = out.get("data")
            if isinstance(data, dict):
                for mime, body in data.items():
                    if mime.startswith(("text/", "application/json")):
                        chunks.append(("output", body))
        for part, body in chunks:
            if isinstance(body, list):
                body = "".join(str(x) for x in body)
            if not isinstance(body, str) or not body:
                continue
            seen: set = set()
            local: list = []
            for ln, line in enumerate(body.splitlines(), 1):
                scan_line(line, ln, local, seen)
            for f in local:
                f["cell"] = ci
                f["part"] = part
                findings.append(f)
    return findings


def classify_path(rel: str):
    """How a file should be read: 'env', 'key', 'binary-key', 'notebook', 'history',
    'profile' or None when it is not one of the inspected kinds."""
    name = rel.rsplit("/", 1)[-1]
    low = name.lower()
    if is_example(name):
        return None
    if low in HISTORY_NAMES:
        return "history"
    if low in PROFILE_NAMES:
        return "profile"
    if NOTEBOOK_RE.match(name):
        return "notebook"
    if BINARY_KEY_RE.match(name):
        return "binary-key"
    if KEY_FILE_RE.match(name):
        return "key"
    if ENV_NAME_RE.match(name):
        return "env"
    return None


# --include-source keeps only findings that rest on a token's own shape, so
# ordinary code is not flagged for its variable names.
SOURCE_LABELS = {label for label, _ in VALUE_PATTERNS} | {"private key", "bearer token"}


def scan_blob(rel: str, kind: str, raw: bytes) -> list:
    """Findings for one file's bytes. Pure: no I/O."""
    if kind == "source":
        if b"\x00" in raw[:4096]:
            return None
        return [f for f in scan_text(raw.decode("utf-8", errors="replace")) if f["label"] in SOURCE_LABELS]
    if kind == "binary-key":
        return [{"line": None, "name": "(file)", "severity": "medium",
                 "label": "key store file by name", "length": len(raw)}]
    if b"\x00" in raw[:4096] and kind != "notebook":
        if kind == "key":
            # A DER-encoded key has no readable text; flag it by its name.
            return [{"line": None, "name": "(file)", "severity": "medium",
                     "label": "binary key file by name", "length": len(raw)}]
        return None  # not read as text; the caller lists it under Not inspected
    if kind == "notebook":
        nb = notebook_findings(raw)
        if nb is not None:
            return nb
    text = raw.decode("utf-8", errors="replace")
    findings = scan_text(text)
    base = rel.rsplit("/", 1)[-1].lower()
    if base in (".netrc", "_netrc"):
        findings += netrc_findings(text)
    elif base == ".pgpass":
        findings += pgpass_findings(text)
    if kind == "key" and not any(f["label"] == "private key" for f in findings):
        if PRIVATE_KEY_RE.search(text):
            findings.append({"line": 1, "name": "(PEM block)", "severity": "high",
                             "label": "private key", "length": 0})
    if kind == "env" and rel.lower().endswith(".json") and '"private_key"' in text \
            and '"service_account"' in text and not any(f["label"] == "private key" for f in findings):
        findings.append({"line": 1, "name": "(service account)", "severity": "high",
                         "label": "service-account key file", "length": 0})
    return findings


# --------------------------------------------------------------- root checks

def refuse_unsafe_root(arg: str) -> Path:
    """Resolve the project root or raise Refused. No file inside it is read here."""
    p = Path(arg)
    try:
        if p.is_symlink():
            raise Refused("the project root is a symlink; name the real folder")
        root = p.resolve(strict=True)
    except OSError:
        raise Refused("the project root does not exist")
    if not root.is_dir():
        raise Refused("the project root is not a folder")
    home = Path(os.path.expanduser("~")).resolve()
    if root == Path(root.anchor) or len(root.parts) <= 1:
        raise Refused("refusing the filesystem root")
    if root == home:
        raise Refused("refusing the home folder; run it from one project folder")
    if home.is_relative_to(root):
        raise Refused("refusing a folder that contains the home folder; run it from one project folder")
    try:
        rel_parts = root.relative_to(home).parts if root.is_relative_to(home) else root.parts
    except ValueError:
        rel_parts = root.parts
    for part in rel_parts:
        if part.lower() in CREDENTIAL_DIR_NAMES:
            raise Refused(f"refusing a folder inside a credential or settings folder ({safe_label(part)})")
    return root


# ------------------------------------------------------------- tree scanning

class Report:
    def __init__(self) -> None:
        self.findings: list = []
        self.not_inspected: dict[str, dict] = {}
        self.inspected_files = 0
        self.inspected_bytes = 0

    def skip(self, reason: str, path: str) -> None:
        slot = self.not_inspected.setdefault(reason, {"count": 0, "examples": []})
        slot["count"] += 1
        if len(slot["examples"]) < EXAMPLE_LIMIT:
            slot["examples"].append(safe_label(path, 120))

    def add(self, where: str, kind: str, findings: list, path: str) -> None:
        for f in findings:
            self.findings.append({"where": safe_label(path, 200), "source": where, "kind": kind, **f})


def read_regular_file(path: str, limit: int):
    """Read up to limit+1 bytes of a regular file, never following a symlink.
    Returns (bytes, None) or (None, reason)."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        return None, "unreadable"
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            return None, "not a regular file"
        if st.st_size > limit:
            return None, "over the size cap"
        with os.fdopen(fd, "rb", closefd=False) as fh:
            return fh.read(limit + 1), None
    except OSError:
        return None, "unreadable"
    finally:
        os.close(fd)


def scan_tree(root: Path, rep: Report, max_file: int, max_files: int, max_total: int) -> None:
    files_seen = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        keep = []
        for d in sorted(dirnames):
            full = os.path.join(dirpath, d)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if os.path.islink(full):
                rep.skip("symlink (not followed)", rel)
            elif d in SKIP_DIR_NAMES:
                if d != ".git":
                    rep.skip("folder skipped by name", rel)
            else:
                keep.append(d)
        dirnames[:] = keep
        for fn in sorted(filenames):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            kind = classify_path(rel)
            if kind is None:
                continue
            if os.path.islink(full):
                rep.skip("symlink (not followed)", rel)
                continue
            files_seen += 1
            if files_seen > max_files:
                rep.skip("file count cap reached", rel)
                continue
            if rep.inspected_bytes >= max_total:
                rep.skip("total byte cap reached", rel)
                continue
            raw, why = read_regular_file(full, max_file)
            if raw is None or len(raw) > max_file:
                rep.skip(why or "over the size cap", rel)
                continue
            found = scan_blob(rel, kind, raw)
            if found is None:
                rep.skip("binary or non-UTF-8 file (not read as text)", rel)
                continue
            rep.inspected_files += 1
            rep.inspected_bytes += len(raw)
            rep.add("working tree", kind, found, rel)


# ------------------------------------------------------------ git plumbing

def git_env(tmp: str) -> dict:
    env = {
        "PATH": os.environ.get("PATH", os.defpath),
        "LC_ALL": "C",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_ASKPASS": "false",
        "GIT_PAGER": "cat",
        "GIT_EXTERNAL_DIFF": "",
        "HOME": tmp,
        "XDG_CONFIG_HOME": tmp,
    }
    for k in ("SYSTEMROOT", "TEMP", "TMP"):
        if k in os.environ:
            env[k] = os.environ[k]
    return env


class Git:
    """Read-only git plumbing against one repository, hardened against its own configuration."""

    HARD = [
        "-c", "core.fsmonitor=false", "-c", "core.hooksPath=" + os.devnull,
        "-c", "core.pager=cat", "-c", "core.alternateRefsCommand=",
        "-c", "core.sshCommand=false", "-c", "protocol.allow=never",
        "-c", "diff.external=", "-c", "gc.auto=0", "-c", "core.untrackedCache=false",
        "-c", "core.attributesFile=" + os.devnull, "-c", "core.excludesFile=" + os.devnull,
        "-c", "safe.bareRepository=explicit",
    ]

    def __init__(self, root: Path, tmp: str) -> None:
        git_dir = root / ".git"
        if git_dir.is_symlink():
            raise Refused("the .git entry in the project root is a symlink; it is not read")
        if git_dir.is_file():
            git_dir = self.read_gitfile(git_dir)
        if not git_dir.is_dir() or not (git_dir / "HEAD").is_file():
            raise Refused("no git repository in the project root")
        exe = shutil.which("git")
        if not exe:
            raise Refused("git is not installed, so history cannot be read")
        self.exe = exe
        self.root = root
        self.git_dir = str(git_dir)
        self.env = git_env(tmp)

    @staticmethod
    def read_gitfile(path: Path) -> Path:
        """A linked worktree's .git file: one 'gitdir: <path>' line, read as data."""
        try:
            if path.stat().st_size > 4096:
                raise Refused("the .git file is too large to be a worktree pointer")
            line = path.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            raise Refused("the .git file could not be read")
        if not line.startswith("gitdir:") or "\n" in line:
            raise Refused("the .git file is not a worktree pointer")
        target = Path(line.split(":", 1)[1].strip())
        if not target.is_absolute():
            target = path.parent / target
        return target.resolve()

    def run(self, args: list, stdin: bytes | None = None) -> bytes:
        cmd = [self.exe, "--no-pager", f"--git-dir={self.git_dir}", *self.HARD, *args]
        try:
            proc = subprocess.run(cmd, input=stdin, capture_output=True, env=self.env, cwd=str(self.root),
                                  timeout=GIT_TIMEOUT_SECONDS, shell=False, check=False)
        except subprocess.TimeoutExpired:
            raise Refused("git took too long; history was not read")
        except OSError:
            raise Refused("git could not be started")
        if proc.returncode != 0:
            raise Refused("git could not read this repository (" + safe_label(proc.stderr.decode("utf-8", "replace").strip().splitlines()[-1] if proc.stderr.strip() else "no message", 120) + ")")
        if len(proc.stdout) > MAX_GIT_OUTPUT_BYTES:
            raise Refused("git output was larger than the cap; history was not read")
        return proc.stdout

    def has_commits(self) -> bool:
        try:
            self.run(["rev-parse", "--verify", "--quiet", "HEAD"])
            return True
        except Refused:
            return False


def batch_read(git: Git, specs: list, max_each: int, max_total: int) -> list:
    """Read objects by name. Returns one (bytes or None, reason or None) per spec, in order.

    Sizes are asked first (cat-file --batch-check) so nothing over a cap is ever
    read into memory, and the total is bounded before the contents are requested.
    """
    if not specs:
        return []
    sizes = git.run(["cat-file", "--batch-check"], stdin=("\n".join(specs) + "\n").encode()).decode("utf-8", "replace").splitlines()
    plan: list = []
    total = 0
    for i in range(len(specs)):
        parts = sizes[i].split() if i < len(sizes) else []
        if len(parts) == 3 and parts[1] == "blob" and parts[2].isdigit():
            size = int(parts[2])
            if size > max_each:
                plan.append((None, "over the size cap"))
            elif total + size > max_total:
                plan.append((None, "total byte cap reached"))
            else:
                total += size
                plan.append((size, None))
        elif len(parts) == 2 and parts[1] == "missing":
            plan.append((None, "missing object"))
        else:
            plan.append((None, "not a readable blob"))
    wanted = [specs[i] for i, (size, _) in enumerate(plan) if size is not None]
    out = git.run(["cat-file", "--batch"], stdin=("\n".join(wanted) + "\n").encode()) if wanted else b""
    results: list = []
    pos = 0
    for size, why in plan:
        if size is None:
            results.append((None, why))
            continue
        nl = out.find(b"\n", pos)
        header = out[pos:nl].split() if nl >= 0 else []
        if len(header) != 3 or not header[2].isdigit() or int(header[2]) != size:
            results.append((None, "unreadable"))
            break
        pos = nl + 1
        results.append((out[pos:pos + size], None))
        pos += size + 1
    while len(results) < len(plan):
        results.append((None, "unreadable"))
    return results


def scan_history(git: Git, rep: Report, max_each: int, max_blobs: int, max_total: int, include_source: bool = False) -> None:
    if not git.has_commits():
        return
    listing = git.run(["rev-list", "--objects", "--all"]).decode("utf-8", "replace").splitlines()
    head_paths = set()
    try:
        head_paths = {p for p in git.run(["ls-tree", "-r", "--name-only", "-z", "HEAD"]).decode("utf-8", "replace").split("\0") if p}
    except Refused:
        pass
    picked: list[tuple[str, str, str]] = []
    seen_oids: set = set()
    for line in listing:
        if " " not in line:
            continue
        oid, path = line.split(" ", 1)
        if oid in seen_oids:
            continue
        kind = classify_path(path)
        if kind is None:
            if not include_source:
                continue
            kind = "source"
        seen_oids.add(oid)
        if len(picked) >= max_blobs:
            rep.skip("history blob count cap reached", path)
            continue
        picked.append((oid, path, kind))
    for (oid, path, kind), (body, why) in zip(picked, batch_read(git, [p[0] for p in picked], max_each, max_total)):
        if body is None:
            rep.skip("history: " + (why or "unreadable"), path)
            continue
        found = scan_blob(path, kind, body)
        if found is None:
            rep.skip("history: binary or non-UTF-8 file (not read as text)", path)
            continue
        rep.inspected_files += 1
        rep.inspected_bytes += len(body)
        where = f"history {oid[:10]}" + ("" if path in head_paths else ", not in the current tree")
        rep.add(where, kind, found, path)


def scan_staged(git: Git, rep: Report, max_each: int, max_total: int, include_source: bool = False) -> None:
    base = ["diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR", "--no-ext-diff", "--no-textconv"]
    names = [p for p in git.run(base).decode("utf-8", "replace").split("\0") if p]
    picked = []
    for path in names:
        kind = classify_path(path)
        if kind is None:
            if not include_source:
                continue
            kind = "source"
        if "\n" in path:
            rep.skip("staged path with a newline", path)
            continue
        picked.append((path, kind))
    for (path, kind), (body, why) in zip(picked, batch_read(git, [":" + p[0] for p in picked], max_each, max_total)):
        if body is None:
            rep.skip("staged: " + (why or "unreadable"), path)
            continue
        found = scan_blob(path, kind, body)
        if found is None:
            rep.skip("binary or non-UTF-8 file (not read as text)", path)
            continue
        rep.inspected_files += 1
        rep.inspected_bytes += len(body)
        rep.add("staged", kind, found, path)


# --------------------------------------------------------------------- output

def render_text(rep: Report, root_name: str, shown_min: str) -> str:
    order = SEVERITY_ORDER
    shown = [f for f in rep.findings if order[f["severity"]] <= order[shown_min]]
    shown.sort(key=lambda f: (order[f["severity"]], f["where"], f["source"], f.get("cell") or 0, f["line"] or 0))
    out = []
    if shown:
        out.append(f"Found {len(shown)} likely secret(s) in {safe_label(root_name)}. Values are never shown.")
        out.append("")
        out.append(f"{'sev':6} {'name':26} {'what':40} where")
        for f in shown:
            what = f["label"] + (f" ({f['length']} chars)" if f["length"] else "")
            loc = f["where"]
            if f.get("cell"):
                loc += f" cell {f['cell']} {f['part']} line {f['line']}"
            elif f["line"]:
                loc += f":{f['line']}"
            out.append(f"{f['severity']:6} {f['name'][:26]:26} {what[:40]:40} {loc} [{f['source']}]")
        out.append("")
        out.append("Anything real that was ever shared, committed or pushed is exposed: rotate it first, then clean up.")
    else:
        out.append(f"Nothing found that looks like a credential in {safe_label(root_name)} within the coverage below.")
    out.append("")
    out.append(f"Inspected {rep.inspected_files} file(s), {rep.inspected_bytes} bytes.")
    if rep.not_inspected:
        out.append("Not inspected:")
        for reason, slot in sorted(rep.not_inspected.items()):
            ex = "; ".join(slot["examples"])
            out.append(f"  {reason}: {slot['count']} (e.g. {ex})")
    else:
        out.append("Not inspected: nothing was skipped.")
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="check_secrets.py", description="Find credentials in one project folder and its git history. Never prints a value.")
    ap.add_argument("root", nargs="?", default=".", help="the project root (default: the current folder)")
    ap.add_argument("--history", action="store_true", help="also read every reachable commit through git plumbing")
    ap.add_argument("--staged", action="store_true", help="read the staged copies of files instead of the working tree")
    ap.add_argument("--include-source", action="store_true", help="with --staged or --history, also read every other text file for high-confidence token shapes (names alone are not judged)")
    ap.add_argument("--fail-on", choices=["high", "medium", "low"], default="medium", help="lowest severity that gives exit status 1 (default medium)")
    ap.add_argument("--min-severity", choices=["high", "medium", "low"], default="low", help="lowest severity to show (default low)")
    ap.add_argument("--json", action="store_true", help="print a JSON report (still no values)")
    ap.add_argument("--strict-coverage", action="store_true", help="exit 3 when anything was not inspected")
    ap.add_argument("--max-file-bytes", type=int, default=DEFAULT_MAX_FILE_BYTES)
    ap.add_argument("--max-files", type=int, default=DEFAULT_MAX_FILES)
    ap.add_argument("--max-total-bytes", type=int, default=DEFAULT_MAX_TOTAL_BYTES)
    ap.add_argument("--max-history-blobs", type=int, default=DEFAULT_MAX_HISTORY_BLOBS)
    ap.add_argument("--max-history-bytes", type=int, default=DEFAULT_MAX_HISTORY_BYTES)
    ap.add_argument("--version", action="version", version=VERSION)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        root = refuse_unsafe_root(args.root)
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    rep = Report()
    try:
        with tempfile.TemporaryDirectory(prefix="check-secrets-") as tmp:
            if args.staged:
                scan_staged(Git(root, tmp), rep, args.max_file_bytes, args.max_total_bytes, args.include_source)
            else:
                scan_tree(root, rep, args.max_file_bytes, args.max_files, args.max_total_bytes)
                if args.history:
                    scan_history(Git(root, tmp), rep, args.max_file_bytes, args.max_history_blobs, args.max_history_bytes, args.include_source)
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    if args.json:
        shown = [f for f in rep.findings if SEVERITY_ORDER[f["severity"]] <= SEVERITY_ORDER[args.min_severity]]
        print(json.dumps({"version": VERSION, "root": root.name, "findings": shown,
                          "inspected_files": rep.inspected_files, "inspected_bytes": rep.inspected_bytes,
                          "not_inspected": rep.not_inspected}, indent=2))
    else:
        print(render_text(rep, root.name, args.min_severity))
    limit = SEVERITY_ORDER[args.fail_on]
    if any(SEVERITY_ORDER[f["severity"]] <= limit for f in rep.findings):
        return 1
    if args.strict_coverage and rep.not_inspected:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
