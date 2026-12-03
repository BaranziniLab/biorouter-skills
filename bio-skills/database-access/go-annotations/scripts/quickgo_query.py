#!/usr/bin/env python3
"""Look up Gene Ontology terms and annotations through the public QuickGO services.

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
BASE = "https://www.ebi.ac.uk/QuickGO/services"
GO_ID = re.compile(r"^GO:[0-9]{7}$")
PRODUCT = re.compile(r"^(UniProtKB:)?([OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9]([A-Z][A-Z0-9]{2}[0-9]){1,2})(-[0-9]{1,3})?$")
ASPECTS = {"biological_process", "molecular_function", "cellular_component"}


def plan(args):
    if args.cmd == "terms":
        ids = [i.strip() for i in args.ids.split(",") if i.strip()]
        if not 1 <= len(ids) <= 25 or not all(GO_ID.match(i) for i in ids):
            raise Refused("give 1 to 25 GO ids such as GO:0006915, separated by commas")
        return [BASE + "/ontology/go/terms/" + ",".join(ids)]
    if args.cmd == "annotations":
        if not (args.gene_product or args.go_id):
            raise Refused("give --gene-product or --go-id: an unbounded annotation search is refused")
        params = {"limit": bounded(args.limit, 1, 200, "--limit")}
        if args.gene_product:
            if not PRODUCT.match(args.gene_product):
                raise Refused("--gene-product must be a UniProt accession, with or without the UniProtKB: prefix")
            params["geneProductId"] = args.gene_product
        if args.go_id:
            if not GO_ID.match(args.go_id):
                raise Refused("--go-id must look like GO:0006915")
            params["goId"] = args.go_id
            params["goUsage"] = "descendants"
            params["goUsageRelationships"] = "is_a,part_of,occurs_in"
        if args.aspect:
            if args.aspect not in ASPECTS:
                raise Refused("--aspect must be one of %s" % sorted(ASPECTS))
            params["aspect"] = args.aspect
        if args.taxon_id is not None:
            params["taxonId"] = bounded(args.taxon_id, 1, 10**9, "--taxon-id")
        pages = bounded(args.pages, 1, 10, "--pages")
        return [query(BASE + "/annotation/search", dict(params, page=page)) for page in range(1, pages + 1)]
    raise Refused("unknown command")


def tidy(args, report):
    """Mark negated rows and, on request, drop electronic annotations. Never drop silently: counts are reported."""
    if not report.get("sent") or args.cmd != "annotations":
        return report
    for item in report["results"]:
        data = item.get("data")
        rows = data.get("results", []) if isinstance(data, dict) else []
        for row in rows:
            row["negated"] = "NOT" in str(row.get("qualifier", ""))
        dropped = 0
        if args.exclude_iea:
            kept = [r for r in rows if r.get("goEvidence") != "IEA"]
            dropped = len(rows) - len(kept)
            rows = kept
        total = (data or {}).get("numberOfHits") if isinstance(data, dict) else None
        item["data"] = {"numberOfHits": total, "returned": len(rows), "iea_dropped": dropped, "results": rows,
                        "note": "rows marked negated=true say the product does NOT have the function or location; goName is not filled here, use the terms command"}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("terms", help="names, aspects and definitions for GO ids")
    p.add_argument("ids", help="comma-separated GO ids")
    p = sub.add_parser("annotations", help="annotations of one product or one GO term and its descendants")
    p.add_argument("--gene-product")
    p.add_argument("--go-id")
    p.add_argument("--aspect")
    p.add_argument("--taxon-id", type=int)
    p.add_argument("--limit", type=int, default=100)
    p.add_argument("--pages", type=int, default=1)
    p.add_argument("--exclude-iea", action="store_true", help="drop electronic (IEA) annotations after the fetch and report how many")
    for p in sub.choices.values():
        add_send_flags(p)
    args = parser.parse_args()
    write_result(tidy(args, run_plan(plan(args), args, HOSTS)), args)
    return 0


if __name__ == "__main__":
    sys.exit(main_wrapper(main))
