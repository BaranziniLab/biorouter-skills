#!/usr/bin/env python3
"""Static source pre-flight for a LaTeX manuscript. Standard library only, no network.

Part of the latex-manuscript-workbench skill. It reads the .tex and .bib files of
one project and reports problems a build does not catch. It never runs TeX and
never changes a file. Every finding has a code, a level (FAIL, WARN or INFO), the
file and line, and a sentence in plain words.

  python3 -I preflight.py PROJECT_DIR --main main.tex [--json] [--strict]
          [--min-dpi 300] [--column-width-in 3.3] [--prune-bib OUT.bib]
          [--lookup-list OUT.txt]

Exit codes: 0 no FAIL (and no WARN with --strict), 1 a FAIL, 2 bad usage.
Residue findings (placeholders, sample numbers) belong to the claim-evidence-integrity
skill: this script finds them, that skill decides what they should say.
"""
import argparse
import json
import os
import re
import struct
import sys

LEVEL_ORDER = {"FAIL": 0, "WARN": 1, "INFO": 2}
INPUT_RE = re.compile(r"\\(?:input|include|subfile)\s*\{([^}]+)\}")
CITE_RE = re.compile(r"\\(cite[a-z]*|parencite|textcite|autocite|footcite|citep|citet|citealp|citealt|citeauthor|citeyear|nocite)\*?\s*(?:\[[^\]]*\]\s*){0,2}\{([^}]*)\}")
REF_RE = re.compile(r"\\(ref|eqref|autoref|cref|Cref|vref|pageref|nameref)\*?\s*\{([^}]*)\}")
LABEL_RE = re.compile(r"\\label\s*\{([^}]*)\}")
GRAPHICS_RE = re.compile(r"\\includegraphics\*?\s*(?:\[([^\]]*)\])?\s*\{([^}]*)\}")
GRAPHICSPATH_RE = re.compile(r"\\graphicspath\s*\{((?:\s*\{[^}]*\}\s*)+)\}")
BEGIN_RE = re.compile(r"\\begin\s*\{([A-Za-z*]+)\}")
BIB_RE = re.compile(r"\\(?:bibliography|addbibresource)\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")
NATBIB = {"citep", "citet", "citealp", "citealt", "citeauthor", "citeyear"}
BIBLATEX = {"parencite", "textcite", "autocite", "footcite"}
NUMBERED_ENVS = {"equation", "align", "gather", "multline", "eqnarray", "flalign"}
PREFIX = {"figure": ("fig",), "figure*": ("fig",), "table": ("tab",), "table*": ("tab",),
          "section": ("sec",), "subsection": ("sec",), "subsubsection": ("sec",),
          "appendix": ("app", "sec"), "theorem": ("thm", "lem", "prop", "cor", "def", "thm"),
          "equation": ("eq",), "align": ("eq",), "gather": ("eq",)}
THEOREM_ENVS = ("theorem", "lemma", "proposition", "corollary", "definition")
RESIDUE = [
    (re.compile(r"\b(TODO|FIXME|XXX|TBD|TBC)\b"), "a to-do marker"),
    (re.compile(r"\[VERIFY\]|\[CITATION NEEDED\]|\[citation needed\]|\[REF\]"), "an unresolved marker"),
    (re.compile(r"\\todo\s*(?:\[[^\]]*\])?\s*\{"), "a todonotes note"),
    (re.compile(r"\blorem ipsum\b|\\lipsum", re.I), "placeholder filler text"),
    (re.compile(r"(?<![A-Za-z0-9])(?:\d*\.)?X{2,}\d*%?|\bN\s*=\s*X+\b|\b0\.X+\b|\bX\.X+\b"), "a sample number written as X"),
    (re.compile(r"\\textcolor\s*\{\s*red\s*\}|\\color\s*\{\s*red\s*\}"), "red marking text"),
    (re.compile(r"\\(?:hl|highlight)\s*\{"), "highlighted text"),
]
SKIP_RESIDUE_ENVS = ("verbatim", "lstlisting", "minted")


class Report:
    def __init__(self):
        self.items = []

    def add(self, code, level, file, line, msg):
        self.items.append({"code": code, "level": level, "file": file, "line": line, "message": msg})


def strip_comments(text):
    """Blank out % comments (not \\%), keeping line numbers. Returns (clean, comments)."""
    out, comments = [], []
    for i, line in enumerate(text.split("\n"), 1):
        m = re.search(r"(?<!\\)%", line)
        if m:
            comments.append((i, line[m.start():]))
            line = line[:m.start()]
        out.append(line)
    return "\n".join(out), comments


def read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def resolve_tex(project, base_dir, name):
    for cand in (name, name + ".tex"):
        p = os.path.normpath(os.path.join(base_dir, cand))
        if os.path.isfile(p):
            return p
        p = os.path.normpath(os.path.join(project, cand))
        if os.path.isfile(p):
            return p
    return None


def load_document(project, main, rep):
    """Return a list of (file, text, clean) in document order, following \\input."""
    docs, seen = [], set()

    def visit(path):
        if path in seen:
            return
        seen.add(path)
        text = read(path)
        clean, _ = strip_comments(text)
        docs.append((path, text, clean))
        pos = 0
        for m in INPUT_RE.finditer(clean):
            target = resolve_tex(project, os.path.dirname(path), m.group(1).strip())
            if target is None:
                line = clean.count("\n", 0, m.start()) + 1
                rep.add("P11", "FAIL", rel(project, path), line, "\\input target %r was not found" % m.group(1))
            else:
                visit(target)
    visit(main)
    return docs


def rel(project, path):
    return os.path.relpath(path, project)


def flatten(docs):
    """One stream of (file, line, char) positions in order: returns joined text and a mapper."""
    parts, offsets = [], []
    total = 0
    for path, _, clean in docs:
        parts.append(clean)
        offsets.append((total, path, clean))
        total += len(clean) + 1
    return "\n".join(parts), offsets


def locate(offsets, project, pos):
    for start, path, clean in reversed(offsets):
        if pos >= start:
            return rel(project, path), clean.count("\n", 0, pos - start) + 1
    return "?", 0


def check_nbsp(project, offsets, whole, rep):
    for m in re.finditer(r"(\w)[ \t]\\(cite[a-z]*|ref|eqref|autoref|cref|Cref)\b", whole):
        f, l = locate(offsets, project, m.start())
        rep.add("P01", "WARN", f, l, "a plain space before \\%s lets the line break there; use ~ (a non-breaking space)" % m.group(2))


def check_cite_style(project, offsets, whole, rep, style):
    used = {}
    for m in CITE_RE.finditer(whole):
        cmd = m.group(1)
        fam = "natbib" if cmd in NATBIB else "biblatex" if cmd in BIBLATEX else "plain" if cmd == "cite" else "other"
        used.setdefault(fam, []).append((cmd, m.start()))
    fams = [f for f in ("natbib", "biblatex", "plain") if f in used]
    if style:
        allowed = {"natbib": {"natbib"}, "biblatex": {"biblatex"}, "numeric": {"plain", "natbib"}, "plain": {"plain"}}[style]
        for fam in fams:
            if fam not in allowed:
                for cmd, pos in used[fam]:
                    f, l = locate(offsets, project, pos)
                    rep.add("P02", "WARN", f, l, "\\%s does not match the venue style %r" % (cmd, style))
    elif len(fams) > 1 and not (set(fams) == {"plain", "natbib"} and False):
        pos = used[fams[-1]][0][1]
        f, l = locate(offsets, project, pos)
        rep.add("P02", "WARN", f, l, "citation commands from different families are mixed (%s); pick the family the venue style uses" % ", ".join(fams))


def labels_with_context(whole):
    """Yield (label, env, pos) where env is the innermost environment or section command holding the label."""
    stack = []
    events = []
    for m in BEGIN_RE.finditer(whole):
        events.append((m.start(), "begin", m.group(1)))
    for m in re.finditer(r"\\end\s*\{([A-Za-z*]+)\}", whole):
        events.append((m.start(), "end", m.group(1)))
    for m in re.finditer(r"\\(section|subsection|subsubsection|chapter)\*?\s*(?:\[[^\]]*\])?\s*\{", whole):
        events.append((m.start(), "sec", m.group(1)))
    for m in LABEL_RE.finditer(whole):
        events.append((m.start(), "label", m.group(1)))
    events.sort()
    current_sec = None
    for pos, kind, val in events:
        if kind == "begin":
            stack.append(val)
        elif kind == "end":
            if val in stack:
                while stack and stack.pop() != val:
                    pass
        elif kind == "sec":
            current_sec = val
        else:
            env = None
            for e in reversed(stack):
                if e in PREFIX or e.rstrip("*") in NUMBERED_ENVS or e in THEOREM_ENVS:
                    env = e
                    break
            if env is None and current_sec:
                env = current_sec
            yield val, env, pos


def check_labels(project, offsets, whole, rep):
    seen = {}
    labels = []
    for label, env, pos in labels_with_context(whole):
        f, l = locate(offsets, project, pos)
        if label in seen:
            rep.add("P06", "FAIL", f, l, "label %r is defined twice (first at %s:%d)" % (label, seen[label][0], seen[label][1]))
        seen[label] = (f, l)
        labels.append((label, env, pos, f, l))
        prefixes = PREFIX.get(env or "", None) or (("thm", "lem", "prop", "cor", "def") if env in THEOREM_ENVS else None)
        if prefixes and not any(label.startswith(p + ":") for p in prefixes):
            rep.add("P05", "WARN", f, l, "label %r in a %s should start with %s" % (label, env, " or ".join(p + ":" for p in prefixes)))
        if env and env.endswith("*") and env.rstrip("*") in NUMBERED_ENVS:
            rep.add("P05", "WARN", f, l, "label %r sits in a starred (unnumbered) %s" % (label, env))
    refs = []
    for m in REF_RE.finditer(whole):
        for key in m.group(2).split(","):
            refs.append((key.strip(), m.start(), m.group(1)))
    for key, pos, cmd in refs:
        if key and key not in seen:
            f, l = locate(offsets, project, pos)
            rep.add("P06", "FAIL", f, l, "\\%s{%s} points to a label that is never defined" % (cmd, key))
    return labels, refs


def check_equations_and_figures(project, offsets, whole, rep, labels, refs):
    first_ref = {}
    for key, pos, _ in refs:
        first_ref.setdefault(key, pos)
    for label, env, pos, f, l in labels:
        base = (env or "").rstrip("*")
        if base in NUMBERED_ENVS and not (env or "").endswith("*"):
            nonum = re.search(r"\\(nonumber|notag)", whole[max(0, pos - 200):pos + 200])
            if label not in first_ref and not nonum:
                rep.add("P03", "WARN", f, l, "numbered equation %r is never referenced; reference it or remove the number" % label)
        if env in ("figure", "figure*"):
            if label not in first_ref:
                rep.add("P04", "WARN", f, l, "figure %r is never cited in the text" % label)
            elif first_ref[label] > pos:
                rep.add("P04", "WARN", f, l, "figure %r appears before its first mention; cite a figure before it appears" % label)


def check_theorem_restatement(project, offsets, whole, rep):
    seen = {}
    for env in THEOREM_ENVS:
        for m in re.finditer(r"\\begin\{%s\}(?:\[[^\]]*\])?(.*?)\\end\{%s\}" % (env, env), whole, re.S):
            body = re.sub(r"\\label\{[^}]*\}", "", m.group(1))
            norm = re.sub(r"\s+", " ", body).strip()
            head = " ".join(norm.split(" ")[:12]).lower()
            if len(head) < 30:
                continue
            f, l = locate(offsets, project, m.start())
            if head in seen and seen[head][0] != norm:
                rep.add("P08", "WARN", f, l, "a %s starts like the one at %s:%d but its text differs; check the restatement against the original" % (env, seen[head][1], seen[head][2]))
            seen.setdefault(head, (norm, f, l))


def graphics_paths(whole):
    paths = ["."]
    for m in GRAPHICSPATH_RE.finditer(whole):
        paths += re.findall(r"\{([^}]*)\}", m.group(1))
    return paths


def image_size(path):
    with open(path, "rb") as fh:
        head = fh.read(32)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:2] == b"\xff\xd8":
            fh.seek(2)
            while True:
                b = fh.read(1)
                while b and b != b"\xff":
                    b = fh.read(1)
                while b == b"\xff":
                    b = fh.read(1)
                if not b:
                    return None
                marker = b[0]
                if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                    seg = fh.read(7)
                    h, w = struct.unpack(">HH", seg[3:7])
                    return w, h
                ln = struct.unpack(">H", fh.read(2))[0]
                fh.seek(ln - 2, 1)
    return None


def width_in_inches(opts, column_in):
    m = re.search(r"width\s*=\s*([0-9.]+)\s*\\(linewidth|textwidth|columnwidth)", opts or "")
    if m and column_in:
        return float(m.group(1)) * column_in
    m = re.search(r"width\s*=\s*([0-9.]+)\s*(cm|mm|in|pt)", opts or "")
    if m:
        v, u = float(m.group(1)), m.group(2)
        return v * {"cm": 1 / 2.54, "mm": 1 / 25.4, "in": 1, "pt": 1 / 72.27}[u]
    return None


def check_graphics(project, offsets, whole, rep, min_dpi, column_in):
    paths = graphics_paths(whole)
    exts = ["", ".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg"]
    for m in GRAPHICS_RE.finditer(whole):
        name = m.group(2).strip()
        f, l = locate(offsets, project, m.start())
        found = None
        for p in paths:
            for e in exts:
                cand = os.path.normpath(os.path.join(project, p, name + e))
                if os.path.isfile(cand):
                    found = cand
                    break
            if found:
                break
        if not found:
            rep.add("P09", "FAIL", f, l, "image %r was not found in the project or on \\graphicspath" % name)
            continue
        ext = os.path.splitext(found)[1].lower()
        if ext in (".png", ".jpg", ".jpeg"):
            size = image_size(found)
            width = width_in_inches(m.group(1), column_in)
            hint = re.search(r"plot|chart|curve|roc|graph|bar|line", os.path.basename(found), re.I)
            if hint:
                rep.add("P09", "WARN", f, l, "%s is a raster file with a name that suggests a plot; plots belong in vector form (pdf or svg), micrographs in raster at the venue's resolution" % os.path.basename(found))
            if size and width:
                dpi = size[0] / width
                if dpi < min_dpi:
                    rep.add("P09", "WARN", f, l, "%s prints at about %d dpi at %.2f in wide, under the %d dpi minimum" % (os.path.basename(found), dpi, width, min_dpi))
        if ext == ".svg":
            rep.add("P09", "WARN", f, l, "an .svg is not read by pdfLaTeX; convert it to pdf first")


def check_paths(project, offsets, whole, rep):
    pat = re.compile(r"\\(input|include|includegraphics\*?|bibliography|addbibresource|graphicspath)\s*(?:\[[^\]]*\])?\s*\{+\s*(/|~|\.\./|[A-Za-z]:[\\/])([^}]*)")
    for m in pat.finditer(whole):
        f, l = locate(offsets, project, m.start())
        rep.add("P12", "WARN", f, l, "\\%s uses the path %r outside the project; it will not exist on the submission system and may show the author's folder names" % (m.group(1), (m.group(2) + m.group(3))[:50]))


def parse_bib(path):
    text = read(path)
    entries = {}
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,(.*?)(?=\n@|\Z)", text, re.S):
        kind, key, body = m.group(1).lower(), m.group(2), m.group(3)
        if kind in ("comment", "string", "preamble"):
            continue
        fields = {fm.group(1).lower(): fm.group(2) or fm.group(3) or "" for fm in re.finditer(r"(\w+)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|\"([^\"]*)\"|(\w+))", body)}
        # the regexp above captures bare words in group 4 as well; fold them in
        for fm in re.finditer(r"(\w+)\s*=\s*(\d+)\s*[,}\n]", body):
            fields.setdefault(fm.group(1).lower(), fm.group(2))
        entries[key] = (kind, fields, text[:m.start()].count("\n") + 1, m.group(0))
    return entries


REQUIRED = {"article": ("author", "title", "journal", "year"), "inproceedings": ("author", "title", "booktitle", "year"),
            "book": ("title", "publisher", "year"), "misc": ("title", "year")}


def check_bib(project, offsets, whole, rep, prune_to, lookup_to):
    names = []
    for m in BIB_RE.finditer(whole):
        names += [n.strip() for n in m.group(1).split(",") if n.strip()]
    cited = set()
    for m in CITE_RE.finditer(whole):
        if m.group(1) == "nocite" and m.group(2).strip() == "*":
            cited.add("*")
        cited.update(k.strip() for k in m.group(2).split(",") if k.strip())
    entries = {}
    for n in names:
        p = os.path.join(project, n if n.endswith(".bib") else n + ".bib")
        if not os.path.isfile(p):
            rep.add("P07", "FAIL", n, 0, "bibliography file %r was not found" % n)
            continue
        for k, v in parse_bib(p).items():
            entries[k] = (v, os.path.basename(p))
    if not names:
        return
    for k in sorted(cited - {"*"}):
        if k not in entries:
            rep.add("P07", "FAIL", "", 0, "\\cite key %r is not in the bibliography file" % k)
    lookup = []
    for k, ((kind, fields, line, raw), fname) in sorted(entries.items()):
        if "*" not in cited and k not in cited:
            rep.add("P07", "INFO", fname, line, "bib entry %r is never cited (removing it keeps the file honest)" % k)
        missing = [r for r in REQUIRED.get(kind, ("title", "year")) if not fields.get(r)]
        if fields.get("author", "").strip().lower() in ("anonymous", "unknown"):
            missing.append("a real author (it says Anonymous)")
        if missing:
            rep.add("P07", "WARN", fname, line, "bib entry %r (%s) lacks %s" % (k, kind, ", ".join(missing)))
        if missing or not fields.get("doi"):
            lookup.append("%s\t%s\t%s" % (k, fields.get("doi", ""), fields.get("title", "")))
    if lookup_to:
        with open(lookup_to, "x") as fh:
            fh.write("# key, doi, title: entries to check against Crossref, PubMed or DBLP. This script made no network call.\n")
            fh.write("\n".join(lookup) + "\n")
    if prune_to:
        with open(prune_to, "x") as fh:
            for k, ((kind, fields, line, raw), fname) in sorted(entries.items()):
                if "*" in cited or k in cited:
                    fh.write(raw.rstrip() + "\n\n")


def check_residue(project, docs, rep):
    for path, text, clean in docs:
        # skip verbatim-like environments
        mask = clean
        for env in SKIP_RESIDUE_ENVS:
            mask = re.sub(r"\\begin\{%s\}.*?\\end\{%s\}" % (env, env), lambda mm: re.sub(r"[^\n]", " ", mm.group(0)), mask, flags=re.S)
        for pat, what in RESIDUE:
            for m in pat.finditer(mask):
                rep.add("P10", "FAIL", rel(project, path), mask.count("\n", 0, m.start()) + 1,
                        "%s: %r. Settle it with the claim-evidence-integrity skill before submission" % (what, m.group(0)[:40]))
        # comments carrying markers are residue too, but only INFO
        _, comments = strip_comments(text)
        for ln, c in comments:
            if re.search(r"\b(TODO|FIXME|XXX)\b", c):
                rep.add("P10", "INFO", rel(project, path), ln, "a comment carries a marker: %r" % c[:50])


def run(project, main, style=None, min_dpi=300, column_in=None, prune_to=None, lookup_to=None):
    project = os.path.realpath(project)
    rep = Report()
    main_path = os.path.join(project, main)
    if not os.path.isfile(main_path):
        raise SystemExit("main file not found: %s" % main_path)
    docs = load_document(project, main_path, rep)
    whole, offsets = flatten(docs)
    check_nbsp(project, offsets, whole, rep)
    check_cite_style(project, offsets, whole, rep, style)
    labels, refs = check_labels(project, offsets, whole, rep)
    check_equations_and_figures(project, offsets, whole, rep, labels, refs)
    check_theorem_restatement(project, offsets, whole, rep)
    check_graphics(project, offsets, whole, rep, min_dpi, column_in)
    check_paths(project, offsets, whole, rep)
    check_bib(project, offsets, whole, rep, prune_to, lookup_to)
    check_residue(project, docs, rep)
    rep.items.sort(key=lambda i: (LEVEL_ORDER[i["level"]], i["file"], i["line"], i["code"]))
    return rep.items


def main(argv=None):
    ap = argparse.ArgumentParser(description="Static LaTeX source pre-flight")
    ap.add_argument("project")
    ap.add_argument("--main", default="main.tex")
    ap.add_argument("--style", choices=["natbib", "biblatex", "numeric", "plain"], help="the citation family the venue style needs")
    ap.add_argument("--min-dpi", type=int, default=300)
    ap.add_argument("--column-width-in", type=float, help="text width in inches, to turn width=0.5\\linewidth into inches")
    ap.add_argument("--prune-bib", help="write a copy of the .bib without uncited entries (refuses to overwrite)")
    ap.add_argument("--lookup-list", help="write the entries worth checking online (refuses to overwrite)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="a WARN also fails")
    args = ap.parse_args(argv)
    items = run(args.project, args.main, args.style, args.min_dpi, args.column_width_in, args.prune_bib, args.lookup_list)
    if args.json:
        print(json.dumps(items, indent=1))
    else:
        for i in items:
            print("%s %s %s:%s %s" % (i["level"], i["code"], i["file"], i["line"], i["message"]))
        counts = {lv: sum(1 for i in items if i["level"] == lv) for lv in LEVEL_ORDER}
        print("preflight: %d FAIL, %d WARN, %d INFO" % (counts["FAIL"], counts["WARN"], counts["INFO"]))
    bad = any(i["level"] == "FAIL" for i in items) or (args.strict and any(i["level"] == "WARN" for i in items))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
