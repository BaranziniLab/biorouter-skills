#!/usr/bin/env python3
"""Deterministic evidence pre-check: does a number in the text exist in the raw output it cites?

Adapted for Biorouter from tools/evidence_check.py of Auto-claude-code-research-in-sleep
(MIT, Copyright (c) 2026 wanshuiyin), whose reconcile pattern (a model's own account checked
against mechanical ground truth) came from NousResearch/hermes-agent (MIT, Copyright (c) 2025
Nous Research). The licence texts are in LICENSE-UPSTREAM. Changes for Biorouter: key binding,
root confinement with link and size checks, CSV, TSV and JSON readers, rounding to the claimed
precision, closed reasons, an audit state for "no numbers" and "no raw outputs", and an
aggregate-only inventory mode. Standard library only.

What a result means. `verified` and `rounded_match` say only that the cited number is in the
cited place. They never say the claim is true or that the number supports it; a person or an
independent reader decides that. Every doubtful case resolves to not verified.

Modes:
  check one claim   evidence_precheck.py ROOT --value 73.2 --source results/eval.json [--key a.b[0]]
  check a batch     evidence_precheck.py ROOT --batch claims.json
  inventory         evidence_precheck.py ROOT --inventory

A batch file is a JSON list of {"id", "value", "source", "key", "row", "decimals"}:
  source    a file under ROOT, or a glob under ROOT
  key       optional. JSON: a dotted path such as metrics.auc or folds[2].auc. CSV or TSV: a column name
  row       optional, CSV or TSV only: {"column": "arm", "equals": "treated"} or {"index": 3}
  decimals  optional: the number of decimals the manuscript shows, for rounding to that precision
Output never contains a file value unless --show-raw is given (use it only for aggregate result
files; patient-level files must never be shown).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import itertools
import json
import os
import re
import sys
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

MAX_BYTES = 20 * 1024 * 1024
MAX_FILES = 2000
TABULAR = {".csv": ",", ".tsv": "\t"}
READABLE = {".json", ".csv", ".tsv", ".txt", ".log", ".md", ".yaml", ".yml", ".out", ".tex"}

# Numeric core: optional sign, integer with optional comma grouping, plain integer or decimal,
# optional exponent.
_NUM_CORE = r"[+-]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
# Allow-list boundaries. A number touching anything else (a digit, a colon, a slash, a hyphen,
# a Unicode dash or minus, an apostrophe) is part of a larger construct such as a date, a
# version, a fraction or a locale-grouped number, and does not count as a match.
_BEFORE_OK = r"\s=(\[{\x22"
_AFTER_OK = r"\s)\]}\x22;,."
_NUM_TOKEN_RE = re.compile(
    r"(?<![^" + _BEFORE_OK + r"])(" + _NUM_CORE + r")(%?)(?=[" + _AFTER_OK + r"]|$)(?![.,]\d)"
)
_WS_GROUP_TAIL = re.compile(r"\d\s+$")
_WS_GROUP_LEAD = re.compile(r"\s+\d{3}(?!\d)")
_GROUP_TAIL_TOK = re.compile(r"\d{3}(?:\.\d+)?")
_PURE_NUMBER_RE = re.compile(_NUM_CORE)


def _dec(text: str) -> Decimal:
    return Decimal(text.replace(",", "").strip())


def pure_number(text: str):
    """(Decimal, has_percent) when the text is exactly one number, else None."""
    v = text.strip()
    pct = v.endswith("%")
    core = v[:-1].strip() if pct else v
    if not _PURE_NUMBER_RE.fullmatch(core):
        return None
    try:
        return _dec(core), pct
    except InvalidOperation:
        return None


def decimals_of(text: str):
    """How many decimals a number is written with, or None for a non-number."""
    pn = pure_number(text)
    if pn is None:
        return None
    core = text.strip().rstrip("%").strip().replace(",", "")
    mant = re.split(r"[eE]", core)[0]
    return len(mant.split(".")[1]) if "." in mant else 0


def value_in_text(value: str, text: str) -> bool:
    """True when the value is in the text. A pure number matches by exact decimal equality of a
    safely bounded token (with the percent sign agreeing); anything else by whitespace-folded
    substring. Empty values never match."""
    if not value.strip():
        return False
    pn = pure_number(value)
    if pn is None:
        return value.strip() in re.sub(r"\s+", " ", text)
    want, want_pct = pn
    for m in _NUM_TOKEN_RE.finditer(text):
        tok = m.group(1)
        if _GROUP_TAIL_TOK.fullmatch(tok) and _WS_GROUP_TAIL.search(text[: m.start()]):
            continue
        if _WS_GROUP_LEAD.match(text[m.end():]):
            continue
        try:
            if _dec(tok) == want and bool(m.group(2)) == want_pct:
                return True
        except InvalidOperation:
            continue
    return False


def round_matches(raw: Decimal, claimed: Decimal, places: int) -> bool:
    """True when raw, rounded to the claimed precision, equals the claim. Both common rounding
    rules are tried, because a manuscript tool may use either; a tie that depends on the rule is
    reported as a match only when both agree with the claim."""
    q = Decimal(1).scaleb(-places)
    return (raw.quantize(q, rounding=ROUND_HALF_UP) == claimed
            and raw.quantize(q, rounding=ROUND_HALF_EVEN) == claimed)


# ---------------------------------------------------------------- root confinement

class Refused(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def confined(root: Path, rel: str) -> Path:
    """Resolve rel under root, refusing absolute paths, parent hops and any link that leaves it."""
    if not rel or "\x00" in rel:
        raise Refused("empty_or_invalid_path")
    if os.path.isabs(rel) or re.match(r"^[A-Za-z]:", rel):
        raise Refused("outside_root")
    real_root = root.resolve()
    cand = (real_root / rel)
    try:
        real = cand.resolve(strict=False)
    except (OSError, RuntimeError):
        raise Refused("unreadable")
    if real != real_root and real_root not in real.parents:
        raise Refused("outside_root")
    return real


def expand(root: Path, source: str):
    """Files a source names under root: the file itself, or the matches of a glob that stay inside."""
    real_root = root.resolve()
    if any(c in source for c in "*?["):
        if os.path.isabs(source) or ".." in Path(source).parts:
            raise Refused("outside_root")
        out = []
        for p in sorted(itertools.islice(real_root.glob(source), MAX_FILES * 5)):
            try:
                r = p.resolve()
            except (OSError, RuntimeError):
                continue
            if r.is_file() and (real_root in r.parents):
                out.append(r)
            if len(out) > MAX_FILES:
                break
        return out
    p = confined(root, source)
    return [p] if p.is_file() else []


def read_text(path: Path):
    """(text, reason). Reason is None when read."""
    try:
        if path.stat().st_size > MAX_BYTES:
            return None, "too_large"
        return path.read_text(encoding="utf-8", errors="replace"), None
    except OSError:
        return None, "unreadable"


# ---------------------------------------------------------------- key binding

_KEY_PART = re.compile(r"([^.\[\]]+)|\[(\d+)\]")


def json_lookup(doc, key: str):
    """Follow a dotted path with [n] list indexes. Returns (found, value)."""
    cur = doc
    for m in _KEY_PART.finditer(key):
        name, idx = m.group(1), m.group(2)
        if idx is not None:
            if not isinstance(cur, list) or int(idx) >= len(cur):
                return False, None
            cur = cur[int(idx)]
        else:
            if not isinstance(cur, dict) or name not in cur:
                return False, None
            cur = cur[name]
    return True, cur


def scalar_text(v):
    if isinstance(v, bool) or v is None or isinstance(v, (dict, list)):
        return None
    return str(v)


def tabular_cell(text: str, delim: str, key: str, row):
    """(status, cell). status: ok, key_missing, row_missing, row_ambiguous."""
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    rows = list(reader)
    if not rows:
        return "key_missing", None
    header, body = rows[0], rows[1:]
    if key not in header:
        return "key_missing", None
    col = header.index(key)
    if row is None:
        picks = body
    elif "index" in row:
        i = row["index"]
        picks = [body[i]] if isinstance(i, int) and 0 <= i < len(body) else []
    elif "column" in row and "equals" in row and row["column"] in header:
        rc = header.index(row["column"])
        picks = [r for r in body if len(r) > rc and r[rc] == str(row["equals"])]
    else:
        return "row_missing", None
    if not picks:
        return "row_missing", None
    if len(picks) > 1:
        return "row_ambiguous", None
    r = picks[0]
    return ("ok", r[col]) if len(r) > col else ("key_missing", None)


# ---------------------------------------------------------------- checks

def _result(status, claim, **extra):
    out = {"status": status, "id": claim.get("id"), "source": claim.get("source")}
    out.update(extra)
    return out


def check_claim(claim: dict, root, show_raw: bool = False) -> dict:
    root = Path(root)
    value, source = claim.get("value"), claim.get("source")
    if value is None or source is None or not str(value).strip() or not str(source).strip():
        return _result("unparseable", claim, reason="needs a value and a source")
    value = str(value)
    key = claim.get("key")
    try:
        files = expand(root, str(source))
    except Refused as e:
        return _result("outside_root" if e.reason == "outside_root" else "unreadable", claim, reason=e.reason)
    if not files:
        return _result("path_missing", claim, reason="no file matches under the root")
    pn = pure_number(value)
    places = claim.get("decimals")
    if places is None and pn is not None:
        places = decimals_of(value)
    read_any, too_big, other_key = False, False, False
    for f in files:
        text, why = read_text(f)
        if text is None:
            too_big = too_big or why == "too_large"
            continue
        read_any = True
        if key is None:
            if value_in_text(value, text):
                return _result("verified", claim, file=f.name, reason="the number is in the file; no key was bound")
            continue
        got = _bound_value(f, text, str(key), claim.get("row"))
        if got[0] != "ok":
            if got[0] in ("key_missing", "row_missing", "row_ambiguous", "not_scalar"):
                last = got[0]
                if value_in_text(value, text):
                    other_key = True
                if len(files) == 1:
                    return _result(last, claim, file=f.name, found_elsewhere=other_key,
                                   reason="the bound key or row did not resolve to one value")
            continue
        cell = got[1]
        pc = pure_number(cell)
        if pn is None:
            if value.strip() == cell.strip():
                return _result("verified", claim, file=f.name, reason="the text equals the bound value")
        elif pc is not None and pc[1] == pn[1]:
            raw = pc[0]
            extra = {"raw": cell} if show_raw else {}
            if raw == pn[0]:
                return _result("verified", claim, file=f.name, reason="equal at the bound key", **extra)
            if places is not None and round_matches(raw, pn[0], int(places)):
                return _result("rounded_match", claim, file=f.name,
                               reason=f"equal after rounding to {int(places)} decimals", **extra)
            return _result("mismatch", claim, file=f.name, found_elsewhere=value_in_text(value, text),
                           reason="the bound value differs from the claim", **extra)
        else:
            return _result("mismatch", claim, file=f.name, found_elsewhere=value_in_text(value, text),
                           reason="the bound value is not a comparable number")
    if not read_any:
        return _result("too_large" if too_big else "unreadable", claim, reason="no matching file could be read")
    return _result("value_not_found", claim, files_checked=len(files),
                   reason="not found; a reader must look at the raw output")


def _bound_value(path: Path, text: str, key: str, row):
    suffix = path.suffix.lower()
    if suffix == ".json":
        try:
            doc = json.loads(text)
        except ValueError:
            return "key_missing", None
        found, v = json_lookup(doc, key)
        if not found:
            return "key_missing", None
        s = scalar_text(v)
        return ("ok", s) if s is not None else ("not_scalar", None)
    if suffix in TABULAR:
        return tabular_cell(text, TABULAR[suffix], key, row)
    return "key_missing", None


def check_batch(claims, root, show_raw: bool = False) -> dict:
    results = [check_claim(c, root, show_raw) for c in claims]
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    if not claims:
        state = "NOT_APPLICABLE"
    elif all(r["status"] in ("path_missing", "outside_root", "unparseable") for r in results):
        state = "BLOCKED"
    else:
        state = "CHECKED"
    return {"audit_state": state, "results": results, "summary": counts}


# ---------------------------------------------------------------- aggregate-only inventory

def inventory(root) -> dict:
    """Counts and fingerprints of what is under root. No value, no header name, no file name of a
    data row ever appears; each file is named by its path and described by size, type, row and
    column counts and a SHA-256."""
    real_root = Path(root).resolve()
    files, skipped = [], 0
    for dirpath, dirnames, names in os.walk(real_root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and not os.path.islink(os.path.join(dirpath, d)))
        for n in sorted(names):
            p = Path(dirpath) / n
            if p.is_symlink() or p.suffix.lower() not in READABLE:
                skipped += 1
                continue
            if len(files) >= MAX_FILES:
                skipped += 1
                continue
            entry = {"path": str(p.relative_to(real_root)), "type": p.suffix.lower().lstrip("."), "bytes": p.stat().st_size}
            if entry["bytes"] <= MAX_BYTES:
                data = p.read_bytes()
                entry["sha256"] = hashlib.sha256(data).hexdigest()
                text = data.decode("utf-8", errors="replace")
                if p.suffix.lower() in TABULAR:
                    rows = list(csv.reader(io.StringIO(text), delimiter=TABULAR[p.suffix.lower()]))
                    entry["rows"] = max(len(rows) - 1, 0)
                    entry["columns"] = len(rows[0]) if rows else 0
                elif p.suffix.lower() == ".json":
                    try:
                        doc = json.loads(text)
                        entry["json_kind"] = type(doc).__name__
                        if isinstance(doc, (list, dict)):
                            entry["top_level_items"] = len(doc)
                    except ValueError:
                        entry["json_kind"] = "invalid"
            else:
                entry["note"] = "too_large_to_read"
            files.append(entry)
    return {"root": ".", "files": files, "file_count": len(files), "skipped_not_readable_type_or_link": skipped}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Deterministic evidence pre-check (existence of a cited number, never support).")
    ap.add_argument("root", help="project root; every source must stay under it")
    ap.add_argument("--value")
    ap.add_argument("--source")
    ap.add_argument("--key")
    ap.add_argument("--decimals", type=int)
    ap.add_argument("--batch", help="JSON file with a list of claims; read from under the root or from where you run")
    ap.add_argument("--inventory", action="store_true", help="aggregate-only listing of the raw outputs")
    ap.add_argument("--show-raw", action="store_true", help="print the bound raw value; aggregate result files only")
    a = ap.parse_args(argv)
    root = Path(a.root)
    if not root.is_dir():
        print(json.dumps({"error": "the root is not a folder"}))
        return 2
    if a.inventory:
        print(json.dumps(inventory(root), indent=2))
        return 0
    if a.batch:
        try:
            claims = json.loads(Path(a.batch).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            print(json.dumps({"error": "the batch file could not be read as JSON"}))
            return 2
        if not isinstance(claims, list) or not all(isinstance(c, dict) for c in claims):
            print(json.dumps({"error": "the batch must be a list of objects"}))
            return 2
        out = check_batch(claims, root, a.show_raw)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        ok = {"verified", "rounded_match"}
        return 0 if out["results"] and all(r["status"] in ok for r in out["results"]) else 1
    if not a.value or not a.source:
        ap.error("give --value and --source, or --batch, or --inventory")
    claim = {"value": a.value, "source": a.source, "key": a.key, "decimals": a.decimals}
    res = check_claim(claim, root, a.show_raw)
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] in ("verified", "rounded_match") else 1


if __name__ == "__main__":
    sys.exit(main())
