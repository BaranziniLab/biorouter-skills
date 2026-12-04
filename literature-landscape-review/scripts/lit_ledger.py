#!/usr/bin/env python3
"""Dedup ledger and search log for a literature run.

Both files are JSON lines in the project folder. The ledger keeps every record the run saw,
rejects included, so a rejected paper is not re-screened. Dates are always passed in; the
script reads no clock.

Commands:
  add LEDGER           read one JSON record on stdin; print added, duplicate or reject-kept
  summary LEDGER       counts by status
  new LEDGER           read a JSON list on stdin; print the records the ledger has not seen
  matches LEDGER       list title-only matches that were not added, for a person to review
  log SEARCHLOG --query Q --source S --date YYYY-MM-DD --hits N [--note T]
  show-log SEARCHLOG   print the log as a table

A record is {"title": ..., "year": ..., "doi": ..., "pmid": ..., "status": "kept|rejected|pending",
"reason": ..., "source": ...}. Duplicates are found in this order: DOI, PMID, then a
normalised title that is exactly equal. Title matches are reported and also appended to
LEDGER.title-matches (list them with `matches`) so a person can look at them; an entry already
there is not written again, so rerunning a batch leaves one entry per match. A title match
is not a duplicate when both records carry a DOI, or both a PMID, and the values differ. A
title match where only one record carries an identifier is still treated as a duplicate: it is
withheld from `new` and its title is printed to stderr, so a genuinely new version of a paper
recorded without a DOI is never dropped without a trace; `matches` lists it for a person to
overturn. `new` reports and never writes the ledger itself. A year that is not a plain number
counts as unknown. Two records more than one year apart are never treated as the same paper
by title alone. The order is DOI, PMID, then exact normalised title; fuzzy title similarity is not a
deduplication key because related papers can have near-identical titles. Standard library
only. This file is written for Biorouter.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

STATUSES = {"kept", "rejected", "pending"}


def norm_title(title: str) -> str:
    t = re.sub(r"[^a-z0-9 ]+", " ", (title or "").lower())
    return re.sub(r"\s+", " ", t).strip()


def norm_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", doi.strip(), flags=re.I).lower()
    return d or None


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}: line {n} is not JSON ({exc})")
            if not isinstance(rec, dict):
                raise SystemExit(f"{path}: line {n} is not a JSON object (found {type(rec).__name__}); each line holds one record")
            out.append(rec)
    return out


def year_of(rec: dict) -> int | None:
    """The year as an int, or None when absent or not a plain number ('n.d.', '2020a')."""
    try:
        return int(str(rec.get("year")).strip())
    except (TypeError, ValueError):
        return None


def matches_path(ledger: Path) -> Path:
    return ledger.with_name(ledger.name + ".title-matches")


def _match_key(entry: dict) -> str:
    return json.dumps([entry.get("record"), entry.get("matched_title")], ensure_ascii=False, sort_keys=True)


def record_title_match(ledger: Path, rec: dict, old: dict) -> bool:
    """A title-only match is dropped from the ledger but kept here for a person to review.

    An identical record already listed (same record, same matched title) is not written again,
    so rerunning a batch or re-adding a record leaves one entry. Returns True when it was written.
    """
    path = matches_path(ledger)
    entry = {"record": rec, "matched_title": old.get("title"), "matched_status": old.get("status")}
    key = _match_key(entry)
    if any(_match_key(e) == key for e in load(path)):
        return False
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
    return True


def find_duplicate(rec: dict, existing: list[dict]) -> tuple[dict, str] | None:
    doi = norm_doi(rec.get("doi"))
    pmid = str(rec.get("pmid") or "").strip() or None
    for old in existing:
        if doi and norm_doi(old.get("doi")) == doi:
            return old, "doi"
    for old in existing:
        if pmid and str(old.get("pmid") or "").strip() == pmid:
            return old, "pmid"
    title = norm_title(rec.get("title", ""))
    if len(title) < 12:
        return None
    for old in existing:
        other = norm_title(old.get("title", ""))
        if not other:
            continue
        if title == other:
            # Distinct identifiers on both sides mean distinct papers (corrections, errata,
            # annual updates and Part I/II titles repeat).
            if doi and norm_doi(old.get("doi")) and norm_doi(old.get("doi")) != doi:
                continue
            if pmid and str(old.get("pmid") or "").strip() and str(old.get("pmid")).strip() != pmid:
                continue
            y1, y2 = year_of(rec), year_of(old)
            if y1 is not None and y2 is not None and abs(y1 - y2) > 1:
                continue
            return old, "title"
    return None


def validate(rec: dict) -> None:
    if not isinstance(rec, dict) or not rec.get("title"):
        raise SystemExit("a record needs a title")
    rec.setdefault("status", "pending")
    if rec["status"] not in STATUSES:
        raise SystemExit(f"status must be one of {sorted(STATUSES)}")
    if rec["status"] == "rejected" and not rec.get("reason"):
        raise SystemExit("a rejected record needs a one-line reason")


def cmd_add(args: argparse.Namespace) -> int:
    rec = json.loads(sys.stdin.read())
    validate(rec)
    path = Path(args.ledger)
    existing = load(path)
    dup = find_duplicate(rec, existing)
    if dup:
        old, how = dup
        if how == "title":
            record_title_match(path, rec, old)
        print(f"duplicate\tmatched-by={how}\tstatus={old.get('status')}\ttitle={old.get('title')}")
        return 0
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    print("reject-kept" if rec["status"] == "rejected" else "added")
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    counts: dict[str, int] = {}
    for rec in load(Path(args.ledger)):
        counts[rec.get("status", "pending")] = counts.get(rec.get("status", "pending"), 0) + 1
    total = sum(counts.values())
    print(f"total={total} " + " ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return 0


def cmd_new(args: argparse.Namespace) -> int:
    existing = load(Path(args.ledger))
    items = json.loads(sys.stdin.read())
    if not isinstance(items, list):
        raise SystemExit("stdin must be a JSON list")
    fresh = []
    withheld = []
    for rec in items:
        dup = find_duplicate(rec, existing)
        if not dup:
            fresh.append(rec)
            existing.append(rec)
        elif dup[1] == "title":
            record_title_match(Path(args.ledger), rec, dup[0])
            withheld.append(rec.get("title"))
    for title in withheld:
        print(f"withheld as a title-only match (review with `matches`): {title}", file=sys.stderr)
    print(json.dumps(fresh, ensure_ascii=False, indent=2))
    return 0


def cmd_matches(args: argparse.Namespace) -> int:
    for e in load(matches_path(Path(args.ledger))):
        print(f"{e['record'].get('title')}\tmatched={e.get('matched_title')}\tstatus={e.get('matched_status')}")
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", args.date):
        raise SystemExit("--date must be YYYY-MM-DD")
    entry = {"query": args.query, "source": args.source, "date": args.date, "hits": args.hits}
    if args.note:
        entry["note"] = args.note
    with Path(args.searchlog).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
    print("logged")
    return 0


def cmd_show_log(args: argparse.Namespace) -> int:
    print("date\tsource\thits\tquery")
    for e in load(Path(args.searchlog)):
        print(f"{e['date']}\t{e['source']}\t{e['hits']}\t{e['query']}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("add", cmd_add), ("summary", cmd_summary), ("new", cmd_new), ("matches", cmd_matches)):
        s = sub.add_parser(name)
        s.add_argument("ledger")
        s.set_defaults(fn=fn)
    s = sub.add_parser("log")
    s.add_argument("searchlog")
    s.add_argument("--query", required=True)
    s.add_argument("--source", required=True)
    s.add_argument("--date", required=True)
    s.add_argument("--hits", type=int, required=True)
    s.add_argument("--note")
    s.set_defaults(fn=cmd_log)
    s = sub.add_parser("show-log")
    s.add_argument("searchlog")
    s.set_defaults(fn=cmd_show_log)
    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
