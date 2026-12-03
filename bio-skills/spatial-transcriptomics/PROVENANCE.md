# Provenance and credits: Spatial Transcriptomics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `spatial-transcriptomics` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: spatial-transcriptomics at d91ed3d, as this item's README.md, high-resolution-binning/SKILL.md, high-resolution-binning/examples/bin_to_cell_logic.py and 31 more files | `README.md`, `high-resolution-binning/SKILL.md`, `high-resolution-binning/examples/bin_to_cell_logic.py`, `high-resolution-binning/usage-guide.md`, `image-analysis/SKILL.md`, `image-analysis/examples/extract_features.py`, `image-analysis/usage-guide.md`, `spatial-communication/SKILL.md`, `spatial-communication/examples/ligrec_analysis.py`, `spatial-communication/usage-guide.md`, `spatial-data-io/SKILL.md`, `spatial-data-io/examples/load_visium.py`, `spatial-data-io/usage-guide.md`, `spatial-deconvolution/SKILL.md`, `spatial-deconvolution/examples/deconvolve_spatial.py`, `spatial-deconvolution/usage-guide.md`, `spatial-domains/SKILL.md`, `spatial-domains/examples/detect_domains.py`, `spatial-domains/usage-guide.md`, `spatial-multiomics/SKILL.md`, `spatial-multiomics/examples/integrate_multiomics.py`, `spatial-multiomics/usage-guide.md`, `spatial-neighbors/SKILL.md`, `spatial-neighbors/examples/build_spatial_graph.py`, `spatial-neighbors/usage-guide.md`, `spatial-preprocessing/SKILL.md`, `spatial-preprocessing/examples/preprocess_spatial.py`, `spatial-preprocessing/usage-guide.md`, `spatial-statistics/SKILL.md`, `spatial-statistics/examples/spatial_autocorr.py`, `spatial-statistics/usage-guide.md`, `spatial-visualization/SKILL.md`, `spatial-visualization/examples/spatial_plot.py`, `spatial-visualization/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/spatial-pipeline` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/spatial-pipeline at d91ed3d, as this item's spatial-transcriptomics-pipeline/SKILL.md, spatial-transcriptomics-pipeline/examples/visium_workflow.py and spatial-transcriptomics-pipeline/usage-guide.md | `spatial-transcriptomics-pipeline/SKILL.md`, `spatial-transcriptomics-pipeline/examples/visium_workflow.py`, `spatial-transcriptomics-pipeline/usage-guide.md` |  |
| [SpatialAgent](https://github.com/Genentech/SpatialAgent): `Genentech/SpatialAgent`, `spatialagent/skill/panel_design.md, spatialagent/skill/mapping_validation.md` | commit `521ea0374451`, taken 2026-12-01 | MIT; Copyright (c) 2025 Genentech, Inc. | Genentech, Inc.; people: Hanchen Wang, Yichun He, Coelho Paula, Matthew Bucci, Abbas Nazir | text: the outline of the SpatialAgent panel design guide (exact size, per-type allocation, several marker sources, a per-gene reason, coverage and error tables) and of its mapping validation guide (step order, troubleshooting table, checklist idea), rewritten in new wording, with the corrections its reviews required, as this item's panel-design/SKILL.md, panel-design/usage-guide.md, reference-mapping-imputation/SKILL.md and reference-mapping-imputation/usage-guide.md; no code is copied | `panel-design/SKILL.md`, `panel-design/usage-guide.md`, `reference-mapping-imputation/SKILL.md`, `reference-mapping-imputation/usage-guide.md` |  |

Changes for Biorouter: Edited: spatial-domains/SKILL.md. Of 2573 lines taken from its sources, 2573 are kept unchanged and 0 changed; 1 lines are written for Biorouter. Version 1.3.0 adds two components written for Biorouter after the SpatialAgent guides. panel-design plans a targeted imaging panel (intake, matched reference first, allocation by separability, constraints pass, recovery against random panels, provenance audit) with scripts/panel_audit.py, scripts/panel_recovery.py and scripts/self_test.py. reference-mapping-imputation maps a single-cell reference onto imaging data and judges it on genes held out before training, with scripts/split_genes.py, scripts/score_heldout.py, scripts/estimate_cost.py and scripts/self_test.py. Their thresholds are not carried over from the source and their tool names are replaced by Biorouter scripts. The scripts and invented examples are written for Biorouter.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### high-resolution-binning (`spatial-transcriptomics-high-resolution-binning`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/high-resolution-binning`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### image-analysis (`spatial-transcriptomics-image-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/image-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-communication (`spatial-transcriptomics-spatial-communication`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-communication`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-data-io (`spatial-transcriptomics-spatial-data-io`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-data-io`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-deconvolution (`spatial-transcriptomics-spatial-deconvolution`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-deconvolution`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-domains (`spatial-transcriptomics-spatial-domains`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-domains`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-multiomics (`spatial-transcriptomics-spatial-multiomics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-multiomics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-neighbors (`spatial-transcriptomics-spatial-neighbors`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-neighbors`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-preprocessing (`spatial-transcriptomics-spatial-preprocessing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-preprocessing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-proteomics (`spatial-transcriptomics-spatial-proteomics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `imaging-mass-cytometry/imaging-mass-cytometry-spatial-proteomics`. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-proteomics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-statistics (`spatial-transcriptomics-spatial-statistics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-statistics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-visualization (`spatial-transcriptomics-spatial-visualization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:spatial-transcriptomics/spatial-visualization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spatial-transcriptomics-pipeline (`spatial-transcriptomics-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/spatial-pipeline`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### panel-design (`spatial-transcriptomics-panel-design`)

Adapted from SpatialAgent by Genentech, Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [SpatialAgent](https://github.com/Genentech/SpatialAgent).

References: geneBasis: an iterative approach for unsupervised selection of targeted gene panels from scRNA-seq, by Alsu Missarova and colleagues. Cite: Missarova et al. 2021, Genome Biology; PERSIST: gene panel selection for single-cell transcriptomics, by Ian Covert and colleagues. Cite: Covert et al. 2023, Nature Communications; SpaPROS: spatial gene panel selection, by Kuemmerle and colleagues. Cite: Kuemmerle et al. 2024, Nature Methods; NS-Forest: marker gene selection, by Brian Aevermann and colleagues. Cite: Aevermann et al. 2021, Genome Research.

Files written for Biorouter in this component:

- `panel-design/scripts/panel_audit.py`: an audit, written for Biorouter on 2026-12-01, that fails a panel table whose size is not N, whose symbols repeat, whose categories are short, or whose reasons name a source or a validation that no column holds. In-house, Apache-2.0.
- `panel-design/scripts/panel_recovery.py`: a nearest-centroid recovery check, written for Biorouter on 2026-12-01, that scores a panel on held-out reference cells against random panels of the same size. In-house, Apache-2.0.
- `panel-design/scripts/self_test.py`: a self-test of both scripts on invented data, written for Biorouter on 2026-12-01. In-house, Apache-2.0.
- `panel-design/examples/invented_panel.csv`: an invented twelve-gene panel table. In-house, Apache-2.0.
- `panel-design/examples/invented_categories.txt`: the cell categories of the invented panel. In-house, Apache-2.0.

### reference-mapping-imputation (`spatial-transcriptomics-reference-mapping-imputation`)

Adapted from SpatialAgent by Genentech, Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [SpatialAgent](https://github.com/Genentech/SpatialAgent).

References: Deep learning and alignment of spatially resolved single-cell transcriptomes with Tangram, by Tommaso Biancalani and colleagues. Cite: Biancalani et al. 2021, Nature Methods 18; Benchmarking spatial and single-cell transcriptomics integration methods for transcript distribution prediction and cell type deconvolution, by Bin Li and colleagues. Cite: Li et al. 2022, Nature Methods 19.

Files written for Biorouter in this component:

- `reference-mapping-imputation/scripts/split_genes.py`: a gene splitter, written for Biorouter on 2026-12-01, that holds genes out before any training, stratified by sparsity and marker status, and refuses a held-out set that is too small. In-house, Apache-2.0.
- `reference-mapping-imputation/scripts/score_heldout.py`: a scorer, written for Biorouter on 2026-12-01, that compares predicted and measured expression on held-out genes only, against an optional cluster-mean baseline. In-house, Apache-2.0.
- `reference-mapping-imputation/scripts/estimate_cost.py`: an estimator, written for Biorouter on 2026-12-01, of the memory and disk a mapping, projection or cross-validation needs. In-house, Apache-2.0.
- `reference-mapping-imputation/scripts/self_test.py`: a self-test of the three scripts on invented data, written for Biorouter on 2026-12-01. In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
