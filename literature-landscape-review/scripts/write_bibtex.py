#!/usr/bin/env python3
"""Write a BibTeX file from verified records, refusing anything that is not a plain reference.

Usage:
  write_bibtex.py RECORDS.json OUT.bib      records are a JSON list of objects
  write_bibtex.py --check FILE.bib          scan an existing file and report what the writer would refuse

The writer is all or nothing: if any record is refused, nothing is written and every refusal
is printed. It refuses:
  * an entry type of preamble, string or comment (a preamble is raw TeX run at compile time);
  * a field outside the allowed list;
  * a value that carries a TeX control sequence that reads or writes files, defines macros or
    changes category codes (input, include, write, newwrite, scantokens, openout, def, catcode,
    csname, and the like), a `^^` caret escape (TeX reads it as another character, such as a
    backslash) or a `\\@` internal name;
  * a value with an unescaped percent sign (it comments out the rest of the line);
  * a value with unbalanced braces, or a line that starts a new @entry;
  * a doi, pmid, pmcid or arXiv id that fails scripts/id_gate.py.
Values are written in braces, with line breaks folded to spaces. Standard library only.
This file is written for Biorouter.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import id_gate  # noqa: E402

ENTRY_TYPES = {"article", "inproceedings", "book", "incollection", "techreport", "phdthesis", "misc", "unpublished"}
REFUSED_TYPES = {"preamble", "string", "comment"}
FIELDS = {
    "title", "author", "year", "journal", "booktitle", "volume", "number", "pages", "doi", "pmid",
    "pmcid", "url", "eprint", "archiveprefix", "publisher", "note", "month", "editor", "series",
    "institution", "school", "howpublished", "abstract",
}
# TeX control sequences that read files, write files, define macros or change how text is read.
CONTROL = re.compile(
    r"\\(input|include|includeonly|write|immediate|openin|openout|read|readline|def|edef|gdef|xdef|let|"
    r"futurelet|catcode|csname|expandafter|newcommand|renewcommand|providecommand|newenvironment|"
    r"usepackage|RequirePackage|documentclass|directlua|special|pdfshellescape|ShellEscape|"
    r"verbatiminput|lstinputlisting|InputIfFileExists|ifx|if|else|fi|newwrite|newread|closeout|closein|"
    r"scantokens|lowercase|uppercase|detokenize|unexpanded|string|number|romannumeral|"
    r"endlinechar|everyeof|input@path|openin|inputlineno)(?![A-Za-z])"
    r"|\\@|\^\^"
)
# A percent sign is a comment unless an odd number of backslashes precede it.
UNESCAPED_PERCENT = re.compile(r"(?<!\\)(?:\\\\)*%")


def _balanced(value: str) -> bool:
    depth = 0
    for ch in value:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def _fold(value: str) -> str:
    value = unicodedata.normalize("NFC", str(value))
    return re.sub(r"\s+", " ", value).strip()


def problems_for(rec: dict) -> list[str]:
    out: list[str] = []
    kind = str(rec.get("type", "article")).lower()
    if kind in REFUSED_TYPES:
        return [f"entry type {kind!r} is refused (it can carry raw TeX)"]
    if kind not in ENTRY_TYPES:
        out.append(f"entry type {kind!r} is not one of {sorted(ENTRY_TYPES)}")
    for key, value in rec.items():
        if key in ("type", "key"):
            continue
        if key not in FIELDS:
            out.append(f"field {key!r} is not allowed")
            continue
        if key == "author" and isinstance(value, list):
            value = " and ".join(str(v) for v in value)
        text = _fold(value)
        if CONTROL.search(text):
            out.append(f"field {key!r} carries a TeX control sequence")
        if not _balanced(text):
            out.append(f"field {key!r} has unbalanced braces")
        if re.search(r"(^|\s)@\w+\s*\{", text):
            out.append(f"field {key!r} contains what looks like a new entry")
        if UNESCAPED_PERCENT.search(text):
            out.append(f"field {key!r} has an unescaped percent sign (it comments out the rest of the line)")
        gate = {"doi": "doi", "pmid": "pmid", "pmcid": "pmcid", "eprint": "arxiv", "url": "url"}.get(key)
        if gate and text:
            try:
                id_gate.check(gate, text)
            except ValueError as exc:
                out.append(f"field {key!r}: {exc}")
    if not rec.get("title"):
        out.append("a record needs a title")
    return out


def make_key(rec: dict, used: set[str]) -> str:
    if rec.get("key") and re.match(r"^[A-Za-z0-9_:\-]{1,60}$", str(rec["key"])):
        base = str(rec["key"])
    else:
        authors = rec.get("author", "")
        first = (authors[0] if isinstance(authors, list) and authors else str(authors)).split(" and ")[0]
        surname = first.split(",")[0].split()[-1] if first.strip() else "anon"
        surname = re.sub(r"[^A-Za-z]", "", unicodedata.normalize("NFKD", surname)) or "anon"
        base = f"{surname}{rec.get('year', 'nd')}"
    key, n = base, 0
    while key in used:
        n += 1
        key = f"{base}{chr(96 + n)}" if n < 27 else f"{base}{n}"
    used.add(key)
    return key


def render(records: list[dict]) -> str:
    used: set[str] = set()
    chunks = []
    for rec in records:
        key = make_key(rec, used)
        lines = [f"@{str(rec.get('type', 'article')).lower()}{{{key},"]
        for field in sorted(k for k in rec if k not in ("type", "key")):
            value = rec[field]
            if field == "author" and isinstance(value, list):
                value = " and ".join(value)
            lines.append(f"  {field} = {{{_fold(value)}}},")
        lines.append("}")
        chunks.append("\n".join(lines))
    return "\n\n".join(chunks) + "\n"


def check_file(path: Path) -> int:
    text = path.read_text(encoding="utf-8", errors="replace")
    bad = 0
    for m in re.finditer(r"(?im)^\s*@(preamble|string|comment)\b", text):
        line = text.count("\n", 0, m.start()) + 1
        print(f"{path}:{line}: @{m.group(1).lower()} entry (refused)")
        bad += 1
    for m in CONTROL.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        what = f"\\{m.group(1)}" if m.group(1) else m.group(0)
        print(f"{path}:{line}: TeX control sequence {what}")
        bad += 1
    if bad:
        print(f"refused: {bad} problem(s)")
        return 1
    print("ok: no preamble, string or comment entries and no file or macro control sequences")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--check"] and len(argv) == 2:
        return check_file(Path(argv[1]))
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    records = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    if not isinstance(records, list):
        print("refused: the records file must hold a JSON list", file=sys.stderr)
        return 1
    failures = []
    for n, rec in enumerate(records, 1):
        if not isinstance(rec, dict):
            failures.append(f"record {n}: not an object")
            continue
        for p in problems_for(rec):
            failures.append(f"record {n} ({str(rec.get('title', ''))[:40]!r}): {p}")
    if failures:
        print("refused, nothing written:")
        for f in failures:
            print("  " + f)
        return 1
    Path(argv[1]).write_text(render(records), encoding="utf-8")
    print(f"wrote {len(records)} entries to {argv[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
