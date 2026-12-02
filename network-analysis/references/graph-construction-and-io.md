# Building a graph and moving it between formats

Adapted in part from the K-Dense NetworkX skill (see `../PROVENANCE.md`) and tested against
NetworkX 3.7. Code blocks that start with `# runs` are executed by `tests/test_snippets.py` on
invented data.

## Choose the graph class on purpose

| Class | Direction | Parallel edges | Use it when |
|---|---|---|---|
| `Graph` | none | no | symmetric relations such as a protein interaction or a co-expression link |
| `DiGraph` | yes | no | regulation, citation, referral, flow, anything with a source and a target |
| `MultiGraph` | none | yes | repeated observations you must keep apart, such as one interaction seen in several assays |
| `MultiDiGraph` | yes | yes | repeated directed events, such as messages |

All four allow self-loops. Collapsing a multigraph into a simple graph changes degrees, so decide
first whether repeats are replicate evidence (aggregate them, keep the count as an attribute) or
errors (remove them and say how many). Repeated `Graph.add_edge(u, v)` calls update one edge; they
never add up observations.

## Build from a table and keep the isolates

An edge list cannot hold a node with no edges. Keep a node table and add it first.

```python
# runs
import pandas as pd
import networkx as nx

edges = pd.DataFrame({"source": ["A", "B", "C"], "target": ["B", "C", "A"], "score": [900, 400, 650]})
nodes = pd.DataFrame({"node": ["A", "B", "C", "D"], "kind": ["gene", "gene", "gene", "gene"]})  # D has no edge

G = nx.Graph()
G.add_nodes_from((r.node, {"kind": r.kind}) for r in nodes.itertuples())
G.add_edges_from((r.source, r.target, {"score": r.score}) for r in edges.itertuples())
assert G.number_of_nodes() == 4 and list(nx.isolates(G)) == ["D"]

# nx.from_pandas_edgelist keeps attributes but cannot create D
H = nx.from_pandas_edgelist(edges, "source", "target", edge_attr="score")
assert "D" not in H
```

Check at load time: the number of rows against the number of edges (the difference is repeats and
self-loops), the node count against the node table, and the type of every identifier. Gene
identifiers read as numbers lose their leading zeros and some symbols turn into dates in
spreadsheets, so read identifier columns as text and keep one identifier system, mapping others
to it with a stated table.

## Weights: say what they mean

```python
# runs
import networkx as nx

# a distance: bigger is farther
D = nx.Graph()
D.add_weighted_edges_from([(1, 2, 1), (2, 5, 1), (1, 5, 5)], weight="distance")
assert nx.shortest_path(D, 1, 5, weight="distance") == [1, 2, 5]
assert nx.shortest_path_length(D, 1, 5, weight="distance") == 2

# a similarity: bigger is closer, so convert before any path or betweenness calculation
S = nx.Graph()
S.add_weighted_edges_from([(1, 2, 0.9), (2, 5, 0.8), (1, 5, 0.1)], weight="similarity")
for u, v, d in S.edges(data=True):
    d["distance"] = 1.0 - d["similarity"] + 1e-9     # a stated rule; the small term keeps every distance above zero
assert nx.shortest_path(S, 1, 5, weight="distance") == [1, 2, 5]
```

Validate the chosen attribute on every edge: present, numeric, finite, and for distances
strictly positive when you will use betweenness. A correlation can be negative; decide whether
negative links are removed, shown as a separate signed graph, or transformed, and do not feed
them to a shortest path. The rule `1 - similarity` is one choice among several (a negative log,
a rank transform); say which and test whether the answer depends on it.

## Read and write

Prefer plain text formats. Do not use pickle for graphs from other people, and note that the
old `read_gpickle`, `write_gpickle`, `nx.info` and `read_shp` functions no longer exist in
NetworkX 3.

| Format | Keeps | Watch for |
|---|---|---|
| Edge list or CSV | pairs, optional weight | no isolates, no node attributes, identifiers are text unless you convert them |
| GraphML | node and edge attributes of simple types, direction | node ids come back as strings; large files are slow; read only files you trust to be well-formed XML |
| GML | attributes, direction | strict about quoting and unusual characters in labels |
| Node-link JSON | everything JSON can hold, multigraph keys | the edge list key is `edges` from NetworkX 3.6 and `links` in older files; name it explicitly |
| Adjacency matrix (dense, sparse) | weights | parallel edges are summed, node order must be saved, zero weights vanish in sparse form |
| Matrix Market, Pajek, GEXF | topology and some attributes | check what an attribute becomes after a round trip |

```python
# runs
import json
import numpy as np
import networkx as nx

G = nx.MultiDiGraph()
G.add_edge("a", "b", key="assay1", weight=0.5)
G.add_edge("a", "b", key="assay2", weight=0.7)
G.add_node("lonely")

# node-link JSON keeps isolates and multigraph keys; name the edge key
data = nx.node_link_data(G, edges="edges")
text = json.dumps(data)
H = nx.node_link_graph(json.loads(text), edges="edges")
assert H.is_directed() and H.is_multigraph()
assert H.number_of_edges() == 2 and "lonely" in H

# a matrix sums parallel weights and forgets labels unless you keep the order yourself
S = nx.Graph()
S.add_weighted_edges_from([("x", "y", 2.0), ("y", "z", 3.0)])
nodes = list(S)
A = nx.to_numpy_array(S, nodelist=nodes, nonedge=np.nan)
S2 = nx.from_numpy_array(A, nodelist=nodes, create_using=type(S), nonedge=np.nan)
assert sorted(S2.edges(data="weight")) == sorted(S.edges(data="weight"))
```

After any conversion, compare node count, edge count, direction, isolates, node order and the
weight sum with the original. A conversion that ran without error has not shown that it kept
everything.

## Subgraphs and components

Report component sizes before choosing one. Say how many nodes and edges the largest component
holds and what the rest looks like, because path measures are undefined between components.

```python
# runs
import networkx as nx

G = nx.Graph([(1, 2), (2, 3), (4, 5)])
G.add_node(6)
sizes = sorted((len(c) for c in nx.connected_components(G)), reverse=True)
assert sizes == [3, 2, 1]
core = G.subgraph(max(nx.connected_components(G), key=len)).copy()   # copy: a subgraph is a view
assert core.number_of_nodes() == 3
```

For a directed graph use weak components (ignore direction) or strong components (mutually
reachable), and say which.

## Random seeds

Set a seed on every random generator and force-directed layout, and record it. A seed makes a
run repeatable; it does not make one run representative. Repeat with several seeds when the
result could depend on it (communities, layouts, random graphs).

## Related files

- `centrality-paths-and-communities.md` for what to compute next
- `../scripts/graph_audit.py` to check an edge list before loading it into an analysis
