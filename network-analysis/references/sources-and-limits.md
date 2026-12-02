# Sources, versions and limits

## What was adapted and what was written here

| Part | Origin |
|---|---|
| Analysis contract wording, the weight-is-not-a-distance rule, graph class table, format and conversion cautions, node-link `edges` key, matrix round trips, sampled and approximate measures, backend dispatch caution, drawing guidance, generator list | adapted from the K-Dense NetworkX skill (Scientific Agent Skills, K-Dense Inc.), rewritten in Biorouter's words |
| Community stability method and script, the Leiden metric warning, null models, mixing check, degree-preserving ensembles and their reading | written for Biorouter |
| Network medicine guidance and `network_medicine.py` (random walk with restart, module test, proximity, leave-one-out check) | written for Biorouter from the published methods cited in `network-medicine.md` |
| Social network pointers, the dual-use review | written for Biorouter |
| `assets/example/` | invented by the Baranzini Lab for this skill; no row describes a real gene or person |

The upstream skill was read at commit `c21d13b3cc2894680229ba9959a53281acb9200e` of
K-Dense-AI/scientific-agent-skills (`skills/networkx/`, skill version 1.4, targeting NetworkX 3.7,
last reviewed upstream 2026-10-01). Its licence field reads "3-clause BSD license" and the
repository's licence is MIT; `LICENSE-UPSTREAM` keeps the notices.

## Tested here

- NetworkX 3.7, NumPy 2.5, SciPy 1.18, pandas 3.1 and Matplotlib 3.11 on Python 3.15, on invented
  data, with `python3 -I`. Run `python3 -W error -I tests/test_scripts.py` and
  `python3 -W error -I tests/test_snippets.py` from the skill folder.
- The scripts also ran with the network denied (macOS `sandbox-exec`).
- The Leiden metric warning was checked by removing `metric="modularity"` from the script and
  watching the test fail.

## Not verified

- No real network was analysed: the example is invented, so no biological claim is tested.
- Statistical behaviour on very large graphs, on dense graphs where swaps cannot reach their budget,
  and on directed multigraphs was not measured.
- NetworkX accelerated backends, Graphviz, pydot, LEDA, SQL and interactive tools (Plotly, PyVis,
  Cytoscape) were not run. Notes about them are cautions, not tested recipes.
- Database descriptions (STRING, BioGRID, IntAct, HuRI) are summaries of how each is generally described;
  confirm the current release notes and terms before relying on a detail.
- Package versions older than NetworkX 3.7 will lack `leiden_communities`; Louvain works from 3.4.
- The module and proximity scripts treat the network as undirected and unsigned. Directed or
  signed interaction networks need their own method.

## Related files

- `../PROVENANCE.md`
- `../LICENSE-UPSTREAM`
