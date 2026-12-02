#!/usr/bin/env python3
"""Check ChEMBL for a paper's curated activities and curate an exported activity table offline.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.
Standard library only. Dry run by default: without --send nothing leaves the machine.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# --- shared guard code: fixed hosts, timeouts, caps, no patient data -------------
# Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Standard library only.

USER_AGENT = "biorouter-skill/1.0 (+https://biorouter.ucsf.edu)"
TIMEOUT_SECONDS = 30
MAX_RESPONSE_BYTES = 8_000_000
MAX_REQUESTS_HARD_CAP = 50


class Refused(Exception):
    """A request or an input was refused before anything was sent."""


def check_url(url, hosts):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise Refused("only https URLs are sent")
    if parts.username or parts.password:
        raise Refused("URLs with credentials are refused")
    if parts.port not in (None, 443):
        raise Refused("only port 443 is used")
    if parts.hostname.lower() not in hosts:
        raise Refused("host %s is not one of the fixed hosts %s" % (parts.hostname, sorted(hosts)))
    return url


class _SameHostRedirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl, self.hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPEN = None  # tests replace this with a function (request, timeout) -> response-like


def _open(request, hosts, timeout):
    if _OPEN is not None:
        return _OPEN(request, timeout)
    opener = urllib.request.build_opener(_SameHostRedirects(hosts))
    return opener.open(request, timeout=timeout)


def fetch_json(url, hosts, *, headers=None, data=None, retries=2, pause=0.5, sleep=time.sleep):
    """GET (or POST when data is given) one URL and return parsed JSON, or None for an empty reply."""
    check_url(url, hosts)
    head = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    head.update(headers or {})
    body = None if data is None else json.dumps(data).encode()
    if body is not None:
        head["Content-Type"] = "application/json"
    last = None
    for attempt in range(retries + 1):
        request = urllib.request.Request(url, data=body, headers=head)
        try:
            with _open(request, hosts, TIMEOUT_SECONDS) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
                status = getattr(response, "status", 200)
        except urllib.error.HTTPError as error:
            status, raw = error.code, b""
            if status in (408, 429, 502, 503, 504) and attempt < retries:
                wait = error.headers.get("Retry-After", "") if error.headers else ""
                sleep(min(float(wait), 30.0) if wait.replace(".", "", 1).isdigit() else pause * (attempt + 1) * 2)
                last = "HTTP %d" % status
                continue
            raise Refused("HTTP %d from %s" % (status, urllib.parse.urlsplit(url).hostname))
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last = type(error).__name__
            if attempt < retries:
                sleep(pause * (attempt + 1) * 2)
                continue
            raise Refused("network failure (%s) for %s" % (last, urllib.parse.urlsplit(url).hostname))
        if len(raw) > MAX_RESPONSE_BYTES:
            raise Refused("response larger than %d bytes; narrow the query" % MAX_RESPONSE_BYTES)
        sleep(pause)
        if status == 204 or not raw.strip():
            return None
        try:
            return json.loads(raw)
        except ValueError:
            raise Refused("the reply was not JSON")
    raise Refused("gave up after %d tries (%s)" % (retries + 1, last))


def query(path_or_url, params=None):
    """Join a base URL and parameters; the parameters are always percent-encoded."""
    if not params:
        return path_or_url
    pairs = []
    for key, value in params.items():
        for one in value if isinstance(value, (list, tuple)) else [value]:
            if one is not None and one != "":
                pairs.append((key, str(one)))
    return path_or_url + ("&" if "?" in path_or_url else "?") + urllib.parse.urlencode(pairs, safe=",:")


def bounded(value, low, high, name):
    value = int(value)
    if not low <= value <= high:
        raise Refused("%s must be between %d and %d" % (name, low, high))
    return value


def add_send_flags(parser):
    parser.add_argument("--send", action="store_true", help="send the requests; without it the planned URLs are printed and nothing is sent")
    parser.add_argument("--confirm-public-query", action="store_true", help="state that every term in the query is a public identifier, not taken from private data")
    parser.add_argument("--max-requests", type=int, default=10, help="request cap for this run (at most %d)" % MAX_REQUESTS_HARD_CAP)
    parser.add_argument("--output", help="write the result here instead of standard output; an existing file is never overwritten")


def write_result(result, args):
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        with open(args.output, "x", encoding="utf-8") as handle:
            handle.write(text)
    else:
        sys.stdout.write(text)


def run_plan(urls, args, hosts, headers=None, pause=0.5):
    """Plan or send the URLs. Returns the report dict."""
    cap = bounded(args.max_requests, 1, MAX_REQUESTS_HARD_CAP, "--max-requests")
    if len(urls) > cap:
        raise Refused("%d requests planned, above the cap of %d" % (len(urls), cap))
    for url in urls:
        check_url(url, hosts)
    if not args.send:
        return {"sent": False, "planned": urls, "note": "dry run: add --send and --confirm-public-query to send"}
    if not args.confirm_public_query:
        raise Refused("--send needs --confirm-public-query: the query terms go to a public service, so they must not come from private data")
    results = []
    for url in urls:
        results.append({"url": url, "data": fetch_json(url, hosts, headers=headers, pause=pause)})
    return {"sent": True, "results": results}


def main_wrapper(main):
    try:
        return main()
    except Refused as error:
        sys.stderr.write("refused: %s\n" % error)
        return 2
    except BrokenPipeError:
        return 0
    except FileExistsError:
        sys.stderr.write("refused: the output file already exists and is never overwritten\n")
        return 2
# --- end of shared guard code ----------------------------------------------------

import csv
import math
import statistics

HOSTS = {"www.ebi.ac.uk"}
CHEMBL = "https://www.ebi.ac.uk/chembl/api/data"
CHEMBL_ID = re.compile(r"^CHEMBL[0-9]{1,9}$")
DOI = re.compile(r"^10\.[0-9]{4,9}/[-._;()/:A-Za-z0-9<>+]{1,200}$")
PMID = re.compile(r"^[0-9]{1,9}$")
POTENCY_TYPES = {"IC50", "Ki", "Kd", "EC50", "XC50", "AC50", "Potency"}
TO_NM = {"nM": 1.0, "uM": 1000.0, "µM": 1000.0, "um": 1000.0, "mM": 1_000_000.0, "pM": 0.001, "M": 1e9}


def plan(args):
    limit = bounded(args.limit, 1, 1000, "--limit")
    if args.cmd == "document":
        keys = [("doi", args.doi), ("pubmed_id", args.pmid)]
        given = [(k, v) for k, v in keys if v]
        if len(given) != 1:
            raise Refused("give exactly one of --doi or --pmid; both work as a filter on the document resource")
        key, value = given[0]
        if (key == "doi" and not DOI.match(value)) or (key == "pubmed_id" and not PMID.match(value)):
            raise Refused("the %s is not in the expected form" % key)
        return [query(CHEMBL + "/document.json", {key: value, "limit": 5})]
    if args.cmd == "activities":
        params = {"limit": limit, "offset": bounded(args.offset, 0, 1_000_000, "--offset"), "format": "json"}
        for key, value in (("document_chembl_id", args.document), ("target_chembl_id", args.target), ("molecule_chembl_id", args.molecule)):
            if value:
                if not CHEMBL_ID.match(value):
                    raise Refused("%s %r is not a ChEMBL id" % (key, value))
                params[key] = value
        if len(params) == 3:
            raise Refused("give --document, --target or --molecule: an unbounded activity query is refused")
        if args.standard_type:
            if args.standard_type not in POTENCY_TYPES:
                raise Refused("--standard-type must be one of %s" % sorted(POTENCY_TYPES))
            params["standard_type"] = args.standard_type
        params["only"] = None
        return [query(CHEMBL + "/activity.json", params)]
    raise Refused("unknown command")


def to_float(text):
    try:
        value = float(str(text).strip())
    except ValueError:
        return None
    return value if math.isfinite(value) and value > 0 else None


def curate(rows):
    """Return (curated records, report). Every drop has a counted reason; nothing is dropped silently."""
    drops = {}

    def drop(reason):
        drops[reason] = drops.get(reason, 0) + 1

    groups = {}
    for row in rows:
        kind = (row.get("standard_type") or "").strip()
        if kind not in POTENCY_TYPES:
            drop("type %r is not a potency or affinity type" % kind)
            continue
        if (row.get("data_validity_comment") or "").strip():
            drop("data_validity_comment is set (%s)" % row.get("data_validity_comment").strip())
            continue
        if (row.get("standard_relation") or "=").strip() != "=":
            drop("censored value (relation %s)" % row.get("standard_relation").strip())
            continue
        unit = (row.get("standard_units") or "").strip()
        value = to_float(row.get("standard_value"))
        if unit not in TO_NM or value is None:
            drop("unit %r or value %r is not usable" % (unit, row.get("standard_value")))
            continue
        nm = value * TO_NM[unit]
        key = (row.get("molecule_chembl_id"), row.get("target_chembl_id"), kind)
        if not all(key):
            drop("molecule, target or type missing")
            continue
        groups.setdefault(key, []).append({"nM": nm, "assay": row.get("assay_chembl_id"), "document": row.get("document_chembl_id"), "duplicate_flag": str(row.get("potential_duplicate", "0")) not in ("0", "", "False", "false"), "smiles": row.get("canonical_smiles")})
    curated = []
    for (mol, tgt, kind), items in sorted(groups.items()):
        values = [i["nM"] for i in items]
        pvals = [9 - math.log10(v) for v in values]
        spread = max(pvals) - min(pvals)
        curated.append({"molecule_chembl_id": mol, "target_chembl_id": tgt, "standard_type": kind, "n_measurements": len(items), "median_nM": round(statistics.median(values), 6),
                        "median_pActivity": round(statistics.median(pvals), 3), "spread_log_units": round(spread, 3), "flag_spread_over_1_log": spread > 1.0,
                        "flag_potential_duplicate": any(i["duplicate_flag"] for i in items), "n_documents": len({i["document"] for i in items}), "smiles": items[0]["smiles"]})
    return curated, {"input_rows": len(rows), "curated_rows": len(curated), "dropped_by_reason": drops,
                     "note": "pActivity = 9 - log10(nM); a type mixing assays is not pooled across types; spread over one log unit needs a look at the assays"}


def extract_rows(data):
    """Find activity rows in a saved export: a bare list, {"activities": [...]}, or the wrapper
    that `activities --send --output` writes ({"sent": true, "results": [{"url", "data": {"activities": [...]}}]})."""
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        return []
    rows = list(data.get("activities") or [])
    for result in data.get("results") or []:
        inner = result.get("data") if isinstance(result, dict) else None
        if isinstance(inner, dict):
            rows.extend(inner.get("activities") or [])
        elif isinstance(inner, list):
            rows.extend(inner)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("document", help="plan or send a ChEMBL document check by DOI or PubMed id")
    p.add_argument("--doi")
    p.add_argument("--pmid")
    p.add_argument("--limit", type=int, default=5)
    add_send_flags(p)
    p = sub.add_parser("activities", help="plan or send one bounded activity query")
    p.add_argument("--document")
    p.add_argument("--target")
    p.add_argument("--molecule")
    p.add_argument("--standard-type")
    p.add_argument("--limit", type=int, default=200)
    p.add_argument("--offset", type=int, default=0)
    add_send_flags(p)
    p = sub.add_parser("curate", help="curate a saved activity CSV or JSON export offline")
    p.add_argument("export")
    p.add_argument("--out", required=True, help="new CSV file; an existing file is never overwritten")
    args = parser.parse_args()
    if args.cmd in ("document", "activities"):
        write_result(run_plan(plan(args), args, HOSTS), args)
        return 0
    with open(args.export, encoding="utf-8") as handle:
        text = handle.read(50_000_000)
    if text.lstrip().startswith(("{", "[")):
        data = json.loads(text)
        rows = extract_rows(data)
    else:
        rows = list(csv.DictReader(text.splitlines()))
    if not rows:
        raise Refused("no activity rows were read from %s; expected a CSV, a JSON list, an object with an 'activities' list, or the saved output of 'activities --send'" % args.export)
    curated, report = curate(rows)
    if curated:
        with open(args.out, "x", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(curated[0].keys()))
            writer.writeheader()
            writer.writerows(curated)
    report["written"] = args.out if curated else None
    sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main_wrapper(main))
