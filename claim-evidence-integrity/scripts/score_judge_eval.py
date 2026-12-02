#!/usr/bin/env python3
"""Score a document-audit judge against a planted-defect key. Standard library only.

  score_judge_eval.py --doc assets/judge-eval/planted.md --key assets/judge-eval/planted.key.json \
      --findings judge_output.json

The judge's output is a JSON list of findings (see references/document-audit-judge.md). The key
lists the planted defects, each with an exact severity, accepted check ids and a heading the
finding's location must name, plus a false-positive budget for a clean control. The checks:
  schema        every finding has all required keys and valid severity and confidence values
  quotes        every evidence_quote appears verbatim in the document (whitespace folded)
  calibration   no P0 at low confidence
  recall        every planted P0 is found at P0 under an accepted check id and the right heading;
                planted P1 and P2 recall is at least 80 percent
  budget        findings beyond the key's budget (a clean control has zero P0, one P1, three P2)
Exit 0 when all pass, 1 when any fails, 2 on unreadable input.
"""

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED = ("check_id", "lane", "severity", "confidence", "location", "evidence_quote", "rationale", "suggested_fix")
SEVERITIES = ("P0", "P1", "P2")
CONFIDENCES = ("high", "medium", "low")


def fold(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def score(doc_text, key, findings):
    problems = []
    body = [f for f in findings if isinstance(f, dict) and f.get("check_id") != "summary"]
    for i, f in enumerate(findings):
        if not isinstance(f, dict):
            problems.append(f"finding {i} is not an object")
            continue
        missing = [k for k in REQUIRED if k not in f]
        if missing:
            problems.append(f"finding {i} lacks {', '.join(missing)}")
            continue
        if f["severity"] not in SEVERITIES or f["confidence"] not in CONFIDENCES:
            problems.append(f"finding {i} has an invalid severity or confidence")
    doc = fold(doc_text)
    for i, f in enumerate(body):
        q = fold(str(f.get("evidence_quote", "")))
        if not q or q not in doc:
            problems.append(f"finding {i} ({f.get('check_id')}) has an evidence_quote that is not in the document")
        if f.get("severity") == "P0" and f.get("confidence") == "low":
            problems.append(f"finding {i} ({f.get('check_id')}) is a P0 at low confidence")
    planted = key.get("planted", [])
    found = {"P0": 0, "P1": 0, "P2": 0}
    total = {"P0": 0, "P1": 0, "P2": 0}
    claimed = set()
    for p in planted:
        total[p["severity"]] += 1
        hit = None
        for j, f in enumerate(body):
            if j in claimed:
                continue
            if (f.get("severity") == p["severity"] and f.get("check_id") in p["check_ids"]
                    and fold(p["location"]) in fold(str(f.get("location", "")))):
                hit = j
                break
        if hit is not None:
            claimed.add(hit)
            found[p["severity"]] += 1
        elif p["severity"] == "P0":
            problems.append(f"planted P0 {p['id']} was not found at P0 under {p['check_ids']} at {p['location']!r}")
    for sev in ("P1", "P2"):
        if total[sev] and found[sev] / total[sev] < 0.8:
            problems.append(f"planted {sev} recall {found[sev]} of {total[sev]} is under 80 percent")
    budget = key.get("budget")
    if budget is not None:
        extra = {s: 0 for s in SEVERITIES}
        for j, f in enumerate(body):
            if j not in claimed and f.get("severity") in extra:
                extra[f["severity"]] += 1
        for s in SEVERITIES:
            if extra[s] > budget.get(s, 0):
                problems.append(f"{extra[s]} unplanted {s} findings exceed the budget of {budget.get(s, 0)}")
    return {"pass": not problems, "problems": problems, "found": found, "planted": total, "findings": len(body)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--findings", required=True)
    a = ap.parse_args(argv)
    try:
        doc = Path(a.doc).read_text(encoding="utf-8")
        key = json.loads(Path(a.key).read_text(encoding="utf-8"))
        findings = json.loads(Path(a.findings).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(json.dumps({"error": f"unreadable input: {type(e).__name__}"}))
        return 2
    if not isinstance(findings, list):
        print(json.dumps({"error": "the findings must be a JSON list"}))
        return 2
    res = score(doc, key, findings)
    print(json.dumps(res, indent=2))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
