#!/usr/bin/env python3
"""Network medicine on an undirected interaction network you supply as a file.

Three subcommands, each with degree-matched null sets so that hub bias is visible:

  rwr        random walk with restart from a seed set; ranks the other nodes and gives a z score
             and empirical p for each top node against degree-matched random seed sets
  module     size of the largest connected component formed by a seed set in the network, against
             degree-matched random sets of the same size (a disease-module test)
  proximity  closest distance from a target set to a seed set (the d_c of Guney and colleagues,
             2016), against degree-matched random sets for both

The network is read as undirected and restricted to its largest connected component, and the
script says how many nodes that dropped. Edge weights are used only by rwr --weighted, as
transition strengths; hop distances ignore them. Nothing is downloaded: bring the network file
(for example a STRING, BioGRID, IntAct or HuRI export you are allowed to use) and the seed lists.
Knowledge-graph questions go to the SPOKE extension, not here. These are exploratory ranks, not
evidence of mechanism.

Examples:
  python3 -I network_medicine.py rwr edges.tsv --seeds seeds.txt --restart 0.5 --top 20
  python3 -I network_medicine.py module edges.tsv --seeds seeds.txt --n 1000
  python3 -I network_medicine.py proximity edges.tsv --seeds seeds.txt --targets targets.txt --n 1000
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import sys
from collections import deque

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import _netio as io  # noqa: E402


# ---------- shared pieces ----------

def load_lcc(a, weighted=False):
    nx = io.require_networkx()
    G, rep = io.load_simple_graph(a.edges, directed=False, delimiter=a.delimiter, weighted=weighted, max_edges=a.max_edges)
    if G.number_of_edges() == 0:
        raise io.InputError("the network has no edges")
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    lcc = comps[0]
    info = {"nodes_in_file": G.number_of_nodes(), "components": len(comps), "nodes_in_largest_component": len(lcc),
            "nodes_dropped_outside_largest_component": G.number_of_nodes() - len(lcc), "input_report": rep}
    return G.subgraph(lcc).copy(), info, nx


def split_ids(ids, G):
    present = [i for i in ids if i in G]
    absent = [i for i in ids if i not in G]
    return present, absent


def degree_bins(G, min_bin):
    """Bins of nodes by degree, each with at least min_bin nodes (the last bin may hold the remainder)."""
    ordered = sorted(G.nodes(), key=lambda v: (G.degree(v), str(v)))
    bins, current = [], []
    for v in ordered:
        if current and len(current) >= min_bin and G.degree(v) != G.degree(current[-1]):
            bins.append(current)
            current = []
        current.append(v)
    if current:
        if bins and len(current) < min_bin:
            bins[-1].extend(current)
        else:
            bins.append(current)
    where = {}
    for k, b in enumerate(bins):
        for v in b:
            where[v] = k
    return bins, where


def draw_matched(rng, bins, where, nodes, exclude=frozenset()):
    """One random node per input node, from the same degree bin, all distinct. Widens to neighbouring bins if a bin runs out."""
    used, out = set(exclude), []
    for v in nodes:
        k = where[v]
        for radius in range(len(bins)):
            pool = []
            for kk in {k - radius, k + radius}:
                if 0 <= kk < len(bins):
                    pool.extend(x for x in bins[kk] if x not in used)
            if pool:
                pick = rng.choice(pool)
                used.add(pick)
                out.append(pick)
                break
        else:
            raise io.InputError("not enough nodes to draw a degree-matched set; lower --min-bin or use a larger network")
    return out


def choose_min_bin(G, requested):
    return requested if requested else max(2, min(100, G.number_of_nodes() // 10))


def emp_p_high(obs, null):
    return (1 + sum(1 for x in null if x >= obs)) / (1 + len(null))


def emp_p_low(obs, null):
    return (1 + sum(1 for x in null if x <= obs)) / (1 + len(null))


def zscore(obs, null):
    if len(null) < 2:
        return None
    sd = statistics.stdev(null)
    return None if sd == 0 else (obs - statistics.fmean(null)) / sd


# ---------- rwr ----------

def rwr_scores(np, sp, W, p0, restart, tol, max_iter):
    p = p0.copy()
    for it in range(max_iter):
        nxt = (1 - restart) * (W @ p) + restart * p0
        if np.abs(nxt - p).sum() < tol:
            return nxt, it + 1
        p = nxt
    return p, max_iter


def cmd_rwr(a):
    import numpy as np  # noqa: PLC0415
    import scipy.sparse as sp  # noqa: PLC0415
    G, info, nx = load_lcc(a, weighted=a.weighted)
    if not 0 < a.restart < 1:
        raise io.InputError("--restart must be strictly between 0 and 1")
    seeds, absent = split_ids(io.read_id_list(a.seeds), G)
    if len(seeds) < 2:
        raise io.InputError(f"only {len(seeds)} seed(s) are in the network's largest component; need at least 2")
    nodes = sorted(G.nodes(), key=str)
    idx = {v: i for i, v in enumerate(nodes)}
    A = nx.to_scipy_sparse_array(G, nodelist=nodes, weight="weight" if a.weighted else None, format="csr", dtype=float)
    deg = np.asarray(A.sum(axis=1)).ravel()
    if a.normalization == "column":
        W = (A @ sp.diags(1.0 / deg)).tocsr()          # column-stochastic: probability moves along edges
    else:
        d = sp.diags(1.0 / np.sqrt(deg))
        W = (d @ A @ d).tocsr()                          # symmetric: damps the pull of hubs
    def run(seed_nodes):
        p0 = np.zeros(len(nodes))
        p0[[idx[s] for s in seed_nodes]] = 1.0 / len(seed_nodes)
        return rwr_scores(np, sp, W, p0, a.restart, a.tol, a.max_iter)
    score, iters = run(seeds)
    if iters >= a.max_iter:
        raise io.InputError("random walk did not converge within --max-iter; raise it or raise --tol")
    min_bin = choose_min_bin(G, a.min_bin)
    bins, where = degree_bins(G, min_bin)
    rng = random.Random(a.seed)
    seedset = set(seeds)
    ranked = [v for v in sorted(nodes, key=lambda v: (-score[idx[v]], str(v))) if v not in seedset]
    top = ranked[: a.top]
    null = {v: [] for v in top}
    for _ in range(a.n):
        rs = draw_matched(rng, bins, where, seeds)
        s_null, _it = run(rs)
        rs_set = set(rs)
        for v in top:
            if v not in rs_set:      # a node that was itself a null seed would score high for a trivial reason
                null[v].append(s_null[idx[v]])
    rows = []
    for rank, v in enumerate(top, start=1):
        s = float(score[idx[v]])
        rows.append({"rank": rank, "node": str(v), "degree": G.degree(v), "score": float(f"{s:.6g}"),
                     "z_vs_degree_matched_seeds": None if len(null[v]) < 10 else (None if zscore(s, null[v]) is None else round(zscore(s, null[v]), 2)),
                     "empirical_p": None if len(null[v]) < 10 else round(emp_p_high(s, null[v]), 4)})
    loo = None
    if a.loo:
        # Leave one seed out: rank it among every node that is not a remaining seed, and compare with ranking by degree alone.
        per_seed, base = [], []
        degrees = {v: G.degree(v) for v in nodes}
        for held in seeds:
            rest = [x for x in seeds if x != held]
            sc, _it = run(rest)
            pool = [v for v in nodes if v not in set(rest)]
            order = sorted(pool, key=lambda v: (-sc[idx[v]], str(v)))
            rank = order.index(held) + 1
            dorder = sorted(pool, key=lambda v: (-degrees[v], str(v)))
            drank = dorder.index(held) + 1
            per_seed.append({"held_out": str(held), "rank": rank, "of": len(pool), "percentile": round(100.0 * rank / len(pool), 1),
                             "rank_by_degree_alone": drank, "percentile_by_degree_alone": round(100.0 * drank / len(pool), 1)})
            base.append((rank / len(pool), drank / len(pool)))
        loo = {"per_seed": per_seed,
               "median_percentile": round(100.0 * statistics.median(r for r, _ in base), 1),
               "median_percentile_by_degree_alone": round(100.0 * statistics.median(d for _, d in base), 1),
               "reading": "A lower percentile is better. If the propagation percentile is not clearly below the degree-only one, the walk adds little beyond hub bias for this seed set and network."}
    return {
        "command": "rwr", "network": info, "seeds_used": len(seeds), "seeds_not_in_network": absent,
        "restart": a.restart, "normalization": a.normalization, "weighted": a.weighted, "iterations": iters,
        "min_bin": min_bin, "null_seed_sets": a.n, "seed": a.seed, "top": rows, "leave_one_out": loo,
        "reading": ("A high score is proximity to the seeds, not evidence that a node is causal. Hubs score high for almost any seed set: "
                    "prefer the z score and empirical p against degree-matched seed sets, test a few restart values, and read the list with the "
                    "database's study bias in mind. The p values are per node and are not corrected for the number of nodes ranked."),
        "networkx": nx.__version__,
    }


# ---------- module ----------

def lcc_size(G, nodes):
    sub = G.subgraph(nodes)
    if sub.number_of_nodes() == 0:
        return 0
    seen, best = set(), 0
    for s in sub:
        if s in seen:
            continue
        size, stack = 0, [s]
        seen.add(s)
        while stack:
            u = stack.pop()
            size += 1
            for w in sub[u]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        best = max(best, size)
    return best


def cmd_module(a):
    G, info, nx = load_lcc(a)
    seeds, absent = split_ids(io.read_id_list(a.seeds), G)
    if len(seeds) < 3:
        raise io.InputError(f"only {len(seeds)} seed(s) are in the network's largest component; need at least 3")
    min_bin = choose_min_bin(G, a.min_bin)
    bins, where = degree_bins(G, min_bin)
    rng = random.Random(a.seed)
    obs = lcc_size(G, seeds)
    null = [lcc_size(G, draw_matched(rng, bins, where, seeds)) for _ in range(a.n)]
    sub = G.subgraph(seeds)
    comp_sizes = sorted((len(c) for c in nx.connected_components(sub)), reverse=True)
    z = zscore(obs, null)
    return {
        "command": "module", "network": info, "seeds_used": len(seeds), "seeds_not_in_network": absent,
        "seed_components": comp_sizes[:10], "seed_edges_among_seeds": sub.number_of_edges(),
        "observed_largest_component": obs, "null_sets": a.n, "min_bin": min_bin, "seed": a.seed,
        "null_mean": round(statistics.fmean(null), 3), "null_sd": round(statistics.stdev(null), 3) if len(null) > 1 else None,
        "z": None if z is None else round(z, 2), "empirical_p_greater": round(emp_p_high(obs, null), 5),
        "smallest_possible_p": round(1 / (1 + len(null)), 5),
        "reading": ("A seed set that connects more than degree-matched random sets suggests a module in this network. "
                    "Interactomes are incomplete and studied unevenly, so a small component is not evidence of no module, and a large one can reflect "
                    "that the seeds are well-studied genes. Gene lists from the same pathway database or the same study can connect for reasons other than disease."),
        "networkx": nx.__version__,
    }


# ---------- proximity ----------

def multi_source_hops(adj, sources):
    dist = {s: 0 for s in sources}
    q = deque(sources)
    while q:
        u = q.popleft()
        for w in adj[u]:
            if w not in dist:
                dist[w] = dist[u] + 1
                q.append(w)
    return dist


def closest_distance(adj, a_nodes, b_nodes):
    dist = multi_source_hops(adj, a_nodes)
    return sum(dist[t] for t in b_nodes) / len(b_nodes)


def cmd_proximity(a):
    G, info, nx = load_lcc(a)
    seeds, s_absent = split_ids(io.read_id_list(a.seeds), G)
    targets, t_absent = split_ids(io.read_id_list(a.targets), G)
    if len(seeds) < 2 or len(targets) < 2:
        raise io.InputError(f"need at least 2 seeds and 2 targets in the largest component (have {len(seeds)} and {len(targets)})")
    adj = {v: list(G[v]) for v in G}
    min_bin = choose_min_bin(G, a.min_bin)
    bins, where = degree_bins(G, min_bin)
    rng = random.Random(a.seed)
    obs = closest_distance(adj, seeds, targets)
    null = []
    for _ in range(a.n):
        rs = draw_matched(rng, bins, where, seeds)
        rt = draw_matched(rng, bins, where, targets)
        null.append(closest_distance(adj, rs, rt))
    z = zscore(obs, null)
    return {
        "command": "proximity", "network": info, "seeds_used": len(seeds), "targets_used": len(targets),
        "seeds_not_in_network": s_absent, "targets_not_in_network": t_absent,
        "overlap_between_seeds_and_targets": len(set(seeds) & set(targets)),
        "closest_distance": round(obs, 4), "null_sets": a.n, "min_bin": min_bin, "seed": a.seed,
        "null_mean": round(statistics.fmean(null), 4), "null_sd": round(statistics.stdev(null), 4) if len(null) > 1 else None,
        "z": None if z is None else round(z, 2), "empirical_p_less": round(emp_p_low(obs, null), 5),
        "smallest_possible_p": round(1 / (1 + len(null)), 5),
        "reading": ("A distance shorter than degree-matched sets means the target set sits closer to the seed set than chance given degree. "
                    "It ranks hypotheses for review; it does not show efficacy, mechanism or safety. Report the seed source, the network "
                    "release, the number of seeds and targets outside the network, and the bin size. Several drugs against one disease are "
                    "multiple tests and need a stated correction."),
        "networkx": nx.__version__,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("edges")
        p.add_argument("--delimiter")
        p.add_argument("--max-edges", type=int, default=io.MAX_EDGES_DEFAULT)
        p.add_argument("--seed", type=int, default=1)
        p.add_argument("--min-bin", type=int, default=0, help="smallest degree bin (default: about a tenth of the nodes, at most 100)")
        p.add_argument("--out")
        p.add_argument("--force", action="store_true")

    r = sub.add_parser("rwr", help="random walk with restart")
    common(r)
    r.add_argument("--seeds", required=True)
    r.add_argument("--restart", type=float, default=0.5)
    r.add_argument("--normalization", choices=["column", "symmetric"], default="column")
    r.add_argument("--weighted", action="store_true", help="use the weight column as a transition strength")
    r.add_argument("--top", type=int, default=20)
    r.add_argument("--loo", action="store_true", help="also hold each seed out in turn and report its rank, against ranking by degree alone")
    r.add_argument("--n", type=int, default=100, help="degree-matched random seed sets for the null (0 to skip)")
    r.add_argument("--tol", type=float, default=1e-9)
    r.add_argument("--max-iter", type=int, default=10000)
    m = sub.add_parser("module", help="largest component of the seed set")
    common(m)
    m.add_argument("--seeds", required=True)
    m.add_argument("--n", type=int, default=1000)
    p = sub.add_parser("proximity", help="closest distance between a target set and a seed set")
    common(p)
    p.add_argument("--seeds", required=True)
    p.add_argument("--targets", required=True)
    p.add_argument("--n", type=int, default=1000)
    a = ap.parse_args(argv)
    if a.n < 0 or (a.cmd != "rwr" and a.n < 20):
        raise io.InputError("--n must be at least 20 (or 0 for rwr, to skip the null)")
    result = {"rwr": cmd_rwr, "module": cmd_module, "proximity": cmd_proximity}[a.cmd](a)
    io.emit(result, a.out, a.force)
    return 0


if __name__ == "__main__":
    sys.exit(io.run(main))
