#!/usr/bin/env python3
"""Look up InterPro entries for a protein, or proteins for an entry, through the public InterPro API.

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

HOSTS = {"www.ebi.ac.uk"}
BASE = "https://www.ebi.ac.uk/interpro/api"
UNIPROT = re.compile(r"^([OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9]([A-Z][A-Z0-9]{2}[0-9]){1,2})(-[0-9]{1,3})?$")
ENTRY = re.compile(r"^(IPR[0-9]{6}|PF[0-9]{5}|PS[0-9]{5}|SM[0-9]{5}|cd[0-9]{5}|PTHR[0-9]{5}(:SF[0-9]+)?|G3DSA:[0-9.]+|SSF[0-9]{5}|TIGR[0-9]{5}|NF[0-9]{8})$")
ENTRY_DB = {"interpro", "pfam", "pirsf", "prosite", "smart", "cdd", "panther", "cathgene3d", "ssf", "ncbifam", "prints", "hamap", "sfld"}
PROTEIN_DB = {"uniprot", "reviewed", "unreviewed"}


def need(pattern, value, what):
    if not pattern.match(value or ""):
        raise Refused("%s %r is not in the expected form" % (what, value))
    return value


def plan(args):
    size = bounded(args.page_size, 1, 200, "--page-size")
    if args.cmd == "protein-entries":
        acc = need(UNIPROT, args.accession, "UniProt accession")
        db = args.entry_db
        if db not in ENTRY_DB:
            raise Refused("--entry-db must be one of %s" % sorted(ENTRY_DB))
        return query("%s/entry/%s/protein/uniprot/%s" % (BASE, db, acc), {"page_size": size})
    if args.cmd == "entry":
        acc = need(ENTRY, args.accession, "entry accession")
        return query("%s/entry/%s/%s" % (BASE, args.entry_db if args.entry_db in ENTRY_DB else "interpro", acc), {})
    if args.cmd == "entry-proteins":
        acc = need(ENTRY, args.accession, "entry accession")
        if args.protein_db not in PROTEIN_DB:
            raise Refused("--protein-db must be one of %s" % sorted(PROTEIN_DB))
        params = {"page_size": size}
        if args.tax_id is not None:
            params["tax_id"] = bounded(args.tax_id, 1, 10**9, "--tax-id")
        db = args.entry_db if args.entry_db in ENTRY_DB else "interpro"
        return query("%s/protein/%s/entry/%s/%s" % (BASE, args.protein_db, db, acc), params)
    raise Refused("unknown command")


def follow(first_url, args):
    """Send the first page and follow 'next' links on the same host, within the request cap."""
    cap = bounded(args.max_requests, 1, MAX_REQUESTS_HARD_CAP, "--max-requests")
    pages, url = [], first_url
    while url and len(pages) < cap:
        data = fetch_json(url, HOSTS)
        pages.append({"url": url, "data": data})
        url = data.get("next") if isinstance(data, dict) else None
    return {"sent": True, "pages": pages, "truncated": bool(url), "note": "a truncated list is a lower bound, not the full set" if url else ""}


def summarise(report):
    """One line per entry or protein: accession, name, type, source database, count of locations."""
    rows = []
    for page in report.get("pages", []):
        data = page.get("data") or {}
        for item in data.get("results", []) if isinstance(data, dict) else []:
            meta = item.get("metadata", {})
            row = {"accession": meta.get("accession"), "name": meta.get("name"), "source_database": meta.get("source_database"), "type": meta.get("type")}
            locs = 0
            for protein in item.get("proteins", []) or []:
                for loc in protein.get("entry_protein_locations", []) or []:
                    locs += len(loc.get("fragments", []) or [])
            if locs:
                row["fragments_on_this_protein"] = locs
            rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("protein-entries", help="entries (domains, families, sites) that match one UniProt protein")
    p.add_argument("accession")
    p = sub.add_parser("entry", help="one entry's record")
    p.add_argument("accession")
    p = sub.add_parser("entry-proteins", help="proteins that match one entry")
    p.add_argument("accession")
    p.add_argument("--protein-db", default="reviewed")
    p.add_argument("--tax-id", type=int)
    for p in sub.choices.values():
        p.add_argument("--entry-db", default="interpro", help="member database or interpro (default interpro)")
        p.add_argument("--page-size", type=int, default=50)
        p.add_argument("--summary", action="store_true", help="print one short row per record instead of the full reply")
        add_send_flags(p)
    args = parser.parse_args()
    url = plan(args)
    if not args.send:
        result = run_plan([url], args, HOSTS)
    elif not args.confirm_public_query:
        raise Refused("--send needs --confirm-public-query: the query terms go to a public service, so they must not come from private data")
    else:
        result = follow(url, args)
        if args.summary:
            result = {"rows": summarise(result), "truncated": result["truncated"], "note": result["note"]}
    write_result(result, args)
    return 0


if __name__ == "__main__":
    sys.exit(main_wrapper(main))
