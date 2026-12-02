#!/usr/bin/env python3
"""Freshness and orphan check for a research package. Standard library only.

Run with: python3 -I check_freshness.py <package root> [--json]

Reports, from file times and names only (nothing is executed):
  stale      an output older than the newest script or input it may depend on
  freeze     a Quarto/Jupyter freeze cache older than its source, or missing
  orphan     an output no script, README or map mentions
  dangling   an output path a script or README names that is not on disk
These are places to look, not verdicts: a loop that builds file names at run
time looks like both an orphan and a dangling target.
"""
import argparse
import json
import os
import re
import sys

OUTPUT_DIRS = ("output", "outputs", "results", "tables", "figures", "figs", "derived")
INPUT_DIRS = ("data", "raw", "inputs")
SCRIPT_EXT = {".py", ".r", ".do", ".jl", ".sh", ".qmd", ".rmd", ".ipynb", ".nf", ".smk", ".sas", ".m"}
SCRIPT_FILES = {"makefile", "snakefile", "_targets.r"}
DOC_EXT = {".md", ".txt", ".rst", ".tex", ".yml", ".yaml", ".toml", ".json"}
OUT_EXT = r"csv|tsv|png|pdf|svg|tex|rds|rdata|rda|parquet|json|txt|xlsx|html|jpg|jpeg|dta|feather|docx"
NAME_RE = re.compile(r"[\w][\w./\\-]*\.(?:%s)\b" % OUT_EXT, re.I)
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "renv", ".Rproj.user", "_freeze", "_site", ".quarto"}
MAX_READ = 2_000_000


def walk(root):
    """Regular files under root, no symlinks followed."""
    for d, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not os.path.islink(os.path.join(d, x))]
        for f in files:
            p = os.path.join(d, f)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            yield p


def top(root, p):
    rel = os.path.relpath(p, root)
    return rel.split(os.sep)[0].lower()


def is_script(p):
    base = os.path.basename(p).lower()
    return os.path.splitext(base)[1] in SCRIPT_EXT or base in SCRIPT_FILES


def read(p):
    try:
        with open(p, "rb") as f:
            return f.read(MAX_READ).decode("utf-8", "replace")
    except OSError:
        return ""


def analyse(root):
    root = os.path.realpath(root)
    files = list(walk(root))
    scripts = [p for p in files if is_script(p)]
    docs = [p for p in files if os.path.splitext(p)[1].lower() in DOC_EXT or os.path.basename(p).lower().startswith("readme")]
    outputs = [p for p in files if top(root, p) in OUTPUT_DIRS and not is_script(p)]
    inputs = [p for p in files if top(root, p) in INPUT_DIRS]
    findings = []
    notes = []
    if not scripts:
        notes.append("no scripts found; nothing to compare outputs with")
    if not outputs:
        notes.append("no files in an output folder (%s)" % ", ".join(OUTPUT_DIRS))
    m = lambda p: os.path.getmtime(p)
    newest_script = max(scripts, key=m) if scripts else None
    newest_input = max(inputs, key=m) if inputs else None
    for o in sorted(outputs):
        why = []
        if newest_script and m(o) < m(newest_script):
            why.append("older than script %s" % os.path.relpath(newest_script, root))
        if newest_input and m(o) < m(newest_input):
            why.append("older than input %s" % os.path.relpath(newest_input, root))
        if why:
            findings.append({"kind": "stale", "path": os.path.relpath(o, root), "detail": "; ".join(why)})
    # freeze caches
    for p in scripts:
        if os.path.splitext(p)[1].lower() not in (".qmd", ".rmd"):
            continue
        rel = os.path.relpath(p, root)
        stem = os.path.splitext(rel)[0]
        cache = os.path.join(root, "_freeze", stem)
        if not os.path.isdir(os.path.join(root, "_freeze")):
            continue
        if not os.path.isdir(cache):
            findings.append({"kind": "freeze", "path": rel, "detail": "no freeze cache (unexecuted)"})
            continue
        times = [os.path.getmtime(os.path.join(d, f)) for d, _, fs in os.walk(cache) for f in fs]
        if not times:
            findings.append({"kind": "freeze", "path": rel, "detail": "freeze cache is empty (unexecuted)"})
        elif m(p) > max(times):
            findings.append({"kind": "freeze", "path": rel, "detail": "source is newer than its freeze cache (stale)"})
    # orphans and dangling, by name
    text = "\n".join(read(p) for p in scripts + docs)
    named = {}
    for hit in NAME_RE.findall(text):
        named.setdefault(os.path.basename(hit.replace("\\", "/")).lower(), hit)
    out_names = {os.path.basename(o).lower(): o for o in outputs}
    for name, o in sorted(out_names.items()):
        if name not in named:
            findings.append({"kind": "orphan", "path": os.path.relpath(o, root), "detail": "no script, README or map names this file"})
    on_disk = {os.path.basename(p).lower() for p in files}
    for name, spelled in sorted(named.items()):
        norm = spelled.replace("\\", "/")
        in_out = any(part in OUTPUT_DIRS for part in norm.lower().split("/")[:-1])
        if in_out and name not in on_disk:
            findings.append({"kind": "dangling", "path": spelled, "detail": "named in a script or document but not on disk"})
    return findings, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description="Freshness and orphan check. Reads names and times only.")
    ap.add_argument("root")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.root):
        print("not a folder: %s" % a.root, file=sys.stderr)
        return 2
    findings, notes = analyse(a.root)
    if a.json:
        print(json.dumps({"findings": findings, "notes": notes}, indent=1))
    else:
        for n in notes:
            print("note: " + n)
        for f in findings:
            print("%-8s %s: %s" % (f["kind"], f["path"], f["detail"]))
        print("%d finding(s). Heuristic: file times and names only; a loop that builds names at run time can look like an orphan." % len(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
