#!/usr/bin/env python3
"""Audit an edge list before any analysis: what the graph really contains.

Reads one delimited edge list (header with source and target columns, optional weight column)
and prints JSON: counts, repeated pairs, self-loops, reciprocal pairs, isolates against an
optional node table, weight validity, components, density and degree summary, and plain-language
warnings. It reads only the files you name and makes no network calls.

Example:
  python3 -I graph_audit.py edges.tsv --nodes nodes.txt --weight-meaning similarity
"""
from __future__ import annotations

import argparse
import math
import statistics
import sys

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import _netio as io  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edges")
    ap.add_argument("--nodes", help="optional node list (one id per line) so isolates survive")
    ap.add_argument("--directed", action="store_true")
    ap.add_argument("--delimiter", help="tab, comma, space or one character (default: from the file name)")
    ap.add_argument("--weight-meaning", choices=["none", "distance", "similarity"], default="none",
                    help="what the weight column means; a similarity is not a distance")
    ap.add_argument("--max-edges", type=int, default=io.MAX_EDGES_DEFAULT)
    ap.add_argument("--max-bytes", type=int, default=io.MAX_BYTES_DEFAULT)
    ap.add_argument("--top-hubs", type=int, default=5)
    ap.add_argument("--out")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--fail-on-problems", action="store_true", help="exit 1 when a problem (not a note) is found")
    a = ap.parse_args(argv)

    nx = io.require_networkx()
    rows, info = io.read_edge_rows(a.edges, delimiter=a.delimiter, max_edges=a.max_edges, max_bytes=a.max_bytes)
    problems, notes = [], []

    seen_pairs = {}
    self_loops = 0
    bad = {"missing": 0, "not a number": 0, "not finite": 0}
    weights = []
    for u, v, wtext, line_no in rows:
        if not u or not v:
            problems.append(f"line {line_no}: an empty node identifier")
            continue
        if u == v:
            self_loops += 1
        key = (u, v) if a.directed else tuple(sorted((u, v)))
        seen_pairs[key] = seen_pairs.get(key, 0) + 1
        if info["weight_column"]:
            value, problem = io.parse_weight(wtext)
            if problem:
                bad[problem] += 1
            else:
                weights.append(value)

    repeated = sum(c - 1 for c in seen_pairs.values() if c > 1)
    if repeated:
        notes.append(f"{repeated} repeated row(s) for the same pair; analysis scripts keep the largest weight. "
                     "Decide whether repeats are replicate evidence to aggregate or errors to remove.")
    if self_loops:
        notes.append(f"{self_loops} self-loop row(s); the analysis scripts drop them. Confirm they carry no meaning.")

    reciprocal = 0
    if a.directed:
        reciprocal = sum(1 for (u, v) in seen_pairs if u != v and (v, u) in seen_pairs) // 2

    G = nx.DiGraph() if a.directed else nx.Graph()
    G.add_edges_from(seen_pairs.keys())
    node_table = None
    if a.nodes:
        node_table = io.read_id_list(a.nodes)
        table = set(node_table)
        missing = sorted(set(G) - table)
        if missing:
            problems.append(f"{len(missing)} node(s) in the edge list are absent from the node table, e.g. {missing[:5]}")
        G.add_nodes_from(node_table)
    n, m = G.number_of_nodes(), G.number_of_edges()
    if n == 0:
        problems.append("the graph has no nodes")

    weight_report = None
    if info["weight_column"]:
        weight_report = {"column": info["weight_column"], "count": len(weights), "bad": bad}
        if weights:
            weight_report.update(min=min(weights), max=max(weights), mean=statistics.fmean(weights),
                                 zero=sum(1 for w in weights if w == 0), negative=sum(1 for w in weights if w < 0))
            if weight_report["negative"] and a.weight_meaning in ("distance", "similarity"):
                problems.append(f"{weight_report['negative']} negative weight(s): shortest paths and betweenness need "
                                "non-negative distances; random-walk methods need non-negative strengths")
            if weight_report["zero"] and a.weight_meaning == "distance":
                problems.append(f"{weight_report['zero']} zero distance(s): weighted betweenness needs strictly positive distances")
        if sum(bad.values()):
            problems.append(f"bad weight values: {bad}")
        if a.weight_meaning == "none":
            notes.append("a weight column is present but --weight-meaning was not given. A weight is not a distance: "
                         "say whether larger means farther (distance) or stronger (similarity) before weighted paths "
                         "or betweenness, and convert a similarity explicitly.")
        if a.weight_meaning == "similarity":
            notes.append("weights are similarities: use them as strengths (random walks, weighted degree, modularity), "
                         "and convert to a distance with a stated rule before shortest paths or betweenness.")

    comps = {}
    if n:
        if a.directed:
            weak = sorted((len(c) for c in nx.weakly_connected_components(G)), reverse=True)
            strong = sorted((len(c) for c in nx.strongly_connected_components(G)), reverse=True)
            comps = {"weak_count": len(weak), "weak_largest": weak[:5], "strong_count": len(strong), "strong_largest": strong[:5]}
        else:
            sizes = sorted((len(c) for c in nx.connected_components(G)), reverse=True)
            comps = {"count": len(sizes), "largest": sizes[:5], "largest_fraction": round(sizes[0] / n, 4)}
            if len(sizes) > 1:
                notes.append(f"{len(sizes)} connected components; report their sizes before choosing a subset. "
                             "Path-based measures are undefined between components.")

    isolates = sum(1 for _ in nx.isolates(G)) if n else 0
    degs = [d for _, d in G.degree()] if n else []
    deg = {}
    if degs:
        deg = {"min": min(degs), "median": statistics.median(degs), "mean": round(statistics.fmean(degs), 4), "max": max(degs)}
        hubs = sorted(G.degree(), key=lambda t: (-t[1], str(t[0])))[: a.top_hubs]
        deg["top"] = [{"node": str(h), "degree": d} for h, d in hubs]
        if deg["max"] > 20 * max(deg["mean"], 1):
            notes.append("a few nodes have far more neighbours than the mean. Hub-heavy edge lists often reflect how the "
                         "data were collected (well-studied genes, curated hubs), not only biology.")
    density = nx.density(G) if n > 1 else None

    result = {
        "file": a.edges, "directed": a.directed, "rows": len(rows), "nodes": n, "edges": m,
        "node_table_used": bool(a.nodes), "self_loop_rows": self_loops, "repeated_rows": repeated,
        "reciprocal_pairs": reciprocal if a.directed else None, "isolates": isolates,
        "density": None if density is None else float(f"{density:.6g}"),
        "components": comps, "degree": deg, "weights": weight_report,
        "problems": problems, "notes": notes,
        "networkx": nx.__version__,
    }
    io.emit(result, a.out, a.force)
    return 1 if (a.fail_on_problems and problems) else 0


if __name__ == "__main__":
    sys.exit(io.run(main))
