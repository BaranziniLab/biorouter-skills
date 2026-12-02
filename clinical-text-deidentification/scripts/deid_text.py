# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the clinical-text-deidentification skill for Biorouter.
"""
Replaces the personal identifiers in clinical text files with typed placeholders, with
a local script that makes no network calls. The agent runs it and never reads the
files it works on.

  doctor   check the operating-system sandbox and the detector's own tests
  plan     read the files and print counts for each type and each layer; writes nothing
  anon     write a placeholder copy of each file, and with --key-dir a key file that
           lets the person restore the original values later (rehydrate.py)
  measure  measure recall and over-redaction on invented notes

Everything is printed as one JSON object a line: counts, positions (#1, #2) and the names
of files the script wrote. Never a value found, never a text, never an input file's name.

A run reads and writes files only inside an operating-system sandbox with networking
denied (sandbox-exec on macOS, unshare or bubblewrap on Linux); it starts itself again
inside it and refuses unless a connection really fails there. Without a sandbox it
refuses unless the person allows it (--allow-no-os-sandbox).

Fail closed: if any layer cannot run, fails its own test or leaves text unread, if a file
is too large, not UTF-8 text, or already holds a placeholder, or if any output cannot be
created without overwriting something, nothing is written (exit 3 or 2).

Exit codes: 0 finished; 2 refused before any file was processed (arguments, paths,
inputs, limits, the sandbox); 3 a layer failed or an erasure check failed, nothing
written; 4 finished, but a file needs the person's attention (see its flags); 5 an
unexpected error. An error is printed as its type name only.

A finished run is not certified de-identification, not HIPAA de-identification and
never "safe". The person reads the review file or the placeholder copy before it leaves
the institution.
"""

from __future__ import annotations

import socket
import sys


# ---------------------------------------------------------------- no network
# A guard against accidental connections, not a sandbox (the sandbox is below).
def _network_disabled(*_args, **_kwargs):
    raise OSError("network access is disabled in deid_text.py")


for _name in ("create_connection", "getaddrinfo", "gethostbyname",
              "gethostbyname_ex", "gethostbyaddr", "socketpair"):
    setattr(socket, _name, _network_disabled)
for _name in ("connect", "connect_ex", "sendto", "sendmsg", "bind"):
    setattr(socket.socket, _name, _network_disabled)

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import html  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import secrets  # noqa: E402
import stat  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from datetime import date  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth  # noqa: E402
import text_detect as D  # noqa: E402

SCRIPT_VERSION = "1.0.0"
SANDBOX_ENV = "CLINICAL_TEXT_DEID_SANDBOX"
MACOS_PROFILE = "(version 1)(allow default)(deny network*)"
TEST_NET_ADDRESS = ("192.0.2.1", 9)

EXIT_OK, EXIT_REFUSED, EXIT_FAILED, EXIT_REVIEW, EXIT_ERROR = 0, 2, 3, 4, 5
KEY_FORMAT = "ctd-key/1"
SENTINEL_OPEN = "{{CTD-"
PLACEHOLDER_RX = re.compile(r"\{\{CTD-([0-9a-f]{6})-([A-Z]{2,8})-(\d{4})\}\}")
TEXT_SUFFIXES = (".txt", ".md", ".markdown", ".text")
OWN_SUFFIXES = (".ctdkey.json", ".placeholders.txt", ".restored.txt", ".review.html", ".terms.txt")
MAX_FILE_BYTES_DEFAULT = 2 * 1024 * 1024
MAX_FILES = 500
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_TERMS = 10_000

NOT_CERTIFIED = ("Not certified de-identification and not HIPAA de-identification. Names, places and other identifiers "
                 "the detector does not recognise stay in the text. A person reads the output before it leaves the "
                 "institution.")


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=True, sort_keys=False), flush=True)


class Refusal(Exception):
    """Stops the run before any file is written (exit 2)."""


class Failed(Exception):
    """A layer or a check failed; nothing was written (exit 3)."""


# ---------------------------------------------------------------- the OS sandbox

def network_reachable() -> bool:
    import _socket

    s = _socket.socket(_socket.AF_INET, _socket.SOCK_DGRAM)
    try:
        s.connect(TEST_NET_ADDRESS)
        return True
    except OSError:
        return False
    finally:
        s.close()


def _works(cmd: list[str]) -> bool:
    try:
        return subprocess.run(cmd + ["/bin/true"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=20, env={"PATH": "/usr/bin:/bin"}).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def sandbox_prefix() -> tuple[str, list[str]] | None:
    if sys.platform == "darwin" and os.path.isfile("/usr/bin/sandbox-exec"):
        return "macos-sandbox-exec", ["/usr/bin/sandbox-exec", "-p", MACOS_PROFILE]
    if sys.platform.startswith("linux"):
        for path in ("/usr/bin/unshare", "/bin/unshare"):
            if os.path.isfile(path) and _works([path, "--net", "--map-root-user"]):
                return "linux-unshare", [path, "--net", "--map-root-user"]
        path = "/usr/bin/bwrap"
        cmd = [path, "--dev-bind", "/", "/", "--unshare-net", "--die-with-parent"]
        if os.path.isfile(path) and _works(cmd):
            return "linux-bwrap", cmd
    return None


def enter_sandbox(args: argparse.Namespace) -> str:
    """Starts this script again inside the sandbox and exits with its code, or returns the
    name of the sandbox this process already runs in."""
    kind = os.environ.get(SANDBOX_ENV)
    if kind:
        if network_reachable():
            raise Refusal("the sandbox did not deny network access; nothing was processed")
        return kind
    if getattr(args, "allow_no_os_sandbox", False):
        return "none (the person allowed a run without one)"
    pre = sandbox_prefix()
    if pre is None:
        raise Refusal("no operating-system sandbox is available here (sandbox-exec, unshare or bubblewrap); "
                      "the person may allow a run without one with --allow-no-os-sandbox")
    kind, prefix = pre
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/"), SANDBOX_ENV: kind,
           "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"}
    for key in ("BIOROUTER_PATH_ROOT", "TMPDIR"):
        if key in os.environ:
            env[key] = os.environ[key]
    cmd = prefix + [sys.executable, "-I", str(Path(__file__).resolve())] + sys.argv[1:]
    sys.stdout.flush()
    sys.exit(subprocess.run(cmd, env=env).returncode)


# ---------------------------------------------------------------- places a file may and may not be

_SYNC_PARTS = ("dropbox", "onedrive", "google drive", "googledrive", "icloud", "icloud drive", "mobile documents",
               "cloudstorage", "nextcloud", "owncloud", "pcloud", "sharepoint", "syncthing", "sync.com", "tresorit",
               "megasync", "box sync", "box")
_SYNC_PREFIXES = ("box-", "box ", "onedrive-", "onedrive ", "dropbox-", "dropbox ", "googledrive-", "icloud")


def synced_location(path: Path) -> str | None:
    """Why `path` (already resolved) looks like synced storage, or None. On macOS the Desktop
    and Documents folders can be synced to iCloud with no mark in their path, so they count."""
    home = Path(os.path.realpath(os.path.expanduser("~")))
    parts = [p.casefold() for p in path.parts]
    for p in parts:
        if p in _SYNC_PARTS or p.startswith(_SYNC_PREFIXES):
            return "a folder named like synced storage"
    if sys.platform == "darwin":
        for name in ("Desktop", "Documents"):
            base = home / name
            if path == base or base in path.parents:
                return f"~/{name}, which iCloud may sync"
    return None


def _inside(child: Path, parent: Path) -> bool:
    return child == parent or parent in child.parents


def _private_dir_problem(d: Path) -> str | None:
    try:
        st = d.stat()
    except OSError:
        return "does not exist"
    if not stat.S_ISDIR(st.st_mode):
        return "is not a folder"
    if hasattr(os, "geteuid") and st.st_uid != os.geteuid():
        return "belongs to another account"
    if st.st_mode & 0o022:
        return "can be written by others"
    return None


def resolve_folder(arg: str, what: str, create: bool) -> Path:
    p = Path(os.path.abspath(os.path.expanduser(arg)))
    if p.is_symlink():
        raise Refusal(f"the {what} folder is a link")
    if not p.exists():
        if not create:
            raise Refusal(f"the {what} folder does not exist")
        if not p.parent.is_dir():
            raise Refusal(f"the parent of the {what} folder does not exist")
        os.mkdir(p, 0o700)
    real = Path(os.path.realpath(p))
    bad = _private_dir_problem(real)
    if bad:
        raise Refusal(f"the {what} folder {bad}")
    return real


# ---------------------------------------------------------------- inputs

def collect_inputs(inputs: list[str], recursive: bool, max_bytes: int) -> list[Path]:
    """The text files to process, resolved, sorted by path, none of them a link, a key, an
    output of this skill or over the size limit."""
    files: list[Path] = []
    for raw in inputs:
        p = Path(os.path.abspath(os.path.expanduser(raw)))
        if p.is_symlink():
            raise Refusal("an input is a link")
        if p.is_dir():
            it = p.rglob("*") if recursive else p.glob("*")
            for q in sorted(it):
                if q.is_symlink() or not q.is_file():
                    continue
                if q.suffix.casefold() in TEXT_SUFFIXES and not q.name.casefold().endswith(OWN_SUFFIXES):
                    files.append(Path(os.path.realpath(q)))
        elif p.is_file():
            if p.name.casefold().endswith(OWN_SUFFIXES):
                raise Refusal("an input is a key, a placeholder copy, a restored file, a review file or a terms file of this skill")
            if p.suffix.casefold() not in TEXT_SUFFIXES:
                raise Refusal("an input is not a .txt, .md, .markdown or .text file")
            files.append(Path(os.path.realpath(p)))
        else:
            raise Refusal("an input does not exist")
    files = sorted(set(files))
    if not files:
        raise Refusal("no text files were found")
    if len(files) > MAX_FILES:
        raise Refusal(f"more than {MAX_FILES} files; run them in parts")
    total = 0
    for f in files:
        size = f.stat().st_size
        if size > max_bytes:
            raise Refusal(f"a file is larger than the limit of {max_bytes} bytes; nothing is cut, so split it first")
        total += size
    if total > MAX_TOTAL_BYTES:
        raise Refusal("the files together are larger than the total limit")
    return files


def read_text(path: Path) -> str:
    data = path.read_bytes()
    if b"\x00" in data:
        raise Refusal("a file holds NUL bytes, so it is not text")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Refusal("a file is not UTF-8 text; save it as UTF-8 first") from None
    if SENTINEL_OPEN in text or '"format": "ctd-key' in text[:400] or '"format":"ctd-key' in text[:400]:
        raise Refusal("a file already holds a placeholder or is a key; it is not an original")
    return text


def read_terms(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    terms = [t.strip() for t in text.splitlines() if t.strip() and not t.lstrip().startswith("#")]
    if len(terms) > MAX_TERMS:
        raise Refusal("the terms file has too many lines")
    short = [t for t in terms if len(re.sub(r"\W", "", t)) < 3]
    if short:
        raise Refusal("a line of the terms file is shorter than three letters or digits")
    return terms


# ---------------------------------------------------------------- building a placeholder copy

def make_tag() -> str:
    return secrets.token_hex(3)


def build_copy(text: str, spans: list[D.Span], tag: str) -> tuple[str, list[dict], dict[str, int]]:
    """The text with each span replaced by a placeholder, the key entries and the count of
    spans by type. The same exact value of the same type gets the same placeholder."""
    pieces: list[str] = []
    entries: list[dict] = []
    assigned: dict[tuple[str, str], str] = {}
    next_number: dict[str, int] = {}
    by_type: dict[str, int] = {}
    cursor = 0
    for sp in spans:
        kind_name = D.type_of(sp.kind)
        slot = (kind_name, sp.value)
        if slot not in assigned:
            n = next_number.get(kind_name, 0) + 1
            next_number[kind_name] = n
            assigned[slot] = "{{CTD-%s-%s-%04d}}" % (tag, kind_name, n)
            entries.append({"placeholder": assigned[slot], "type": kind_name, "original": sp.value})
        pieces += [text[cursor:sp.start], assigned[slot]]
        cursor = sp.end
        by_type[kind_name] = by_type.get(kind_name, 0) + 1
    pieces.append(text[cursor:])
    return "".join(pieces), entries, by_type


def erasure_check(copy: str, entries: list[dict]) -> int:
    """How many values found are still in the copy as whole words. It checks that the
    replacement worked; it says nothing about identifiers that were not found."""
    bad = 0
    for e in entries:
        v = e["original"]
        if len(re.sub(r"\W", "", v)) < 3:
            continue
        rx = re.compile(r"(?i)(?<![\w])" + r"\s+".join(re.escape(p) for p in v.split()) + r"(?![\w])")
        if rx.search(copy):
            bad += 1
    return bad


def review_html(text: str, spans: list[D.Span], copy: str) -> str:
    """A page for the person's own spot-check: the original with what was found marked, and the
    placeholder copy. Text and attributes are escaped, there is no script, no link, no remote
    resource, and the policy forbids any."""
    parts = []
    last = 0
    for sp in spans:
        parts.append(html.escape(text[last:sp.start]))
        t = D.type_of(sp.kind).lower()
        parts.append(f'<mark class="t-{t}" title="{html.escape(t)}">{html.escape(text[sp.start:sp.end])}</mark>')
        last = sp.end
    parts.append(html.escape(text[last:]))
    css = ("body{font:14px/1.5 system-ui,sans-serif;margin:16px;max-width:1200px}"
           "pre{white-space:pre-wrap;word-break:break-word;background:#f4f4f2;padding:12px;border-radius:6px}"
           "mark{background:#ffd9a8;color:inherit}.row{flex-wrap:wrap;gap:16px;display:flex}"
           ".row>div{flex:1 1 360px;min-width:0}h2{font-size:15px;margin:0 0 6px}"
           "@media(prefers-color-scheme:dark){body{background:#1c1c1a;color:#eee}pre{background:#2a2a27}mark{background:#6b4a1b}}")
    return ("<!DOCTYPE html><!-- written by deid_text.py for the person only -->"
            "<html lang=\"en\"><head><title>Review before sharing</title>"
            "<meta name=\"viewport\" content=\"initial-scale=1,width=device-width\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">"
            "<meta charset=\"utf-8\"><style>" + css + "</style></head><body>"
            "<p><strong>For the person only.</strong> This page holds the original text. It is not certified "
            "de-identification. Read both columns: what is marked was replaced; anything personal that is not "
            "marked is still in the placeholder copy.</p><div class=\"row\"><div><h2>Original, found values marked</h2><pre>"
            + "".join(parts) + "</pre></div><div><h2>Placeholder copy</h2><pre>" + html.escape(copy)
            + "</pre></div></div></body></html>")


# ---------------------------------------------------------------- writing

def _create(path: Path, data: bytes) -> None:
    mode_bits = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, mode_bits, 0o600)
    handle = os.fdopen(fd, "wb")
    try:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    except Exception:
        handle.close()
        try:
            os.unlink(path)
        except OSError:
            pass
        raise
    handle.close()


def _read_back(path: Path, sha: str) -> bool:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest() == sha


# ---------------------------------------------------------------- commands

def _year(args) -> int:
    return args.reference_year or date.today().year


def _common(args):
    files = collect_inputs(args.inputs, args.recursive, args.max_kb * 1024)
    terms_rx = None
    terms_path = None
    if args.terms:
        terms_path = Path(os.path.realpath(os.path.expanduser(args.terms)))
        if not terms_path.is_file():
            raise Refusal("the terms file does not exist")
        if terms_path in files:
            raise Refusal("the terms file is also an input")
        terms_rx = D.term_pattern(read_terms(terms_path))
    return files, terms_rx, terms_path


def _flags(info: dict, by_type: dict[str, int]) -> list[str]:
    flags = []
    if info["invisible"]:
        flags.append("invisible_characters_kept")
    if not by_type.get("PERSON") and info["chars"] > 200:
        flags.append("no_person_found")
    return flags


def cmd_plan(args) -> int:
    files, terms_rx, _ = _common(args)
    year = _year(args)
    D.selftest(year)
    docs = []
    totals: dict[str, int] = {}
    for n, f in enumerate(files, 1):
        text = read_text(f)
        spans, status, info = D.detect(text, year, terms_rx)
        _, _, by_type = build_copy(text, spans, "000000")
        for t, c in by_type.items():
            totals[t] = totals.get(t, 0) + c
        docs.append({"file": f"#{n}", "chars": info["chars"], "windows": info["windows"],
                     "found_by_type": dict(sorted(by_type.items())),
                     "layers": {k: v for k, v in status.items()}, "flags": _flags(info, by_type)})
    emit({"event": "plan", "files": len(files), "documents": docs, "found_by_type": dict(sorted(totals.items())),
          "note": "A coarse screen: counts of what the detector finds, never a measure of what it misses. " + NOT_CERTIFIED})
    return EXIT_OK


def cmd_anon(args) -> int:
    files, terms_rx, terms_path = _common(args)
    year = _year(args)
    out_dir = resolve_folder(args.output_dir, "output", create=True)
    key_dir = resolve_folder(args.key_dir, "key", create=False) if args.key_dir else None
    review_dir = resolve_folder(args.review_dir, "review", create=False) if args.review_dir else None
    roots = [f.parent for f in files]
    for what, d in (("output", out_dir), ("key", key_dir), ("review", review_dir)):
        if d is None:
            continue
        for f in files:
            if _inside(d, f.parent) and d == f.parent:
                raise Refusal(f"the {what} folder is an input folder")
        for r in roots:
            if _inside(d, r) and what != "output" and d == r:
                raise Refusal(f"the {what} folder is an input folder")
    for what, d in (("key", key_dir), ("review", review_dir)):
        if d is None:
            continue
        if d == out_dir or _inside(d, out_dir) or _inside(out_dir, d):
            raise Refusal(f"the {what} folder must be apart from the output folder")
        why = synced_location(d)
        if why:
            raise Refusal(f"the {what} folder is in {why}; choose a local folder")
    if key_dir and review_dir and (key_dir == review_dir):
        raise Refusal("the key and review folders must differ")
    for f in files:
        if _inside(out_dir, f) or any(_inside(f, d) for d in (out_dir, key_dir, review_dir) if d):
            raise Refusal("an input lies inside an output, key or review folder")
    skill_dir = Path(__file__).resolve().parent.parent
    for what, d in (("output", out_dir), ("key", key_dir), ("review", review_dir)):
        if d and (_inside(d, skill_dir)):
            raise Refusal(f"the {what} folder is inside the skill's own folder")
    if terms_path and any(_inside(terms_path, d) for d in (out_dir, key_dir, review_dir) if d):
        raise Refusal("the terms file lies inside an output, key or review folder")

    D.selftest(year)  # a layer that fails its own test stops the run before any file is read
    prepared = []
    for n, f in enumerate(files, 1):
        text = read_text(f)
        spans, status, info = D.detect(text, year, terms_rx)
        tag = make_tag()
        copy, entries, by_type = build_copy(text, spans, tag)
        if erasure_check(copy, entries):
            raise Failed("an erasure check failed: a value found is still in the copy")
        if SENTINEL_OPEN not in copy and spans:
            raise Failed("the copy holds no placeholder though values were found")
        prepared.append((n, f, text, spans, status, info, tag, copy, entries, by_type))

    created: list[Path] = []
    results = []
    flagged = False
    try:
        for n, f, text, spans, status, info, tag, copy, entries, by_type in prepared:
            data = copy.encode("utf-8")
            sha = hashlib.sha256(data).hexdigest()
            base = f"note-{n:04d}-{tag}"
            out_path = out_dir / f"{base}.placeholders.txt"
            _create(out_path, data)
            created.append(out_path)
            if not _read_back(out_path, sha):
                raise Failed("a written file did not read back the same")
            row = {"file": f"#{n}", "output": out_path.name, "chars": info["chars"], "doc_tag": tag,
                   "replaced_by_type": dict(sorted(by_type.items())), "distinct_values": len(entries),
                   "layers": status, "flags": _flags(info, by_type)}
            if key_dir:
                key = {"format": KEY_FORMAT, "doc_tag": tag, "placeholders_sha256": sha,
                       "created": date.today().isoformat(), "entries": entries}
                kp = key_dir / f"{base}.ctdkey.json"
                _create(kp, json.dumps(key, ensure_ascii=False, indent=1).encode("utf-8"))
                created.append(kp)
                row["key"] = kp.name
            if review_dir:
                rp = review_dir / f"{base}.review.html"
                _create(rp, review_html(text, spans, copy).encode("utf-8"))
                created.append(rp)
                row["review"] = rp.name
            flagged = flagged or bool(row["flags"])
            results.append(row)
    except Exception:
        for p in created:
            try:
                os.unlink(p)
            except OSError:
                pass
        raise
    emit({"event": "anon", "files": len(results), "documents": results, "key_written": bool(key_dir),
          "restore_possible": bool(key_dir), "output_in_synced_folder": bool(synced_location(out_dir)),
          "os_sandbox": args._sandbox, "script_version": SCRIPT_VERSION, "note": NOT_CERTIFIED})
    return EXIT_REVIEW if flagged else EXIT_OK


def _start_of(span):
    return span.start


def cover(truth: tuple[int, int], spans: list[D.Span]) -> bool:
    a, b = truth
    pos = a
    for sp in sorted(spans, key=_start_of):
        if sp.end <= pos:
            continue
        if sp.start > pos:
            return False
        pos = max(pos, sp.end)
        if pos >= b:
            return True
    return pos >= b


def run_measure(seed: int, count: int) -> dict:
    """Recall by kind and by bucket on `count` invented notes, and the spans found on invented
    notes with no identifiers at all."""
    year = 2026
    notes = synth.make_notes(seed, count)
    by_bucket: dict[str, list[int]] = {}
    by_kind: dict[str, list[int]] = {}
    chars_found = 0
    for doc in notes:
        spans, _, _ = D.detect(doc.text, year)
        for kind, bucket, a, b in doc.truth:
            ok = int(cover((a, b), spans))
            by_bucket.setdefault(bucket, [0, 0])
            by_kind.setdefault(kind, [0, 0])
            by_bucket[bucket][0] += ok
            by_bucket[bucket][1] += 1
            by_kind[kind][0] += ok
            by_kind[kind][1] += 1
    import random
    rng = random.Random(seed + 1)
    benign_words = 0
    false_spans = 0
    for _ in range(max(10, count // 2)):
        text = synth.make_benign(rng)
        spans, _, _ = D.detect(text, year)
        false_spans += len(spans)
        benign_words += len(text.split())
        chars_found += len("".join(sp.value for sp in spans))
    sets = {}
    for label, lines in (("hand_written_tuned_on", synth.HARD), ("hand_written_held_out", synth.HELDOUT)):
        per: dict[str, list[int]] = {}
        for line in lines:
            doc = synth.parse_marked(line)
            spans, _, _ = D.detect(doc.text, year)
            for kind, _bucket, a_, b_ in doc.truth:
                per.setdefault(kind, [0, 0])
                per[kind][0] += int(cover((a_, b_), spans))
                per[kind][1] += 1
        sets[label] = per
    fmt = lambda d: {k: {"found": v[0], "of": v[1], "recall": round(v[0] / v[1], 3)} for k, v in sorted(d.items())}  # noqa: E731
    total = [sum(v[0] for v in by_kind.values()), sum(v[1] for v in by_kind.values())]
    def whole(per):
        f, n = sum(v[0] for v in per.values()), sum(v[1] for v in per.values())
        return {"found": f, "of": n, "recall": round(f / n, 3), "by_kind": fmt(per)}

    return {"seed": seed, "notes": count, "by_kind": fmt(by_kind), "by_bucket": fmt(by_bucket),
            "hand_written_tuned_on": whole(sets["hand_written_tuned_on"]),
            "hand_written_held_out": whole(sets["hand_written_held_out"]),
            "all_identifiers": {"found": total[0], "of": total[1], "recall": round(total[0] / total[1], 3)},
            "benign_text": {"words": benign_words, "spans_found": false_spans,
                            "spans_per_1000_words": round(1000 * false_spans / max(1, benign_words), 2)}}


def cmd_measure(args) -> int:
    res = run_measure(args.seed, args.notes)
    res["event"] = "measure"
    res["note"] = ("Recall on invented notes written by the skill's author. It is not recall on any real clinical "
                   "text, and the notes are easier than most real ones. " + NOT_CERTIFIED)
    emit(res)
    return EXIT_OK


def cmd_doctor(_args) -> int:
    checks = []
    pre = sandbox_prefix()
    checks.append(("os_sandbox", pre is not None, pre[0] if pre else "none found"))
    try:
        D.selftest(date.today().year)
        checks.append(("layers", True, "every layer found what its own test text holds"))
    except D.LayerFailure as e:
        checks.append(("layers", False, str(e)))
    inside = bool(os.environ.get(SANDBOX_ENV))
    checks.append(("network_denied_here", (not network_reachable()) if inside else True,
                   "checked inside the sandbox" if inside else "checked when a run starts"))
    emit({"event": "doctor", "ok": all(c[1] for c in checks),
          "checks": [{"name": n, "ok": ok, "detail": d} for n, ok, d in checks]})
    return EXIT_OK if all(c[1] for c in checks) else EXIT_FAILED


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="deid_text.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="check the sandbox and the detector's own tests")
    for name in ("plan", "anon"):
        p = sub.add_parser(name)
        p.add_argument("inputs", nargs="+")
        p.add_argument("--recursive", action="store_true")
        p.add_argument("--max-kb", type=int, default=MAX_FILE_BYTES_DEFAULT // 1024)
        p.add_argument("--reference-year", type=int, help="the year ages and old dates are judged against")
        p.add_argument("--terms", help="a file of names or numbers to remove, one a line (the person's)")
        p.add_argument("--allow-no-os-sandbox", action="store_true", help=argparse.SUPPRESS)
        if name == "anon":
            p.add_argument("--output-dir", required=True, help="a new or empty folder, apart from the inputs")
            p.add_argument("--key-dir", help="an existing private folder for key files; without it no key is written")
            p.add_argument("--review-dir", help="an existing private folder for review pages, for the person only")
    m = sub.add_parser("measure")
    m.add_argument("--seed", type=int, default=20261201)
    m.add_argument("--notes", type=int, default=60)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "doctor":
            return cmd_doctor(args)
        if args.command == "measure":
            return cmd_measure(args)
        args._sandbox = enter_sandbox(args)
        return cmd_plan(args) if args.command == "plan" else cmd_anon(args)
    except Refusal as e:
        emit({"event": "refused", "reason": str(e)})
        return EXIT_REFUSED
    except (Failed, D.LayerFailure) as e:
        emit({"event": "failed", "reason": str(e), "written": 0})
        return EXIT_FAILED
    except Exception as err:  # broad on purpose: a message or traceback can carry document text
        emit({"event": "error", "error": type(err).__name__})
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
