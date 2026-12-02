#!/usr/bin/env python3
"""List GDC projects and open-access file records through the public GDC API (metadata only).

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

HOSTS = {"api.gdc.cancer.gov"}
BASE = "https://api.gdc.cancer.gov"
PROJECT = re.compile(r"^[A-Z][A-Z0-9]{1,15}-[A-Z0-9]{1,15}$")
PROGRAM = re.compile(r"^[A-Z][A-Za-z0-9-]{1,20}$")
FREE_TEXT = re.compile(r"^[A-Za-z0-9 ._+:()/-]{1,80}$")
DATA_CATEGORIES = {"Transcriptome Profiling", "Simple Nucleotide Variation", "Copy Number Variation", "DNA Methylation", "Clinical", "Sequencing Reads", "Biospecimen", "Proteome Profiling", "Somatic Structural Variation"}


def eq(field, value):
    return {"op": "=", "content": {"field": field, "value": value}}


def and_(*parts):
    return {"op": "and", "content": list(parts)}


def plan(args):
    size = bounded(args.size, 1, 100, "--size")
    if args.cmd == "projects":
        parts = []
        if args.program:
            if not PROGRAM.match(args.program):
                raise Refused("--program must be a program name such as TCGA")
            parts.append(eq("program.name", args.program))
        params = {"size": size, "fields": "project_id,name,primary_site,disease_type,program.name,summary.case_count"}
        if parts:
            params["filters"] = json.dumps(and_(*parts), separators=(",", ":"))
        return [query(BASE + "/projects", params)]
    if args.cmd == "files":
        if not PROJECT.match(args.project or ""):
            raise Refused("--project must look like TCGA-LUAD")
        if args.data_category not in DATA_CATEGORIES:
            raise Refused("--data-category must be one of %s" % sorted(DATA_CATEGORIES))
        parts = [eq("cases.project.project_id", args.project), eq("data_category", args.data_category), eq("access", "open")]
        for field, value in (("data_type", args.data_type), ("analysis.workflow_type", args.workflow), ("experimental_strategy", args.strategy)):
            if value:
                if not FREE_TEXT.match(value):
                    raise Refused("%s value %r is not plain text" % (field, value))
                parts.append(eq(field, value))
        params = {"size": size, "from": bounded(args.offset, 0, 100000, "--offset"),
                  "fields": "file_id,file_name,data_type,data_format,analysis.workflow_type,file_size,md5sum,access,cases.submitter_id,cases.samples.sample_type",
                  "filters": json.dumps(and_(*parts), separators=(",", ":"))}
        return [query(BASE + "/files", params)]
    raise Refused("unknown command")


def total_note(report):
    if report.get("sent"):
        for item in report["results"]:
            data = (item.get("data") or {}).get("data", {})
            pag = data.get("pagination", {})
            if pag:
                item["paging"] = {"returned": pag.get("count"), "total": pag.get("total"), "complete": pag.get("count") == pag.get("total")}
        report["note"] = "files are filtered to open access; a page that is not complete is a lower bound; one case can have several files, so file counts are not case counts"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("projects", help="GDC projects, optionally one program")
    p.add_argument("--program")
    p = sub.add_parser("files", help="open-access file records of one project; metadata only, nothing is downloaded")
    p.add_argument("--project", required=True)
    p.add_argument("--data-category", required=True)
    p.add_argument("--data-type")
    p.add_argument("--workflow", help="analysis workflow type, for example STAR - Counts")
    p.add_argument("--strategy", help="experimental strategy, for example RNA-Seq")
    p.add_argument("--offset", type=int, default=0)
    for p in sub.choices.values():
        p.add_argument("--size", type=int, default=25)
        add_send_flags(p)
    args = parser.parse_args()
    write_result(total_note(run_plan(plan(args), args, HOSTS)), args)
    return 0


if __name__ == "__main__":
    sys.exit(main_wrapper(main))
