"""Shared helpers for the remote-compute-runs scripts. Standard library only.

Nothing here opens a network connection, and nothing here runs a command that
changes a machine. The other scripts import it by file location.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shlex

HASH_CAP = 200_000_000  # bytes hashed in full; a larger file is recorded by size only

_JOB_ID = re.compile(r"^[0-9]{1,12}(_[0-9]{1,9})?$")
_ALIAS = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._@-]{0,127}$")
_KEY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")
_REMOTE_PATH = re.compile(r"^[A-Za-z0-9._+/-]{1,256}$")

_REDACTIONS = [
    (re.compile(r"(https?://[^\s?\"'<>]+)\?[^\s\"'<>]*"), r"\1?[redacted]"),
    (re.compile(r"(?i)(authorization:\s*(?:bearer|basic)\s+)\S+"), r"\1[redacted]"),
    (re.compile(r"\b(?:ghp|gho|ghs|ghu|github_pat)_[A-Za-z0-9_]{16,}"), "[redacted]"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"), "[redacted]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[redacted]"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), "[redacted]"),
    (re.compile(r"(?i)\b((?:api[_-]?key|token|secret|passw(?:or)?d|passwd)\s*[=:]\s*)\S+"), r"\1[redacted]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "[redacted private key]"),
]


class Refusal(Exception):
    """A request the scripts will not carry out; the message says why."""


def slug(text: str, limit: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:limit].strip("-")
    return s or "job"


def valid_job_id(text: str) -> bool:
    return bool(_JOB_ID.match(str(text)))


def valid_alias(text: str) -> bool:
    return bool(_ALIAS.match(str(text)))


def valid_key(text: str) -> bool:
    return bool(_KEY.match(str(text)))


def valid_remote_path(text: str) -> bool:
    t = str(text)
    if not _REMOTE_PATH.match(t):
        return False
    return ".." not in t.split("/")


def redact(text: str) -> str:
    out = str(text)
    for pattern, repl in _REDACTIONS:
        out = pattern.sub(repl, out)
    return out


def sha256_file(path: str) -> tuple[str | None, int]:
    """Return (hex digest or None when over the cap, size). Raises OSError."""
    size = os.path.getsize(path)
    if size > HASH_CAP:
        return None, size
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest(), size


def inside(root: str, path: str) -> bool:
    """True when path, with links resolved, sits under root."""
    r = os.path.realpath(root)
    p = os.path.realpath(path)
    return p == r or p.startswith(r + os.sep)


def relative_workspace_path(path: str, root: str | None = None) -> str:
    """The path as a clean relative path inside the workspace, or a Refusal."""
    root = root or os.getcwd()
    if os.path.isabs(path):
        raise Refusal(f"{path}: give a path relative to the workspace, not an absolute one")
    norm = os.path.normpath(path)
    if norm.startswith("..") or norm == ".":
        raise Refusal(f"{path}: the path leaves the workspace")
    if not inside(root, os.path.join(root, norm)):
        raise Refusal(f"{path}: the path resolves outside the workspace through a link")
    return norm.replace(os.sep, "/")


def write_private(path: str, text: str, root: str | None = None) -> None:
    """Write text to path as a new 0600 file, then move it into place.

    The temporary file is created exclusively and without following a link, so a
    pre-planted link cannot redirect the write. The final move replaces the
    directory entry itself, never the target of a link. The parent must sit inside
    root (default: the current directory).
    """
    root = root or os.getcwd()
    path = os.path.abspath(path)
    parent = os.path.dirname(path)
    if not inside(root, parent):
        raise Refusal(f"{path}: not inside {root}")
    os.makedirs(parent, mode=0o700, exist_ok=True)
    tmp = os.path.join(parent, f".{os.path.basename(path)}.{secrets.token_hex(6)}.tmp")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(tmp, flags, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def append_line(path: str, line: str, root: str | None = None) -> None:
    """Append one line to a 0600 log without following a link at the final name."""
    root = root or os.getcwd()
    path = os.path.abspath(path)
    parent = os.path.dirname(path)
    if not inside(root, parent):
        raise Refusal(f"{path}: not inside {root}")
    os.makedirs(parent, mode=0o700, exist_ok=True)
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    try:
        os.write(fd, (line.rstrip("\n") + "\n").encode("utf-8"))
    finally:
        os.close(fd)


def read_jsonl(path: str) -> tuple[list[dict], list[str]]:
    """Return (records, problems). A missing file is an empty list, not a problem."""
    records: list[dict] = []
    problems: list[str] = []
    try:
        with open(path, encoding="utf-8") as f:
            for n, raw in enumerate(f, 1):
                if not raw.strip():
                    continue
                try:
                    rec = json.loads(raw)
                except json.JSONDecodeError:
                    problems.append(f"line {n}: not valid JSON")
                    continue
                if not isinstance(rec, dict):
                    problems.append(f"line {n}: not a JSON object")
                    continue
                records.append(rec)
    except FileNotFoundError:
        pass
    return records, problems


def quote(text: str) -> str:
    return shlex.quote(text)


def ssh_prefix(alias: str, ssh_config: str | None = None) -> list[str]:
    """The argv head for a read-only ssh call to a host alias the person named.

    Always BatchMode (never prompts, never sends a password), always the default
    strict host key checking (the option is not set), and the alias is checked so it
    cannot start with a dash or carry shell characters.
    """
    if not valid_alias(alias):
        raise Refusal(f"{alias!r} is not a plain host alias")
    argv = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15"]
    if ssh_config:
        argv += ["-F", ssh_config]
    argv += ["--", alias]
    return argv
