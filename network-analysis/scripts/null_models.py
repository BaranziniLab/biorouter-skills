#!/usr/bin/env python3
"""Compare a network statistic with degree-preserving randomised graphs.

Swaps edges (Maslov and Sneppen style double edge swaps) so every node keeps its degree, builds an
ensemble, and reports the observed statistic against it: mean, sd, z, and an empirical p that
counts the observed graph in the ensemble ((1 + k) / (1 + n)). Undirected simple graphs use
double_edge_swap; --directed keeps each node's in-degree and out-degree with directed_edge_swap.
--mixing-check shows one chain's statistic after growing swap budgets so you can see whether the
chain has stopped drifting. Weights are ignored: the null is on topology.

Example:
  python3 -I null_models.py edges.tsv --statistic transitivity --n 200 --seed 1 --mixing-check
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import sys

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import _netio as io  # noqa: E402

STATISTICS = ["transitivity", "average_clustering", "degree_assortativity", "largest_component_fraction"]


def compute(nx, G, name, directed):
    if name == "transitivity":
        return nx.transitivity(G.to_undirected()) if directed else nx.transitivity(G)
    if name == "average_clustering":
        return nx.average_clustering(G.to_undirected()) if directed else nx.average_clustering(G)
    if name == "degree_assortativity":
        value = nx.degree_assortativity_coefficient(G)
        return value if not math.isnan(value) else float("nan")
    if name == "largest_component_fraction":
        comps = nx.weakly_connected_components(G) if directed else nx.connected_components(G)
        return max(len(c) for c in comps) / G.number_of_nodes()
    raise io.InputError(f"unknown statistic {name}")


def swap(nx, G, directed, nswap, seed):
    # max_tries is generous so a dense graph reports a shortfall instead of looping for ever.
    tries = max(nswap * 100, 1000)
    if directed:
        nx.directed_edge_swap(G, nswap=nswap, max_tries=tries, seed=seed)
    else:
        nx.double_edge_swap(G, nswap=nswap, max_tries=tries, seed=seed)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edges")
    ap.add_argument("--statistic", choices=STATISTICS, default="transitivity")
    ap.add_argument("--n", type=int, default=100, help="number of randomised graphs")
    ap.add_argument("--swaps-per-edge", type=float, default=10.0)
    ap.add_argument("--directed", action="store_true")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--mixing-check", action="store_true")
    ap.add_argument("--delimiter")
    ap.add_argument("--max-edges", type=int, default=io.MAX_EDGES_DEFAULT)
    ap.add_argument("--out")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    nx = io.require_networkx()
    if a.n < 10:
        raise io.InputError("--n must be at least 10")
    G, rep = io.load_simple_graph(a.edges, directed=a.directed, delimiter=a.delimiter, weighted=False, max_edges=a.max_edges)
    m = G.number_of_edges()
    if m < 4:
        raise io.InputError("the graph needs at least 4 edges to randomise")
    observed = compute(nx, G, a.statistic, a.directed)
    rng = random.Random(a.seed)
    nswap = max(1, int(a.swaps_per_edge * m))
    values, short = [], 0
    for _ in range(a.n):
        H = G.copy()
        try:
            swap(nx, H, a.directed, nswap, rng.randrange(2**31))
        except nx.NetworkXAlgorithmError:
            short += 1
            continue
        values.append(compute(nx, H, a.statistic, a.directed))
    result = {"file": a.edges, "directed": a.directed, "nodes": G.number_of_nodes(), "edges": m,
              "statistic": a.statistic, "networkx": nx.__version__, "input_report": rep,
              "null": "degree-preserving edge swaps on the simple graph" if not a.directed else
                      "in-degree and out-degree preserving edge swaps on the simple digraph",
              "swaps_per_graph": nswap, "seed": a.seed, "observed": observed, "graphs_requested": a.n,
              "graphs_used": len(values), "graphs_short_of_swap_budget": short}
    clean = [v for v in values if not math.isnan(v)]
    if len(clean) < 10 or math.isnan(observed):
        result["verdict"] = "not enough defined values to compare (a statistic can be undefined, for example assortativity on a regular graph)"
    else:
        mu, sd = statistics.fmean(clean), statistics.stdev(clean)
        hi = sum(1 for v in clean if v >= observed)
        lo = sum(1 for v in clean if v <= observed)
        k = len(clean)
        result.update({
            "null_mean": round(mu, 6), "null_sd": round(sd, 6),
            "z": None if sd == 0 else round((observed - mu) / sd, 3),
            "p_greater": round((1 + hi) / (1 + k), 5), "p_less": round((1 + lo) / (1 + k), 5),
            "p_two_sided": round(min(1.0, 2 * min((1 + hi), (1 + lo)) / (1 + k)), 5),
            "smallest_possible_p": round(1 / (1 + k), 5),
            "note": "this null keeps degrees only. A difference is relative to that choice; pick the null that matches the question and say so. "
                    "A z score from a skewed ensemble is a summary, not a probability, so quote the empirical p.",
        })
    if a.mixing_check:
        chain = G.copy()
        rngm = random.Random(a.seed + 1)
        done, trace = 0, []
        for factor in (0.5, 1, 2, 5, 10, 20):
            target = int(factor * m)
            step = target - done
            if step > 0:
                try:
                    swap(nx, chain, a.directed, step, rngm.randrange(2**31))
                except nx.NetworkXAlgorithmError:
                    trace.append({"swaps_per_edge": factor, "statistic": None, "note": "swap budget not reached"})
                    break
                done = target
            trace.append({"swaps_per_edge": factor, "statistic": round(compute(nx, chain, a.statistic, a.directed), 6)})
        result["mixing_check"] = {"one_chain": trace,
                                  "reading": "the statistic should stop drifting well before the swap budget you use; "
                                             "if it is still moving at the largest budget, raise --swaps-per-edge. A single chain "
                                             "shows drift only, it does not prove the sampler is uniform."}
    io.emit(result, a.out, a.force)
    return 0


if __name__ == "__main__":
    sys.exit(io.run(main))
