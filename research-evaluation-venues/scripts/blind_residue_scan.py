#!/usr/bin/env python3
"""Look for author identity left in a file that is meant for blind review.

Written for Biorouter by the Baranzini Lab. Standard library only. It reads the
files you name, makes no network call, starts no process and writes nothing.

    python3 -I blind_residue_scan.py FILE [FILE ...]
        [--names "Jane Roe;Alex Kim"]   names of the authors, separated by semicolons
        [--double-blind]                the venue asked for a blind copy
        [--anonymized-variant FILE]     the blind copy that pairs with the identified file
        [--allow "Anonymous,Author"]    placeholder values that count as clean
        [--json]

Every check ends in one of three statuses and they are never merged:

    found        the file shows something that could identify an author
    clean        the check ran and saw nothing
    not_checked  the check could not run, and the detail says why

A clean report means only that these checks ran on this file and saw nothing.
It does not show that the manuscript is anonymous: the body text, figures,
images, data repositories and links can still identify the authors.

Exit status: 0 every check ran and saw nothing; 1 at least one finding;
2 usage or input error; 3 no finding, but at least one check was not run.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _manuscript_files as mf  # noqa: E402

DEFAULT_PLACEHOLDERS = ("anonymous", "anon", "author", "authors", "blinded", "redacted", "reviewer")
WORD_MS_NS = "http://schemas.microsoft.com/office/word/"
MAX_OBSERVED = 50
MAX_LEN = 200

SELF_CITATION_PATTERNS = [
    r"\bour\s+(?:previous|earlier|prior|recent|past|own)\s+(?:work|study|studies|paper|papers|findings|results|publication|publications)\b",
    r"\bwe\s+(?:previously|earlier|recently)\s+(?:showed|reported|demonstrated|described|published|found|developed)\b",
    r"\bas\s+(?:we|i)\s+have\s+(?:shown|reported|described|demonstrated)\b",
    r"\b(?:in|from)\s+our\s+(?:lab|laboratory|group|team|institute|department)\b",
    r"\bour\s+(?:lab|laboratory|research\s+group)\b",
]
ACK_RE = re.compile(r"^\s*(?:\d+[.)]?\s*)?(?:#+\s*)?(?:\\(?:sub)*section\*?\{)?acknowledg(?:e)?ments?\b", re.I)


def check(cid: str, status: str, detail: str, observed: list[str] | None = None) -> dict:
    row = {"id": cid, "status": status, "detail": detail}
    if observed:
        row["observed"] = [o[:MAX_LEN] for o in observed[:MAX_OBSERVED]]
        if len(observed) > MAX_OBSERVED:
            row["observed_truncated"] = len(observed) - MAX_OBSERVED
    return row


def is_placeholder(value: str, allowed: tuple[str, ...]) -> bool:
    return value.strip().lower() in allowed


def name_patterns(names: list[str]) -> list[tuple[str, re.Pattern]]:
    """Whole-name and surname patterns. A surname under four letters is matched with its capital letter, to cut false hits."""
    patterns: list[tuple[str, re.Pattern]] = []
    for full in names:
        full = full.strip()
        if not full:
            continue
        patterns.append((full, re.compile(r"(?<![A-Za-z])" + re.escape(full).replace(r"\ ", r"\s+") + r"(?![A-Za-z])", re.I)))
        parts = full.split()
        if len(parts) > 1 and len(parts[-1]) >= 2:
            flags = re.I if len(parts[-1]) >= 4 else 0
            patterns.append((f"{full} (surname {parts[-1]})", re.compile(r"(?<![A-Za-z])" + re.escape(parts[-1]) + r"(?![A-Za-z])", flags)))
    return patterns


def scan_names(text: str, patterns: list[tuple[str, re.Pattern]]) -> list[str]:
    hits: list[str] = []
    for label, pat in patterns:
        m = pat.search(text)
        if m:
            hits.append(f"{label}: {text[max(0, m.start() - 30): m.end() + 30]!r}")
    return hits


def text_checks(lines: list[str], where: str, patterns, supplied_names: bool) -> list[dict]:
    rows: list[dict] = []
    acks = [f"line {i + 1}: {ln.strip()[:80]}" for i, ln in enumerate(lines) if ACK_RE.match(ln)]
    rows.append(
        check("acknowledgements", "found", f"a heading for acknowledgements is present in {where}; a blind copy usually holds it back until acceptance", acks)
        if acks
        else check("acknowledgements", "clean", f"no heading for acknowledgements in {where}")
    )
    selfcite: list[str] = []
    for i, ln in enumerate(lines):
        for pat in SELF_CITATION_PATTERNS:
            m = re.search(pat, ln, re.I)
            if m:
                selfcite.append(f"line {i + 1}: {ln.strip()[:120]}")
                break
    rows.append(
        check("self_citation_phrasing", "found", "phrases that point at the authors' own earlier work; read each one and rewrite it in the third person if it is yours", selfcite)
        if selfcite
        else check("self_citation_phrasing", "clean", f"none of {len(SELF_CITATION_PATTERNS)} phrase patterns matched in {where}; other wording is not covered")
    )
    if supplied_names:
        hits: list[str] = []
        for i, ln in enumerate(lines):
            for h in scan_names(ln, patterns):
                hits.append(f"line {i + 1}: {h}")
        rows.append(
            check("author_names_in_text", "found", "a name you supplied appears in the text", hits)
            if hits
            else check("author_names_in_text", "clean", f"none of the supplied names appears in {where}")
        )
    else:
        rows.append(check("author_names_in_text", "not_checked", "no author names were supplied (--names), so there is nothing to look for"))
    return rows


def scan_docx(data: bytes, patterns, supplied_names: bool, allowed) -> list[dict]:
    rows: list[dict] = []
    try:
        docx = mf.Docx(data)
    except mf.NotRead as exc:
        why = f"the archive was not opened: {exc}"
        return [check(c, "not_checked", why) for c in ("docx_core_properties", "docx_revision_and_comment_authors", "acknowledgements", "self_citation_phrasing", "author_names_in_text")]

    # core and app properties
    observed: list[str] = []
    problems: list[str] = []
    for name, fields in (
        ("docProps/core.xml", {(mf.DC_NS, "creator"): "creator", (mf.CP_NS, "lastModifiedBy"): "lastModifiedBy"}),
        ("docProps/app.xml", {None: ("Company", "Manager")}),
    ):
        try:
            raw = docx.part(name)
            if raw is None:
                continue
            root = mf.parse_xml(raw, name)
        except mf.NotRead as exc:
            problems.append(str(exc))
            continue
        for el in root.iter():
            tag = mf.local(el.tag)
            if name.endswith("core.xml"):
                label = fields.get((mf.ns_of(el.tag), tag))
            else:
                label = tag if tag in fields[None] else None
            if label and el.text and el.text.strip() and not is_placeholder(el.text, allowed):
                observed.append(f"{name} {label}: {el.text.strip()}")
    if observed:
        rows.append(check("docx_core_properties", "found", "document properties name a person or an organisation", observed))
    elif problems:
        rows.append(check("docx_core_properties", "not_checked", "; ".join(problems)))
    else:
        rows.append(check("docx_core_properties", "clean", "creator, lastModifiedBy, Company and Manager are empty or placeholders"))

    # tracked changes and comments
    authors: list[str] = []
    skipped: list[str] = []
    paragraphs: list[str] = []
    for name in docx.word_parts():
        try:
            root = mf.parse_xml(docx.part(name) or b"", name)
        except mf.NotRead as exc:
            skipped.append(str(exc))
            continue
        for el in root.iter():
            for key, val in el.attrib.items():
                if not val.strip() or is_placeholder(val, allowed):
                    continue
                ns, _, attr = key[1:].partition("}") if key.startswith("{") else ("", "", key)
                if not (ns == mf.W_NS or ns.startswith(WORD_MS_NS)):
                    continue
                if attr == "author" or attr == "userId":
                    authors.append(f"{name} <{mf.local(el.tag)}> {attr}: {val.strip()}")
                elif attr == "initials" and mf.local(el.tag) == "comment":
                    authors.append(f"{name} comment initials: {val.strip()}")
        if name == "word/document.xml":
            paragraphs = mf.docx_paragraphs(root, include_deleted=True)
    if authors:
        rows.append(check("docx_revision_and_comment_authors", "found", "tracked changes or comments carry an author name; accept or delete them, then check the properties again", sorted(set(authors))))
    elif skipped:
        rows.append(check("docx_revision_and_comment_authors", "not_checked", "; ".join(skipped)))
    else:
        rows.append(check("docx_revision_and_comment_authors", "clean", "no tracked change or comment carries an author name"))

    if "word/document.xml" in docx.names and paragraphs is not None and any(p for p in paragraphs):
        rows += text_checks(paragraphs, "the document text, deleted text included", patterns, supplied_names)
        # extra hidden places for supplied names
        if supplied_names:
            hidden: list[str] = []
            hidden_skipped: list[str] = []
            for part in docx.word_parts():
                if part == "word/document.xml" or not re.search(r"word/(header|footer|footnotes|endnotes|comments)", part):
                    continue
                try:
                    root = mf.parse_xml(docx.part(part) or b"", part)
                except mf.NotRead as exc:
                    hidden_skipped.append(str(exc))
                    continue
                text = "\n".join(mf.docx_paragraphs(root, include_deleted=True))
                hidden += [f"{part}: {h}" for h in scan_names(text, patterns)]
            if hidden:
                rows.append(check("author_names_in_headers_footnotes_comments", "found", "a name you supplied appears in a header, footer, footnote, endnote or comment", hidden))
            elif hidden_skipped:
                rows.append(check("author_names_in_headers_footnotes_comments", "not_checked", "no supplied name seen, but a part was not read: " + "; ".join(hidden_skipped)))
            else:
                rows.append(check("author_names_in_headers_footnotes_comments", "clean", "none of the supplied names appears there"))
    else:
        why = "word/document.xml has no readable text"
        rows += [check(c, "not_checked", why) for c in ("acknowledgements", "self_citation_phrasing", "author_names_in_text")]
    return rows


def scan_pdf(data: bytes, patterns, supplied_names: bool, allowed) -> list[dict]:
    rows: list[dict] = []
    if mf.pdf_is_encrypted(data):
        why = "the PDF is encrypted, so its metadata strings cannot be read here"
        return [check(c, "not_checked", why) for c in ("pdf_info_author", "pdf_xmp_authors")] + _pdf_text_rows()
    views, info = mf.pdf_text_views(data)
    gaps = []
    if info["other_filter"]:
        gaps.append(f"{info['other_filter']} streams use a filter other than Flate and were not read")
    if info["failed"]:
        gaps.append(f"{info['failed']} Flate streams did not inflate")
    if info["truncated"]:
        gaps.append(f"{info['truncated']} streams were larger than the {mf.MAX_INFLATED_STREAM} byte limit and were read in part")
    if info["total_budget_hit"]:
        gaps.append("the inflated-data budget ran out before every stream was read")
    gap_note = ("; ".join(gaps)) if gaps else ""

    authors = [a for a in mf.pdf_info_authors(views) if not is_placeholder(a, allowed)]
    if authors:
        note = "the Info dictionary names an author" + ("; older revisions saved inside the file can hold other values" if len(authors) > 1 else "")
        rows.append(check("pdf_info_author", "found", note, authors))
    elif gap_note:
        rows.append(check("pdf_info_author", "not_checked", "no author seen, but " + gap_note))
    else:
        rows.append(check("pdf_info_author", "clean", "no /Author value in the file or in its inflated streams"))

    xmp_values: list[str] = []
    xmp_problem: list[str] = []
    for packet in mf.pdf_xmp_packets(views):
        try:
            for field, value in mf.xmp_author_values(packet):
                if not is_placeholder(value, allowed):
                    xmp_values.append(f"{field}: {value}")
        except mf.NotRead as exc:
            xmp_problem.append(str(exc))
    if xmp_values:
        rows.append(check("pdf_xmp_authors", "found", "the XMP metadata names an author", sorted(set(xmp_values))))
    elif xmp_problem:
        rows.append(check("pdf_xmp_authors", "not_checked", "; ".join(xmp_problem)))
    elif mf.pdf_xmp_unparsed(views):
        rows.append(check("pdf_xmp_authors", "not_checked", "the file mentions XMP or dc:creator text but no XMP packet could be read, so an author may be present"))
    elif gap_note:
        rows.append(check("pdf_xmp_authors", "not_checked", "no author seen, but " + gap_note))
    else:
        rows.append(check("pdf_xmp_authors", "clean", "no dc:creator, dc:contributor or pdf:Author value in any XMP packet"))
    return rows + _pdf_text_rows()


def _pdf_text_rows() -> list[dict]:
    why = "page text is not read from a PDF by this tool; run these checks on the .docx, .tex or .txt source of the same manuscript"
    return [check(c, "not_checked", why) for c in ("acknowledgements", "self_citation_phrasing", "author_names_in_text")]


def scan_text(data: bytes, patterns, supplied_names: bool) -> list[dict]:
    text = data.decode("utf-8", "replace")
    return [
        check("metadata", "not_checked", "a plain text or LaTeX file has no author metadata to read"),
    ] + text_checks(text.splitlines(), "the file", patterns, supplied_names)


def scan_file(path: str, patterns, supplied_names: bool, allowed, names: list[str]) -> dict:
    result: dict = {"path": path, "checks": []}
    base = os.path.basename(path)
    ext = os.path.splitext(base)[1].lower()
    try:
        data = mf.read_file(path)
    except mf.NotRead as exc:
        result["kind"] = "unreadable"
        result["checks"].append(check("file", "not_checked", str(exc)))
        return result
    result["sha256"] = mf.sha256_of(data)
    if ext == ".docx":
        result["kind"] = "docx"
        rows = scan_docx(data, patterns, supplied_names, allowed)
    elif ext == ".pdf" or data[:5] == b"%PDF-":
        result["kind"] = "pdf"
        rows = scan_pdf(data, patterns, supplied_names, allowed)
    elif ext in (".txt", ".md", ".tex", ".rtf"):
        result["kind"] = "text"
        rows = scan_text(data, patterns, supplied_names)
    else:
        result["kind"] = "other"
        rows = [check("file", "not_checked", f"file type {ext or '(none)'} is not one this tool reads")]
    if supplied_names:
        hits = scan_names(base, patterns)
        rows.append(check("author_names_in_file_name", "found", "the file name carries a name you supplied", hits) if hits else check("author_names_in_file_name", "clean", "none of the supplied names is in the file name"))
    else:
        rows.append(check("author_names_in_file_name", "not_checked", "no author names were supplied (--names)"))
    result["checks"] = rows
    return result


def pairing(files: list[str], variant: str | None, double_blind: bool) -> dict | None:
    if not double_blind:
        return None  # the pairing check runs only when the author declares a double-blind venue
    if not variant:
        return check("anonymized_variant", "found", "the venue is double-blind and no anonymized variant was named (--anonymized-variant)")
    try:
        blind = mf.read_file(variant)
    except mf.NotRead as exc:
        return check("anonymized_variant", "found", f"the named anonymized variant could not be read: {exc}")
    same = []
    for path in files:
        if os.path.abspath(path) == os.path.abspath(variant):
            continue
        try:
            if mf.read_file(path) == blind:
                same.append(os.path.basename(path))
        except mf.NotRead:
            continue
    if same:
        return check("anonymized_variant", "found", "the anonymized variant is byte-identical to a file you also gave as identified", same)
    return check("anonymized_variant", "clean", "an anonymized variant exists and differs from the other files named; whether it is anonymous is what the checks above say")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--names", default="")
    ap.add_argument("--double-blind", action="store_true")
    ap.add_argument("--anonymized-variant")
    ap.add_argument("--allow", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    names = [n for n in (x.strip() for x in args.names.split(";")) if n]
    patterns = name_patterns(names)
    allowed = tuple(sorted(set(DEFAULT_PLACEHOLDERS) | {a.strip().lower() for a in args.allow.split(",") if a.strip()}))
    scan_set = list(args.files)
    if args.anonymized_variant and args.anonymized_variant not in scan_set:
        scan_set.append(args.anonymized_variant)
    results = [scan_file(p, patterns, bool(names), allowed, names) for p in scan_set]
    pair = pairing(args.files, args.anonymized_variant, args.double_blind)

    counts = {"found": 0, "clean": 0, "not_checked": 0}
    for r in results:
        for c in r["checks"]:
            counts[c["status"]] += 1
    if pair:
        counts[pair["status"]] += 1
    report = {"tool": "blind_residue_scan", "version": "1.0.0", "summary": counts, "pairing": pair if pair else "not requested (no --double-blind)", "files": results,
              "reading_this": "clean means a check ran and saw nothing; not_checked means it did not run. Neither shows the manuscript is anonymous."}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for r in results:
            print(f"== {r['path']} ({r.get('kind')})")
            for c in r["checks"]:
                print(f"  [{c['status']:11}] {c['id']}: {c['detail']}")
                for o in c.get("observed", []):
                    print(f"      - {o}")
        if pair:
            print(f"== pairing\n  [{pair['status']:11}] {pair['id']}: {pair['detail']}")
            for o in pair.get("observed", []):
                print(f"      - {o}")
        print(f"summary: {counts['found']} found, {counts['clean']} clean, {counts['not_checked']} not checked")
        print(report["reading_this"])
    if counts["found"]:
        return 1
    return 3 if counts["not_checked"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception as exc:  # a crash must not read as a pass
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
