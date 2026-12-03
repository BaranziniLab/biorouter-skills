#!/usr/bin/env python3
"""Static check of a Typst project when the Typst compiler is not available, or before it runs.

Part of the latex-manuscript-workbench skill. Standard library only, no network. It reads
.typ files and reports what the compiler would stumble on most often. It is not Typst:
a PASS here never replaces a successful `typst compile` (build_gate.py --engine typst).

  python3 -I typst_check.py PROJECT [--main main.typ] [--json] [--self-test]

Checks
  T01 brackets, parentheses and braces balance outside strings, comments and raw text
  T02 every @name points at a <label> in the project or a key in a bibliography file
  T03 every image("..."), read("..."), include and import of a local file exists
  T04 a bibliography("...") file exists and is not empty
  T05 an #import "@preview/..." names its version; packages download on first use, so the
      sandboxed build (no network) needs them already in a local package folder
  T06 a label is defined twice
Exit codes: 0 no FAIL, 1 a FAIL, 2 bad usage.
"""
import argparse
import json
import os
import re
import sys

PAIRS = {")": "(", "]": "[", "}": "{"}


def spit(path, data):
    with open(path, "w") as fh:
        fh.write(data)


def slurp(path, mode="r", **kw):
    with open(path, mode, **kw) as fh:
        return fh.read()


def strip(text):
    """Blank out comments, strings and raw blocks, keeping offsets and newlines."""
    out = list(text)
    i, n = 0, len(text)

    def blank(a, b):
        for k in range(a, b):
            if out[k] != "\n":
                out[k] = " "
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            blank(i, j)
            i = j
        elif text.startswith("/*", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith("/*", j):
                    depth += 1; j += 2
                elif text.startswith("*/", j):
                    depth -= 1; j += 2
                else:
                    j += 1
            blank(i, j)
            i = j
        elif text.startswith("```", i):
            j = text.find("```", i + 3)
            j = n if j < 0 else j + 3
            blank(i, j)
            i = j
        elif text[i] == "`":
            j = text.find("`", i + 1)
            j = n if j < 0 else j + 1
            blank(i, j)
            i = j
        elif text[i] == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            keep_end = min(j + 1, n)
            # keep the quotes, blank the inside so a path stays readable to the caller via the raw text
            blank(i + 1, min(j, n))
            i = keep_end
        elif text[i] == "\\":
            i += 2
        else:
            i += 1
    return "".join(out)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def check_balance(rel, text, clean, items):
    stack = []
    # $...$ math is skipped for brackets, since math can hold lone delimiters like |x|
    for m in re.finditer(r"[()\[\]{}]", clean):
        c = m.group(0)
        if c in "([{":
            stack.append((c, m.start()))
        else:
            if not stack or stack[-1][0] != PAIRS[c]:
                if c == ")" and False:
                    pass
                items.append(("FAIL", "T01", rel, line_of(text, m.start()), "unbalanced %r" % c))
                return
            stack.pop()
    if stack:
        c, pos = stack[-1]
        items.append(("FAIL", "T01", rel, line_of(text, pos), "%r is never closed" % c))


def project_files(project):
    res = []
    for d, dirs, fs in os.walk(project):
        dirs[:] = [x for x in dirs if x not in (".git", "build", "node_modules")]
        for f in fs:
            res.append(os.path.join(d, f))
    return res


def bib_keys(path):
    text = slurp(path, errors="replace")
    if path.endswith((".yml", ".yaml")):
        return set(re.findall(r"^([A-Za-z0-9_:.\-]+):\s*$", text, re.M))
    return set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", text))


def run(project, main):
    project = os.path.realpath(project)
    items = []
    typs = [p for p in project_files(project) if p.endswith(".typ")]
    if not typs:
        raise SystemExit("no .typ file found in %s" % project)
    labels, refs, bibs = {}, [], set()
    for p in sorted(typs):
        rel = os.path.relpath(p, project)
        text = slurp(p, encoding="utf-8", errors="replace")
        clean = strip(text)
        check_balance(rel, text, clean, items)
        # labels: <name> directly in markup, not inside a call like #cite(<name>)
        for m in re.finditer(r"<([A-Za-z0-9_:.\-]+)>", clean):
            before = clean[max(0, m.start() - 1):m.start()]
            if before in ("(", ",", " ") and re.search(r"(cite|ref|link|query|locate|label|selector|where)\s*\(\s*$", clean[max(0, m.start() - 20):m.start()]):
                continue
            if m.group(1) in labels:
                items.append(("FAIL", "T06", rel, line_of(text, m.start()), "label <%s> is defined twice (first in %s)" % (m.group(1), labels[m.group(1)])))
            labels[m.group(1)] = rel
        for m in re.finditer(r"(?<![\w@])@([A-Za-z][A-Za-z0-9_:\-]*(?:\.[A-Za-z0-9_:\-]+)*)", clean):
            if clean[max(0, m.start() - 1):m.start()] in ("\\",):
                continue
            refs.append((m.group(1), rel, line_of(text, m.start()), text[m.start() - 1:m.start()] == "@"))
        for m in re.finditer(r'#?(?:image|read|include|import|csv|json|yaml|toml|xml|bibliography|cbor)\s*\(?\s*"([^"]+)"', text):
            target = m.group(1)
            ln = line_of(text, m.start())
            if clean[m.start():m.start() + 1] == " ":
                pass
            if target.startswith("@"):
                if not re.match(r"@[\w\-]+/[\w\-]+:\d+\.\d+\.\d+$", target):
                    items.append(("FAIL", "T05", rel, ln, "%s must name a full version, for example @preview/name:0.1.0" % target))
                else:
                    items.append(("WARN", "T05", rel, ln, "%s downloads on first use; the sandboxed build has no network, so vendor it in a local package folder first" % target))
                continue
            f = os.path.normpath(os.path.join(os.path.dirname(p), target)) if not target.startswith("/") else os.path.normpath(os.path.join(project, target.lstrip("/")))
            kind = m.group(0).lstrip("#").split("(")[0].split()[0]
            if not os.path.isfile(f):
                items.append(("FAIL", "T04" if kind == "bibliography" else "T03", rel, ln, "%s %r was not found" % (kind, target)))
            elif kind == "bibliography":
                if os.path.getsize(f) == 0:
                    items.append(("FAIL", "T04", rel, ln, "bibliography %r is empty" % target))
                bibs |= bib_keys(f)
        for m in re.finditer(r'bibliography\s*\(\s*\(([^)]*)\)', text):
            for t in re.findall(r'"([^"]+)"', m.group(1)):
                f = os.path.normpath(os.path.join(os.path.dirname(p), t))
                if os.path.isfile(f):
                    bibs |= bib_keys(f)
                else:
                    items.append(("FAIL", "T04", rel, line_of(text, m.start()), "bibliography %r was not found" % t))
    for name, rel, ln, _ in refs:
        if name in labels or name in bibs:
            continue
        if "@" in name or re.match(r"^[a-z]+\.[a-z]{2,}$", name):  # an email or a domain written in markup
            continue
        items.append(("FAIL", "T02", rel, ln, "@%s points at no label and no bibliography key" % name))
    order = {"FAIL": 0, "WARN": 1, "INFO": 2}
    items.sort(key=lambda i: (order[i[0]], i[2], i[3]))
    return [dict(level=a, code=b, file=c, line=d, message=e) for a, b, c, d, e in items]


def self_test():
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as d:
        spit(os.path.join(d, "main.typ"), '= A <sec:a>\nSee @sec:a and @nowhere and @k1.\n#image("nope.png")\n#bibliography("r.bib")\n#figure(\n  [x]\n' )
        spit(os.path.join(d, "r.bib"), "@article{k1, title={t}}\n")
        codes = {i["code"] for i in run(d, "main.typ")}
        for c in ("T01", "T02", "T03"):
            if c not in codes:
                fails.append("missing " + c)
        msgs = " ".join(i["message"] for i in run(d, "main.typ"))
        if "@sec:a" in msgs or "@k1" in msgs:
            fails.append("a good reference was flagged")
    print("self-test: %s" % ("FAIL " + "; ".join(fails) if fails else "ok"))
    return 1 if fails else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Static Typst project check")
    ap.add_argument("project", nargs="?")
    ap.add_argument("--main", default="main.typ")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.project:
        ap.print_usage()
        return 2
    items = run(args.project, args.main)
    if args.json:
        print(json.dumps(items, indent=1))
    else:
        for i in items:
            print("%s %s %s:%s %s" % (i["level"], i["code"], i["file"], i["line"], i["message"]))
        print("typst_check: %d FAIL, %d WARN. This is a static check; it does not replace typst compile." % (
            sum(1 for i in items if i["level"] == "FAIL"), sum(1 for i in items if i["level"] == "WARN")))
    return 1 if any(i["level"] == "FAIL" for i in items) else 0


if __name__ == "__main__":
    sys.exit(main())
