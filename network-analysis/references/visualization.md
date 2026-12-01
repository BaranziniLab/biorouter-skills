# Drawing a network

Adapted in part from the K-Dense NetworkX skill (see `../PROVENANCE.md`). Blocks that start with
`# runs` use a non-interactive Matplotlib backend and are executed by `tests/test_snippets.py`.

A node-link diagram is a picture of a layout algorithm as much as of the data. Position, distance
and cluster shape come from the algorithm, so say which one and record the seed.

## Decide what the figure must show

- **Structure of a small graph (up to a few hundred nodes).** A force-directed or circular layout
  with labels for a few nodes.
- **Groups.** Colour by a stated partition and put the partition's source in the caption. If the
  layout was computed from the same edges, the groups will look separated whether or not they are
  meaningful, so a figure of communities found on the same graph is a display, not a test.
- **Large graphs.** A hairball shows nothing. Draw a subnetwork, a community graph (one node per
  community, edges weighted by links between them), a heat map of an ordered adjacency matrix, or a
  degree or path-length distribution instead.
- **Ranking.** A table or bar chart of the top nodes is clearer than node size on a hairball.

## A reproducible figure

```python
# runs
import matplotlib
matplotlib.use("Agg")                       # no window, safe on a server
import matplotlib.pyplot as plt
import networkx as nx

G = nx.planted_partition_graph(3, 15, 0.4, 0.03, seed=2)
comms = nx.community.louvain_communities(G, seed=2)
group = {n: i for i, c in enumerate(comms) for n in c}
pos = nx.spring_layout(G, seed=2)           # keep the seed; layouts change without one
fig, ax = plt.subplots(figsize=(6, 5))
nx.draw_networkx_edges(G, pos, ax=ax, alpha=0.3, width=0.6)
nx.draw_networkx_nodes(G, pos, ax=ax, node_size=[40 + 12 * G.degree(n) for n in G],
                       node_color=[group[n] for n in G], cmap="tab10", edgecolors="white", linewidths=0.5)
ax.set_axis_off()
fig.savefig("network.png", dpi=200, bbox_inches="tight")
plt.close(fig)
import os
assert os.path.getsize("network.png") > 1000
```

Use colour palettes that remain distinct in greyscale and for colour-blind readers, label only
what the reader needs, and give the size and colour legend a unit. Save the layout coordinates
beside the figure so it can be redrawn.

## Layouts

| Layout | Good for | Caution |
|---|---|---|
| `spring_layout` (force-directed) | general structure | position depends on the seed; distance is not a measurement |
| `kamada_kawai_layout` | small connected graphs | slow and needs a connected graph or care with distances |
| `circular_layout`, `shell_layout` | showing groups in rings, edge bundling | long edges cross the figure |
| `spectral_layout` | a fast first look | clusters can collapse onto each other |
| bipartite layouts | two node types | keep the two sets as given |

## Interactive and publication output

Interactive tools (Plotly, PyVis, Cytoscape, Gephi) are useful for exploration; export a static
figure with fixed positions for a paper. Do not paste a private network into a hosted viewer.
Vector output (PDF or SVG) keeps text sharp. For journal figure style, use `ggplot-visualization`
or `scientific-visual-communication` rather than redoing it here.

## Related files

- `centrality-paths-and-communities.md`
