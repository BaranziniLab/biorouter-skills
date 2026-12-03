#!/usr/bin/env python3
"""Pattern gate for identifiers and URLs before any shell call.

Usage:
  id_gate.py KIND VALUE            print the normalised value, exit 0, or exit 1 with a reason
  id_gate.py --stdin               read "KIND<TAB>VALUE" lines, print "ok" or "refused" lines

KIND is one of: doi, pmid, pmcid, arxiv, nct, openalex, url.

The gate is deliberately narrow. A value that does not match is refused, never repaired, and
the caller looks it up by title instead of passing it to a shell. Only the Python standard
library is used. This file is written for Biorouter.
"""
from __future__ import annotations

import re
import sys
from urllib.parse import urlsplit

DOI_RE = re.compile(r"^10\.\d{4,9}/[A-Za-z0-9._()/:\-]{1,200}$")
PMID_RE = re.compile(r"^[1-9]\d{0,8}$")
PMCID_RE = re.compile(r"^PMC[1-9]\d{0,8}$")
ARXIV_NEW_RE = re.compile(r"^\d{4}\.\d{4,5}(v[1-9]\d?)?$")
ARXIV_OLD_RE = re.compile(r"^[a-z]{1,10}(-[a-z]{1,10})?(\.[A-Z]{2})?/\d{7}(v[1-9]\d?)?$")
NCT_RE = re.compile(r"^NCT\d{8}$")
OPENALEX_RE = re.compile(r"^[WAISCFPT][1-9]\d{3,11}$")
URL_PATH_RE = re.compile(r"^/[A-Za-z0-9._~/:+\-]{0,300}$")

# Hosts a literature run may name. Anything else is refused, so a fetched page cannot
# steer a later call at a host nobody reviewed.
URL_HOSTS = frozenset(
    {
        "doi.org",
        "pubmed.ncbi.nlm.nih.gov",
        "www.ncbi.nlm.nih.gov",
        "pmc.ncbi.nlm.nih.gov",
        "europepmc.org",
        "www.ebi.ac.uk",
        "arxiv.org",
        "www.biorxiv.org",
        "www.medrxiv.org",
        "openalex.org",
        "api.openalex.org",
        "api.crossref.org",
        "clinicaltrials.gov",
        "www.isrctn.com",
        "anzctr.org.au",
        "www.chictr.org.cn",
        "trialsearch.who.int",
        "euclinicaltrials.eu",
        "reporter.nih.gov",
    }
)


def _clean(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("value is not text")
    v = value.strip()
    if not v or len(v) > 400:
        raise ValueError("empty or too long")
    if any(ord(c) < 33 or ord(c) > 126 for c in v):
        raise ValueError("contains a space, control or non-ASCII character")
    return v


def check(kind: str, value: str) -> str:
    """Return the normalised value or raise ValueError with a short reason."""
    v = _clean(value)
    if kind == "doi":
        v = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", v, flags=re.I)
        if not DOI_RE.match(v):
            raise ValueError("not a DOI the gate accepts")
        return v.lower()
    if kind == "pmid":
        if not PMID_RE.match(v):
            raise ValueError("not a PMID")
        return v
    if kind == "pmcid":
        v = v.upper()
        if not PMCID_RE.match(v):
            raise ValueError("not a PMCID")
        return v
    if kind == "arxiv":
        v = re.sub(r"^arxiv:", "", v, flags=re.I)
        if not (ARXIV_NEW_RE.match(v) or ARXIV_OLD_RE.match(v)):
            raise ValueError("not an arXiv identifier")
        return v
    if kind == "nct":
        v = v.upper()
        if not NCT_RE.match(v):
            raise ValueError("not an NCT number")
        return v
    if kind == "openalex":
        v = re.sub(r"^https://openalex\.org/", "", v)
        if not OPENALEX_RE.match(v):
            raise ValueError("not an OpenAlex id")
        return v
    if kind == "url":
        parts = urlsplit(v)
        if parts.scheme != "https":
            raise ValueError("only https URLs are accepted")
        if parts.username or parts.password or parts.port:
            raise ValueError("credentials or a port in the URL")
        if parts.query or parts.fragment:
            raise ValueError("a query string or fragment in the URL")
        host = (parts.hostname or "").lower()
        if host not in URL_HOSTS:
            raise ValueError(f"host {host or '(none)'} is not on the literature host list")
        if not URL_PATH_RE.match(parts.path or ""):
            raise ValueError("path has characters the gate does not accept")
        return f"https://{host}{parts.path}"
    raise ValueError(f"unknown kind {kind!r}")


def main(argv: list[str]) -> int:
    if argv[:1] == ["--stdin"]:
        status = 0
        for line in sys.stdin:
            line = line.rstrip("\n")
            if not line:
                continue
            kind, _, value = line.partition("\t")
            try:
                print(f"ok\t{kind}\t{check(kind, value)}")
            except ValueError as exc:
                print(f"refused\t{kind}\t{exc}")
                status = 1
        return status
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        print(check(argv[0], argv[1]))
        return 0
    except ValueError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
