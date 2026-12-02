#!/usr/bin/env python3
"""Offline helpers for researcher-profile-management.

orcid-check   test an ORCID iD's shape and ISO 7064 MOD 11-2 check digit
dedup         group works by DOI, then by first author surname and title overlap

Standard library only. Reads only the file named on the command line. No network.
"""
import argparse
import json
import re
import sys
import unicodedata

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_RECORDS = 20000
STOPWORDS = {"a", "an", "the", "in", "of", "for", "on", "to", "and", "with", "by", "et", "al"}
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"<>]+")
ORCID_RE = re.compile(r"^(?:https?://orcid\.org/)?(\d{4})-(\d{4})-(\d{4})-(\d{3}[\dX])$")
JACCARD_MIN = 0.90


def check_digit(base_digits):
    total = 0
    for ch in base_digits:
        total = (total + int(ch)) * 2
    result = (12 - total % 11) % 11
    return "X" if result == 10 else str(result)


def orcid_check(text):
    """Return (ok, normalised iD or None, reason)."""
    m = ORCID_RE.match(text.strip())
    if not m:
        return False, None, "not four groups of four characters, the last a digit or X"
    digits = "".join(m.groups())
    if check_digit(digits[:15]) != digits[15]:
        return False, None, "the check digit does not match"
    return True, "-".join(m.groups()), "valid shape and check digit"


def normalise_doi(value):
    if not value:
        return None
    text = str(value).strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi:"):
        if text.startswith(prefix):
            text = text[len(prefix):]
    m = DOI_RE.search(text)
    if not m:
        return None
    return m.group(0).rstrip(".,;)")


def title_tokens(title):
    text = unicodedata.normalize("NFKD", str(title or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^\w\s]", " ", text)
    return {t for t in text.split() if t not in STOPWORDS}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def surname(record):
    explicit = record.get("first_author_surname")
    if explicit:
        return str(explicit).strip().lower()
    authors = record.get("authors") or []
    if not authors:
        return ""
    first = str(authors[0]).strip()
    if "," in first:
        return first.split(",")[0].strip().lower()
    parts = first.split()
    return parts[-1].lower() if parts else ""


def completeness(record):
    return sum(1 for k in ("doi", "volume", "pages") if record.get(k))


def preference_key(record):
    preprint = str(record.get("type", "")).lower() == "preprint"
    try:
        cites = int(record.get("citation_count") or 0)
    except (TypeError, ValueError):
        cites = 0
    return (completeness(record), 0 if preprint else 1, cites)


def group_records(records):
    n = len(records)
    parent = list(range(n))
    reason = {}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j, why):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri
            reason.setdefault(ri, set()).add(why)
            reason.setdefault(ri, set()).update(reason.pop(rj, set()))
        else:
            reason.setdefault(ri, set()).add(why)

    dois = [normalise_doi(r.get("doi")) for r in records]
    tokens = [title_tokens(r.get("title")) for r in records]
    names = [surname(r) for r in records]
    def component_dois(i):
        r = find(i)
        return {dois[k] for k in range(n) if dois[k] and find(k) == r}

    seen = {}
    for i, d in enumerate(dois):
        if d is None:
            continue
        if d in seen:
            union(seen[d], i, "same DOI")
        else:
            seen[d] = i
    for i in range(n):
        for j in range(i + 1, n):
            if dois[i] and dois[j]:
                # Two different DOIs are two works for this rule (a preprint and its article
                # stay apart unless the person merges them); no title guess overrides a DOI.
                continue
            if find(i) == find(j):
                continue
            # A record with no DOI must not bridge two groups that hold different DOIs.
            if component_dois(i) | component_dois(j) and len(component_dois(i) | component_dois(j)) > 1:
                continue
            if names[i] and names[i] == names[j] and jaccard(tokens[i], tokens[j]) >= JACCARD_MIN:
                union(i, j, "same first author surname and title overlap of %.2f or more, no DOI to confirm" % JACCARD_MIN)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    out = []
    for root, members in groups.items():
        best = max(members, key=lambda k: preference_key(records[k]))
        out.append({
            "keep": best,
            "members": members,
            "reasons": sorted(reason.get(root, [])),
        })
    out.sort(key=lambda g: g["members"][0])
    return out


def load_records(path):
    with open(path, "rb") as fh:
        raw = fh.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("file is larger than %d bytes" % MAX_FILE_BYTES)
    data = json.loads(raw.decode("utf-8"))
    if isinstance(data, dict):
        data = data.get("records") or data.get("works")
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise ValueError("expected a JSON list of objects, or an object with a records or works list")
    if len(data) > MAX_RECORDS:
        raise ValueError("more than %d records" % MAX_RECORDS)
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("orcid-check")
    p1.add_argument("orcid")
    p2 = sub.add_parser("dedup")
    p2.add_argument("file")
    p2.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "orcid-check":
        ok, norm, why = orcid_check(args.orcid)
        print(("valid " + norm) if ok else ("invalid: " + why))
        return 0 if ok else 1
    try:
        records = load_records(args.file)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("not read: %s" % exc, file=sys.stderr)
        return 2
    groups = group_records(records)
    merged = [g for g in groups if len(g["members"]) > 1]
    if args.json:
        print(json.dumps({"records": len(records), "groups": len(groups), "merged_groups": merged}, indent=2))
        return 0
    print("%d records, %d distinct works, %d merged groups" % (len(records), len(groups), len(merged)))
    for g in merged:
        print("- group of %d, keep record %d: %s" % (len(g["members"]), g["keep"], "; ".join(g["reasons"])))
        for k in g["members"]:
            r = records[k]
            print("    %d [%s] %s | %s" % (k, r.get("source", "?"), r.get("doi") or "no DOI", str(r.get("title", ""))[:90]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
