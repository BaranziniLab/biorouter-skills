#!/usr/bin/env python3
"""Check an audit run folder against the quality gate before the report goes to anyone.

One level marker is used everywhere: a line that is exactly `Level: N` (N from 1 to 4). Every
finding file has exactly one; the report's headline is one such line under the heading
"Severity headline". Older spellings (`**Level 2**`, `## Level 2`) are reported as errors and
never counted, because a gate that reads only one spelling can pass a folder full of findings.

Run layout (names are fixed):
  input_manifest.md  audit_report.md  dispositions.md
  findings/numbers/*.md   findings/images/*.md     (one file per finding, or _clean.md or _inapplicable.md)

  python3 -I check_audit.py RUN_DIR [--json out.json]

Exit status: 0 every hard gate passes, 1 a hard gate fails, 2 the folder cannot be read.
Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

TRACKS = ("numbers", "images")
MARK = re.compile(r"^Level: ([1-4])\s*$", re.M)
OLD_MARKS = re.compile(r"(\*\*Level [1-4]\*\*|^#+\s*Level [1-4]\b|^Level [1-4]\s*$|^Severity:? ?[1-4]\s*$)", re.M | re.I)
VERDICT = re.compile(r"\b(fraud\w*|fabricat\w*|falsif\w*|forg(?:ed|ery)|intentional(?:ly)?|deliberate(?:ly)?|cheat\w*|guilty|liar|lying|dishonest\w*)\b", re.I)
REPORT_SECTIONS = ["Paper under audit", "Materials consulted", "What was run", "Findings", "Severity headline",
                   "Requested raw data", "Next steps for the person", "Not audited", "Confidence"]
NO_CONTACT = "No contact with an editor, an integrity office or the authors was made by this audit."
FINDING_PARTS = [r"^- Paper:", r"^- Location:", r"^- Source artefact:", r"^## What was observed", r"^## Why this matters",
                 r"^## Requested raw data", r"^## Closest benign explanation", MARK.pattern]
NUMBERS_EXTRA = r"^## Recomputation"
IMAGES_EXTRA = r"^## Transformation"


def read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def findings(run):
    out = []
    for t in TRACKS:
        d = os.path.join(run, "findings", t)
        if not os.path.isdir(d):
            out.append((t, None))
            continue
        for f in sorted(os.listdir(d)):
            if f.endswith(".md"):
                out.append((t, os.path.join(d, f)))
    return out


def run_gate(run: str) -> dict:
    hard, soft = [], []

    def fail(gate, msg):
        hard.append({"gate": gate, "message": msg})

    def warn(gate, msg):
        soft.append({"gate": gate, "message": msg})

    man = os.path.join(run, "input_manifest.md")
    if not os.path.isfile(man) or not read(man).strip():
        fail("G1", "input_manifest.md is missing or empty")
    else:
        text = read(man)
        if not re.search(r"^#+\s*(Attempted but blocked|Not examined)", text, re.M | re.I):
            fail("G1", "input_manifest.md has no 'Attempted but blocked' or 'Not examined' section (write 'none' if nothing was blocked)")
    per_track = {t: [] for t in TRACKS}
    levels = {}
    for t, path in findings(run):
        if path is None:
            fail("G2", f"findings/{t}/ is missing")
            continue
        per_track[t].append(path)
    for t in TRACKS:
        files = per_track[t]
        if not files:
            fail("G2", f"findings/{t}/ has no file: write a finding, _clean.md (it ran and found nothing) or _inapplicable.md (it does not apply)")
            continue
        names = {os.path.basename(f) for f in files}
        for f in files:
            base = os.path.basename(f)
            text = read(f)
            rel = os.path.relpath(f, run)
            if base in {"_clean.md", "_inapplicable.md"}:
                if len(text.split()) < 25:
                    fail("G2", f"{rel} says almost nothing: list what was checked and what was not")
                if base == "_clean.md" and not re.search(r"(checked|ran|run|swept)", text, re.I):
                    fail("G2", f"{rel} does not say what was run")
                continue
            if OLD_MARKS.search(text):
                fail("G3", f"{rel} uses an older level spelling; write one line `Level: N`")
            marks = MARK.findall(text)
            if len(marks) != 1:
                fail("G3", f"{rel} must have exactly one `Level: N` line, found {len(marks)}")
            else:
                levels[rel] = int(marks[0])
            need = list(FINDING_PARTS) + [NUMBERS_EXTRA if t == "numbers" else IMAGES_EXTRA]
            for pat in need:
                if not re.search(pat, text, re.M):
                    fail("G3", f"{rel} is missing a required part matching {pat!r}")
            if t == "numbers":
                rec = re.search(r"^## Recomputation\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
                if rec and len(rec.group(1).strip()) < 30:
                    warn("S4", f"{rel} gives no arithmetic under Recomputation: write the formula, the inputs and the result")
            if levels.get(rel, 0) >= 3:
                raw = re.search(r"^## Requested raw data\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
                if raw and len(raw.group(1).strip()) < 40:
                    warn("S2", f"{rel} is Level {levels[rel]} and the raw data it asks for is not specific")
            if VERDICT.search(text):
                fail("G7", f"{rel} uses verdict language ({VERDICT.search(text).group(0)!r}); describe the inconsistency")
        if "_clean.md" in names and "_inapplicable.md" in names:
            warn("S1", f"findings/{t}/ has both _clean.md and _inapplicable.md")
    rep = os.path.join(run, "audit_report.md")
    if not os.path.isfile(rep):
        fail("G4", "audit_report.md is missing")
        rtext = ""
    else:
        rtext = read(rep)
        for s in REPORT_SECTIONS:
            if not re.search(r"^#+\s*(\d+\.?\s*)?" + re.escape(s), rtext, re.M | re.I):
                fail("G4", f"audit_report.md has no section '{s}'")
        if NO_CONTACT not in rtext:
            fail("G4", "audit_report.md must carry the no-contact statement from the template")
        for m in re.findall(r"findings/(?:numbers|images)/[A-Za-z0-9._-]+\.md", rtext):
            if not os.path.isfile(os.path.join(run, m)):
                fail("G5", f"the report cites {m}, which does not exist")
        if VERDICT.search(rtext):
            fail("G7", f"audit_report.md uses verdict language ({VERDICT.search(rtext).group(0)!r})")
        if OLD_MARKS.search(rtext):
            fail("G6", "audit_report.md uses an older level spelling; write one line `Level: N`")
        head = re.search(r"Severity headline[^\n]*\n+(?:[^\n]*\n+){0,3}?^Level: ([1-4])\s*$", rtext, re.M | re.I)
        top = max(levels.values()) if levels else 0
        if levels and not head:
            fail("G6", "the report has findings but no `Level: N` line under 'Severity headline'")
        elif head and int(head.group(1)) != top:
            fail("G6", f"the report headline is Level {head.group(1)} but the highest finding is Level {top}; the headline is the maximum, not an average or a count")
        elif not levels and head:
            fail("G6", "the report states a headline level but no finding carries one")
        for rel, lv in levels.items():
            if lv >= 2 and os.path.isfile(os.path.join(run, rel)):
                t = read(os.path.join(run, rel))
                m = re.search(r"^## Requested raw data\s*\n(.*?)(?=^## |\Z)", t, re.M | re.S)
                if not m or len(m.group(1).strip()) < 15:
                    fail("G3", f"{rel} is Level {lv} and names no raw data to resolve it")
        if not re.search(r"^#+\s*(\d+\.?\s*)?Not audited\s*\n+\S", rtext, re.M | re.I):
            warn("S5", "the 'Not audited' section is empty")
    dis = os.path.join(run, "dispositions.md")
    if os.path.isfile(dis):
        lines = [l for l in read(dis).splitlines() if l.strip()]
        chain = os.path.join(run, ".dispositions.chain")
        stored = {}
        if os.path.isfile(chain):
            for l in read(chain).splitlines():
                n, h = l.split(":", 1)
                stored[int(n)] = h
        for l in lines:
            if not re.match(r"^\d{4}-\d{2}-\d{2} \| [^|]+ \| [^|]+ \| .+", l):
                fail("G8", f"dispositions.md line not in 'DATE | finding | decision | by whom' form: {l[:60]!r}")
        pref = hashlib.sha256()
        new = []
        for i, l in enumerate(lines, start=1):
            pref.update((l + "\n").encode())
            h = pref.hexdigest()
            if i in stored and stored[i] != h:
                fail("G8", f"dispositions.md was edited before line {i}: the list is append-only")
                break
            if i not in stored:
                new.append(f"{i}:{h}")
        if len(stored) > len(lines):
            fail("G8", "dispositions.md has fewer lines than before: the list is append-only")
        if not any(g["gate"] == "G8" for g in hard) and new:
            with open(chain, "a", encoding="utf-8") as fh:
                fh.write("\n".join(new) + "\n")
    else:
        warn("S3", "no dispositions.md yet; every decision about a finding goes there, one line at a time")
    return {"run": run, "hard_failures": hard, "soft_warnings": soft, "levels": levels,
            "passed": not hard}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run_dir")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.run_dir):
        print(f"not a folder: {a.run_dir}", file=sys.stderr)
        return 2
    try:
        res = run_gate(a.run_dir)
    except (OSError, UnicodeDecodeError) as e:
        print(f"cannot read the run folder: {e}", file=sys.stderr)
        return 2
    for f in res["hard_failures"]:
        print(f"FAIL {f['gate']}: {f['message']}")
    for f in res["soft_warnings"]:
        print(f"warn {f['gate']}: {f['message']}")
    print("quality gate: " + ("passed" if res["passed"] else f"{len(res['hard_failures'])} hard failure(s)"))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
