#!/usr/bin/env python3
"""Checks that make AI-assisted screening safe to report. Standard library only.

Three commands, each reading plain tables and writing nothing unless --output is given.

  audit    decisions.csv --protocol-version V [--expect-n N]
  sample   decisions.csv --seed S [--fraction 0.1] [--minimum 20] [--output FILE]
  pilot    gold.csv ai.csv [--min-sensitivity 0.95] [--min-includes 10]

decisions.csv columns: record_id, reviewer, reviewer_type (human or ai), role (reviewer or resolver),
decision (include, exclude or uncertain), reason, protocol_version.

The audit exits 1 when any of these hold, and prints one line per finding:
  MISSING_DECISION     a blank or unknown decision (no silent default)
  PROTOCOL_VERSION     a decision stamped with a different protocol version than the one given
  AI_SOLE_EXCLUDER     a record excluded with no human exclude decision or definite human resolution
  CONFLICT_UNRESOLVED  include and exclude decisions disagree without consistent, definite human resolution
  UNCERTAIN_UNRESOLVED an uncertain decision lacks consistent, definite human resolution
  EXCLUDE_NO_REASON    an exclusion without one reason
  COUNT                the number of distinct records differs from --expect-n
"""
import argparse
import math
import random
import sys

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _safe import emit, read_table

DEFINITE = {"include", "exclude"}
VALID = DEFINITE | {"uncertain"}


def _clean(row):
    return {k: (v or "").strip() for k, v in row.items() if k is not None}


def audit(rows, protocol_version, expect_n=None):
    findings = []
    by_record = {}
    for i, raw in enumerate(rows, start=2):
        row = _clean(raw)
        rid = row.get("record_id", "")
        if not rid:
            findings.append(f"MISSING_DECISION row {i}: no record_id")
            continue
        dec = row.get("decision", "").lower()
        if dec not in VALID:
            findings.append(f"MISSING_DECISION {rid} row {i}: decision '{dec}'")
            continue
        if row.get("protocol_version", "") != protocol_version:
            findings.append(f"PROTOCOL_VERSION {rid} row {i}: '{row.get('protocol_version', '')}' is not '{protocol_version}'")
        row["decision"] = dec
        by_record.setdefault(rid, []).append(row)
    if expect_n is not None and len(by_record) != expect_n:
        findings.append(f"COUNT expected {expect_n} records, found {len(by_record)}")
    for rid, rs in sorted(by_record.items()):
        decs = {r["decision"] for r in rs}
        human_resolutions = {
            r["decision"] for r in rs
            if r.get("reviewer_type", "").lower() == "human"
            and r.get("role", "").lower() == "resolver"
        }
        has_resolution = len(human_resolutions) == 1 and human_resolutions <= DEFINITE
        human_exclude = any(r.get("reviewer_type", "").lower() == "human" and r["decision"] == "exclude" for r in rs)
        if "exclude" in decs and not (human_exclude or has_resolution):
            findings.append(f"AI_SOLE_EXCLUDER {rid}")
        if "exclude" in decs and "include" in decs and not has_resolution:
            findings.append(f"CONFLICT_UNRESOLVED {rid}")
        if "uncertain" in decs and not has_resolution:
            findings.append(f"UNCERTAIN_UNRESOLVED {rid}")
        for r in rs:
            if r["decision"] == "exclude" and not r.get("reason"):
                findings.append(f"EXCLUDE_NO_REASON {rid} ({r.get('reviewer', '?')})")
    return findings, by_record


def ai_exclusions(by_record):
    out = []
    for rid, rs in by_record.items():
        ai_ex = any(r.get("reviewer_type", "").lower() == "ai" and r["decision"] == "exclude" for r in rs)
        if ai_ex:
            out.append(rid)
    return sorted(out)


def draw_sample(ids, seed, fraction, minimum):
    if not ids:
        return []
    size = min(len(ids), max(minimum, math.ceil(fraction * len(ids))))
    return sorted(random.Random(seed).sample(sorted(ids), size))


def _pilot_decisions(rows, label, allowed, notes):
    decisions = {}
    for i, raw in enumerate(rows, start=2):
        row = _clean(raw)
        rid = row.get("record_id", "")
        decision = row.get("decision", "").lower()
        if not rid:
            notes.append(f"{label} row {i}: missing record_id")
        elif rid in decisions:
            notes.append(f"{label} row {i}: duplicate record_id '{rid}'")
        else:
            decisions[rid] = decision
        if decision not in allowed:
            notes.append(f"{label} row {i}: invalid decision '{decision}'")
    return decisions


def pilot(gold_rows, ai_rows, min_sensitivity, min_includes):
    notes = []
    gold = _pilot_decisions(gold_rows, "gold", DEFINITE, notes)
    ai = _pilot_decisions(ai_rows, "AI", VALID, notes)
    missing = gold.keys() - ai.keys()
    extra = ai.keys() - gold.keys()
    gold_inc = [r for r, d in gold.items() if d == "include"]
    gold_exc = [r for r, d in gold.items() if d == "exclude"]
    kept = [r for r in gold_inc if ai.get(r) in ("include", "uncertain")]
    sens = len(kept) / len(gold_inc) if gold_inc else None
    spare = [r for r in gold_exc if ai.get(r) == "exclude"]
    spec = len(spare) / len(gold_exc) if gold_exc else None
    if missing:
        notes.append(f"the AI left {len(missing)} gold records undecided")
    if extra:
        notes.append(f"the AI returned {len(extra)} record IDs absent from the gold table")
    if len(gold_inc) < min_includes:
        notes.append(f"only {len(gold_inc)} person-labelled includes; at least {min_includes} are needed to judge sensitivity")
    elif sens < min_sensitivity:
        notes.append(f"sensitivity {sens:.3f} is below {min_sensitivity}")
    return {"verdict": "FAIL" if notes else "PASS", "gold_includes": len(gold_inc), "gold_excludes": len(gold_exc),
            "sensitivity": None if sens is None else round(sens, 4),
            "ai_excluded_share_of_gold_excludes": None if spec is None else round(spec, 4),
            "missed_includes": sorted(r for r in gold_inc if ai.get(r) not in ("include", "uncertain")),
            "notes": notes}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit")
    a.add_argument("table")
    a.add_argument("--protocol-version", required=True)
    a.add_argument("--expect-n", type=int)
    s = sub.add_parser("sample")
    s.add_argument("table")
    s.add_argument("--seed", type=int, required=True)
    s.add_argument("--fraction", type=float, default=0.1)
    s.add_argument("--minimum", type=int, default=20)
    s.add_argument("--output")
    s.add_argument("--overwrite", action="store_true")
    p = sub.add_parser("pilot")
    p.add_argument("gold")
    p.add_argument("ai")
    p.add_argument("--min-sensitivity", type=float, default=0.95)
    p.add_argument("--min-includes", type=int, default=10)
    args = ap.parse_args(argv)

    if args.cmd == "audit":
        findings, by_record = audit(read_table(args.table), args.protocol_version, args.expect_n)
        for f in findings:
            print(f)
        print(f"{len(by_record)} records, {len(findings)} findings")
        return 1 if findings else 0
    if args.cmd == "sample":
        _, by_record = audit(read_table(args.table), "")
        ids = ai_exclusions(by_record)
        chosen = draw_sample(ids, args.seed, args.fraction, args.minimum)
        text = "record_id\n" + "".join(c + "\n" for c in chosen)
        emit(text, args.output, args.overwrite)
        print(f"sampled {len(chosen)} of {len(ids)} AI exclusions with seed {args.seed}; a person screens each one", file=sys.stderr)
        return 0
    result = pilot(read_table(args.gold), read_table(args.ai), args.min_sensitivity, args.min_includes)
    import json
    print(json.dumps(result, indent=2))
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
