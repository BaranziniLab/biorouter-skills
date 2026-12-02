# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the clinical-text-deidentification skill for Biorouter.
"""
Puts the original values back into an analysis written about a placeholder copy, so the
person can read a result in terms of the real record. The agent runs this script and
never reads the restored file, the key or the placeholder copy.

  python3 -I rehydrate.py --analysis FILE --placeholders FILE --key FILE --out-dir DIR

The script is one self-contained file that imports only the standard library, so there is
no module of the skill folder or of the working folder for anything to replace. Start it
by its absolute path with `python3 -I`.

It refuses, and writes nothing, unless all of these hold:
  - the key is the structured format this skill writes, owned by the person, readable by
    nobody else (mode 0600), with every placeholder well formed and carrying its own tag;
  - the placeholder copy is the file the key was made with (its SHA-256 matches);
  - every placeholder in the analysis carries the key's tag, is in the key, and stands in
    the placeholder copy, so a hallucinated or foreign placeholder stops the run;
  - the analysis holds at least one placeholder.

It substitutes only in prose. A placeholder inside a code block or code span, a link or image
target, a bare web address, a reference definition or an HTML tag is left as it is and
counted. Remote images are replaced by a note and a "<" that opens an HTML tag is written
&lt;, so the restored file carries nothing that loads or runs. Whitespace is never consumed
around a placeholder. The result is one plain-text file, 0600, created without overwriting,
in a folder the person names that exists, belongs to them and is apart from the inputs,
the working folder, any git work tree, synced storage and the skill's own folder.

Printed: counts only, never a path, a value or a text. Exit codes: 0 restored with nothing
left over; 2 refused before anything was read or written (arguments, paths, folders);
3 the pairing check failed, nothing written; 4 restored, with placeholders left as they
were or near misses that were not restored; 5 an unexpected error (its type name only).

A restored analysis can be wrong in ways the placeholders hide: a model that swaps two
placeholders states one person's facts about another. The person checks the restored file
against the source before using it.
"""

from __future__ import annotations

import socket
import sys


def _network_disabled(*_args, **_kwargs):
    raise OSError("network access is disabled in rehydrate.py")


for _name in ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr", "socketpair"):
    setattr(socket, _name, _network_disabled)
for _name in ("connect", "connect_ex", "sendto", "sendmsg", "bind"):
    setattr(socket.socket, _name, _network_disabled)

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import stat  # noqa: E402
from pathlib import Path  # noqa: E402

KEY_FORMAT = "ctd-key/1"
EXIT_OK, EXIT_REFUSED, EXIT_PAIRING, EXIT_LEFTOVER, EXIT_ERROR = 0, 2, 3, 4, 5
# The same grammar deid_text.py writes. tests check the two spellings agree.
PLACEHOLDER = re.compile(r"\{\{CTD-([0-9a-f]{6})-([A-Z]{2,8})-(\d{4})\}\}")
# Anything that looks like a mangled placeholder: counted, never restored.
NEAR_MISS = re.compile(r"(?i)\{\{?\s*CTD[\s_\-]*[0-9a-f]{6}[\s_\-]*[A-Z]{2,8}[\s_\-]*\d{4}\s*\}?\}?"
                       r"|\bCTD[_\-][0-9a-f]{6}[_\-][A-Z]{2,8}[_\-]\d{4}\b")
MAX_KEY_BYTES = 32 * 1024 * 1024
MAX_TEXT_BYTES = 16 * 1024 * 1024
OWN_SUFFIXES = (".ctdkey.json", ".placeholders.txt", ".restored.txt", ".review.html", ".terms.txt")

CHECK_REMINDER = ("Not certified. Check the restored text against the source before any use: a model can swap two "
                  "placeholders and state one person's facts about another.")

_SYNC_PARTS = ("dropbox", "onedrive", "google drive", "googledrive", "icloud", "icloud drive", "mobile documents",
               "cloudstorage", "nextcloud", "owncloud", "pcloud", "sharepoint", "syncthing", "sync.com", "tresorit",
               "megasync", "box sync", "box")
_SYNC_PREFIXES = ("box-", "box ", "onedrive-", "onedrive ", "dropbox-", "dropbox ", "googledrive-", "icloud")


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=True), flush=True)


class Refusal(Exception):
    pass


class PairingFailure(Exception):
    pass


def _inside(child: Path, parent: Path) -> bool:
    return child == parent or parent in child.parents


def synced_location(path: Path) -> bool:
    home = Path(os.path.realpath(os.path.expanduser("~")))
    for p in (x.casefold() for x in path.parts):
        if p in _SYNC_PARTS or p.startswith(_SYNC_PREFIXES):
            return True
    if sys.platform == "darwin":
        for name in ("Desktop", "Documents"):
            base = home / name
            if _inside(path, base):
                return True
    return False


def in_git_work_tree(path: Path) -> bool:
    return any((p / ".git").exists() for p in (path, *path.parents))


def read_file(arg: str, what: str, limit: int) -> tuple[Path, bytes]:
    p = Path(os.path.abspath(os.path.expanduser(arg)))
    if p.is_symlink():
        raise Refusal(f"the {what} is a link")
    if not p.is_file():
        raise Refusal(f"the {what} does not exist")
    real = Path(os.path.realpath(p))
    if real.stat().st_size > limit:
        raise Refusal(f"the {what} is too large")
    fd = os.open(real, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        return real, f.read()


def load_key(arg: str) -> tuple[Path, dict]:
    p = Path(os.path.abspath(os.path.expanduser(arg)))
    if p.is_symlink() or not p.is_file():
        raise Refusal("the key is missing or a link")
    st = os.stat(p)
    if hasattr(os, "geteuid") and st.st_uid != os.geteuid():
        raise Refusal("the key belongs to another account")
    if st.st_mode & 0o077:
        raise Refusal("the key can be read by others; it must be mode 0600")
    real, data = read_file(arg, "key", MAX_KEY_BYTES)
    try:
        key = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise Refusal("the key is not a key file of this skill") from None
    if not isinstance(key, dict) or set(key) != {"format", "doc_tag", "placeholders_sha256", "created", "entries"} \
            or key["format"] != KEY_FORMAT:
        raise Refusal("the key is not a key file of this skill")
    tag = key["doc_tag"]
    if not (isinstance(tag, str) and re.fullmatch(r"[0-9a-f]{6}", tag)):
        raise Refusal("the key has no valid document tag")
    if not (isinstance(key["placeholders_sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", key["placeholders_sha256"])):
        raise Refusal("the key has no valid digest")
    if not isinstance(key["entries"], list):
        raise Refusal("the key has no entries list")
    seen = set()
    for e in key["entries"]:
        if not isinstance(e, dict) or set(e) != {"placeholder", "type", "original"}:
            raise Refusal("a key entry has the wrong fields")
        ph, typ, orig = e["placeholder"], e["type"], e["original"]
        if not all(isinstance(x, str) for x in (ph, typ, orig)) or not orig:
            raise Refusal("a key entry has a field that is not text")
        m = PLACEHOLDER.fullmatch(ph)
        if not m or m.group(1) != tag or m.group(2) != typ:
            raise Refusal("a key entry has a placeholder that does not fit its tag or type")
        if "{{CTD-" in orig:
            raise Refusal("a key entry holds a placeholder as its value")
        if ph in seen:
            raise Refusal("a key entry repeats a placeholder")
        seen.add(ph)
    return real, key


# ---------------------------------------------------------------- where a placeholder may be replaced

_FENCE = re.compile(r"(?ms)^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]{0,3}\1[`~]*[ \t]*$|\Z)")
_INLINE_CODE = re.compile(r"(`+)(?!`).+?(?<!`)\1(?!`)", re.S)
_IMAGE = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]*)[^)]*\)")
_PROTECTED = [
    re.compile(r"\]\([^)\n]*\)"),                              # a link or image target
    re.compile(r"(?m)^[ \t]{0,3}\[[^\]\n]+\]:[ \t]*\S+.*$"),    # a reference definition
    re.compile(r"(?i)(?:https?://|ftp://|www\.|mailto:|data:)[^\s<>)\]]*"),  # a web address
    re.compile(r"</?[A-Za-z][^>\n]*>"),                        # an HTML tag
]


def _segments(text: str) -> list[tuple[bool, str]]:
    """(is_code, text) pieces: fenced blocks and inline code spans are code."""
    spans = [(m.start(), m.end()) for m in _FENCE.finditer(text)]
    out: list[tuple[bool, str]] = []
    pos = 0
    for a, b in spans:
        out += _prose_and_inline(text[pos:a])
        out.append((True, text[a:b]))
        pos = b
    out += _prose_and_inline(text[pos:])
    return out


def _prose_and_inline(chunk: str) -> list[tuple[bool, str]]:
    out: list[tuple[bool, str]] = []
    pos = 0
    for m in _INLINE_CODE.finditer(chunk):
        out.append((False, chunk[pos:m.start()]))
        out.append((True, m.group(0)))
        pos = m.end()
    out.append((False, chunk[pos:]))
    return [s for s in out if s[1]]


def _escape_html(text: str, counts: dict) -> str:
    """A "<" that opens an HTML tag, a closing tag, a comment or a declaration is written &lt;."""
    counts["html_escaped"] += len(re.findall(r"<(?=[A-Za-z/!?])", text))
    return re.sub(r"<(?=[A-Za-z/!?])", "&lt;", text)


def restore(text: str, key: dict) -> tuple[str, dict]:
    """The text with each placeholder in prose replaced by its original, and counts."""
    table = {row["placeholder"]: row["original"] for row in key["entries"]}
    counts = {"restored": 0, "left_in_code_or_link": 0, "html_escaped": 0, "images_removed": 0}
    used: set[str] = set()
    out: list[str] = []

    for is_code, seg in _segments(text):
        if is_code:
            counts["left_in_code_or_link"] += len(PLACEHOLDER.findall(seg))
            out.append(seg)
            continue
        n_img = len(_IMAGE.findall(seg))
        seg = _IMAGE.sub(lambda m: "[image not loaded: " + m.group(1) + "]", seg)
        counts["images_removed"] += n_img
        # mark the protected regions first, on the text as written, then replace only outside them
        mask = [False] * len(seg)
        for rx in _PROTECTED:
            for m in rx.finditer(seg):
                for i in range(m.start(), m.end()):
                    mask[i] = True
        pieces: list[str] = []
        pos = 0
        for m in PLACEHOLDER.finditer(seg):
            pieces.append(_escape_html(seg[pos:m.start()], counts))
            if any(mask[m.start():m.end()]):
                counts["left_in_code_or_link"] += 1
                pieces.append(m.group(0))
            else:
                pieces.append(_escape_html(table[m.group(0)], counts))
                counts["restored"] += 1
                used.add(m.group(0))
            pos = m.end()
        pieces.append(_escape_html(seg[pos:], counts))
        out.append("".join(pieces))
    counts["distinct_restored"] = len(used)
    counts["key_entries_not_used"] = len(table) - len(used)
    return "".join(out), counts


def check_out_dir(arg: str, inputs: list[Path]) -> Path:
    p = Path(os.path.abspath(os.path.expanduser(arg)))
    if p.is_symlink() or not p.is_dir():
        raise Refusal("the output folder does not exist or is a link")
    real = Path(os.path.realpath(p))
    st = real.stat()
    if hasattr(os, "geteuid") and st.st_uid != os.geteuid():
        raise Refusal("the output folder belongs to another account")
    if st.st_mode & 0o022:
        raise Refusal("the output folder can be written by others")
    for f in inputs:
        if real == f.parent:
            raise Refusal("the output folder holds an input")
    cwd = Path(os.path.realpath(os.getcwd()))
    home = Path(os.path.realpath(os.path.expanduser("~")))
    if cwd not in (home, Path(cwd.anchor)) and _inside(real, cwd):
        raise Refusal("the output folder is inside the working folder")
    skill = Path(__file__).resolve().parent.parent
    if _inside(real, skill):
        raise Refusal("the output folder is inside the skill's own folder")
    if synced_location(real):
        raise Refusal("the output folder looks like synced storage")
    if in_git_work_tree(real):
        raise Refusal("the output folder is inside a git work tree")
    return real


def run(args) -> int:
    ana_path, ana_bytes = read_file(args.analysis, "analysis", MAX_TEXT_BYTES)
    ph_path, ph_bytes = read_file(args.placeholders, "placeholder copy", MAX_TEXT_BYTES)
    key_path, key = load_key(args.key)
    inputs = [ana_path, ph_path, key_path]
    if len(set(inputs)) != 3:
        raise Refusal("two inputs are the same file")
    out_dir = check_out_dir(args.out_dir, inputs)
    try:
        analysis = ana_bytes.decode("utf-8")
        copy = ph_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise Refusal("an input is not UTF-8 text") from None
    if b"\x00" in ana_bytes:
        raise Refusal("the analysis is not text")

    if hashlib.sha256(ph_bytes).hexdigest() != key["placeholders_sha256"]:
        raise PairingFailure("the placeholder copy is not the file this key was made with")
    tag = key["doc_tag"]
    known = {e["placeholder"] for e in key["entries"]}
    in_copy = set(PLACEHOLDER.findall(copy))
    in_copy_full = {f"{{{{CTD-{a}-{b}-{c}}}}}" for a, b, c in in_copy}
    if not known >= in_copy_full:
        raise PairingFailure("the placeholder copy holds a placeholder the key does not")
    found = [m for m in PLACEHOLDER.finditer(analysis)]
    if not found:
        emit({"event": "nothing_to_restore", "restored": 0, "written": 0, "note": CHECK_REMINDER})
        return EXIT_LEFTOVER
    for m in found:
        if m.group(1) != tag:
            raise PairingFailure("the analysis holds a placeholder of another document")
        if m.group(0) not in known:
            raise PairingFailure("the analysis holds a placeholder the key does not have")
        if m.group(0) not in in_copy_full:
            raise PairingFailure("the analysis holds a placeholder the placeholder copy does not have")

    restored, counts = restore(analysis, key)
    strict_spans = [(m.start(), m.end()) for m in PLACEHOLDER.finditer(analysis)]
    near = sum(1 for m in NEAR_MISS.finditer(analysis)
               if not any(a <= m.start() and m.end() <= b for a, b in strict_spans))
    out_path = out_dir / f"restored-{tag}.restored.txt"
    mode_bits = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(out_path, mode_bits, 0o600)
    except FileExistsError:
        raise Refusal("the output file already exists; nothing is overwritten") from None
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(restored.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
    except Exception:
        try:
            os.unlink(out_path)
        except OSError:
            pass
        raise
    if out_path.stat().st_mode & 0o177:
        os.chmod(out_path, 0o600)
    left = counts["left_in_code_or_link"]
    emit({"event": "restored", "output": out_path.name, "doc_tag": tag, **counts, "near_misses_not_restored": near,
          "written": 1, "note": CHECK_REMINDER})
    return EXIT_LEFTOVER if (left or near or counts["images_removed"]) else EXIT_OK


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="rehydrate.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--analysis", required=True)
    ap.add_argument("--placeholders", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args(argv)
    try:
        return run(args)
    except Refusal as e:
        emit({"event": "refused", "reason": str(e), "written": 0})
        return EXIT_REFUSED
    except PairingFailure as e:
        emit({"event": "pairing_failed", "reason": str(e), "written": 0})
        return EXIT_PAIRING
    except Exception as err:  # broad on purpose: a message can carry a path or a value
        emit({"event": "error", "error": type(err).__name__})
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
