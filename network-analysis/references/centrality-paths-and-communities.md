# Centrality, paths, components and communities

Adapted in part from the K-Dense NetworkX skill (see `../PROVENANCE.md`) and tested against
NetworkX 3.7. Blocks that start with `# runs` are executed by `tests/test_snippets.py`.

## Choose a measure for the question

A centrality is a hypothesis about what matters. Pick it from the process you care about, not from a
list.

| Question | Measure | Note |
|---|---|---|
| Who has many direct contacts | degree (`degree_centrality`) | on a directed graph use in-degree and out-degree separately |
| Who sits on many shortest routes between others | betweenness (`betweenness_centrality`) | needs distances; assumes flow takes shortest routes; slow on big graphs |
| Who is close to everyone | closeness (`closeness_centrality`) | on a directed graph NetworkX measures inward distance by default; only meaningful within one component |
| Who is linked to well-linked nodes | eigenvector, PageRank (`pagerank`) | PageRank has a damping parameter and handles directed graphs; report it |
| Who is a hub or an authority | `hits` | directed graphs |
| Which edge or node holds the graph together | bridges, articulation points, k-core, minimum cuts | structural, not a flow claim |

Compute two or three that should agree on your question and look at where they do not. A rank
correlation among them is a cheap check on how much the choice mattered. Centralities depend on
the observed graph: a node looks central because it was measured more, so compare with the
degree-matched null in `null-models.md` before saying a node is special.

```python
# runs
import networkx as nx
from scipy.stats import spearmanr

G = nx.barabasi_albert_graph(150, 3, seed=4)
deg = nx.degree_centrality(G)
btw = nx.betweenness_centrality(G)
pr = nx.pagerank(G)
nodes = sorted(G)
rho_db = spearmanr([deg[n] for n in nodes], [btw[n] for n in nodes]).statistic
rho_dp = spearmanr([deg[n] for n in nodes], [pr[n] for n in nodes]).statistic
assert rho_dp > 0.8 and 0 < rho_db < 1
```

## Shortest paths

Weighted path functions read a weight as a cost; see the weight section of
`graph-construction-and-io.md`. `nx.shortest_path` and `nx.shortest_path_length` must be given the
same `weight` name or the route and its length describe different graphs. Unreachable pairs raise
`NetworkXNoPath`; handle them rather than dropping them silently, because the fraction of
unreachable pairs is itself a finding. For many sources use the all-pairs or multi-source
functions, and for very large graphs sample (see `large-graphs.md`).

## Components and connectivity

`nx.is_connected` applies to nonempty undirected graphs. For a directed graph use
`is_weakly_connected` or `is_strongly_connected`. Report component counts and the size of the
largest, and say whether later steps use the largest component only.

## Communities are an objective, not a discovery

A community detection method returns the partition that optimises a chosen objective under a
random seed and a resolution. Three things follow.

1. **Name the objective and its parameters.** Modularity compares within-community edges with a
   degree-matched expectation. Louvain and Leiden maximise it greedily and depend on the node
   visiting order. Leiden guarantees connected communities; Louvain does not. Label propagation is
   fast and not deterministic. In NetworkX 3.7 `nx.community.leiden_communities` defaults to the
   Constant Potts Model, so pass `metric="modularity"` when you mean modularity; at its default
   resolution CPM gives one community per node on an ordinary graph.
2. **Modularity has a resolution limit and a degeneracy problem.** Small communities merge in a
   large graph, and many very different partitions score almost the same (Fortunato and Barthélemy
   2007; Good, de Montjoye and Clauset 2010). Scan the resolution and report where the structure
   changes.
3. **A random graph has a best partition too.** Modularity maxima are well above zero in
   degree-matched random graphs. Compare with the null (`scripts/community_stability.py --null`)
   before calling a partition real.

```python
# runs
import networkx as nx

G = nx.planted_partition_graph(4, 25, 0.4, 0.02, seed=1)
comms = nx.community.leiden_communities(G, seed=1, metric="modularity")
assert len(comms) == 4 and nx.community.modularity(G, comms) > 0.5
cpm = nx.community.leiden_communities(G, seed=1)       # the default objective is not modularity
assert len(cpm) > 4                                     # in NetworkX 3.7 this is one per node here
louvain = nx.community.louvain_communities(G, seed=1)
assert len(louvain) == 4
```

### Stability

Run the method over many seeds and resolutions and measure agreement between runs. The adjusted
Rand index (1 for identical partitions, near 0 for chance agreement) summarises a pair, and a
per-node score (the mean overlap between the community a node lands in across runs) shows which
nodes switch. `scripts/community_stability.py` does both.

```bash
python3 -I scripts/community_stability.py edges.tsv --seeds 20 --resolutions 0.5,1,2 --null 20
```

How to read it:

- **Median adjusted Rand index of 0.9 or more, few unstable nodes.** The partition is reproducible
  at that resolution. Report the run you use and the spread.
- **0.6 to 0.9.** Partly reproducible. List the unstable nodes, report the communities as cores plus
  uncertain members, or build a consensus partition from co-assignment across runs.
- **Below 0.6.** The method is not finding a stable structure at that resolution. Say so; do not
  pick the run with the highest modularity.
- **High stability and a null comparison close to the null.** Stable noise is possible in dense
  graphs. The null comparison and the stability answer different questions; report both.

Stability among runs of one algorithm does not show agreement between algorithms. For an important
result also run a second method (for example Louvain beside Leiden, or an overlapping or
stochastic block model approach) and compare. Communities do not have to be modules of the thing
you care about: check against an outside annotation, and say when the check is circular because
the annotation helped build the network.

## References

- Fortunato S, Barthélemy M. Resolution limit in community detection. Proc Natl Acad Sci USA
  2007;104:36-41. doi:10.1073/pnas.0605965104
- Good BH, de Montjoye Y-A, Clauset A. Performance of modularity maximization in practical
  contexts. Phys Rev E 2010;81:046106. doi:10.1103/PhysRevE.81.046106
- Traag VA, Waltman L, van Eck NJ. From Louvain to Leiden: guaranteeing well-connected
  communities. Sci Rep 2019;9:5233. doi:10.1038/s41598-019-41695-z

## Related files

- `null-models.md` for the randomised ensembles
- `../scripts/community_stability.py`
