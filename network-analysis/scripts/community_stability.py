#!/usr/bin/env python3
"""How stable is a community partition? Repeat it over seeds and resolutions.

Runs Leiden (NetworkX 3.7 or later, modularity objective) or Louvain on an undirected edge list
many times and reports, for each resolution: number of communities, modularity, agreement between
runs (adjusted Rand index), and a per-node stability score. With --null it also compares the best
modularity with degree-preserving randomised graphs, because modularity maximisation finds
structure in random graphs too. A partition is a result of an objective, not a significance test.

Example:
  python3 -I community_stability.py edges.tsv --seeds 20 --resolutions 0.5,1,2 --null 20 --weighted
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import sys
from collections import Counter

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import _netio as io  # noqa: E402


def labels_from(communities, order):
    index = {}
    for k, comm in enumerate(communities):
        for node in comm:
            index[node] = k
    return [index[v] for v in order]


def adjusted_rand(x, y):
    """Adjusted Rand index of two label lists (Hubert and Arabie)."""
    n = len(x)
    if n < 2:
        return 1.0
    pair = Counter(zip(x, y))
    rows, cols = Counter(x), Counter(y)
    c2 = lambda k: k * (k - 1) / 2  # noqa: E731
    sum_ij = sum(c2(v) for v in pair.values())
    sum_a = sum(c2(v) for v in rows.values())
    sum_b = sum(c2(v) for v in cols.values())
    expected = sum_a * sum_b / c2(n)
    maximum = (sum_a + sum_b) / 2
    if maximum == expected:
        return 1.0
    return (sum_ij - expected) / (maximum - expected)


def node_jaccard(x, y):
    """For each node, Jaccard overlap of its community in run x with its community in run y."""
    pair = Counter(zip(x, y))
    sx, sy = Counter(x), Counter(y)
    out = []
    for a, b in zip(x, y):
        inter = pair[(a, b)]
        out.append(inter / (sx[a] + sy[b] - inter))
    return out


def detect(nx, G, method, resolution, seed, weight):
    if method == "leiden":
        if not hasattr(nx.community, "leiden_communities"):
            raise io.InputError("this NetworkX has no leiden_communities (added in 3.7); use --method louvain or upgrade NetworkX")
        # metric must be named: the default objective is the Constant Potts Model, not modularity.
        return nx.community.leiden_communities(G, weight=weight, resolution=resolution, seed=seed, metric="modularity")
    return nx.community.louvain_communities(G, weight=weight, resolution=resolution, seed=seed)


def summarize(values):
    return {"median": round(statistics.median(values), 4), "min": round(min(values), 4), "max": round(max(values), 4)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edges")
    ap.add_argument("--method", choices=["leiden", "louvain"], default="leiden")
    ap.add_argument("--seeds", type=int, default=20, help="number of random seeds per resolution")
    ap.add_argument("--resolutions", default="1.0", help="comma-separated resolutions, for example 0.5,1,2")
    ap.add_argument("--weighted", action="store_true", help="use the weight column as a similarity strength")
    ap.add_argument("--null", type=int, default=0, help="number of degree-preserving randomised graphs (0 = skip)")
    ap.add_argument("--swaps-per-edge", type=float, default=10.0)
    ap.add_argument("--seed", type=int, default=1, help="base seed; run i uses base + i")
    ap.add_argument("--delimiter")
    ap.add_argument("--max-edges", type=int, default=io.MAX_EDGES_DEFAULT)
    ap.add_argument("--max-nodes", type=int, default=20000, help="refuse larger graphs (pairwise comparison cost)")
    ap.add_argument("--unstable-below", type=float, default=0.6, help="node stability below this is listed as unstable")
    ap.add_argument("--out")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    nx = io.require_networkx()
    if a.seeds < 2:
        raise io.InputError("--seeds must be at least 2 to compare runs")
    try:
        resolutions = [float(x) for x in a.resolutions.split(",") if x.strip()]
    except ValueError as exc:
        raise io.InputError(f"--resolutions {a.resolutions!r} is not a comma-separated list of numbers") from exc
    if not resolutions or any(r <= 0 or not math.isfinite(r) for r in resolutions):
        raise io.InputError("every resolution must be a positive number")

    G, rep = io.load_simple_graph(a.edges, directed=False, delimiter=a.delimiter, weighted=a.weighted, max_edges=a.max_edges)
    if G.number_of_nodes() > a.max_nodes:
        raise io.InputError(f"{G.number_of_nodes()} nodes is over --max-nodes {a.max_nodes}")
    if G.number_of_edges() == 0:
        raise io.InputError("the graph has no edges")
    weight = "weight" if a.weighted else None
    order = sorted(G.nodes(), key=str)
    result = {"file": a.edges, "method": a.method, "objective": "modularity", "weighted": a.weighted,
              "nodes": len(order), "edges": G.number_of_edges(), "input_report": rep,
              "networkx": nx.__version__, "runs_per_resolution": a.seeds, "resolutions": []}

    for res in resolutions:
        partitions, mods = [], []
        for i in range(a.seeds):
            comms = detect(nx, G, a.method, res, a.seed + i, weight)
            partitions.append(labels_from(comms, order))
            mods.append(nx.community.modularity(G, comms, weight=weight, resolution=1.0))
        aris = [adjusted_rand(partitions[i], partitions[j]) for i in range(len(partitions)) for j in range(i + 1, len(partitions))]
        stab = [0.0] * len(order)
        pairs = 0
        for i in range(len(partitions)):
            for j in range(i + 1, len(partitions)):
                for k, s in enumerate(node_jaccard(partitions[i], partitions[j])):
                    stab[k] += s
                pairs += 1
        stab = [s / pairs for s in stab]
        counts = [len(set(p)) for p in partitions]
        unstable = [order[k] for k in range(len(order)) if stab[k] < a.unstable_below]
        block = {
            "resolution": res,
            "communities": summarize(counts),
            "modularity": summarize(mods),
            "adjusted_rand_between_runs": summarize(aris),
            "node_stability": summarize(stab),
            "unstable_nodes": {"threshold": a.unstable_below, "count": len(unstable), "first": [str(u) for u in unstable[:20]]},
            "reading": ("runs agree closely" if statistics.median(aris) >= 0.9 else
                        "runs agree partly; report the unstable nodes and prefer a consensus or a coarser resolution"
                        if statistics.median(aris) >= 0.6 else
                        "runs disagree; the partition is not reproducible at this resolution"),
        }
        result["resolutions"].append(block)

    if a.null > 0:
        rng = random.Random(a.seed)
        # The observed value is the same statistic as the null's: best unweighted modularity at
        # resolution 1 over the same number of runs the null graphs get (one run each is the
        # fairest; the best of --seeds runs would favour the observed graph, so use one run).
        observed_runs = []
        for i in range(a.seeds):
            comms = detect(nx, G, a.method, 1.0, a.seed + i, None)
            observed_runs.append(nx.community.modularity(G, comms))
        obs = statistics.median(observed_runs)
        null_mods = []
        for k in range(a.null):
            H = G.copy()
            nswap = int(a.swaps_per_edge * H.number_of_edges())
            try:
                nx.double_edge_swap(H, nswap=nswap, max_tries=nswap * 100, seed=rng.randrange(2**31))
            except nx.NetworkXAlgorithmError:
                result.setdefault("warnings", []).append(f"null graph {k}: swap budget not reached; graph may be too dense or too small to randomise")
                continue
            comms = detect(nx, H, a.method, 1.0, rng.randrange(2**31), None)
            null_mods.append(nx.community.modularity(H, comms))
        if null_mods:
            mu, sd = statistics.fmean(null_mods), (statistics.stdev(null_mods) if len(null_mods) > 1 else float("nan"))
            ge = sum(1 for x in null_mods if x >= obs)
            result["null_comparison"] = {
                "statistic": "unweighted modularity at resolution 1, one run per graph; the observed value is the median over --seeds runs",
                "null": "degree-preserving edge swaps on the simple graph (weights ignored)",
                "graphs": len(null_mods), "observed": round(obs, 4), "null_mean": round(mu, 4),
                "null_sd": None if math.isnan(sd) else round(sd, 4),
                "z": None if (math.isnan(sd) or sd == 0) else round((obs - mu) / sd, 2),
                "empirical_p_one_sided": round((1 + ge) / (1 + len(null_mods)), 4),
                "smallest_possible_p": round(1 / (1 + len(null_mods)), 4),
                "note": "raise --null for a finer p. A small p says modularity exceeds what degree alone gives under this null; it does not validate any single community",
            }
    io.emit(result, a.out, a.force)
    return 0


if __name__ == "__main__":
    sys.exit(io.run(main))
