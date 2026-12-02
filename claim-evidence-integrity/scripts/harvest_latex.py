#!/usr/bin/env python3
"""Harvest the citation keys a LaTeX manuscript really uses, and cross-check them offline.

Standard library only; no network. Reads only files under --root (default: the current
folder): the main .tex file, the files it pulls in with \\input, \\include or \\subfile, the
.bib file and the .bbl file. A path that leaves the root, including through a symbolic link,
is refused and reported.

What it reports (qc/latex_citations.json):
  cited          every key used by an allowlisted cite command, with the first file and line
  nocite         keys named by \\nocite (a star means the whole .bib file)
  undefined      cited keys with no entry in the .bib file
  uncited        .bib entries nothing cites (and no \\nocite{*} covers)
  bbl            when a .bbl file is given: keys it lists, keys cited but missing from it and
                 keys listed but never cited, so a stale .bbl is caught before submission

Comments, \\begin{comment} blocks and verbatim environments are skipped, so a key mentioned
only there is not counted. Written for Biorouter; the allowlist and the .bbl key-set
cross-check follow the approach of the citation cross-check skills named in LICENSE-UPSTREAM.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MAX_FILE_BYTES = 5_000_000
MAX_DEPTH = 20

# Cite commands whose arguments are bibliography keys. Anything not listed is ignored, so a
# command defined by the author (\mycite) is not guessed at; list it with --extra-command.
CITE_COMMANDS = {
    "cite", "citep", "citet", "citealp", "citealt", "citeauthor", "citeyear", "citeyearpar",
    "citenum", "citetext", "Citep", "Citet", "Citealp", "Citeauthor",
    "parencite", "textcite", "autocite", "footcite", "footcitetext", "smartcite", "supercite",
    "fullcite", "footfullcite", "citetitle", "citeurl", "volcite", "Cite", "Parencite",
    "Textcite", "Autocite", "Smartcite", "Footcite",
    "nocite",
}
MULTI_COMMANDS = {"cites", "parencites", "textcites", "autocites", "footcites", "smartcites",
                  "Cites", "Parencites", "Textcites", "Autocites"}

_VERBATIM_ENVS = ("verbatim", "lstlisting", "minted", "comment", "Verbatim")
_INCLUDE_RE = re.compile(r"\\(input|include|subfile)\s*\{([^}]*)\}")
_BIB_ENTRY_RE = re.compile(r"@\s*([A-Za-z]+)\s*[{(]\s*([^,\s{}()]+)\s*,")
_BIBITEM_RE = re.compile(r"\\bibitem\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")
_NON_ENTRY = {"comment", "string", "preamble"}


class Refused(Exception):
    pass


def confined(path: Path, root: Path) -> Path:
    """Resolve `path` and refuse it unless it is a regular file under `root`."""
    real = path.resolve()
    try:
        real.relative_to(root)
    except ValueError:
        raise Refused(f"{path} is outside the project root")
    if not real.is_file():
        raise Refused(f"{path} is not a file")
    if real.stat().st_size > MAX_FILE_BYTES:
        raise Refused(f"{path} is larger than {MAX_FILE_BYTES} bytes")
    return real


def read_text(path: Path, root: Path) -> str:
    return confined(path, root).read_text(encoding="utf-8", errors="replace")


def strip_comments(text: str) -> str:
    """Blank out comments and verbatim-like blocks, keeping line numbers."""
    for env in _VERBATIM_ENVS:
        text = re.sub(r"\\begin\{%s\*?\}.*?\\end\{%s\*?\}" % (env, env),
                      lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
    out_lines = []
    for line in text.split("\n"):
        i = 0
        cut = len(line)
        while i < len(line):
            if line[i] == "\\":
                i += 2
                continue
            if line[i] == "%":
                cut = i
                break
            i += 1
        out_lines.append(line[:cut])
    return "\n".join(out_lines)


def _split_keys(arg: str) -> list[str]:
    return [k.strip() for k in arg.split(",") if k.strip()]


def harvest_text(text: str, extra: set[str] | None = None) -> list[tuple[str, str, int]]:
    """(command, key, line) for every key in an allowlisted cite command."""
    commands = CITE_COMMANDS | (extra or set())
    found: list[tuple[str, str, int]] = []
    for m in re.finditer(r"\\([A-Za-z]+)\*?", text):
        name = m.group(1)
        if name not in commands and name not in MULTI_COMMANDS:
            continue
        line = text.count("\n", 0, m.start()) + 1
        pos = m.end()
        # Skip optional [..] arguments (pre/post notes) and whitespace.
        def skip_opts(p: int) -> int:
            while True:
                q = p
                while q < len(text) and text[q] in " \t\n":
                    q += 1
                if q < len(text) and text[q] in "[(":
                    end = text.find("]" if text[q] == "[" else ")", q)
                    if end == -1:
                        return p
                    p = end + 1
                else:
                    return p
        pos = skip_opts(pos)
        groups = 0
        while True:
            q = pos
            while q < len(text) and text[q] in " \t\n":
                q += 1
            if q < len(text) and text[q] == "{":
                end = text.find("}", q)
                if end == -1:
                    break
                for key in _split_keys(text[q + 1:end]):
                    found.append((name, key, line))
                pos = skip_opts(end + 1)
                groups += 1
                if name not in MULTI_COMMANDS:
                    break
            else:
                break
    return found


def collect_sources(main: Path, root: Path) -> tuple[list[tuple[Path, str]], list[str]]:
    """The main file and everything it includes, depth-first, each read once."""
    seen: set[Path] = set()
    out: list[tuple[Path, str]] = []
    problems: list[str] = []

    def visit(path: Path, depth: int) -> None:
        if depth > MAX_DEPTH:
            problems.append(f"include depth over {MAX_DEPTH} at {path.name}")
            return
        try:
            real = confined(path, root)
        except Refused as err:
            problems.append(str(err))
            return
        if real in seen:
            return
        seen.add(real)
        text = real.read_text(encoding="utf-8", errors="replace")
        out.append((real, text))
        for m in _INCLUDE_RE.finditer(strip_comments(text)):
            target = m.group(2).strip()
            cand = (real.parent / target)
            if not cand.suffix:
                cand = cand.with_suffix(".tex")
            visit(cand, depth + 1)

    visit(main, 0)
    return out, problems


def bib_keys(text: str) -> list[str]:
    keys = []
    for m in _BIB_ENTRY_RE.finditer(text):
        if m.group(1).lower() not in _NON_ENTRY:
            keys.append(m.group(2))
    return keys


def bbl_keys(text: str) -> list[str]:
    return [k.strip() for m in _BIBITEM_RE.finditer(text) for k in [m.group(1)] if k.strip()]


def build_report(main: Path, root: Path, bib: Path | None, bbl: Path | None,
                 extra: set[str] | None = None) -> dict:
    sources, problems = collect_sources(main, root)
    cited: dict[str, dict] = {}
    nocite: list[str] = []
    order = 0
    for path, raw in sources:
        rel = path.relative_to(root).as_posix()
        for cmd, key, line in harvest_text(strip_comments(raw), extra):
            if cmd == "nocite":
                nocite.append(key)
                continue
            if key not in cited:
                order += 1
                cited[key] = {"key": key, "order": order, "command": cmd, "file": rel, "line": line, "uses": 0}
            cited[key]["uses"] += 1
    report: dict = {
        "main": main.resolve().relative_to(root).as_posix(),
        "files_read": [p.relative_to(root).as_posix() for p, _ in sources],
        "problems": problems,
        "cited": sorted(cited.values(), key=lambda d: d["order"]),
        "nocite": sorted(set(nocite)),
    }
    if bib is not None:
        try:
            keys = bib_keys(read_text(bib, root))
        except Refused as err:
            problems.append(str(err))
            keys = []
        dup = sorted({k for k in keys if keys.count(k) > 1})
        keyset = set(keys)
        all_nocite = "*" in nocite
        report["bib"] = {
            "entries": len(keys),
            "duplicate_keys": dup,
            "undefined": sorted(k for k in cited if k not in keyset),
            "uncited": sorted(k for k in keyset if k not in cited and not all_nocite and k not in nocite),
        }
    if bbl is not None:
        try:
            bk = bbl_keys(read_text(bbl, root))
        except Refused as err:
            problems.append(str(err))
            bk = []
        bset = set(bk)
        expected = set(cited) | (set(bib_keys(read_text(bib, root))) if ("*" in nocite and bib) else set(nocite) - {"*"})
        report["bbl"] = {
            "entries": len(bk),
            "cited_missing_from_bbl": sorted(expected - bset),
            "in_bbl_never_cited": sorted(bset - expected),
            "stale": bool(expected ^ bset),
        }
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Harvest cited keys from a LaTeX manuscript and cross-check them.")
    ap.add_argument("main", help="main .tex file")
    ap.add_argument("--root", default=".", help="project root; every file read stays under it")
    ap.add_argument("--bib", help=".bib file to compare against")
    ap.add_argument("--bbl", help=".bbl file to compare against")
    ap.add_argument("--extra-command", action="append", default=[],
                    help="an author-defined cite command to count (name without the backslash)")
    ap.add_argument("--out", help="write the report here (default qc/latex_citations.json under the root)")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 on undefined keys, a stale .bbl or an unreadable file")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    try:
        main_path = confined(root / args.main if not Path(args.main).is_absolute() else Path(args.main), root)
        bib = confined(root / args.bib if args.bib and not Path(args.bib).is_absolute() else Path(args.bib), root) if args.bib else None
        bbl = confined(root / args.bbl if args.bbl and not Path(args.bbl).is_absolute() else Path(args.bbl), root) if args.bbl else None
    except Refused as err:
        print(f"CHECK FAILED: {err}", file=sys.stderr)
        return 2
    report = build_report(main_path, root, bib, bbl, set(args.extra_command))
    out = Path(args.out) if args.out else root / "qc" / "latex_citations.json"
    try:
        out.resolve().relative_to(root)
    except ValueError:
        print("CHECK FAILED: --out is outside the project root", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    undefined = report.get("bib", {}).get("undefined", [])
    stale = report.get("bbl", {}).get("stale", False)
    summary = {"cited": len(report["cited"]), "nocite": len(report["nocite"]),
               "undefined": len(undefined), "uncited": len(report.get("bib", {}).get("uncited", [])),
               "bbl_stale": stale, "problems": len(report["problems"])}
    print(json.dumps(summary, indent=2))
    if args.strict and (undefined or stale or report["problems"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
