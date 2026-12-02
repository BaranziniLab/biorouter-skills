#!/usr/bin/env python3
"""Anonymity sweep for a manuscript submitted for blind review. Standard library only, no network.

Part of the latex-manuscript-workbench skill. It looks for what names the authors in
the source, in file names and in the compiled PDF. It does not change anything.

  python3 -I anonymity_sweep.py PROJECT [--pdf main.pdf ...] --name "Jane Doe" --name "J. Doe"
          [--affiliation "UCSF"] [--email jane@example.org] [--json] [--self-test]

The names, affiliations and emails to look for are supplied by the person. The
script never guesses them, never reads a git history and never sends them anywhere.
Every finding is a FAIL (the author is named) or a WARN (could identify). A missing
check is reported as NOT_CHECKED, never as clean: for example the PDF metadata cannot
be read without a PDF.

Exit codes: 0 no FAIL, 1 a FAIL, 2 bad usage.
"""
import argparse
import json
import os
import re
import sys
import zlib

SELF_CITE = re.compile(r"\b(our (?:previous|earlier|prior|recent) (?:work|paper|study|studies|results)|we (?:previously|have previously|recently) (?:showed|reported|proposed|published|developed|introduced)|in our (?:previous|earlier|prior) (?:work|paper)|as we (?:showed|reported|described) (?:in|earlier))", re.I)
IDENT_URL = re.compile(r"https?://(?:www\.)?(?:github\.com|gitlab\.com|bitbucket\.org|osf\.io|figshare\.com|zenodo\.org)/[^\s}\\]+", re.I)
ACK_RE = re.compile(r"\\(?:section|subsection|paragraph)\*?\s*\{\s*(?:Acknowledg\w+|Funding)\b|\\begin\{(?:ack|acknowledgments?|acknowledgements?)\}|\\acknowledg\w*|\\thanks\s*\{", re.I)
AUTHOR_CMDS = re.compile(r"\\(author|affil|affiliation|institute|email|orcid|address|corref|thanks|fnmark)\b\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")
SKIP_DIRS = {".git", "build", "node_modules", "__pycache__", ".svn", ".hg"}
CLUTTER = (".synctex.gz", ".fdb_latexmk", ".fls")


def spit(path, data):
    with open(path, "w") as fh:
        fh.write(data)


def slurp(path, mode="r", **kw):
    with open(path, mode, **kw) as fh:
        return fh.read()


class Rep:
    def __init__(self):
        self.items, self.not_checked = [], []

    def add(self, level, code, where, msg):
        self.items.append({"level": level, "code": code, "where": where, "message": msg})


def walk(project):
    for root, dirs, files in os.walk(project):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in sorted(files):
            yield os.path.join(root, f)


def needles(names, affils, emails):
    out = []
    for n in names:
        out.append(("name", n))
        parts = [p for p in re.split(r"[\s,.]+", n) if len(p) >= 4]
        for p in parts:
            out.append(("name part", p))
    out += [("affiliation", a) for a in affils] + [("email", e) for e in emails]
    seen, uniq = set(), []
    for kind, n in out:
        if n.lower() not in seen:
            seen.add(n.lower())
            uniq.append((kind, n))
    return uniq


def find(text, needle):
    return re.search(r"(?<![A-Za-z])" + re.escape(needle) + r"(?![A-Za-z])", text, re.I)


def scan_tex(project, path, rep, ndl):
    rel = os.path.relpath(path, project)
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        lines = fh.read().split("\n")
    for i, line in enumerate(lines, 1):
        m = re.search(r"(?<!\\)%", line)
        comment = line[m.start():] if m else ""
        body = line[:m.start()] if m else line
        for kind, n in ndl:
            if comment and find(comment, n):
                rep.add("FAIL", "A01", "%s:%d" % (rel, i), "a comment names the author (%s %r); comments stay in the source you upload" % (kind, n))
            if find(body, n):
                rep.add("FAIL", "A02", "%s:%d" % (rel, i), "the text names the author (%s %r)" % (kind, n))
        for am in AUTHOR_CMDS.finditer(body):
            if am.group(1) in ("author", "thanks") and re.search(r"anonymous", am.group(2), re.I):
                continue
            rep.add("FAIL", "A03", "%s:%d" % (rel, i), "\\%s{%s...} is still filled in; use an anonymous block for review" % (am.group(1), am.group(2)[:30]))
        if ACK_RE.search(body):
            rep.add("FAIL", "A04", "%s:%d" % (rel, i), "an acknowledgements, funding or \\thanks block is in the anonymized source")
        if SELF_CITE.search(body):
            rep.add("WARN", "A05", "%s:%d" % (rel, i), "phrasing that points at the authors' own earlier work; cite it in the third person")
        for u in IDENT_URL.findall(body):
            rep.add("WARN", "A06", "%s:%d" % (rel, i), "a repository or archive link may identify the authors (%s); use an anonymized mirror" % u[:60])
        if re.search(r"author\s*=\s*[\{\"]\s*(anonymous|unknown)", body, re.I):
            rep.add("INFO", "A07", "%s:%d" % (rel, i), "a bibliography entry has Anonymous as its author")


def pdf_strings(path):
    """Info dictionary values and XMP creator fields from a PDF, read without any PDF library."""
    raw = slurp(path, "rb")
    blobs = [raw]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        try:
            blobs.append(zlib.decompress(m.group(1)))
        except Exception:
            pass
    found = {}
    for b in blobs:
        for key in ("Author", "Creator", "Producer", "Title", "Subject", "Keywords"):
            for m in re.finditer(rb"/%s\s*\(((?:\\.|[^\\)])*)\)" % key.encode(), b):
                found.setdefault(key, []).append(m.group(1).decode("latin-1"))
            for m in re.finditer(rb"/%s\s*<([0-9A-Fa-f\s]+)>" % key.encode(), b):
                hexs = re.sub(rb"\s", b"", m.group(1))
                try:
                    data = bytes.fromhex(hexs.decode())
                    txt = data.decode("utf-16", "replace") if data[:2] in (b"\xfe\xff", b"\xff\xfe") else data.decode("latin-1")
                    found.setdefault(key, []).append(txt)
                except ValueError:
                    pass
        for m in re.finditer(rb"<dc:creator>(.*?)</dc:creator>", b, re.S):
            found.setdefault("XMP creator", []).append(re.sub(rb"<[^>]+>", b" ", m.group(1)).decode("utf-8", "replace").strip())
        for m in re.finditer(rb"<pdf:Author>(.*?)</pdf:Author>|<xmp:CreatorTool>(.*?)</xmp:CreatorTool>", b, re.S):
            found.setdefault("XMP", []).append((m.group(1) or m.group(2)).decode("utf-8", "replace"))
    return found


def scan_pdf(path, rep, ndl):
    try:
        info = pdf_strings(path)
    except OSError as e:
        rep.not_checked.append("PDF metadata of %s: %s" % (path, e))
        return
    name = os.path.basename(path)
    for key, vals in info.items():
        for v in vals:
            v = v.strip()
            if not v:
                continue
            hit = [n for _, n in ndl if find(v, n)]
            if key in ("Author", "XMP creator", "XMP") and v and not re.fullmatch(r"(?i)anonymous|pdftex.*|latex.*", v):
                rep.add("FAIL", "A10", name, "PDF %s field holds %r" % (key, v[:60]))
            elif hit:
                rep.add("FAIL", "A10", name, "PDF %s field names the author (%r)" % (key, hit[0]))
    # Text of the PDF body is read by the page-by-page render check; not repeated here.


def scan_names(project, rep, ndl):
    for p in walk(project):
        rel = os.path.relpath(p, project)
        base = os.path.basename(p)
        for kind, n in ndl:
            if kind == "name part" or kind == "name":
                if find(base.replace("_", " ").replace("-", " "), n):
                    rep.add("FAIL", "A08", rel, "the file name contains the author's name (%r)" % n)
        if base.endswith(CLUTTER):
            rep.add("WARN", "A09", rel, "a build by-product may carry paths and the author's user name; leave it out of the upload")
        if base in (".DS_Store",):
            rep.add("INFO", "A09", rel, "a folder-view file; leave it out of the upload")
    if os.path.isdir(os.path.join(project, ".git")):
        rep.add("WARN", "A09", ".git", "a git folder holds commit authors; upload an export, not the repository")


def run(project, pdfs, names, affils, emails):
    project = os.path.realpath(project)
    rep = Rep()
    ndl = needles(names, affils, emails)
    if not ndl:
        rep.not_checked.append("author names: none were supplied, so names, affiliations and emails in the text and metadata were not looked for (pass --name)")
    for p in walk(project):
        if p.endswith((".tex", ".bib", ".sty", ".cls", ".bbx", ".bst", ".txt", ".md")):
            scan_tex(project, p, rep, ndl)
    scan_names(project, rep, ndl)
    if pdfs:
        for pdf in pdfs:
            scan_pdf(os.path.join(project, pdf) if not os.path.isabs(pdf) else pdf, rep, ndl)
    else:
        rep.not_checked.append("PDF metadata: no PDF was given (pass --pdf), so Author, Creator and XMP fields were not read")
    rep.items.sort(key=lambda i: ({"FAIL": 0, "WARN": 1, "INFO": 2}[i["level"]], i["where"]))
    return rep


def self_test():
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "s"))
        spit(os.path.join(d, "main.tex"), "\\author{Jane Doe}\n% note from Jane\nOur previous work showed it.\n\\section*{Acknowledgements}\nThanks.\n")
        spit(os.path.join(d, "jane-draft.tex"), "x\n")
        rep = run(d, [], ["Jane Doe"], [], [])
        codes = {i["code"] for i in rep.items}
        for c in ("A01", "A03", "A04", "A05", "A08"):
            if c not in codes:
                fails.append("missing " + c)
        if not rep.not_checked:
            fails.append("a missing PDF must be reported as not checked")
    print("self-test: %s" % ("FAIL " + "; ".join(fails) if fails else "ok"))
    return 1 if fails else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Blind-review anonymity sweep")
    ap.add_argument("project", nargs="?")
    ap.add_argument("--pdf", action="append", default=[])
    ap.add_argument("--name", action="append", default=[], help="an author name as it might appear (repeatable)")
    ap.add_argument("--affiliation", action="append", default=[])
    ap.add_argument("--email", action="append", default=[])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.project:
        ap.print_usage()
        return 2
    rep = run(args.project, args.pdf, args.name, args.affiliation, args.email)
    if args.json:
        print(json.dumps({"findings": rep.items, "not_checked": rep.not_checked}, indent=1))
    else:
        for i in rep.items:
            print("%s %s %s %s" % (i["level"], i["code"], i["where"], i["message"]))
        for n in rep.not_checked:
            print("NOT_CHECKED %s" % n)
        fails = sum(1 for i in rep.items if i["level"] == "FAIL")
        print("sweep: %d FAIL, %d not checked%s" % (fails, len(rep.not_checked), "" if fails or rep.not_checked else "; clean for the checks listed above"))
    return 1 if any(i["level"] == "FAIL" for i in rep.items) else 0


if __name__ == "__main__":
    sys.exit(main())
