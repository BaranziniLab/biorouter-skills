#!/usr/bin/env python3
"""Query GTEx (bulk RNA medians and eQTLs) and the Human Protein Atlas gene record through their public APIs.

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

HOSTS = {"gtexportal.org", "www.proteinatlas.org"}
GTEX = "https://gtexportal.org/api/v2"
HPA = "https://www.proteinatlas.org"
DATASETS = {"gtex_v8", "gtex_v10"}
SYMBOL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._@-]{0,29}$")
GENCODE = re.compile(r"^ENSG[0-9]{11}\.[0-9]{1,3}$")
ENSG = re.compile(r"^ENSG[0-9]{11}$")
TISSUE = re.compile(r"^[A-Za-z0-9_-]{2,60}$")
HPA_FIELDS_DEFAULT = ["Gene", "Ensembl", "Uniprot", "Chromosome", "Position", "RNA tissue specificity", "RNA tissue distribution", "RNA tissue specific nTPM", "Protein tissue specificity", "Subcellular main location"]


def need(pattern, value, what):
    if not pattern.match(value or ""):
        raise Refused("%s %r is not in the expected form" % (what, value))
    return value


def dataset(args):
    if args.dataset not in DATASETS:
        raise Refused("--dataset must be one of %s" % sorted(DATASETS))
    return args.dataset


def plan(args):
    size = bounded(args.items, 1, 250, "--items")
    if args.cmd == "gtex-gene":
        return [query(GTEX + "/reference/geneSearch", {"geneId": need(SYMBOL, args.symbol, "gene symbol"), "itemsPerPage": 100})]
    if args.cmd == "gtex-median":
        return [query(GTEX + "/expression/medianGeneExpression", {"gencodeId": need(GENCODE, args.gencode_id, "versioned GENCODE id"), "datasetId": dataset(args), "itemsPerPage": size})]
    if args.cmd == "gtex-eqtl":
        pages = bounded(args.pages, 1, 10, "--pages")
        return [query(GTEX + "/association/singleTissueEqtl", {"gencodeId": need(GENCODE, args.gencode_id, "versioned GENCODE id"), "tissueSiteDetailId": need(TISSUE, args.tissue, "tissue id"), "datasetId": dataset(args), "itemsPerPage": size, "page": page}) for page in range(pages)]
    if args.cmd == "hpa-gene":
        return [HPA + "/" + need(ENSG, args.ensembl_id, "unversioned Ensembl gene id") + ".json"]
    raise Refused("unknown command")


def trim(args, report):
    """Keep the exact-symbol hit for gtex-gene and chosen fields for hpa-gene; everything else is passed through."""
    if not report.get("sent"):
        return report
    for item in report["results"]:
        data = item.get("data")
        if args.cmd == "gtex-gene" and isinstance(data, dict):
            hits = data.get("data", [])
            exact = [h for h in hits if str(h.get("geneSymbolUpper", "")) == args.symbol.upper()]
            item["data"] = {"exact_symbol_matches": exact, "other_hits_ignored": len(hits) - len(exact), "note": "geneSearch matches substrings: take the exact symbol, and pin the versioned GENCODE id it returns"}
        if args.cmd == "hpa-gene" and isinstance(data, dict):
            wanted = args.fields.split("|") if args.fields else HPA_FIELDS_DEFAULT
            item["data"] = {k: data.get(k) for k in wanted if k in data}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("gtex-gene", help="resolve a gene symbol to its versioned GENCODE id (exact symbol only)")
    p.add_argument("symbol")
    p = sub.add_parser("gtex-median", help="median TPM per tissue for one gene")
    p.add_argument("gencode_id")
    p = sub.add_parser("gtex-eqtl", help="significant single-tissue eQTLs for one gene in one tissue")
    p.add_argument("gencode_id")
    p.add_argument("--tissue", required=True)
    p.add_argument("--pages", type=int, default=1)
    p = sub.add_parser("hpa-gene", help="Human Protein Atlas record for one gene, trimmed to chosen fields")
    p.add_argument("ensembl_id")
    p.add_argument("--fields", help="field names separated by |, as named in the Atlas JSON")
    for p in sub.choices.values():
        p.add_argument("--dataset", default="gtex_v8")
        p.add_argument("--items", type=int, default=100, help="items per page, at most 250")
        add_send_flags(p)
    args = parser.parse_args()
    report = trim(args, run_plan(plan(args), args, HOSTS))
    write_result(report, args)
    return 0


if __name__ == "__main__":
    sys.exit(main_wrapper(main))
