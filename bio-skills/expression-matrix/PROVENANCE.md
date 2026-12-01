# Provenance and credits: Expression Matrix

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `expression-matrix` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: expression-matrix at d91ed3d, as this item's README.md, counts-ingest/SKILL.md, counts-ingest/examples/load_counts.py and 13 more files | `README.md`, `counts-ingest/SKILL.md`, `counts-ingest/examples/load_counts.py`, `counts-ingest/usage-guide.md`, `gene-id-mapping/SKILL.md`, `gene-id-mapping/examples/map_gene_ids.py`, `gene-id-mapping/usage-guide.md`, `metadata-joins/SKILL.md`, `metadata-joins/examples/join_metadata.py`, `metadata-joins/usage-guide.md`, `normalization/SKILL.md`, `normalization/examples/normalization_workflow.py`, `normalization/usage-guide.md`, `sparse-handling/SKILL.md`, `sparse-handling/examples/sparse_operations.py`, `sparse-handling/usage-guide.md` |  |

Changes for Biorouter: Version 1.1.0 is packaging only: front matter rewritten for Biorouter. Version 1.2.0 adds the immune-deconvolution component, written for Biorouter, and a row for it in README.md; the five other components are unchanged apart from their version.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### counts-ingest (`expression-matrix-counts-ingest`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/counts-ingest`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### gene-id-mapping (`expression-matrix-gene-id-mapping`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/gene-id-mapping`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### metadata-joins (`expression-matrix-metadata-joins`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/metadata-joins`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### normalization (`expression-matrix-normalization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/normalization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### sparse-handling (`expression-matrix-sparse-handling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/sparse-handling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### immune-deconvolution (`expression-matrix-immune-deconvolution`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Medical Research Skills (AIpoch).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Medical Research Skills](https://github.com/aipoch/medical-research-skills), a skill by AIpoch (MIT): the scope of the guide (ssGSEA or GSVA immune scoring of bulk expression, sample alignment, gene-set overlap filtering, a rank-sum group comparison and a correlation view), from its ssgsea-immune-infiltration-analysis skill. Ideas only, no text or code taken: read at e12621d6a3bdc8ef2def65d467bcf0590cbf761a on 2026-12-01: the text, scripts, tests and gene-set data were not copied; the component and its scorer are written fresh for Biorouter. Version read: e12621d6a3bdc8ef2def65d467bcf0590cbf761a.

Files written for Biorouter in this component:

- `immune-deconvolution/examples/ssgsea_scores.py`: a small ssGSEA scorer with a per-cell-type rank-sum comparison and Benjamini-Hochberg control, written for Biorouter on 2026-12-01; it reads three tables and writes new files only. In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
