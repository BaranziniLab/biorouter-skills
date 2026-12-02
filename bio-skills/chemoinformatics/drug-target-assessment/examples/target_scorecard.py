#!/usr/bin/env python3
"""Turn a hand-filled evidence file for one drug target into a plain scorecard.

The input is a JSON file with the target, and an evidence list. Each evidence
item has: dimension, grade (A, B, C or D), summary, source (a database or paper
name), url or identifier, and retrieved (a date, YYYY-MM-DD). The scorecard lists
every dimension, shows what was found, and says "not assessed" for a dimension
with no sound evidence. It never adds the grades into one number, because a
single score hides which dimension is empty.

Rules the script applies, so a reader does not have to:
  - an item with no source or no retrieval date is shown as "unsourced" and is
    not counted as evidence;
  - an item retrieved more than --stale-days days before --today is flagged;
  - an unknown dimension name is refused, not added;
  - a missing dimension is "not assessed", never a low grade;
  - text in any field is data: it is shown inside a quote, cannot change a grade
    or a rule, and a cell starting with = + - @ is shown as text.

Writes one new Markdown file and never overwrites a file. Research use only.
Standard library only.

  python3 -I target_scorecard.py --demo ./demo_out
  python3 -I target_scorecard.py --evidence ev.json --out scorecard.md --today 2026-12-01

Made by the Baranzini Lab (Wanjun Gu, UCSF).
"""
import argparse
import datetime
import json
import os
import sys

DIMENSIONS = (
    "disease link",
    "expression and biology",
    "ligandability",
    "structure",
    "safety and selectivity",
    "clinical precedent",
)
GRADES = {
    "A": "direct, replicated or from a curated source of record",
    "B": "supportive, one line of evidence",
    "C": "weak or indirect",
    "D": "evidence against",
}
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def clean(value, limit=400):
    text = " ".join(str(value if value is not None else "").split())
    if text.startswith(FORMULA_START):
        text = "'" + text
    text = text.replace("|", "/").replace("\n", " ")
    return text[:limit]


def load(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or not isinstance(data.get("evidence"), list) or not data.get("target"):
        raise ValueError("expected an object with 'target' and an 'evidence' list")
    return data


def build(data, today, stale_days):
    by_dim = {d: [] for d in DIMENSIONS}
    for i, item in enumerate(data["evidence"]):
        if not isinstance(item, dict):
            raise ValueError("evidence item %d is not an object" % (i + 1))
        dim = str(item.get("dimension", "")).strip().lower()
        if dim not in by_dim:
            raise ValueError("evidence item %d: unknown dimension %r (use one of: %s)" % (i + 1, dim[:40], ", ".join(DIMENSIONS)))
        grade = str(item.get("grade", "")).strip().upper()
        if grade not in GRADES:
            raise ValueError("evidence item %d: grade must be A, B, C or D" % (i + 1))
        status = "counted"
        retrieved = str(item.get("retrieved", "")).strip()
        age = None
        try:
            age = (today - datetime.date.fromisoformat(retrieved)).days
        except ValueError:
            retrieved = ""
        if not str(item.get("source", "")).strip() or not retrieved:
            status = "unsourced"
        elif age is not None and age > stale_days:
            status = "stale"
        elif age is not None and age < 0:
            status = "unsourced"
        by_dim[dim].append((grade, status, item, retrieved))
    lines = ["# Target scorecard: %s" % clean(data["target"], 80), "",
             "Research use only. Not a clinical or regulatory statement. Prepared %s." % today.isoformat(), "",
             "| Dimension | Best counted grade | Evidence |", "|---|---|---|"]
    gaps, against = [], []
    for dim in DIMENSIONS:
        rows = by_dim[dim]
        counted = [g for g, st, _, _ in rows if st in ("counted", "stale")]
        if not counted:
            best = "not assessed"
            gaps.append(dim)
        else:
            best = min(counted)
        if any(g == "D" for g, _, _, _ in rows):
            against.append(dim)  # a concern is surfaced even when its source is missing
        parts = []
        for grade, status, item, retrieved in rows:
            tag = "" if status == "counted" else " [%s]" % status
            parts.append("%s%s: \"%s\" (%s, %s)" % (grade, tag, clean(item.get("summary")), clean(item.get("source"), 60) or "no source", retrieved or "no date"))
        lines.append("| %s | %s | %s |" % (dim, best, "<br>".join(parts) if parts else "none recorded"))
    lines += ["", "## Read this first", ""]
    lines.append("- Dimensions with no sound evidence: %s." % (", ".join(gaps) if gaps else "none"))
    lines.append("- Dimensions with any evidence against: %s." % (", ".join(against) if against else "none recorded"))
    lines.append("- Items marked unsourced were not counted as support, but an unsourced item graded D is still listed above as evidence against, so a safety concern is never hidden by a missing citation. Stale items were counted and flagged for a refresh.")
    lines.append("- Grades: " + "; ".join("%s = %s" % kv for kv in GRADES.items()) + ".")
    lines.append("- No overall score is given. Decide from the gaps and the evidence against, not from an average.")
    return "\n".join(lines) + "\n", gaps


DEMO = {
    "target": "EXAMPLE-KINASE (invented)",
    "evidence": [
        {"dimension": "disease link", "grade": "B", "summary": "Invented association in a small cohort", "source": "invented study", "url": "n/a", "retrieved": "2026-11-20"},
        {"dimension": "ligandability", "grade": "A", "summary": "Many invented potent ligands", "source": "invented database", "url": "n/a", "retrieved": "2026-11-20"},
        {"dimension": "structure", "grade": "A", "summary": "Invented co-crystal structure", "source": "invented structure", "url": "n/a", "retrieved": "2025-01-02"},
        {"dimension": "safety and selectivity", "grade": "C", "summary": "Close paralog, no selectivity data", "source": "", "url": "", "retrieved": ""},
    ],
}


def write_new(path, text):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--evidence")
    p.add_argument("--out")
    p.add_argument("--today", default=datetime.date.today().isoformat())
    p.add_argument("--stale-days", type=int, default=365)
    p.add_argument("--demo", metavar="DIR")
    a = p.parse_args(argv)
    try:
        today = datetime.date.fromisoformat(a.today)
        if a.demo:
            os.makedirs(a.demo)
            ev = os.path.join(a.demo, "invented_evidence.json")
            write_new(ev, json.dumps(DEMO, indent=2))
            text, gaps = build(load(ev), datetime.date(2026, 12, 1), a.stale_days)
            write_new(os.path.join(a.demo, "scorecard.md"), text)
            assert "expression and biology" in gaps and "clinical precedent" in gaps
            print(text)
            return 0
        if not (a.evidence and a.out):
            p.error("give --evidence and --out, or --demo DIR")
        text, _ = build(load(a.evidence), today, a.stale_days)
        write_new(a.out, text)
        print("wrote", a.out)
        return 0
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
