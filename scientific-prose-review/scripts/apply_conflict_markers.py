#!/usr/bin/env python3
"""Turn a review report's Original / Recommended pairs into git conflict markers.

Stdlib only. It reads a report (any Markdown file in which each suggested edit
has an "**Original:**" line and a "**Recommended:**" line) and a source file,
and writes the source with each edit wrapped as

    <<<<<<< original
    the lines as they are
    =======
    the same lines with the recommended text in place
    >>>>>>> proposed

so the author can accept or reject each edit in an editor's merge view, or
with git. By default the result goes to a COPY next to the source. It changes
the source file itself only with --in-place, and only when the file is inside
a git work tree and has no uncommitted changes, so git can restore it.

Adapted from the pseudo-merge skill in christopherkenny/skills (SKILL.md),
MIT licence, Copyright (c) 2026 Christopher T. Kenny, at commit 46829385.
Changes for Biorouter: the procedure is a deterministic script instead of
prose; markers always start at the beginning of a line (an edit in the middle
of a line wraps the whole line); the result goes to a copy unless the tree is
clean; matching is exact or whitespace-normalised, never fuzzy; fenced code,
math display blocks and LaTeX or HTML comments are never edited; a source
that already holds conflict markers is refused. See LICENSE-UPSTREAM.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

OUR = "<<<<<<< original"
MID = "======="
THEIR = ">>>>>>> proposed"
MARKER_LINE = re.compile(r"^(<<<<<<<|=======|>>>>>>>)( |$)", re.M)

LABEL_RE = re.compile(
    r"^[ \t>*-]*(?:\*\*)?(Original|Recommended|Revision|Reason|Why)(?:\*\*)?:(?:\*\*)?[ \t]*(.*)$",
    re.I)
HEADING_RE = re.compile(r"^[ \t>]*(#{1,6}[ \t]|\*\*\[)")


def _unquote(value: str) -> str:
    value = value.strip().strip("`").strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1].strip()
    elif len(value) >= 2 and value[0] == "\u201c" and value[-1] == "\u201d":
        value = value[1:-1].strip()
    return value


def _value(lines: list[str], i: int, first: str):
    """Read a value that may continue until a blank line, another label or a heading."""
    parts = [first]
    i += 1
    while i < len(lines) and lines[i].strip() and not LABEL_RE.match(lines[i]) \
            and not HEADING_RE.match(lines[i]):
        parts.append(lines[i].strip())
        i += 1
    return _unquote(" ".join(p for p in parts if p)), i


def parse_report(text: str) -> list[tuple[str, str]]:
    """Return the (original, recommended) pairs in report order.

    Accepts "**Original:** ... **Recommended:** ..." and the bullet form
    "- Original: ... - Revision: ...". A value may continue over several lines.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    pairs: list[tuple[str, str]] = []
    i = 0
    while i < len(lines):
        m = LABEL_RE.match(lines[i])
        if not m or m.group(1).lower() != "original":
            i += 1
            continue
        orig, i = _value(lines, i, m.group(2))
        j = i
        while j < len(lines) and not lines[j].strip():
            j += 1
        r = LABEL_RE.match(lines[j]) if j < len(lines) else None
        if not r or r.group(1).lower() not in ("recommended", "revision"):
            continue
        rec, i = _value(lines, j, r.group(2))
        if orig and orig != rec:
            pairs.append((orig, rec))
    return pairs


FENCE_RE = re.compile(r"^(```|~~~).*?^\1[ \t]*$|^(```|~~~).*\Z", re.S | re.M)
PROTECTED_RES = [
    FENCE_RE,
    re.compile(r"<!--.*?-->", re.S),
    re.compile(r"^\$\$.*?^\$\$[ \t]*$", re.S | re.M),
    re.compile(r"\\begin\{(equation|align|eqnarray|verbatim|lstlisting)\*?\}.*?\\end\{\1\*?\}", re.S),
    re.compile(r"\{\{<.*?>\}\}", re.S),
]
# A percent sign starts a comment only in LaTeX. In Markdown or plain text it is
# an ordinary character ("12% of patients"), so this rule is added for TeX only.
LATEX_COMMENT_RE = re.compile(r"(?<!\\)%.*$", re.M)
LATEX_SUFFIXES = {".tex", ".latex", ".sty", ".cls", ".ltx"}


def protected_spans(text: str, latex: bool = False) -> list[tuple[int, int]]:
    spans = []
    for rx in PROTECTED_RES + ([LATEX_COMMENT_RE] if latex else []):
        spans += [(m.start(), m.end()) for m in rx.finditer(text)]
    return spans


def in_spans(a: int, b: int, spans) -> bool:
    return any(a < e and b > s for s, e in spans)


def find_all(text: str, needle: str) -> list[tuple[int, int]]:
    """Matches of needle, tolerating differences in whitespace (line wraps)."""
    words = needle.split()
    if len(words) < 3:
        out, start = [], 0
        while True:
            k = text.find(needle, start)
            if k < 0:
                return out
            out.append((k, k + len(needle)))
            start = k + len(needle)
    rx = re.compile(r"\s+".join(re.escape(w) for w in words))
    return [(m.start(), m.end()) for m in rx.finditer(text)]


def section_range(text: str, label: str) -> tuple[int, int] | None:
    """Span of the Markdown section whose heading carries {#label}, or whose
    text equals label, up to the next heading of the same or higher level."""
    label = label.lstrip("@")
    heads = [(m.start(), m.end(), len(m.group(1)), m.group(2))
             for m in re.finditer(r"^(#{1,6})[ \t]+(.*)$", text, re.M)]
    for k, (s, _e, level, title) in enumerate(heads):
        if f"{{#{label}}}" in title or title.strip() == label:
            for s2, _e2, level2, _t in heads[k + 1:]:
                if level2 <= level:
                    return (s, s2)
            return (s, len(text))
    return None


def list_labels(text: str) -> list[str]:
    return re.findall(r"\{#([A-Za-z0-9:_\-]+)\}", text)


def expand_to_lines(text: str, a: int, b: int) -> tuple[int, int]:
    a = text.rfind("\n", 0, a) + 1
    nl = text.find("\n", b)
    b = len(text) if nl < 0 else nl
    return a, b


def apply(source: str, pairs, section: str | None = None, latex: bool = False,
          stats: dict | None = None):
    """Return (new_text, applied, unmatched, outside).

    latex turns on the percent-comment rule. If stats is a dict it receives
    "skipped_protected": originals found only inside protected spans, and
    "overlapping": originals found but not applied because an earlier edit
    already took their line (a block always wraps whole lines)."""
    if MARKER_LINE.search(source):
        raise ValueError("the source already contains conflict markers; resolve them first")
    crlf = source.count("\r\n")
    if crlf and source.count("\n") > crlf:
        raise ValueError("the source mixes Windows (CRLF) and Unix (LF) line endings; "
                         "make them one kind first, so the edit copy keeps the file's formatting")
    ending = "\r\n" if crlf else "\n"
    source = source.replace("\r\n", "\n")
    spans = protected_spans(source, latex)
    skipped_protected: list[str] = []
    overlapping: list[str] = []
    scope = (0, len(source))
    if section:
        scope = section_range(source, section)
        if scope is None:
            raise ValueError(
                f"no section {section!r} in the source; labels found: "
                + (", ".join(list_labels(source)) or "none"))
    claimed: list[tuple[int, int, str, str]] = []  # line span, old block, new block
    taken: list[tuple[int, int]] = []
    applied = 0
    unmatched: list[str] = []
    outside = 0
    counts: dict[str, int] = {}
    for orig, rec in pairs:
        counts[orig] = counts.get(orig, 0) + 1
    seen: dict[str, int] = {}
    for orig, rec in pairs:
        found = find_all(source, orig)
        occ = [(a, b) for a, b in found if not in_spans(a, b, spans)]
        inside = [(a, b) for a, b in occ if scope[0] <= a and b <= scope[1]]
        outside += len(occ) - len(inside)
        k = seen.get(orig, 0)
        seen[orig] = k + 1
        # one pair marks every occurrence; several pairs for one sentence take
        # the occurrences in order
        chosen = inside if counts[orig] == 1 else inside[k:k + 1]
        done = False
        overlapped = False
        for a, b in chosen:
            la, lb = expand_to_lines(source, a, b)
            if any(la < e and lb > s for s, e in taken):
                overlapped = True
                continue
            old = source[la:lb]
            new = source[la:a] + rec + source[b:lb]
            claimed.append((la, lb, old, new))
            taken.append((la, lb))
            applied += 1
            done = True
        if not done and overlapped:
            overlapping.append(orig)
        elif not done and not (occ and not inside):
            if found and not occ:
                skipped_protected.append(orig)
            else:
                unmatched.append(orig)
    if stats is not None:
        stats["skipped_protected"] = skipped_protected
        stats["overlapping"] = overlapping
    out = source
    for la, lb, old, new in sorted(claimed, reverse=True):
        out = out[:la] + f"{OUR}\n{old}\n{MID}\n{new}\n{THEIR}" + out[lb:]
    if ending != "\n":
        out = out.replace("\n", ending)
    return out, applied, unmatched, outside


def git_clean(path: Path) -> tuple[bool, str]:
    try:
        top = subprocess.run(["git", "-C", str(path.parent), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=20)
        if top.returncode != 0:
            return False, "the file is not inside a git work tree"
        st = subprocess.run(["git", "-C", str(path.parent), "status", "--porcelain", "--", path.name],
                            capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"git could not be run: {exc}"
    if st.returncode != 0:
        return False, "git status failed"
    if st.stdout.strip():
        return False, "the file has uncommitted changes"
    return True, ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("report", type=Path)
    ap.add_argument("source", type=Path)
    ap.add_argument("--section", help="only edit this Markdown section: its {#label} or heading text")
    ap.add_argument("--out", type=Path, help="where to write the result (default: a copy beside the source)")
    ap.add_argument("--in-place", action="store_true",
                    help="change the source itself; needs a git work tree with no uncommitted changes to it")
    ap.add_argument("--dry-run", action="store_true", help="report what would happen and write nothing")
    args = ap.parse_args(argv)
    try:
        pairs = parse_report(args.report.read_text(encoding="utf-8"))
        with open(args.source, encoding="utf-8", newline="") as fh:
            source = fh.read()
    except OSError as exc:
        print(f"cannot read: {exc}", file=sys.stderr)
        return 2
    if not pairs:
        print("no Original/Recommended pairs found in the report", file=sys.stderr)
        return 2
    try:
        stats: dict = {}
        text, applied, unmatched, outside = apply(
            source, pairs, args.section,
            latex=args.source.suffix.lower() in LATEX_SUFFIXES, stats=stats)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    target = args.source
    if args.in_place:
        ok, why = git_clean(args.source)
        if not ok:
            print(f"refusing --in-place: {why}. Omit --in-place to write a copy.", file=sys.stderr)
            return 2
    else:
        target = args.out or args.source.with_name(args.source.stem + ".edits" + args.source.suffix)
        if target.resolve() == args.source.resolve():
            print("--out must not be the source file; use --in-place", file=sys.stderr)
            return 2
    if not args.dry_run and applied:
        with open(target, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    json.dump({
        "pairs_in_report": len(pairs),
        "conflict_blocks_written": applied,
        "unmatched": unmatched,
        "skipped_protected": stats["skipped_protected"],
        "overlapping": stats["overlapping"],
        "left_outside_section": outside,
        "written_to": None if args.dry_run or not applied else str(target),
    }, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
