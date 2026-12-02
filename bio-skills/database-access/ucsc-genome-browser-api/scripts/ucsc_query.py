#!/usr/bin/env python3
"""Read conservation and binding-site tracks from the public UCSC Genome Browser API.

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

HOSTS = {"api.genome.ucsc.edu"}
BASE = "https://api.genome.ucsc.edu"
GENOMES = {"hg38", "hg19", "hs1", "mm39", "mm10"}
TRACK = re.compile(r"^[A-Za-z0-9_]{2,40}$")
REGION = re.compile(r"^(chr[0-9XYM]{1,2}|chrUn_[A-Za-z0-9_]+):([0-9,]+)-([0-9,]+)$")
MAX_SPAN = 100_000
PAUSE_SECONDS = 1.0


def region(text, span_cap):
    match = REGION.match(text or "")
    if not match:
        raise Refused("--region must look like chr17:7676000-7676100 (one-based, as the Browser shows it)")
    start, end = int(match.group(2).replace(",", "")), int(match.group(3).replace(",", ""))
    if not 1 <= start <= end:
        raise Refused("the region start must be at least 1 and not above the end")
    if end - start + 1 > span_cap:
        raise Refused("the region spans %d bases; the cap is %d" % (end - start + 1, span_cap))
    return match.group(1), start - 1, end  # the API is zero-based, half-open


def plan(args):
    if args.genome not in GENOMES:
        raise Refused("--genome must be one of %s" % sorted(GENOMES))
    if args.cmd == "list-tracks":
        return [query(BASE + "/list/tracks", {"genome": args.genome})]
    if args.cmd == "track":
        if not TRACK.match(args.track or ""):
            raise Refused("--track must be one specific track name such as phyloP100way, not a container")
        chrom, start, end = region(args.region, MAX_SPAN)
        return [query(BASE + "/getData/track", {"genome": args.genome, "track": args.track, "chrom": chrom, "start": start, "end": end, "maxItemsOutput": bounded(args.max_items, 1, 5000, "--max-items")})]
    raise Refused("unknown command")


def trim(args, report):
    if not report.get("sent") or args.cmd != "list-tracks":
        return report
    for item in report["results"]:
        data = item.get("data") or {}
        names = sorted(k for k in data.get(args.genome, data) if isinstance(k, str)) if isinstance(data, dict) else []
        term = (args.search or "").lower()
        hits = [n for n in names if term in n.lower()] if term else names
        item["data"] = {"track_count": len(names), "matching": hits[:200], "note": "container tracks fail with HTTP 400: ask for the specific subtrack name"}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list-tracks", help="track names for a genome, filtered by a search word")
    p.add_argument("--search", help="keep track names containing this text")
    p = sub.add_parser("track", help="values or items of one track over one region of at most %d bases" % MAX_SPAN)
    p.add_argument("--track", required=True)
    p.add_argument("--region", required=True)
    p.add_argument("--max-items", type=int, default=1000)
    for p in sub.choices.values():
        p.add_argument("--genome", default="hg38")
        add_send_flags(p)
    args = parser.parse_args()
    report = run_plan(plan(args), args, HOSTS, pause=PAUSE_SECONDS)
    write_result(trim(args, report), args)
    return 0


if __name__ == "__main__":
    sys.exit(main_wrapper(main))
