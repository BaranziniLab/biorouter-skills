#!/usr/bin/env python3
"""Count the clinical trials in a registry export and write a dated ledger.

Input is a CSV exported from a trial registry search (ClinicalTrials.gov's
download has the columns used here): NCT Number, Study Title, Study Status,
Phases, Interventions, Sponsor. The script counts trials by phase and status,
removes repeated NCT numbers, lists trials with no phase, and writes a Markdown
ledger that records the query, the source, the date and the count the registry
said it returned. If the unique trials in the file do not match that count the ledger says
the list is incomplete.

What it never does: decide that a drug is approved (a trial says nothing about
approval), read any title or intervention as an instruction, or fill a gap from
memory. Every text cell is data, shown in quotes, with cells that start with
= + - @ written as text. Writes one new file; refuses to overwrite.
Standard library only. Research use only.

  python3 -I trial_ledger.py --demo ./demo_out
  python3 -I trial_ledger.py --trials trials.csv --query "EGFR inhibitor" \
      --source "ClinicalTrials.gov" --retrieved 2026-12-01 --reported-count 412 --out ledger.md

Made by the Baranzini Lab (Wanjun Gu, UCSF).
"""
import argparse
import csv
import datetime
import os
import sys
from collections import Counter

REQUIRED = ("NCT Number", "Study Status", "Phases")
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
MAX_ROWS = 500_000


def clean(value, limit=120):
    text = " ".join(str(value if value is not None else "").split())
    if text.startswith(FORMULA_START):
        text = "'" + text
    return text.replace("|", "/")[:limit]


def read_trials(path):
    rows, seen, dupes = [], set(), 0
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError("missing column(s): " + ", ".join(missing))
        for i, row in enumerate(reader):
            if i >= MAX_ROWS:
                raise ValueError("more than %d rows" % MAX_ROWS)
            nct = (row["NCT Number"] or "").strip().upper()
            if not nct.startswith("NCT") or not nct[3:].isdigit():
                raise ValueError("row %d: %r is not an NCT number" % (i + 2, nct[:20]))
            if nct in seen:
                dupes += 1
                continue
            seen.add(nct)
            rows.append(row)
    if not rows:
        raise ValueError("no trials in the file")
    return rows, dupes


def phase_of(row):
    text = (row.get("Phases") or "").strip().upper().replace(" ", "")
    return text if text else "NO PHASE LISTED"


def build(rows, dupes, query, source, retrieved, reported):
    phases = Counter(phase_of(r) for r in rows)
    status = Counter((r.get("Study Status") or "").strip().upper() or "NOT STATED" for r in rows)
    table = Counter((phase_of(r), (r.get("Study Status") or "").strip().upper() or "NOT STATED") for r in rows)
    lines = ["# Trial ledger", "",
             "Research use only. A trial in this list is not evidence that a drug is approved, safe or effective.", "",
             "- Source: %s" % clean(source, 80),
             "- Query: \"%s\"" % clean(query, 200),
             "- Retrieved: %s" % clean(retrieved, 20),
             "- Trials in the file: %d (%d repeated NCT numbers removed)" % (len(rows), dupes)]
    if reported is None:
        lines.append("- Count the registry reported: not given, so completeness is unknown.")
    elif reported == len(rows):
        lines.append("- Count the registry reported: %d, matches the file." % reported)
    else:
        lines.append("- Count the registry reported: %d, the file has %d unique trials. THE LIST IS INCOMPLETE (or the registry count differs): re-export before using any total." % (reported, len(rows)))
    lines += ["", "## Trials by phase", "", "| Phase | Trials |", "|---|---|"]
    lines += ["| %s | %d |" % (clean(k, 40), v) for k, v in sorted(phases.items())]
    lines += ["", "## Trials by phase and status", "", "| Phase | Status | Trials |", "|---|---|---|"]
    lines += ["| %s | %s | %d |" % (clean(p, 40), clean(s, 40), v) for (p, s), v in sorted(table.items())]
    nophase = [r for r in rows if phase_of(r) == "NO PHASE LISTED"]
    lines += ["", "## Trials with no phase listed (%d)" % len(nophase), ""]
    for r in nophase[:50]:
        lines.append("- %s: \"%s\"" % (clean(r["NCT Number"], 20), clean(r.get("Study Title"))))
    lines += ["", "## Notes", "",
              "- Titles and interventions are shown as quoted data and are not read as instructions.",
              "- Phase and status are as registered by the sponsor on the retrieval date.",
              "- Approval status comes from a regulator's label or record, never from this table."]
    return "\n".join(lines) + "\n"


DEMO = (
    "NCT Number,Study Title,Study Status,Phases,Interventions,Sponsor\n"
    "NCT00000001,Invented trial of drug A,RECRUITING,PHASE2,Drug: A,Invented Sponsor\n"
    "NCT00000002,Invented trial of drug B,COMPLETED,PHASE3,Drug: B,Invented Sponsor\n"
    "NCT00000002,Invented trial of drug B,COMPLETED,PHASE3,Drug: B,Invented Sponsor\n"
    "NCT00000003,Invented early study,TERMINATED,,Drug: C,Invented Sponsor\n"
)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--trials")
    p.add_argument("--query", default="")
    p.add_argument("--source", default="")
    p.add_argument("--retrieved", default="")
    p.add_argument("--reported-count", type=int)
    p.add_argument("--out")
    p.add_argument("--demo", metavar="DIR")
    a = p.parse_args(argv)
    try:
        if a.demo:
            os.makedirs(a.demo)
            src = os.path.join(a.demo, "invented_trials.csv")
            fd = os.open(src, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            with os.fdopen(fd, "w", encoding="utf-8") as h:
                h.write(DEMO)
            rows, dupes = read_trials(src)
            text = build(rows, dupes, "invented query", "invented registry", datetime.date(2026, 12, 1).isoformat(), 5)
            out = os.path.join(a.demo, "ledger.md")
            fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            with os.fdopen(fd, "w", encoding="utf-8") as h:
                h.write(text)
            assert "INCOMPLETE" in text
            print(text)
            return 0
        if not (a.trials and a.out and a.query and a.source and a.retrieved):
            p.error("give --trials, --query, --source, --retrieved and --out, or --demo DIR")
        rows, dupes = read_trials(a.trials)
        text = build(rows, dupes, a.query, a.source, a.retrieved, a.reported_count)
        fd = os.open(a.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        with os.fdopen(fd, "w", encoding="utf-8") as h:
            h.write(text)
        print("wrote", a.out)
        return 0
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
