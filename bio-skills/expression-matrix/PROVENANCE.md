# Provenance and credits: Expression Matrix

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `expression-matrix` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: expression-matrix at d91ed3d, as this item's README.md, counts-ingest/SKILL.md, counts-ingest/examples/load_counts.py and 13 more files | `README.md`, `counts-ingest/SKILL.md`, `counts-ingest/examples/load_counts.py`, `counts-ingest/usage-guide.md`, `gene-id-mapping/SKILL.md`, `gene-id-mapping/examples/map_gene_ids.py`, `gene-id-mapping/usage-guide.md`, `metadata-joins/SKILL.md`, `metadata-joins/examples/join_metadata.py`, `metadata-joins/usage-guide.md`, `normalization/SKILL.md`, `normalization/examples/normalization_workflow.py`, `normalization/usage-guide.md`, `sparse-handling/SKILL.md`, `sparse-handling/examples/sparse_operations.py`, `sparse-handling/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `rna-quantification/tximport-workflow` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: rna-quantification/tximport-workflow at d91ed3d, as this item's counts-ingest/references/tximport-workflow.md, counts-ingest/references/tximport-workflow-usage-guide.md, counts-ingest/examples/create_tx2gene.R and 1 more files | `counts-ingest/references/tximport-workflow.md`, `counts-ingest/references/tximport-workflow-usage-guide.md`, `counts-ingest/examples/create_tx2gene.R`, `counts-ingest/examples/tximport_deseq2.R` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `rna-quantification/count-matrix-qc` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: rna-quantification/count-matrix-qc at d91ed3d, as this item's normalization/references/count-matrix-qc.md, normalization/references/count-matrix-qc-usage-guide.md, normalization/examples/qc_analysis.py and 1 more files | `normalization/references/count-matrix-qc.md`, `normalization/references/count-matrix-qc-usage-guide.md`, `normalization/examples/qc_analysis.py`, `normalization/examples/qc_report.R` |  |
| [GenoMAS](https://github.com/Liu-Hy/GenoMAS): `Liu-Hy/GenoMAS`, `tools/preprocess.py, prompts/action_units/base` | commit `2d934e122f66`, taken 2026-12-02 | MIT; Copyright (c) 2025 Haoyang Liu, Yijiang Li, Haohan Wang | Haoyang Liu, Yijiang Li, Haohan Wang; people: Haoyang Liu, Yijiang Li, Haohan Wang | text: the preprocessing method of tools/preprocess.py and prompts/action_units/base (geo, tcga) at 2d934e12: the order of steps for a public series, the sample-characteristics survey and per-variable conversion, probe to gene mapping, the two-stage usability record, and the missing-value and bias limits, restated in new wording and, where the source default is unsafe, replaced (summing probe values on a log scale, mean imputation of covariates, a bias rule that needs both a small share and a small count); no code or prompt text is copied | `characteristics-to-covariates/SKILL.md`, `characteristics-to-covariates/usage-guide.md`, `probe-collapse/SKILL.md`, `probe-collapse/usage-guide.md`, `feasibility-gates/SKILL.md`, `feasibility-gates/usage-guide.md` |  |

How each source asks to be cited:

- [GenoMAS](https://github.com/Liu-Hy/GenoMAS): Liu H, Li Y, Wang H. GenoMAS: Guided Multi-Agent Programming for Scientific Discovery from Genomic Data. Findings of the Association for Computational Linguistics: EMNLP 2026. arXiv:2507.21035.

Changes for Biorouter: Packaging only: front matter rewritten for Biorouter. Version 1.2.0: counts-ingest takes in the rna-quantification tximport-workflow (references/tximport-workflow.md, examples/create_tx2gene.R and tximport_deseq2.R) and normalization takes in count-matrix-qc (references/count-matrix-qc.md, examples/qc_analysis.py and qc_report.R); both folded files are kept as written, and a scope paragraph in each SKILL.md is written for Biorouter. It also adds the immune-deconvolution component, written for Biorouter, and a row for it in README.md. Version 1.3.0 adds characteristics-to-covariates, probe-collapse and feasibility-gates, each written for Biorouter in new wording from the GenoMAS preprocessing method (Liu-Hy/GenoMAS at 2d934e12, MIT; its notice is added) with its own script, and three rows in README.md. Where the source default is unsafe the text says so and gives a safer rule. Version 1.3.1 adds a research-only scope line to feasibility-gates. Aligns the licence metadata of five bioSkills components with their MIT catalog records.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### counts-ingest (`expression-matrix-counts-ingest`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/counts-ingest`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills), [bioSkills](https://github.com/GPTomics/bioSkills).

### gene-id-mapping (`expression-matrix-gene-id-mapping`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/gene-id-mapping`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### immune-deconvolution (`expression-matrix-immune-deconvolution`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Medical Research Skills (AIpoch).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Medical Research Skills](https://github.com/aipoch/medical-research-skills), a skill by AIpoch (MIT): the scope of the guide (ssGSEA or GSVA immune scoring of bulk expression, sample alignment, gene-set overlap filtering, a rank-sum group comparison and a correlation view), from its ssgsea-immune-infiltration-analysis skill. Ideas only, no text or code taken: read at e12621d6a3bdc8ef2def65d467bcf0590cbf761a on 2026-12-01: the text, scripts, tests and gene-set data were not copied; the component and its scorer are written fresh for Biorouter. Version read: e12621d6a3bdc8ef2def65d467bcf0590cbf761a.

Files written for Biorouter in this component:

- `immune-deconvolution/examples/ssgsea_scores.py`: a small ssGSEA scorer with a per-cell-type rank-sum comparison and Benjamini-Hochberg control, written for Biorouter on 2026-12-01; it reads three tables and writes new files only. In-house, Apache-2.0.

### metadata-joins (`expression-matrix-metadata-joins`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/metadata-joins`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### normalization (`expression-matrix-normalization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/normalization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills), [bioSkills](https://github.com/GPTomics/bioSkills).

### sparse-handling (`expression-matrix-sparse-handling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:expression-matrix/sparse-handling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### characteristics-to-covariates (`expression-matrix-characteristics-to-covariates`)

Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [GenoMAS](https://github.com/Liu-Hy/GenoMAS).

Files written for Biorouter in this component:

- `characteristics-to-covariates/examples/characteristics_to_covariates.py`: a standard-library script, written for Biorouter on 2026-12-02, that surveys the characteristics rows of a GEO series matrix and converts chosen rows with a declarative rules file; unmatched values stay missing and are counted; it writes a new CSV only. In-house, Apache-2.0.

### probe-collapse (`expression-matrix-probe-collapse`)

Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [GenoMAS](https://github.com/Liu-Hy/GenoMAS).

References: Strategies for aggregating gene expression data: the collapseRows R function, by Jeremy A. Miller, Chaochao Cai, Peter Langfelder, Daniel H. Geschwind, Sunil M. Kurian, Jordan Salma and Steve Horvath. Cite: Miller JA et al. Strategies for aggregating gene expression data: the collapseRows R function. BMC Bioinformatics 12, 322 (2011).

Files written for Biorouter in this component:

- `probe-collapse/examples/probe_collapse.py`: a script, written for Biorouter on 2026-12-02, that collapses a probe-level table to genes by highest mean, median, mean or split-and-sum (linear scale only), drops no-gene and multi-gene probes by default, and writes a gene matrix, an audit table and a report into a new folder. In-house, Apache-2.0.

### feasibility-gates (`expression-matrix-feasibility-gates`)

Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [GenoMAS](https://github.com/Liu-Hy/GenoMAS).

Files written for Biorouter in this component:

- `feasibility-gates/examples/feasibility_gates.py`: a script, written for Biorouter on 2026-12-02, that applies the usability gates to one cohort's gene matrix and covariate table and writes a JSON ledger record with the thresholds used; exit codes 0, 3 and 2; unknown results fail. In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
