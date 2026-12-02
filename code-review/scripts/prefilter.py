#!/usr/bin/env python3
"""A cheap first look for the security pass of the code-review skill.

Usage:
    python3 -I prefilter.py PATH [PATH ...] [--json] [--show-snippets]
                            [--max-bytes N] [--seconds N] [--max-line N]
    some-command | python3 -I prefilter.py - --kind py

It reads text files (it never runs them), tests each line against the bounded
regular expressions in prefilter-rules.json and prints the places an
investigator should look at first. The result is a list of candidates, never a
verdict: a file with no candidate is not shown to be safe, and a candidate is
not shown to be a vulnerability.

What it does not do, on purpose:
  * It never opens a data file, a database, a credential file or a key. Those
    are listed as skipped, by path only (see SKIPPED_NAMES and DATA_EXTENSIONS).
  * It never prints the text of a line unless --show-snippets is given, and
    never for a rule marked "mask" (secret shapes). A location is enough to go
    and read the line.
  * It never follows a symbolic link out of the folder it was given.
  * It reads rules only from the file beside it, so a reviewed repository
    cannot change what the check looks for.

Everything it could not check is counted and reported: a file that was too
large, binary, unreadable, a line that was too long, a file that ran out of
time. "Nothing found" is only worth anything when "not checked" is zero, and
the exit code says so.

Exit codes: 0 read at least one file and everything asked for, no candidate;
1 at least one candidate; 2 usage error or unreadable rules file; 3 no
candidate, but something was not checked: a limit was hit, a dependency or
environment folder (node_modules, venv, renv and the like) was left unread,
a path the caller named was skipped (a credential file, a data file, a symbolic
link), or no file was read at all. Every folder left out is listed as
skipped.

Standard library only; Python 3.8 or later.
"""
import argparse
import json
import os
import re
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(SCRIPT_DIR, "prefilter-rules.json")

MAX_RULES_BYTES = 200000
MAX_CANDIDATES_PER_RULE_PER_FILE = 20
MAX_CANDIDATES_TOTAL = 500
SNIPPET_CHARS = 120

KIND_BY_EXTENSION = {
    ".py": "py", ".pyi": "py",
    ".js": "js", ".jsx": "js", ".ts": "js", ".tsx": "js", ".mjs": "js", ".cjs": "js",
    ".mts": "js", ".cts": "js", ".vue": "js", ".svelte": "js",
    ".r": "r", ".rmd": "r", ".qmd": "r",
    ".sh": "sh", ".bash": "sh", ".zsh": "sh", ".ksh": "sh",
    ".yml": "yaml", ".yaml": "yaml",
    ".md": "md", ".mdx": "md", ".rst": "md", ".txt": "md",
    ".json": "json", ".toml": "json", ".cfg": "json", ".ini": "json",
}
KIND_BY_NAME = {"makefile": "sh", "dockerfile": "sh", "jenkinsfile": "text"}
ALL_KINDS = ("py", "js", "r", "sh", "yaml", "md", "json", "text")

# Never opened. The list is of names and extensions a person would not want a
# model to read: data, databases, uploads, credentials, keys.
DATA_EXTENSIONS = frozenset((
    ".csv", ".tsv", ".parquet", ".feather", ".arrow", ".h5", ".hdf5", ".rds", ".rdata", ".rda",
    ".xlsx", ".xls", ".sav", ".dta", ".sas7bdat", ".vcf", ".bam", ".cram", ".fastq", ".fq",
    ".fasta", ".fa", ".dcm", ".nii", ".gz", ".zip", ".tar", ".tgz", ".bz2", ".xz", ".7z",
    ".sqlite", ".sqlite3", ".db", ".mdb", ".pkl", ".pickle", ".npy", ".npz", ".pt", ".pth",
    ".onnx", ".safetensors", ".ckpt", ".png", ".jpg", ".jpeg", ".gif", ".tif", ".tiff",
    ".pdf", ".docx", ".pptx", ".mp4", ".mov", ".wav", ".mp3", ".log", ".ipynb",
))
CREDENTIAL_EXTENSIONS = frozenset((".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".tfstate", ".kdbx", ".ppk"))
CREDENTIAL_NAME_PATTERN = re.compile(
    r"^(?:\.env(?:\..*)?|\.netrc|\.npmrc|\.pypirc|\.git-credentials|credentials(?:\..*)?|secrets?(?:\..*)?"
    r"|kubeconfig|id_(?:rsa|dsa|ecdsa|ed25519)(?:\.pub)?|.*\.tfstate(?:\.backup)?)$",
    re.IGNORECASE,
)
SKIPPED_DIRECTORIES = frozenset((".git", "node_modules", "__pycache__", ".venv", "venv", "renv", ".tox", ".mypy_cache"))
# Folders that can hold executable source. A run that left one unread cannot
# say "read everything", so it exits 3. The others (version-control data and
# caches) are listed as skipped but do not change the exit code.
CODE_BEARING_SKIPPED = frozenset(("node_modules", ".venv", "venv", "renv", ".tox"))
FOLDER_NOT_READ = "folder not read (dependency, environment, version-control or cache folder)"

FLAG_BITS = {"i": re.IGNORECASE}


def load_rules(path=RULES_PATH):
    """Read and compile the rules. Raises ValueError with a plain reason."""
    try:
        size = os.path.getsize(path)
        if size > MAX_RULES_BYTES:
            raise ValueError("rules file is larger than %d bytes" % MAX_RULES_BYTES)
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("cannot read rules: %s" % exc)
    rules = data.get("rules") if isinstance(data, dict) else None
    if not isinstance(rules, list) or not rules:
        raise ValueError("rules file has no rules list")
    compiled = []
    seen = set()
    for index, raw in enumerate(rules):
        if not isinstance(raw, dict):
            raise ValueError("rule %d is not an object" % index)
        rid = raw.get("id")
        pattern = raw.get("pattern")
        kinds = raw.get("kinds")
        if not isinstance(rid, str) or not rid or rid in seen:
            raise ValueError("rule %d has a missing or repeated id" % index)
        seen.add(rid)
        if not isinstance(pattern, str) or not pattern or len(pattern) > 1500:
            raise ValueError("rule %s has no usable pattern" % rid)
        if not isinstance(kinds, list) or not kinds or any(k != "*" and k not in ALL_KINDS for k in kinds):
            raise ValueError("rule %s has bad kinds" % rid)
        flags = 0
        for letter in str(raw.get("flags", "")):
            if letter not in FLAG_BITS:
                raise ValueError("rule %s has an unknown flag %r" % (rid, letter))
            flags |= FLAG_BITS[letter]
        try:
            regex = re.compile(pattern, flags)
        except re.error as exc:
            raise ValueError("rule %s does not compile: %s" % (rid, exc))
        compiled.append({
            "id": rid,
            "kinds": kinds,
            "regex": regex,
            "mask": bool(raw.get("mask", False)),
            "title": str(raw.get("title", "")),
            "check": str(raw.get("check", "")),
        })
    return compiled


def kind_of(path):
    name = os.path.basename(path).lower()
    if name in KIND_BY_NAME:
        return KIND_BY_NAME[name]
    return KIND_BY_EXTENSION.get(os.path.splitext(name)[1], "text")


def skip_reason(path):
    """Why a file is not opened, or None. Decided from the name alone."""
    name = os.path.basename(path)
    ext = os.path.splitext(name)[1].lower()
    if CREDENTIAL_NAME_PATTERN.match(name) or ext in CREDENTIAL_EXTENSIONS:
        return "credential file, not opened"
    if ext == ".ipynb":
        return "notebook, not opened: pass its source cells through notebook_source.py"
    if ext in DATA_EXTENSIONS:
        return "data or binary file, not opened"
    return None


def walk(paths):
    """Yield (path, skip_reason_or_None) for each file named or found.

    A folder that is left out is yielded too, with a reason, so it is counted
    and shown instead of vanishing from the result.
    """
    for given in paths:
        if os.path.islink(given):
            yield given, "symbolic link, not followed"
            continue
        if os.path.isdir(given):
            for root, dirs, files in os.walk(given, followlinks=False):
                kept = []
                for d in sorted(dirs):
                    full_dir = os.path.join(root, d)
                    if os.path.islink(full_dir):
                        yield full_dir, "symbolic link, not followed"
                    elif d in SKIPPED_DIRECTORIES:
                        yield full_dir, FOLDER_NOT_READ + (": may hold code" if d in CODE_BEARING_SKIPPED else "")
                    else:
                        kept.append(d)
                dirs[:] = kept
                for name in sorted(files):
                    full = os.path.join(root, name)
                    if os.path.islink(full):
                        yield full, "symbolic link, not followed"
                    else:
                        yield full, skip_reason(full)
        else:
            yield given, skip_reason(given)


def read_text(path, max_bytes):
    """Return (text, truncated) or raise OSError. Binary files give text None."""
    with open(path, "rb") as handle:
        raw = handle.read(max_bytes + 1)
    truncated = len(raw) > max_bytes
    if truncated:
        raw = raw[:max_bytes]
    if b"\x00" in raw[:8192]:
        return None, truncated
    return raw.decode("utf-8", errors="replace"), truncated


def scan_text(text, kind, rules, max_line, deadline, label):
    """Scan one file's text. Returns (candidates, notes) where notes lists what was not checked."""
    candidates = []
    notes = []
    per_rule = {}
    long_lines = 0
    applicable = [r for r in rules if "*" in r["kinds"] or kind in r["kinds"]]
    if text.startswith("﻿"):
        text = text[1:]
    for number, line in enumerate(text.split("\n"), 1):
        if number % 200 == 0 and time.monotonic() > deadline:
            notes.append("ran out of time at line %d; the rest was not checked" % number)
            break
        if len(line) > max_line:
            long_lines += 1
            continue
        if not line.strip():
            continue
        for rule in applicable:
            if rule["regex"].search(line) is None:
                continue
            count = per_rule.get(rule["id"], 0)
            per_rule[rule["id"]] = count + 1
            if count >= MAX_CANDIDATES_PER_RULE_PER_FILE:
                continue
            candidates.append({
                "rule": rule["id"], "file": label, "line": number, "title": rule["title"],
                "check": rule["check"], "mask": rule["mask"],
                "snippet": None if rule["mask"] else line.strip()[:SNIPPET_CHARS],
            })
    for rid, count in sorted(per_rule.items()):
        if count > MAX_CANDIDATES_PER_RULE_PER_FILE:
            notes.append("%s matched %d lines; only the first %d are listed" % (rid, count, MAX_CANDIDATES_PER_RULE_PER_FILE))
    if long_lines:
        notes.append("%d line(s) longer than %d characters were not checked" % (long_lines, max_line))
    return candidates, notes


def run(paths, rules, kind_override=None, max_bytes=1000000, seconds=5.0, max_line=2000):
    result = {"files_read": 0, "candidates": [], "not_checked": [], "skipped": []}
    named = set(paths)
    for path, reason in walk(paths):
        if reason:
            if path in named:
                result["named_skipped"] = result.get("named_skipped", 0) + 1
            result["skipped"].append({"file": path, "reason": reason})
            continue
        try:
            text, truncated = read_text(path, max_bytes)
        except OSError as exc:
            result["not_checked"].append({"file": path, "reason": "unreadable: %s" % exc.__class__.__name__})
            continue
        if text is None:
            result["skipped"].append({"file": path, "reason": "binary file, not opened"})
            continue
        found, notes = scan_text(text, kind_override or kind_of(path), rules, max_line, time.monotonic() + seconds, path)
        result["files_read"] += 1
        result["candidates"].extend(found)
        if truncated:
            notes.append("only the first %d bytes were read" % max_bytes)
        for note in notes:
            result["not_checked"].append({"file": path, "reason": note})
    return result


def run_stdin(rules, kind, max_bytes, seconds, max_line):
    raw = sys.stdin.buffer.read(max_bytes + 1)
    result = {"files_read": 1, "candidates": [], "not_checked": [], "skipped": []}
    truncated = len(raw) > max_bytes
    text = raw[:max_bytes].decode("utf-8", errors="replace")
    found, notes = scan_text(text, kind, rules, max_line, time.monotonic() + seconds, "<stdin>")
    result["candidates"].extend(found)
    if truncated:
        notes.append("only the first %d bytes were read" % max_bytes)
    for note in notes:
        result["not_checked"].append({"file": "<stdin>", "reason": note})
    return result


def exit_code(result):
    if result["candidates"]:
        return 1
    if result["not_checked"]:
        return 3
    if any(item["reason"].endswith(": may hold code") for item in result["skipped"]):
        return 3
    if result.get("named_skipped") or (result["files_read"] == 0 and result["skipped"]):
        return 3
    return 0


def render_text(result, show_snippets):
    lines = []
    total = len(result["candidates"])
    shown = result["candidates"][:MAX_CANDIDATES_TOTAL]
    lines.append("prefilter: %d file(s) read, %d candidate(s), %d thing(s) not checked, %d skipped"
                 % (result["files_read"], total, len(result["not_checked"]), len(result["skipped"])))
    for c in shown:
        lines.append("CANDIDATE %s %s:%d  %s" % (c["rule"], c["file"], c["line"], c["title"]))
        lines.append("    check: %s" % c["check"])
        if show_snippets and c["snippet"] is not None:
            lines.append("    line:  %s" % c["snippet"])
    if total > len(shown):
        lines.append("(%d more candidate(s) not listed)" % (total - len(shown)))
    for n in result["not_checked"]:
        lines.append("NOT CHECKED %s: %s" % (n["file"], n["reason"]))
    for s in result["skipped"]:
        lines.append("SKIPPED %s: %s" % (s["file"], s["reason"]))
    lines.append("A candidate is a place to look, not a verdict. No candidate is not evidence that the code is safe,"
                 " and anything listed as not checked or skipped was not looked at.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Cheap first look for the code-review security pass.")
    parser.add_argument("paths", nargs="+", help="files or folders to read, or - for standard input")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument("--show-snippets", action="store_true", help="print each matching line (never for secret shapes)")
    parser.add_argument("--kind", choices=ALL_KINDS, help="the kind of text on standard input")
    parser.add_argument("--max-bytes", type=int, default=1000000, help="bytes read from each file (default 1000000)")
    parser.add_argument("--seconds", type=float, default=5.0, help="time allowed for each file (default 5)")
    parser.add_argument("--max-line", type=int, default=2000, help="longest line checked (default 2000)")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code not in (0, None) else 0
    if args.max_bytes < 1 or args.seconds <= 0 or args.max_line < 1:
        print("prefilter: limits must be positive", file=sys.stderr)
        return 2
    try:
        rules = load_rules()
    except ValueError as exc:
        print("prefilter: %s" % exc, file=sys.stderr)
        return 2
    if "-" in args.paths:
        if len(args.paths) != 1 or not args.kind:
            print("prefilter: standard input takes `-` alone and needs --kind", file=sys.stderr)
            return 2
        result = run_stdin(rules, args.kind, args.max_bytes, args.seconds, args.max_line)
    else:
        result = run(args.paths, rules, None, args.max_bytes, args.seconds, args.max_line)
    if args.json:
        printable = dict(result)
        if not args.show_snippets:
            printable["candidates"] = [dict(c, snippet=None) for c in result["candidates"]]
        print(json.dumps(printable, indent=1))
    else:
        print(render_text(result, args.show_snippets))
    return exit_code(result)


if __name__ == "__main__":
    sys.exit(main())
