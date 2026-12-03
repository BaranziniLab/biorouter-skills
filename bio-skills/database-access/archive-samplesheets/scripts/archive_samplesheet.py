#!/usr/bin/env python3
"""Turn a public sequence-archive file report into a checked sample sheet, and keep a cohort usability ledger.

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
import hashlib

HOSTS = {"www.ebi.ac.uk"}
ENA = "https://www.ebi.ac.uk/ena/portal/api/filereport"
ACCESSION = re.compile(r"^(PRJ[EDN][A-Z][0-9]{1,12}|[EDS]RP[0-9]{4,10}|[EDS]RS[0-9]{4,10}|[EDS]RX[0-9]{4,10}|[EDS]RR[0-9]{4,10}|SAM[EDN][A-Z]?[0-9]{4,12})$")
RUN_FIELDS = "run_accession,experiment_accession,sample_accession,secondary_sample_accession,sample_alias,library_layout,library_strategy,instrument_platform,read_count,fastq_ftp,fastq_md5,fastq_bytes"
SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
MD5 = re.compile(r"^[0-9a-f]{32}$")
SIZE_WARN_BYTES = 500 * 10**9


def plan(args):
    if not ACCESSION.match(args.accession or ""):
        raise Refused("%r is not an ENA, SRA or DDBJ project, study, sample, experiment or run accession" % args.accession)
    return [query(ENA, {"accession": args.accession, "result": "read_run", "fields": RUN_FIELDS, "format": "json", "limit": bounded(args.limit, 1, 5000, "--limit")})]


def load_runs(path):
    """Read a saved ENA filereport as JSON (a list) or tab-separated text."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read(50_000_000)
    stripped = text.lstrip()
    if stripped.startswith("["):
        rows = json.loads(stripped)
    else:
        rows = list(csv.DictReader(stripped.splitlines(), delimiter="\t"))
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise Refused("the file is not an ENA read_run report")
    return rows


def build_samplesheet(rows, scheme="https", strandedness="auto"):
    """Return (sheet rows, problems). A problem is a string; a row with a problem is not written."""
    sheet, problems, seen = [], [], {}
    for row in rows:
        run = str(row.get("run_accession", "")).strip()
        sample = str(row.get("sample_alias") or row.get("secondary_sample_accession") or row.get("sample_accession") or run).strip()
        sample = re.sub(r"[^A-Za-z0-9._-]", "_", sample)
        if not SAFE_NAME.match(sample):
            problems.append("%s: sample name %r is not usable" % (run or "(no run)", sample))
            continue
        files = [f for f in str(row.get("fastq_ftp", "")).split(";") if f]
        md5s = [m for m in str(row.get("fastq_md5", "")).split(";") if m]
        layout = str(row.get("library_layout", "")).upper()
        if not run or not files:
            problems.append("%s: no FASTQ files are listed (the run may be submitted only as SRA or BAM)" % (run or "(no run)"))
            continue
        if len(md5s) != len(files) or not all(MD5.match(m) for m in md5s):
            problems.append("%s: the MD5 list does not match the file list" % run)
            continue
        if layout == "PAIRED":
            r1 = [f for f in files if f.endswith("_1.fastq.gz")]
            r2 = [f for f in files if f.endswith("_2.fastq.gz")]
            if len(r1) != 1 or len(r2) != 1:
                problems.append("%s: paired run without exactly one _1 and one _2 file (a third unpaired file is ignored, never guessed)" % run)
                continue
            fq1, fq2 = r1[0], r2[0]
            sums = {f: m for f, m in zip(files, md5s)}
            md5_1, md5_2 = sums[fq1], sums[fq2]
        elif layout == "SINGLE":
            if len(files) != 1:
                problems.append("%s: single-end run lists %d files" % (run, len(files)))
                continue
            fq1, fq2 = files[0], ""
            md5_1, md5_2 = md5s[0], ""
        else:
            problems.append("%s: library layout %r is not PAIRED or SINGLE" % (run, layout))
            continue
        urls = []
        for f in (fq1, fq2):
            if f and not f.startswith(("ftp.sra.ebi.ac.uk/", "ftp.dra.ddbj.nig.ac.jp/")):
                problems.append("%s: file host is not an ENA or DDBJ archive host" % run)
                break
            urls.append("" if not f else "%s://%s" % (scheme, f))
        else:
            if run in seen:
                problems.append("%s: listed twice" % run)
                continue
            seen[run] = True
            sheet.append({"sample": sample, "fastq_1": urls[0], "fastq_2": urls[1], "strandedness": strandedness, "run_accession": run, "md5_1": md5_1, "md5_2": md5_2})
    return sheet, problems


def write_csv(path, rows, fields):
    with open(path, "x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def total_bytes(rows):
    total = 0
    for row in rows:
        for part in str(row.get("fastq_bytes", "")).split(";"):
            if part.isdigit():
                total += int(part)
    return total


def ledger(path):
    """Usability ledger from a sample table with columns sample, group and optionally batch."""
    with open(path, encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t" if path.endswith(".tsv") else ","))
    groups, batches, notes = {}, {}, []
    for row in rows:
        group, batch = (row.get("group") or "").strip(), (row.get("batch") or "").strip()
        if not group:
            notes.append("sample %s has no group label" % (row.get("sample") or "(unnamed)"))
            continue
        groups[group] = groups.get(group, 0) + 1
        batches.setdefault(batch or "(none)", set()).add(group)
    for group, n in sorted(groups.items()):
        if n < 3:
            notes.append("group %s has %d sample(s); a group test needs at least 3 per group" % (group, n))
    if len(groups) < 2:
        notes.append("fewer than two groups: nothing to compare")
    if len(groups) >= 2 and len(batches) > 1 and all(len(g) == 1 for g in batches.values()):
        notes.append("every batch holds one group only: batch and group cannot be separated")
    return {"samples": len(rows), "per_group": groups, "batches": {b: sorted(g) for b, g in batches.items()}, "usable": not notes, "problems": notes}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ena-plan", help="plan or send one ENA read_run file report request")
    p.add_argument("accession")
    p.add_argument("--limit", type=int, default=1000)
    add_send_flags(p)
    p = sub.add_parser("samplesheet", help="write a rnaseq-style sample sheet from a saved ENA file report (offline)")
    p.add_argument("report")
    p.add_argument("--out", required=True, help="new CSV file; an existing file is never overwritten")
    p.add_argument("--scheme", default="https", choices=["https", "ftp"])
    p.add_argument("--strandedness", default="auto", choices=["auto", "forward", "reverse", "unstranded"])
    p = sub.add_parser("ledger", help="usability ledger from a sample table with sample, group and batch columns (offline)")
    p.add_argument("samples")
    args = parser.parse_args()
    if args.cmd == "ena-plan":
        write_result(run_plan(plan(args), args, HOSTS), args)
        return 0
    if args.cmd == "ledger":
        sys.stdout.write(json.dumps(ledger(args.samples), indent=2, sort_keys=True) + "\n")
        return 0
    rows = load_runs(args.report)
    sheet, problems = build_samplesheet(rows, args.scheme, args.strandedness)
    if not sheet:
        raise Refused("no usable run: %s" % "; ".join(problems[:5]))
    write_csv(args.out, sheet, ["sample", "fastq_1", "fastq_2", "strandedness", "run_accession", "md5_1", "md5_2"])
    size = total_bytes(rows)
    sys.stdout.write(json.dumps({"written": args.out, "rows": len(sheet), "skipped": problems, "total_fastq_bytes": size,
                                 "size_warning": "download size above %d GB: confirm disk and time first" % (SIZE_WARN_BYTES // 10**9) if size > SIZE_WARN_BYTES else None,
                                 "note": "nothing was downloaded; check each file against its MD5 after download"}, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main_wrapper(main))
