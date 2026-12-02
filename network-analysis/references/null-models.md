# Null models, randomisation and synthetic graphs

Generators adapted in part from the K-Dense NetworkX skill (see `../PROVENANCE.md`); the rest is
written for Biorouter. Blocks that start with `# runs` are executed by `tests/test_snippets.py`.

## The question comes first

"More clustered than expected" has no meaning until you say expected under what. Each null keeps
something about the observed graph and randomises the rest.

| Null | Keeps | Randomises | Use when |
|---|---|---|---|
| Erdős-Rényi `G(n, m)` | node and edge counts | everything else | almost never for real networks: it ignores degree, which usually explains most structure |
| Degree-preserving edge swaps | every node's degree (in and out for a digraph) | which nodes connect | the usual null for clustering, motifs, assortativity, modularity, module size |
| Configuration model | the degree sequence, as a multigraph | pairing of stubs | analytic work; simplifying it changes degrees, so keep it a multigraph or accept the change |
| Degree-matched node sets | node degree bin | which nodes are chosen | seed sets and target sets on a fixed network (network medicine) |
| Label permutation | the network | which node carries which attribute | testing attribute assortativity or enrichment on a fixed network |
| Geometric or spatial null | positions, distances | links given distance | spatial networks, where distance explains linking |

If the question is whether a pattern is explained by degree, use swaps or degree-matched sets.
If an attribute such as expression level or study count also drives linking, a degree-only null
will call the pattern significant for a reason you can name; stratify on the attribute or say so.

## Degree-preserving randomisation

`nx.double_edge_swap` rewires pairs of edges, `(a, b), (c, d)` to `(a, d), (c, b)`, rejecting a swap
that would make a self-loop or a repeated edge, so degrees and simplicity are kept
(Maslov and Sneppen 2002). Use `nx.directed_edge_swap` for a digraph.

```python
# runs
import networkx as nx

G = nx.planted_partition_graph(4, 20, 0.3, 0.015, seed=7)
H = G.copy()
nx.double_edge_swap(H, nswap=10 * G.number_of_edges(), max_tries=10_000_000, seed=1)
assert sorted(d for _, d in G.degree()) == sorted(d for _, d in H.degree())
assert nx.transitivity(H) < nx.transitivity(G)          # the planted modules are broken up
```

Things to get right:

- **Swap count.** A common choice is about ten swaps per edge. Do not trust it: record the statistic
  after growing budgets from one chain and see where it stops drifting
  (`scripts/null_models.py --mixing-check`). A chain still moving at the largest budget needs more.
  One chain shows drift, not uniformity.
- **Seeds and ensemble size.** Fix the seed, use hundreds of graphs for a stable z, and thousands
  when the p value matters. The smallest p an ensemble of `n` graphs can give is `1 / (1 + n)`;
  the script prints it.
- **Empirical p.** Count the observed graph in the ensemble: `(1 + k) / (1 + n)` where `k` graphs
  are at least as extreme. Never report p = 0. Report z only as a summary, since a skewed ensemble
  makes z mislead.
- **Weights and attributes.** Edge swaps carry no weights or edge attributes. Randomise topology
  and then ask whether weights depend on it, or permute weights across the new edges as a second
  null.
- **Dense and tiny graphs.** A graph with few possible rewirings cannot reach the swap budget and
  NetworkX raises an error. The script counts such graphs and warns.
- **Constraints.** Bipartite graphs need `nx.bipartite` aware swapping; a temporal or spatial
  network needs a null that keeps its timing or distances. The generic swap breaks both.

```bash
python3 -I scripts/null_models.py edges.tsv --statistic transitivity --n 500 --mixing-check
```

## What the null does not give you

- A significant difference from a degree-preserving null means the observed value is not explained
  by degree under that sampler. It does not show a mechanism.
- A p value from many statistics, many nodes or many seed sets needs a stated multiple-testing
  correction, or a plain statement that the results are exploratory.
- Many real networks contain highly clustered neighbourhoods because of how they were assembled
  (a complex curated as a clique, a pathway database listing every pair). A significant clustering
  excess in such a network measures the curation. Compare with a network built another way.

## Synthetic networks as references and for testing

Generate with a seed, record the parameters, and do not read a fit from a generator as evidence of
the mechanism that produced your data.

```python
# runs
import networkx as nx

er = nx.erdos_renyi_graph(200, 0.05, seed=1)                  # no degree structure
ba = nx.barabasi_albert_graph(200, 3, seed=1)                 # preferential attachment: heavy-tailed degrees
ws = nx.watts_strogatz_graph(200, 6, 0.1, seed=1)             # high clustering, short paths
sbm = nx.stochastic_block_model([50, 50, 50, 50], [[0.2 if i == j else 0.01 for j in range(4)] for i in range(4)], seed=1)
tree = nx.random_labeled_tree(100, seed=1)                    # random_tree was removed in NetworkX 3.4
assert er.number_of_nodes() == ba.number_of_nodes() == ws.number_of_nodes() == 200
assert max(d for _, d in ba.degree()) > max(d for _, d in er.degree())
assert nx.average_clustering(ws) > nx.average_clustering(er)
assert nx.is_tree(tree)

# configuration model: keep it a multigraph, or know that simplifying it changes the degrees
seq = [d for _, d in ba.degree()]
cm = nx.configuration_model(seq, seed=1)
simple = nx.Graph(cm)
simple.remove_edges_from(nx.selfloop_edges(simple))
assert sum(d for _, d in cm.degree()) == sum(seq)
assert sum(d for _, d in simple.degree()) <= sum(seq)
```

The stochastic block model is the right synthetic ground truth for testing community detection:
the planted partition is known, so you can measure how stability and recovery behave as the
within and between densities approach each other.

## Heavy tails and "scale-free"

A heavy-tailed degree distribution does not mean the network is scale-free. Fit the tail with a
method that estimates the lower cutoff, compare against alternatives such as log-normal and
exponential with a likelihood ratio, and say that most empirical networks fit these alternatives at
least as well (Clauset, Shalizi and Newman 2009; Broido and Clauset 2019). A line on a log-log
plot of a binned histogram is not a fit. A preferential-attachment generator reproducing a degree
distribution does not show that preferential attachment generated your data.

## References

- Maslov S, Sneppen K. Specificity and stability in topology of protein networks. Science
  2002;296:910-913. doi:10.1126/science.1065103
- Clauset A, Shalizi CR, Newman MEJ. Power-law distributions in empirical data. SIAM Rev
  2009;51:661-703. doi:10.1137/070710111
- Broido AD, Clauset A. Scale-free networks are rare. Nat Commun 2019;10:1017.
  doi:10.1038/s41467-019-08746-5

## Related files

- `centrality-paths-and-communities.md`
- `network-medicine.md` for degree-matched node sets
- `../scripts/null_models.py`
