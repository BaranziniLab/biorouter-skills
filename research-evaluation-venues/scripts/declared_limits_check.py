#!/usr/bin/env python3
"""Compare a manuscript with limits the author has declared, and with nothing else.

Written for Biorouter by the Baranzini Lab. Standard library only; no network,
no subprocess, nothing written.

    python3 -I declared_limits_check.py FILE --limits limits.json [--json]

limits.json holds only limits you copied from the venue's own instructions,
for example {"abstract_words_max": 250, "main_words_max": 3000, "title_chars_max": 120,
"keywords_max": 6, "pages_max": 10}. A limit you leave out is not checked and
not reported: this tool never fills one in from a journal's name or from memory.
A key it does not know is an error, so a misspelt limit cannot pass unseen.

Each declared limit ends as pass, fail or not_checked. not_checked is never
counted as a pass. Words are counted by splitting on white space, which can
differ from a journal's own counter by a few percent, so a result within 3 per
cent of a limit is reported as "near".

Reads .docx, .txt, .md, .tex (word, title and keyword limits) and .pdf
(pages_max only). The abstract and the reference list are found by their
headings; when a heading is missing the dependent limit is not_checked.

Exit status: 0 every declared limit passed; 1 a limit failed; 2 usage or input
error; 3 nothing failed but a declared limit was not checked.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _manuscript_files as mf  # noqa: E402

KNOWN = {
    "abstract_words_max": "words in the abstract",
    "main_words_max": "words between the abstract and the reference list",
    "title_chars_max": "characters in the title",
    "keywords_max": "number of keywords",
    "pages_max": "pages in the PDF",
}
NEAR = 0.03
SUB_HEADINGS = re.compile(r"^(?:\d+[.)]?\s*)?(?:#+\s*)?(?:background|methods?|results|conclusions?|objectives?|purpose|design|findings|interpretation|significance)\b[:\s]*$", re.I)
STOP_HEADINGS = re.compile(r"^(?:\d+[.)]?\s*)?(?:#+\s*)?(?:introduction|keywords?|key\s*words|materials and methods|main text)\b[:\s]*$", re.I)
REF_HEADING = re.compile(r"^(?:\d+[.)]?\s*)?(?:#+\s*)?(?:references|bibliography|literature cited)\s*$", re.I)
ABS_HEADING = re.compile(r"^(?:\d+[.)]?\s*)?(?:#+\s*)?abstract\s*[:.]?\s*(.*)$", re.I)


def row(key: str, status: str, detail: str, value=None, limit=None) -> dict:
    out = {"limit": key, "status": status, "detail": detail}
    if value is not None:
        out["measured"] = value
    if limit is not None:
        out["declared"] = limit
    return out


def words(text: str) -> int:
    return len(text.split())


def load_lines(path: str, ext: str) -> list[str]:
    data = mf.read_file(path)
    if ext == ".docx":
        docx = mf.Docx(data)
        raw = docx.part("word/document.xml")
        if raw is None:
            raise mf.NotRead("word/document.xml is missing")
        return mf.docx_paragraphs(mf.parse_xml(raw, "word/document.xml"), include_deleted=False)
    text = data.decode("utf-8", "replace")
    if ext == ".tex":
        text = re.sub(r"(?<!\\)%.*", "", text)
    return text.splitlines()


def split_manuscript(lines: list[str]) -> dict:
    """Locate title, abstract, keywords and the end of the main text by their headings."""
    info: dict = {"title": None, "abstract": None, "abstract_how": None, "main": None, "keywords": None, "refs_found": False}
    for ln in lines:
        m = re.match(r"^\s*(?:title\s*:\s*|#\s+|\\title\{)(.+?)\}?\s*$", ln, re.I)
        if m and m.group(1).strip().lower() != "abstract":
            info["title"] = m.group(1).strip()
            break
    for ln in lines:
        m = re.match(r"^\s*(?:key\s*words?|keywords?)\s*[:\u2014-]\s*(.+)$", ln, re.I)
        if m:
            info["keywords"] = [k.strip() for k in re.split(r"[;,]", m.group(1)) if k.strip()]
            break
    abs_idx = None
    inline = ""
    for i, ln in enumerate(lines):
        m = ABS_HEADING.match(ln.strip())
        if m and len(ln.strip()) < 400:
            abs_idx, inline = i, m.group(1)
            break
    ref_idx = next((i for i, ln in enumerate(lines) if REF_HEADING.match(ln.strip())), None)
    info["refs_found"] = ref_idx is not None
    if abs_idx is None:
        return info
    body: list[str] = [inline] if inline else []
    end = len(lines)
    seen_sub: set[str] = set()
    hard_stop = False
    for j in range(abs_idx + 1, len(lines)):
        s = lines[j].strip()
        if REF_HEADING.match(s):
            end = j
            break
        if STOP_HEADINGS.match(s) or re.match(r"^\s*(?:key\s*words?|keywords?)\s*[:\u2014-]", s, re.I):
            end, hard_stop = j, True
            break
        if SUB_HEADINGS.match(s):
            name = re.sub(r"[^a-z]", "", s.lower())
            if name in seen_sub:
                end, hard_stop = j, True
                break
            seen_sub.add(name)
        body.append(lines[j])
    # A lone Background, Methods or Results line inside the abstract is its own subheading.
    # When one appears and nothing marks the abstract's end, the end is a guess.
    # Without a Keywords or Introduction line (or a repeated subheading) the end is a guess,
    # whether or not subheadings were seen, so the abstract is never counted on a guess.
    info["abstract_ambiguous"] = not hard_stop
    info["abstract"] = "\n".join(body)
    info["abstract_how"] = f"text from the Abstract heading (line {abs_idx + 1}) to the next heading or keyword line (line {end + 1})"
    if ref_idx is not None and ref_idx > end:
        info["main"] = "\n".join(lines[end:ref_idx])
    return info


def pass_fail(key: str, value: int, limit: int, unit: str, how: str) -> dict:
    if value > limit:
        return row(key, "fail", f"{value} {unit} against a declared limit of {limit}; {how}", value, limit)
    if value >= limit * (1 - NEAR):
        return row(key, "pass", f"near: {value} {unit} against a declared limit of {limit}; {how}. A journal counter may differ by a few per cent", value, limit)
    return row(key, "pass", f"{value} {unit} against a declared limit of {limit}; {how}", value, limit)


def run(path: str, limits: dict) -> list[dict]:
    ext = os.path.splitext(path)[1].lower()
    results: list[dict] = []
    if ext == ".pdf":
        for key in limits:
            if key != "pages_max":
                results.append(row(key, "not_checked", "this limit is measured on the text source, not on a PDF"))
        if "pages_max" in limits:
            try:
                data = mf.read_file(path)
                if mf.pdf_is_encrypted(data):
                    results.append(row("pages_max", "not_checked", "the PDF is encrypted", None, limits["pages_max"]))
                else:
                    views, _ = mf.pdf_text_views(data)
                    count, how = mf.pdf_page_count(views)
                    if count is None:
                        results.append(row("pages_max", "not_checked", how, None, limits["pages_max"]))
                    else:
                        results.append(pass_fail("pages_max", count, limits["pages_max"], "pages", how))
            except mf.NotRead as exc:
                results.append(row("pages_max", "not_checked", str(exc), None, limits["pages_max"]))
        return results
    if ext not in (".docx", ".txt", ".md", ".tex"):
        return [row(k, "not_checked", f"file type {ext or '(none)'} is not one this tool reads", None, v) for k, v in limits.items()]
    try:
        lines = load_lines(path, ext)
    except mf.NotRead as exc:
        return [row(k, "not_checked", f"the file was not read: {exc}", None, v) for k, v in limits.items()]
    info = split_manuscript(lines)
    for key, limit in limits.items():
        if key == "pages_max":
            results.append(row(key, "not_checked", "pages are counted on a compiled PDF; give the PDF for this limit", None, limit))
        elif key == "title_chars_max":
            if info["title"] is None:
                results.append(row(key, "not_checked", "no title found; put 'Title: ...' or a Markdown '# ' heading on the first line", None, limit))
            else:
                results.append(pass_fail(key, len(info["title"]), limit, "characters", "title taken from the first line"))
        elif key == "keywords_max":
            if info["keywords"] is None:
                results.append(row(key, "not_checked", "no 'Keywords:' line found", None, limit))
            else:
                results.append(pass_fail(key, len(info["keywords"]), limit, "keywords", "split on commas and semicolons"))
        elif key == "abstract_words_max":
            if info["abstract"] is None:
                results.append(row(key, "not_checked", "no Abstract heading found", None, limit))
            elif info.get("abstract_ambiguous"):
                results.append(row(key, "not_checked", "no Keywords line or Introduction heading marks where the abstract ends (it may also have its own subheadings); add a Keywords line or an Introduction heading", None, limit))
            elif words(info["abstract"]) == 0:
                results.append(row(key, "not_checked", "the text under the Abstract heading is empty, so the count would be meaningless", None, limit))
            else:
                results.append(pass_fail(key, words(info["abstract"]), limit, "words", info["abstract_how"]))
        elif key == "main_words_max":
            if info.get("abstract_ambiguous"):
                results.append(row(key, "not_checked", "the end of the abstract is unclear (see abstract_words_max), so the start of the main text is unknown", None, limit))
            elif info["main"] is None:
                results.append(row(key, "not_checked", "needs both an Abstract heading and a References heading in that order", None, limit))
            else:
                results.append(pass_fail(key, words(info["main"]), limit, "words", "text after the abstract up to the References heading; figure legends, tables and methods are counted unless your venue excludes them, so compare with its rule"))
    return results


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file")
    ap.add_argument("--limits", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        with open(args.limits, encoding="utf-8") as handle:
            limits = json.load(handle)
    except (OSError, ValueError) as exc:
        print(f"error: limits file: {exc}", file=sys.stderr)
        return 2
    if not isinstance(limits, dict) or not limits:
        print("error: the limits file must be a non-empty JSON object", file=sys.stderr)
        return 2
    bad = sorted(k for k in limits if k not in KNOWN)
    if bad:
        print(f"error: unknown limit {bad}; known limits: {sorted(KNOWN)}", file=sys.stderr)
        return 2
    for k, v in limits.items():
        if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
            print(f"error: {k} must be a positive whole number", file=sys.stderr)
            return 2
    results = run(args.file, limits)
    counts = {s: sum(1 for r in results if r["status"] == s) for s in ("pass", "fail", "not_checked")}
    if args.json:
        print(json.dumps({"tool": "declared_limits_check", "version": "1.0.0", "file": args.file, "summary": counts, "results": results}, indent=2))
    else:
        for r in results:
            print(f"[{r['status']:11}] {r['limit']}: {r['detail']}")
        print(f"summary: {counts['pass']} passed, {counts['fail']} failed, {counts['not_checked']} not checked")
    if counts["fail"]:
        return 1
    return 3 if counts["not_checked"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception as exc:
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
