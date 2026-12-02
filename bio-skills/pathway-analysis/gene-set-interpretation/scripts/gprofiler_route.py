#!/usr/bin/env python3
"""A no-R route to g:Profiler (g:GOSt) for gene-set interpretation.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Standard library only.
Run it as:  python3 -I <skill folder>/scripts/gprofiler_route.py <command> ...

Commands
  request   build the request body from a gene list file; sends nothing.
  fetch     send a request body to g:Profiler; needs --send, writes a new file.
  evidence  turn a g:Profiler response into the evidence file the verifier reads.
  check     compare the genes of one claim with one term in the evidence file.

The only network call is `fetch`. It sends the gene symbols, the organism and
the options in the body, to one fixed address, and nothing else. It refuses
redirects, caps the size of the reply and never overwrites a file. Names and
descriptions that come back are data from a web service: the script strips
control characters from them and nothing here runs or follows them.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

API_URL = "https://biit.cs.ut.ee/gprofiler/api/gost/profile/"
SOURCES = ("GO:MF", "GO:CC", "GO:BP", "KEGG", "REAC", "WP", "TF", "MIRNA", "HPA", "CORUM", "HP")
DEFAULT_SOURCES = ("GO:BP", "GO:MF", "GO:CC", "KEGG", "REAC", "WP")
GENE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._@-]{0,39}$")
ORGANISM_RE = re.compile(r"^[a-z0-9_]{3,30}$")
MAX_GENES = 2000
MAX_INPUT_BYTES = 1_000_000
MAX_REPLY_BYTES = 20_000_000
TIMEOUT_SECONDS = 60
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")


class RouteError(Exception):
    """A refusal with a message for the person; the script exits 2."""


def clean(text, limit=300):
    """Printable text from a service: control characters out, length bounded."""
    return CONTROL_RE.sub(" ", str(text))[:limit]


def read_text(path):
    if os.path.islink(path) or not os.path.isfile(path):
        raise RouteError("not a regular file: %s" % clean(path))
    if os.path.getsize(path) > MAX_INPUT_BYTES:
        raise RouteError("file is larger than %d bytes: %s" % (MAX_INPUT_BYTES, clean(path)))
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def read_genes(path, label):
    """Symbols from a file: one per line, or separated by commas, tabs or spaces."""
    seen, genes = set(), []
    for token in re.split(r"[\s,;]+", read_text(path)):
        if not token:
            continue
        if not GENE_RE.match(token):
            raise RouteError("%s has an entry that is not a gene symbol: %r" % (label, clean(token, 40)))
        if token.upper() not in seen:
            seen.add(token.upper())
            genes.append(token)
    if not genes:
        raise RouteError("%s holds no gene symbols" % label)
    if len(genes) > MAX_GENES:
        raise RouteError("%s holds %d genes; the limit is %d" % (label, len(genes), MAX_GENES))
    return genes


def write_new(path, text):
    """Create `path`; refuse to replace a file or follow a link."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError:
        raise RouteError("%s already exists; give a new file name" % clean(path))
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)


def load_json(path):
    try:
        return json.loads(read_text(path))
    except ValueError as exc:
        raise RouteError("%s is not valid JSON: %s" % (clean(path), clean(exc, 100)))


def build_request(genes, organism, sources, threshold, background):
    if not ORGANISM_RE.match(organism):
        raise RouteError("organism must look like hsapiens or mmusculus")
    bad = [s for s in sources if s not in SOURCES]
    if bad or not sources:
        raise RouteError("sources must come from: " + ", ".join(SOURCES))
    if not 0 < threshold <= 1:
        raise RouteError("threshold must be above 0 and at most 1")
    body = {
        "organism": organism,
        "query": list(genes),
        "sources": list(sources),
        "user_threshold": threshold,
        "significance_threshold_method": "g_SCS",
        "no_evidences": False,
        "all_results": False,
        "ordered": False,
        "output": "json",
    }
    if background:
        outside = sorted(set(g.upper() for g in genes) - set(g.upper() for g in background))
        if outside:
            raise RouteError("these query genes are not in the background: " + ", ".join(outside[:10]))
        body["domain_scope"] = "custom"
        body["background"] = list(background)
    else:
        body["domain_scope"] = "annotated"
    return body


def validate_body(body):
    """The shape `request` writes, and nothing else, may go to the service."""
    if not isinstance(body, dict):
        raise RouteError("the request body must be a JSON object")
    allowed = {"organism", "query", "sources", "user_threshold", "significance_threshold_method",
               "no_evidences", "all_results", "ordered", "output", "domain_scope", "background"}
    extra = sorted(set(body) - allowed)
    if extra:
        raise RouteError("the request body has fields this route does not send: " + ", ".join(clean(k, 30) for k in extra))
    genes = body.get("query")
    background = body.get("background")
    for name, value in (("query", genes), ("background", background)):
        if value is None and name == "background":
            continue
        if not isinstance(value, list) or not value or len(value) > MAX_GENES or \
                not all(isinstance(g, str) and GENE_RE.match(g) for g in value):
            raise RouteError("%s must be a list of 1 to %d gene symbols" % (name, MAX_GENES))
    rebuilt = build_request(genes, str(body.get("organism")), body.get("sources") or [],
                            body.get("user_threshold"), background) \
        if isinstance(body.get("user_threshold"), (int, float)) else None
    if rebuilt is None or rebuilt != body:
        raise RouteError("the request body does not match what `request` writes; rebuild it with `request`")


def post(body):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": "biorouter-gene-set-interpretation"},
        method="POST",
    )
    try:
        with opener.open(req, timeout=TIMEOUT_SECONDS) as reply:
            raw = reply.read(MAX_REPLY_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise RouteError("g:Profiler answered HTTP %d" % exc.code)
    except (urllib.error.URLError, OSError) as exc:
        raise RouteError("could not reach g:Profiler: %s" % clean(exc, 100))
    if len(raw) > MAX_REPLY_BYTES:
        raise RouteError("the reply is larger than %d bytes; ask for fewer sources" % MAX_REPLY_BYTES)
    return raw.decode("utf-8")


def shape_evidence(response, top):
    """Normalise a g:Profiler response. Membership of a gene in a term comes from
    the per-gene evidence lists, aligned with the mapped gene order in the metadata."""
    if not isinstance(response, dict) or not isinstance(response.get("result"), list) \
            or not isinstance(response.get("meta"), dict):
        raise RouteError("this is not a g:Profiler response (no result and meta)")
    meta = response["meta"]
    queries = (meta.get("genes_metadata") or {}).get("query") or {}
    if len(queries) != 1:
        raise RouteError("the response must hold exactly one query")
    qname, qmeta = next(iter(queries.items()))
    mapping = qmeta.get("mapping") or {}
    ensgs = qmeta.get("ensgs") or []
    input_symbols = ((meta.get("query_metadata") or {}).get("queries") or {}).get(qname) or []
    index_of = {e: i for i, e in enumerate(ensgs)}
    symbol_index = {}
    for symbol, targets in mapping.items():
        idx = sorted({index_of[t] for t in (targets or []) if t in index_of})
        if idx:
            symbol_index[symbol] = idx
    terms = []
    rows = [r for r in response["result"] if isinstance(r, dict) and r.get("significant", True)]
    rows.sort(key=lambda r: (r.get("p_value") if isinstance(r.get("p_value"), (int, float)) else 1.0))
    for number, row in enumerate(rows[:top], start=1):
        evid = row.get("intersections")
        members = []
        if isinstance(evid, list):
            for symbol in input_symbols:
                hit = symbol_index.get(symbol, [])
                if any(i < len(evid) and evid[i] for i in hit):
                    members.append(clean(symbol, 40))
        terms.append({
            "id": "E%d" % number,
            "native": clean(row.get("native"), 40),
            "name": clean(row.get("name")),
            "source": clean(row.get("source"), 20),
            "p_value": row.get("p_value"),
            "term_size": row.get("term_size"),
            "query_size": row.get("query_size"),
            "intersection_size": row.get("intersection_size"),
            "effective_domain_size": row.get("effective_domain_size"),
            "genes": members,
        })
    qm = meta.get("query_metadata") or {}
    gm = meta.get("genes_metadata") or {}
    return {
        "evidence_format": 1,
        "tool": "g:Profiler g:GOSt",
        "database_version": clean(meta.get("version"), 80),
        "retrieved": clean(meta.get("timestamp"), 60),
        "organism": clean(qm.get("organism"), 30),
        "sources": [clean(s, 20) for s in (qm.get("sources") or [])],
        "domain_scope": clean(qm.get("domain_scope"), 20),
        "significance_threshold_method": clean(qm.get("significance_threshold_method"), 20),
        "user_threshold": qm.get("user_threshold"),
        "query_genes": [clean(s, 40) for s in input_symbols],
        "genes_not_mapped": [clean(s, 40) for s in (gm.get("failed") or [])],
        "genes_ambiguous": sorted(clean(k, 40) for k in (gm.get("ambiguous") or {})),
        "terms_listed": len(terms),
        "terms_significant": len(rows),
        "terms": terms,
    }


def check_claim(evidence, native, genes):
    """A mechanical lookup, not a judgement: which of the claim's genes the
    database lists under the term. 'not enriched' is not 'false'."""
    if not isinstance(evidence, dict) or evidence.get("evidence_format") != 1 or not isinstance(evidence.get("terms"), list):
        raise RouteError("this is not an evidence file written by `evidence`")
    query = {g.upper(): g for g in evidence.get("query_genes", [])}
    term = next((t for t in evidence["terms"] if t.get("native") == native), None)
    result = {"term": native, "genes_outside_the_query": [g for g in genes if g.upper() not in query]}
    if term is None:
        result["status"] = "term_not_in_evidence"
        result["note"] = "the term was not significant or not listed; this does not show the claim is false"
        return result
    members = {g.upper() for g in term["genes"]}
    result["evidence_id"] = term["id"]
    result["term_name"] = term["name"]
    result["genes_in_term"] = [g for g in genes if g.upper() in members]
    # A gene g:Profiler could not map, or mapped ambiguously, has no membership
    # in the evidence either way, so it is never reported as outside the term.
    unmapped = {str(g).upper() for g in evidence.get("genes_not_mapped", [])}
    ambiguous = {str(g).upper() for g in evidence.get("genes_ambiguous", [])}
    in_query = [g for g in genes if g.upper() in query]
    result["genes_not_mapped"] = [g for g in in_query if g.upper() in unmapped]
    result["genes_ambiguous"] = [g for g in in_query if g.upper() in ambiguous and g.upper() not in unmapped]
    unchecked = {g.upper() for g in result["genes_not_mapped"] + result["genes_ambiguous"]}
    result["genes_in_term"] = [g for g in result["genes_in_term"] if g.upper() not in unchecked]
    result["genes_not_in_term"] = [g for g in in_query if g.upper() not in members and g.upper() not in unchecked]
    if result["genes_outside_the_query"]:
        result["status"] = "genes_outside_the_query"
    elif result["genes_not_in_term"]:
        result["status"] = "some_genes_not_in_term"
    elif unchecked:
        result["status"] = "some_genes_not_mapped"
        result["note"] = ("g:Profiler could not map or placed ambiguously some genes of the claim; "
                          "the evidence says nothing about them, so this does not show the claim is false")
    else:
        result["status"] = "all_genes_in_term"
    return result


def cmd_request(args):
    genes = read_genes(args.genes, "the gene file")
    background = read_genes(args.background, "the background file") if args.background else None
    sources = [s.strip() for s in args.sources.split(",") if s.strip()]
    body = build_request(genes, args.organism, sources, args.threshold, background)
    text = json.dumps(body, indent=2) + "\n"
    if args.out:
        write_new(args.out, text)
        print("wrote %s: %d genes, %s, nothing sent" % (clean(args.out), len(genes),
              "custom background of %d" % len(background) if background else "annotated background"))
    else:
        sys.stdout.write(text)


def cmd_fetch(args):
    if not args.send:
        raise RouteError("fetch sends the gene symbols in the body to %s; add --send to confirm" % API_URL)
    body = load_json(args.body)
    validate_body(body)
    raw = post(body)
    try:
        parsed = json.loads(raw)
    except ValueError:
        raise RouteError("g:Profiler did not return JSON")
    shape_evidence(parsed, 1)  # refuse a reply that is not a g:Profiler response
    write_new(args.out, raw)
    print("wrote %s (%d bytes)" % (clean(args.out), len(raw)))


def cmd_evidence(args):
    evidence = shape_evidence(load_json(args.response), args.top)
    text = json.dumps(evidence, indent=2) + "\n"
    if args.out:
        write_new(args.out, text)
    print("p-value\tsource\tterm\tname\toverlap\tevidence_id")
    for t in evidence["terms"]:
        print("%.3g\t%s\t%s\t%s\t%s/%s\t%s" % (
            t["p_value"] if isinstance(t["p_value"], (int, float)) else float("nan"),
            t["source"], t["native"], t["name"], t["intersection_size"], t["term_size"], t["id"]))
    print("# %d significant terms, %d listed; database %s; unmapped: %s" % (
        evidence["terms_significant"], evidence["terms_listed"], evidence["database_version"] or "unknown",
        ", ".join(evidence["genes_not_mapped"]) or "none"))


def cmd_check(args):
    genes = [g for g in re.split(r"[\s,;]+", args.genes) if g]
    if not genes or not all(GENE_RE.match(g) for g in genes):
        raise RouteError("--genes needs gene symbols separated by commas")
    print(json.dumps(check_claim(load_json(args.evidence), args.term, genes), indent=2))


def parser():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("request", help="build the request body; sends nothing")
    r.add_argument("--genes", required=True, help="file of gene symbols")
    r.add_argument("--organism", default="hsapiens")
    r.add_argument("--background", help="file of the genes that could have entered the list")
    r.add_argument("--sources", default=",".join(DEFAULT_SOURCES))
    r.add_argument("--threshold", type=float, default=0.05)
    r.add_argument("--out", help="new file for the body (default: print it)")
    r.set_defaults(run=cmd_request)
    f = sub.add_parser("fetch", help="send a body to g:Profiler (needs --send)")
    f.add_argument("--body", required=True)
    f.add_argument("--out", required=True, help="new file for the response")
    f.add_argument("--send", action="store_true", help="confirm that the gene symbols leave this computer")
    f.set_defaults(run=cmd_fetch)
    e = sub.add_parser("evidence", help="write the evidence file from a response")
    e.add_argument("--response", required=True)
    e.add_argument("--out", help="new file for the evidence")
    e.add_argument("--top", type=int, default=25)
    e.set_defaults(run=cmd_evidence)
    c = sub.add_parser("check", help="look up one claim's genes under one term")
    c.add_argument("--evidence", required=True)
    c.add_argument("--term", required=True, help="the term id, for example GO:0007165")
    c.add_argument("--genes", required=True, help="comma-separated gene symbols from the claim")
    c.set_defaults(run=cmd_check)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        args.run(args)
    except RouteError as exc:
        print("refused: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
