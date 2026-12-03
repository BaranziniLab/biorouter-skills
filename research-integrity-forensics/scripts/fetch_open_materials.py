#!/usr/bin/env python3
"""Download openly available paper files from an allowlist of hosts. Nothing else.

What it will not do: use a proxy, send cookies, send a browser user agent, follow a redirect
to a host that is not on the list, retry a refusal with other headers, or try another route to
a page that asked for a login or payment. A 401, 402 or 403, or a redirect to a sign-in page,
is recorded as blocked and the run goes on. Downloaded files are only saved, never opened,
unpacked or run. File names on disk come from a hash, not from the remote name.

The person must approve the URLs and the download first (they are named in the request), and
the agent must have checked that this chat is not a private one: pass --confirm-not-private-chat
only then. In a private chat, ask the person to save the files themselves.

  python3 -I fetch_open_materials.py --out run/materials --approved --confirm-not-private-chat \
      --url https://arxiv.org/pdf/2101.00001 --doi 10.1000/example

Standard library only. Prints the path to a new manifest recording what was asked, saved or blocked.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass, field
from typing import Iterable

USER_AGENT = "biorouter-integrity-forensics/1.0 (research use; no login, no cookies)"
DEFAULT_HOSTS = (
    "doi.org", "api.crossref.org", "arxiv.org", "export.arxiv.org",
    "biorxiv.org", "medrxiv.org", "europepmc.org", "www.ebi.ac.uk",
    "pmc.ncbi.nlm.nih.gov", "www.ncbi.nlm.nih.gov", "eutils.ncbi.nlm.nih.gov",
    "zenodo.org", "figshare.com", "ndownloader.figshare.com", "osf.io", "files.osf.io", "datadryad.org",
    "www.nature.com", "static-content.springer.com", "media.springernature.com", "link.springer.com",
    "journals.plos.org", "elifesciences.org", "www.frontiersin.org", "www.mdpi.com",
)
LOGIN_HINTS = ("/login", "/signin", "/sign-in", "/idp/", "/sso", "/paywall", "/subscribe", "/purchase", "/institutional", "/authorize")
CREDENTIAL_KEYS = {"token", "access_token", "api_key", "apikey", "key", "sig", "signature", "password", "auth", "session", "sessionid", "jwt"}
EXT_BY_TYPE = {"application/pdf": ".pdf", "text/html": ".html", "text/plain": ".txt", "text/csv": ".csv", "application/json": ".json",
               "image/png": ".png", "image/jpeg": ".jpg", "image/tiff": ".tif",
               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx", "application/zip": ".zip",
               "application/xml": ".xml", "text/xml": ".xml"}
MAX_REDIRECTS = 5
MAX_URLS = 40


@dataclass
class Policy:
    hosts: tuple = DEFAULT_HOSTS
    require_https: bool = True
    max_bytes: int = 50 * 1024 * 1024
    timeout: float = 30.0
    notes: list = field(default_factory=list)


def host_ok(host: str, policy: Policy) -> bool:
    host = (host or "").lower().rstrip(".")
    return any(host == h or host.endswith("." + h) for h in policy.hosts)


def check_url(url: str, policy: Policy):
    """Return None if the URL may be requested, else a short reason code."""
    p = urllib.parse.urlsplit(url)
    if policy.require_https and p.scheme != "https":
        return "not_https"
    if p.scheme not in {"https", "http"}:
        return "bad_scheme"
    if p.username or p.password:
        return "credentials_in_url"
    if not host_ok(p.hostname or "", policy):
        return "host_not_allowed"
    q = {k.lower() for k, _ in urllib.parse.parse_qsl(p.query)}
    if q & CREDENTIAL_KEYS:
        return "credential_in_query"
    if any(h in p.path.lower() for h in LOGIN_HINTS):
        return "login_or_paywall_page"
    return None


class Refuse(Exception):
    def __init__(self, code):
        self.code = code


class GuardedRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = MAX_REDIRECTS

    def __init__(self, policy: Policy):
        self.policy = policy

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        why = check_url(target, self.policy)
        if why:
            raise Refuse("redirect_" + why)
        new = urllib.request.Request(target, headers={"User-Agent": USER_AGENT}, method="GET")
        return new


def build_opener(policy: Policy):
    # No proxy handler from the environment, no cookie processor: nothing is carried between requests.
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), GuardedRedirect(policy))


def save_new_file(out_dir: str, name: str, chunks: Iterable[bytes]) -> str:
    os.makedirs(out_dir, exist_ok=True)
    stem, ext = os.path.splitext(name)
    with tempfile.TemporaryDirectory(dir=out_dir, prefix=".fetch-") as staging:
        temp_path = os.path.join(staging, "content")
        with open(temp_path, "wb") as fh:
            for chunk in chunks:
                fh.write(chunk)
        # A hard link publishes the complete file only if the destination is free.
        while True:
            try:
                os.link(temp_path, os.path.join(out_dir, name))
                return name
            except FileExistsError:
                name = f"{stem}-{uuid.uuid4().hex}{ext}"


def fetch_one(url: str, out_dir: str, policy: Policy, opener=None) -> dict:
    rec = {"url": url, "status": "", "code": "", "file": None, "bytes": 0, "sha256": None, "content_type": None}
    why = check_url(url, policy)
    if why:
        rec.update(status="blocked", code=why)
        return rec
    opener = opener or build_opener(policy)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"}, method="GET")
    try:
        with opener.open(req, timeout=policy.timeout) as resp:
            ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            declared = resp.headers.get("Content-Length")
            if declared and declared.isdigit() and int(declared) > policy.max_bytes:
                rec.update(status="blocked", code="too_large", content_type=ctype)
                return rec
            h = hashlib.sha256()
            chunks, size = [], 0
            while True:
                b = resp.read(65536)
                if not b:
                    break
                size += len(b)
                if size > policy.max_bytes:
                    rec.update(status="blocked", code="too_large", content_type=ctype)
                    return rec
                h.update(b)
                chunks.append(b)
            digest = h.hexdigest()
            ext = EXT_BY_TYPE.get(ctype)
            if ext is None:
                m = re.search(r"\.([A-Za-z0-9]{2,5})$", urllib.parse.urlsplit(resp.geturl()).path)
                ext = "." + m.group(1).lower() if m and m.group(1).lower() in {"pdf", "xlsx", "csv", "png", "jpg", "jpeg", "txt", "xml", "tif", "tiff", "json"} else ".bin"
            name = save_new_file(out_dir, f"{digest[:12]}{ext}", chunks)
            rec.update(status="saved", file=name, bytes=size, sha256=digest, content_type=ctype, final_url=resp.geturl())
            return rec
    except Refuse as r:
        rec.update(status="blocked", code=r.code)
    except urllib.error.HTTPError as e:
        e.close()
        code = "access_refused" if e.code in {401, 402, 403, 451} else f"http_{e.code}"
        rec.update(status="blocked", code=code)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        rec.update(status="failed", code=type(e).__name__)
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--url", action="append", default=[])
    ap.add_argument("--doi", action="append", default=[])
    ap.add_argument("--arxiv", action="append", default=[])
    ap.add_argument("--extra-host", action="append", default=[], help="add a host the person named; recorded in the manifest")
    ap.add_argument("--max-mb", type=int, default=50)
    ap.add_argument("--approved", action="store_true", help="the person approved these URLs and this download")
    ap.add_argument("--confirm-not-private-chat", action="store_true", help="the agent checked that this chat is not a private one")
    ap.add_argument("--list-hosts", action="store_true")
    a = ap.parse_args(argv)
    if a.list_hosts:
        print("\n".join(DEFAULT_HOSTS))
        return 0
    if not a.approved:
        print("refused: the person has not approved these downloads (pass --approved only after they said yes to the exact URLs)", file=sys.stderr)
        return 2
    if not a.confirm_not_private_chat:
        print("refused: confirm this is not a private chat with --confirm-not-private-chat; in a private chat ask the person to save the files", file=sys.stderr)
        return 2
    urls = list(a.url)
    for d in a.doi:
        if not re.fullmatch(r"10\.\d{4,9}/[^\s]+", d):
            print(f"refused: '{d}' is not a DOI", file=sys.stderr)
            return 2
        urls.append("https://doi.org/" + urllib.parse.quote(d, safe="/()._-;:"))
    for x in a.arxiv:
        if not re.fullmatch(r"(\d{4}\.\d{4,5}|[a-z\-]+(\.[A-Z]{2})?/\d{7})(v\d+)?", x):
            print(f"refused: '{x}' is not an arXiv id", file=sys.stderr)
            return 2
        urls.append("https://arxiv.org/pdf/" + x)
    if not urls:
        print("nothing to fetch", file=sys.stderr)
        return 2
    if len(urls) > MAX_URLS:
        print(f"refused: more than {MAX_URLS} URLs in one run", file=sys.stderr)
        return 2
    policy = Policy(hosts=DEFAULT_HOSTS + tuple(h.lower() for h in a.extra_host), max_bytes=a.max_mb * 1024 * 1024)
    records = []
    for u in urls:
        r = fetch_one(u, a.out, policy)
        records.append(r)
        print(f"{r['status']:8} {r['code'] or r['file'] or '':28} {u}")
        time.sleep(0.5)
    manifest = json.dumps({"user_agent": USER_AGENT, "extra_hosts": a.extra_host, "approved_by_person": True,
                           "confirmed_not_private_chat": True, "records": records}, indent=1)
    try:
        name = save_new_file(a.out, "fetch_manifest.json", [manifest.encode("utf-8")])
    except OSError as e:
        print(f"could not save fetch manifest: {e}", file=sys.stderr)
        return 1
    print(f"Manifest: {os.path.join(a.out, name)}")
    blocked = sum(1 for r in records if r["status"] != "saved")
    print(f"{len(records) - blocked} saved, {blocked} blocked or failed. A blocked file is recorded in the manifest as not examined.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
