# Large graphs

Adapted in part from the K-Dense NetworkX skill (see `../PROVENANCE.md`); tested against
NetworkX 3.7. The numbers below are rules of thumb, not measurements of your machine: time a
small piece before you commit to the whole.

## First, decide whether the graph is large

NetworkX stores a graph as nested Python dictionaries, which costs on the order of hundreds of
bytes per edge. A few million edges fit on a laptop; tens of millions usually do not. A million
nodes with exact betweenness will not finish. Measure with a subgraph first:

```python
# runs
import time
import networkx as nx

G = nx.barabasi_albert_graph(2000, 3, seed=1)
t = time.perf_counter()
nx.betweenness_centrality(G, k=100, seed=1)      # sampled
sampled = time.perf_counter() - t
t = time.perf_counter()
nx.betweenness_centrality(G)                      # exact
exact = time.perf_counter() - t
assert exact > sampled
```

## Choices, in the order to try them

1. **Reduce what you load.** Read only the columns and rows you need, restrict to the largest
   component or to a relevant subnetwork, and drop edges below a stated evidence threshold. Say
   what the threshold removes.
2. **Use arrays for matrix methods.** For propagation, random walks, spectral measures and
   degree sums, build a SciPy sparse matrix once (`nx.to_scipy_sparse_array(G, nodelist=nodes)`) and
   work on arrays. `scripts/network_medicine.py rwr` does this.
3. **Use sampled or approximate measures.** `betweenness_centrality(G, k=..., seed=...)` samples
   sources; report `k` and the seed and repeat to see the spread. Approximate closeness and
   clustering exist too. Sampling changes rank order in the tail, so do not pick a top ten from a
   sample without checking the rank stability across seeds.
4. **Avoid all-pairs work.** Shortest paths from a few sources, or a multi-source search from a set,
   replaces all-pairs. `scripts/network_medicine.py proximity` uses one multi-source search per
   random set.
5. **Use a backend only after checking it.** Recent NetworkX versions can dispatch some functions
   to an accelerated backend through `backend=` or `nx.config.backend_priority`. Coverage differs by
   function, graph type and parameter; conversion costs, weight handling, seeds and numerical
   results can differ. Run the same small case on both and compare before trusting a large run.
   The K-Dense review did not test accelerated backends, and neither does this skill.
6. **Move to a specialised library** (igraph, graph-tool, a graph database) when a full
   NetworkX run is out of reach. Their community and centrality defaults differ from NetworkX's, so
   restate the objective and parameters rather than assuming equal results.
7. **Parallelise carefully.** Sampling sources or randomised graphs parallelises well; give each
   worker its own seed from one recorded base seed.

## Reproducibility on big runs

Record the NetworkX version, the sampling size, every seed, the thresholds, the component
used, and the wall time. A rerun that cannot reproduce the same top-ranked nodes under a
different seed is telling you something about the measure.

## Related files

- `centrality-paths-and-communities.md`
- `null-models.md`
