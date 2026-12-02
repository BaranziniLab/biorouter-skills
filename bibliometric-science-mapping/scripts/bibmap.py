#!/usr/bin/env python3
"""bibmap: small, offline helpers for bibliometric science mapping.

Standard library only. Reads the files you name, writes the files you name, makes no network
calls and runs no other program. Subcommands:

  merge     combine Web of Science (tab-delimited) and Scopus (CSV) exports, drop duplicates,
            and report what each database added or lacked
  cooccur   term co-occurrence edges with Salton, Jaccard and association strength, after
            an optional thesaurus and stop list
  burst     burst detection for terms by year (Kleinberg two-state model on yearly shares)
  growth    topic output per year as a share of the database's total output that year
  normcite  citations divided by the mean of the same field and year, with group sizes

Run `python3 -I bibmap.py <subcommand> --help` for the options.
"""
import argparse
import csv
import itertools
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

csv.field_size_limit(1 << 20)
SEP = "; "
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")

MERGED_COLUMNS = ["doi", "title", "year", "authors", "source", "keywords", "cited_by_wos", "cited_by_scopus", "ids",
                  "databases"]

WOS_MAP = {"doi": "DI", "title": "TI", "year": "PY", "authors": "AU", "source": "SO",
           "keywords": "DE", "cited_by": "TC", "ids": "UT"}
SCOPUS_MAP = {"doi": "DOI", "title": "Title", "year": "Year", "authors": "Authors",
              "source": "Source title", "keywords": "Author Keywords", "cited_by": "Cited by",
              "ids": "EID"}


class UserError(Exception):
    pass


def safe_cell(value):
    """Neutralise spreadsheet formulas in text written to CSV."""
    s = "" if value is None else str(value)
    if s.startswith(FORMULA_START):
        return "'" + s
    return s


def norm_doi(value):
    s = (value or "").strip().lower()
    s = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", s)
    return s.strip()


def title_key(title):
    return re.sub(r"[^a-z0-9]+", "", (title or "").casefold())


def norm_term(term):
    return re.sub(r"\s+", " ", (term or "").strip().casefold())


def to_int(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def open_out(path, force):
    if os.path.exists(path) and not force:
        raise UserError("%s exists; pass --force to overwrite it" % path)
    return open(path, "w", encoding="utf-8", newline="")


def read_rows(path, delimiter=",", quoting=csv.QUOTE_MINIMAL):
    try:
        with open(path, "r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh, delimiter=delimiter, quoting=quoting)
            if not reader.fieldnames:
                raise UserError("%s has no header row" % path)
            return list(reader)
    except FileNotFoundError:
        raise UserError("%s not found" % path)
    except (csv.Error, UnicodeDecodeError) as exc:
        raise UserError("%s could not be read: %s" % (path, exc))


def need_columns(rows, cols, path, label):
    if not rows:
        return
    missing = [c for c in cols if c not in rows[0]]
    if missing:
        raise UserError("%s: %s export lacks column(s) %s" % (path, label, ", ".join(missing)))


def load_database(paths, mapping, delimiter, quoting, label, db_name):
    records = []
    for path in paths:
        rows = read_rows(path, delimiter, quoting)
        need_columns(rows, [mapping["title"], mapping["year"]], path, label)
        for row in rows:
            rec = {k: (row.get(col) or "").strip() for k, col in mapping.items()}
            rec["db"] = db_name
            records.append(rec)
    return records


def cmd_merge(args):
    if not (args.wos or args.scopus):
        raise UserError("give at least one --wos or --scopus file")
    inputs = []
    inputs += load_database(args.wos or [], WOS_MAP, "\t", csv.QUOTE_NONE, "Web of Science", "wos")
    inputs += load_database(args.scopus or [], SCOPUS_MAP, ",", csv.QUOTE_MINIMAL, "Scopus", "scopus")
    in_counts = Counter(r["db"] for r in inputs)

    groups = []          # each: dict with merged record and set of dbs
    by_doi = {}
    by_title = {}
    conflicts = 0

    def place(rec):
        nonlocal conflicts
        doi = norm_doi(rec["doi"])
        tkey = title_key(rec["title"])
        year = rec["year"]
        tk = (tkey, year) if tkey else None
        gi = None
        if doi and doi in by_doi:
            gi = by_doi[doi]
        elif tk and tk in by_title:
            cand = by_title[tk]
            cdoi = groups[cand]["doi"]
            if doi and cdoi and doi != cdoi:
                conflicts += 1      # same title and year, different DOI: keep apart
            else:
                gi = cand
        if gi is None:
            gi = len(groups)
            groups.append({"doi": doi, "recs": []})
        g = groups[gi]
        if doi and not g["doi"]:
            g["doi"] = doi
        g["recs"].append(rec)
        if doi:
            by_doi.setdefault(doi, gi)
        if tk:
            by_title.setdefault(tk, gi)

    # records with a DOI first, so title matching has DOIs to compare
    for rec in sorted(inputs, key=lambda r: 0 if norm_doi(r["doi"]) else 1):
        place(rec)

    out_rows = []
    unique = Counter()
    both = 0
    within_dups = Counter({d: 0 for d in in_counts})
    cross_matches = 0
    for g in groups:
        per_db = Counter(r["db"] for r in g["recs"])
        for d, n in per_db.items():
            within_dups[d] += n - 1
        cross_matches += len(per_db) - 1
        dbs = sorted(per_db)
        if len(dbs) == 1:
            unique[dbs[0]] += 1
        else:
            both += 1
        first = lambda key: next((r[key] for r in g["recs"] if r[key]), "")
        def cites_in(db):
            # each database counts citations its own way, so the two are never combined
            vals = [to_int(r["cited_by"]) for r in g["recs"] if r["db"] == db]
            vals = [v for v in vals if v is not None]
            return "" if not vals else max(vals)
        out_rows.append({
            "doi": g["doi"], "title": first("title"), "year": first("year"),
            "authors": first("authors"), "source": first("source"),
            "keywords": first("keywords"),
            "cited_by_wos": cites_in("wos"), "cited_by_scopus": cites_in("scopus"),
            "ids": " | ".join(sorted({r["ids"] for r in g["recs"] if r["ids"]})),
            "databases": ",".join(dbs),
        })

    with open_out(args.out, args.force) as fh:
        w = csv.DictWriter(fh, fieldnames=MERGED_COLUMNS)
        w.writeheader()
        for row in out_rows:
            w.writerow({k: safe_cell(v) for k, v in row.items()})

    def share_empty(db, key):
        recs = [r for r in inputs if r["db"] == db]
        return round(sum(1 for r in recs if not r[key]) / len(recs), 3) if recs else None

    report = {
        "input_records": dict(in_counts),
        "duplicates_within_database": dict(within_dups),
        "matched_across_databases": cross_matches,
        "merged_records": len(out_rows),
        "in_both_databases": both,
        "only_in": dict(unique),
        "same_title_year_different_doi_kept_apart": conflicts,
        "share_missing_doi": {d: share_empty(d, "doi") for d in in_counts},
        "share_missing_keywords": {d: share_empty(d, "keywords") for d in in_counts},
        "share_missing_year": {d: share_empty(d, "year") for d in in_counts},
        "arithmetic": "input_records minus duplicates_within_database minus "
                      "matched_across_databases equals merged_records.",
        "note": "Overlap is measured on DOI, then on normalised title and year. "
                "Records with neither can only be matched by hand.",
    }
    text = json.dumps(report, indent=2, sort_keys=True)
    if args.report:
        with open_out(args.report, args.force) as fh:
            fh.write(text + "\n")
    print(text)


def read_terms(rows, column, thesaurus, stop):
    docs = []
    for row in rows:
        raw = row.get(column, "")
        terms = []
        for t in re.split(r"\s*[;|]\s*", raw):
            t = norm_term(t)
            if not t:
                continue
            t = thesaurus.get(t, t)
            if t in stop:
                continue
            terms.append(t)
        docs.append(sorted(set(terms)))
    return docs


def load_thesaurus(path):
    th = {}
    if not path:
        return th
    rows = read_rows(path)
    need_columns(rows, ["variant", "canonical"], path, "thesaurus")
    for r in rows:
        v, c = norm_term(r["variant"]), norm_term(r["canonical"])
        if v and c:
            th[v] = c
    return th


def load_stop(path):
    if not path:
        return set()
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return {norm_term(line) for line in fh if line.strip() and not line.startswith("#")}
    except FileNotFoundError:
        raise UserError("%s not found" % path)


def cmd_cooccur(args):
    rows = read_rows(args.input)
    need_columns(rows, [args.column], args.input, "input")
    docs = read_terms(rows, args.column, load_thesaurus(args.thesaurus), load_stop(args.stop))
    w = Counter(t for d in docs for t in d)
    keep = {t for t, n in w.items() if n >= args.min_count}
    c = Counter()
    for d in docs:
        d = [t for t in d if t in keep]
        for a, b in itertools.combinations(d, 2):
            c[(a, b)] += 1
    edges = []
    for (a, b), n in c.items():
        edges.append((a, b, n, n / math.sqrt(w[a] * w[b]), n / (w[a] + w[b] - n), n / (w[a] * w[b])))
    edges.sort(key=lambda e: (-e[2], e[0], e[1]))
    if args.top:
        edges = edges[: args.top]
    with open_out(args.out, args.force) as fh:
        wr = csv.writer(fh)
        wr.writerow(["term_a", "term_b", "count_a", "count_b", "cooccurrence", "salton", "jaccard",
                     "association_strength"])
        for a, b, n, s, j, As in edges:
            wr.writerow([safe_cell(a), safe_cell(b), w[a], w[b], n, "%.4f" % s, "%.4f" % j, "%.6f" % As])
    print(json.dumps({"documents": len(docs), "terms_kept": len(keep), "edges": len(edges),
                      "note": "association_strength is proportional to the van Eck and Waltman measure "
                              "(count / (count_a * count_b)); compare it only within this file."}, indent=2))


def kleinberg(r, d, scaling, gamma):
    """Two-state Viterbi on binomial costs. r, d: lists of counts per period."""
    n = len(r)
    R, D = sum(r), sum(d)
    if R == 0 or D == 0:
        return []
    p0 = R / D
    p1 = min(scaling * p0, 0.999999)
    if p1 <= p0 or p0 >= 1:
        return []

    def cost(rt, dt, p):
        return -(rt * math.log(p) + (dt - rt) * math.log(1 - p))

    tau = gamma * math.log(max(n, 2))
    inf = float("inf")
    best = [0.0, inf]            # cost to be in state 0 / 1 after period t
    back = []
    for t in range(n):
        c0, c1 = cost(r[t], d[t], p0), cost(r[t], d[t], p1)
        if t == 0:
            new = [c0, tau + c1]
            back.append([0, 0])
        else:
            to0_from = 0 if best[0] <= best[1] else 1
            to1_from = 0 if best[0] + tau <= best[1] else 1
            new = [min(best[0], best[1]) + c0, min(best[0] + tau, best[1]) + c1]
            back.append([to0_from, to1_from])
        best = new
    state = 0 if best[0] <= best[1] else 1
    states = [0] * n
    for t in range(n - 1, -1, -1):
        states[t] = state
        state = back[t][state]
    bursts, t = [], 0
    while t < n:
        if states[t] == 1:
            s = t
            while t < n and states[t] == 1:
                t += 1
            weight = sum(cost(r[i], d[i], p0) - cost(r[i], d[i], p1) for i in range(s, t))
            bursts.append((s, t - 1, weight))
        else:
            t += 1
    return bursts


def cmd_burst(args):
    rows = read_rows(args.input)
    need_columns(rows, [args.column, "year"], args.input, "input")
    docs = read_terms(rows, args.column, load_thesaurus(args.thesaurus), load_stop(args.stop))
    years = [to_int(r.get("year")) for r in rows]
    per_year_docs = Counter(y for y in years if y is not None)
    if len(per_year_docs) < 3:
        raise UserError("burst detection needs at least three distinct years")
    if args.totals:
        trows = read_rows(args.totals)
        need_columns(trows, ["year", "total"], args.totals, "totals")
        totals = {to_int(t["year"]): to_int(t["total"]) for t in trows}
        for y, n in per_year_docs.items():
            if totals.get(y) is None or totals[y] < n:
                raise UserError("totals file lacks year %s or gives fewer records than the sample" % y)
        denom = {y: totals[y] for y in per_year_docs}
    else:
        denom = dict(per_year_docs)
    span = sorted(denom)
    term_year = defaultdict(Counter)
    for y, terms in zip(years, docs):
        if y is None:
            continue
        for t in terms:
            term_year[t][y] += 1
    out = []
    for t, cnt in term_year.items():
        if sum(cnt.values()) < args.min_total:
            continue
        r = [cnt.get(y, 0) for y in span]
        d = [denom[y] for y in span]
        for s, e, wgt in kleinberg(r, d, args.scaling, args.gamma):
            out.append((t, span[s], span[e], wgt, sum(cnt.values())))
    out.sort(key=lambda x: (-x[3], x[0]))
    with open_out(args.out, args.force) as fh:
        wr = csv.writer(fh)
        wr.writerow(["term", "burst_start", "burst_end", "weight", "total_count"])
        for t, s, e, wgt, tot in out:
            wr.writerow([safe_cell(t), s, e, "%.3f" % wgt, tot])
    print(json.dumps({"terms_tested": len(term_year), "bursts": len(out),
                      "denominator": "database totals" if args.totals else
                      "records in this file (a share of the sample, not of the field)"}, indent=2))


def cmd_growth(args):
    rows = read_rows(args.input)
    need_columns(rows, ["year"], args.input, "input")
    trows = read_rows(args.totals)
    need_columns(trows, ["year", "total"], args.totals, "totals")
    topic = Counter(to_int(r["year"]) for r in rows if to_int(r["year"]) is not None)
    totals = {to_int(t["year"]): to_int(t["total"]) for t in trows if to_int(t["year"]) is not None}
    years = sorted(set(topic) | set(totals))
    base = args.base_year
    if base is None:
        base = next((y for y in years if topic.get(y) and totals.get(y)), None)
    base_share = None
    if base is not None and topic.get(base) and totals.get(base):
        base_share = topic[base] / totals[base]
    warnings = []
    with open_out(args.out, args.force) as fh:
        wr = csv.writer(fh)
        wr.writerow(["year", "topic_n", "database_total", "per_10000", "index_vs_base", "flag"])
        for y in years:
            tn, tot = topic.get(y, 0), totals.get(y)
            flag = ""
            if tot is None or tot == 0:
                flag = "no_database_total"
                warnings.append("year %s has no database total; share left blank" % y)
                wr.writerow([y, tn, "", "", "", flag])
                continue
            if args.current_year and y >= args.current_year:
                flag = "incomplete_year"
            share = tn / tot
            idx = "" if base_share in (None, 0) else "%.3f" % (share / base_share)
            wr.writerow([y, tn, tot, "%.3f" % (share * 10000), idx, flag])
    print(json.dumps({"base_year": base, "warnings": warnings}, indent=2))


def cmd_normcite(args):
    rows = read_rows(args.input)
    cc = args.cites_column
    need_columns(rows, [args.group_column, "year", cc], args.input, "input")
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        c, y = to_int(r[cc]), to_int(r["year"])
        if c is None or y is None:
            continue
        groups[(r[args.group_column].strip(), y)].append((i, c))
    result = {}
    for key, members in groups.items():
        cites = [c for _, c in members]
        mean = sum(cites) / len(cites)
        for i, c in members:
            small = len(members) < args.min_group
            ratio = "" if small or mean == 0 else "%.3f" % (c / mean)
            below = sum(1 for x in cites if x < c)
            ties = sum(1 for x in cites if x == c)
            pct = "" if small else "%.1f" % (100.0 * (below + 0.5 * ties) / len(cites))
            result[i] = (len(members), "%.3f" % mean, ratio, pct, "small_group" if small else "")
    with open_out(args.out, args.force) as fh:
        wr = csv.writer(fh)
        wr.writerow(["row", args.group_column, "year", cc, "group_size", "group_mean",
                     "normalised", "percentile", "flag"])
        for i, r in enumerate(rows):
            if i in result:
                gs, mean, ratio, pct, flag = result[i]
                wr.writerow([i + 1, safe_cell(r[args.group_column]), r["year"], r[cc], gs, mean,
                             ratio, pct, flag])
            else:
                wr.writerow([i + 1, safe_cell(r[args.group_column]), r["year"], r[cc], "", "",
                             "", "", "missing_year_or_citations"])
    small = sum(1 for v in result.values() if v[4])
    print(json.dumps({"rows": len(rows), "groups": len(groups), "rows_in_small_groups": small,
                      "note": "Citation counts are skewed; prefer the percentile or a median to the mean "
                              "ratio when a group is small or has a few very highly cited records."}, indent=2))


def build_parser():
    p = argparse.ArgumentParser(prog="bibmap", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--out", required=True, help="file to write")
        sp.add_argument("--force", action="store_true", help="overwrite an existing output file")

    m = sub.add_parser("merge", help="merge WoS and Scopus exports")
    m.add_argument("--wos", nargs="+", help="Web of Science tab-delimited export(s)")
    m.add_argument("--scopus", nargs="+", help="Scopus CSV export(s)")
    m.add_argument("--report", help="also write the overlap report here")
    common(m)
    m.set_defaults(fn=cmd_merge)

    def terms(sp):
        sp.add_argument("--in", dest="input", required=True, help="merged CSV")
        sp.add_argument("--column", default="keywords")
        sp.add_argument("--thesaurus", help="CSV with columns variant,canonical")
        sp.add_argument("--stop", help="text file, one term per line")

    c = sub.add_parser("cooccur", help="term co-occurrence edges")
    terms(c)
    c.add_argument("--min-count", type=int, default=2)
    c.add_argument("--top", type=int, default=0, help="keep only the N strongest edges by count")
    common(c)
    c.set_defaults(fn=cmd_cooccur)

    b = sub.add_parser("burst", help="burst detection")
    terms(b)
    b.add_argument("--totals", help="CSV year,total of the database's output; strongly advised")
    b.add_argument("--min-total", type=int, default=5)
    b.add_argument("--scaling", type=float, default=2.0)
    b.add_argument("--gamma", type=float, default=1.0)
    common(b)
    b.set_defaults(fn=cmd_burst)

    g = sub.add_parser("growth", help="topic share of database output by year")
    g.add_argument("--in", dest="input", required=True)
    g.add_argument("--totals", required=True, help="CSV year,total")
    g.add_argument("--base-year", type=int)
    g.add_argument("--current-year", type=int, help="this year and later are flagged incomplete")
    common(g)
    g.set_defaults(fn=cmd_growth)

    n = sub.add_parser("normcite", help="field and year normalised citations")
    n.add_argument("--in", dest="input", required=True, help="CSV with year, a citation count column and the group column")
    n.add_argument("--group-column", default="field")
    n.add_argument("--cites-column", default="cited_by",
                   help="citation count column; one database's counts only (for a merged file use "
                        "cited_by_wos or cited_by_scopus, never a mix)")
    n.add_argument("--min-group", type=int, default=10)
    common(n)
    n.set_defaults(fn=cmd_normcite)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.fn(args)
    except UserError as exc:
        print("bibmap: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
