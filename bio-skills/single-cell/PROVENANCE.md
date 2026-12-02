# Provenance and credits: Single Cell

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `single-cell/README.md, single-cell/batch-integration, single-cell/cell-annotation, single-cell/cell-communication, single-cell/clustering, single-cell/cnv-inference, single-cell/data-io, single-cell/differential-abundance, single-cell/doublet-detection, single-cell/hashing-demultiplexing, single-cell/lineage-tracing, single-cell/markers-annotation, single-cell/metabolite-communication, single-cell/multimodal-integration, single-cell/preprocessing, single-cell/trajectory-inference` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: single-cell/README.md, single-cell/batch-integration, single-cell/cell-annotation, single-cell/cell-communication, single-cell/clustering, single-cell/cnv-inference, single-cell/data-io, single-cell/differential-abundance, single-cell/doublet-detection, single-cell/hashing-demultiplexing, single-cell/lineage-tracing, single-cell/markers-annotation, single-cell/metabolite-communication, single-cell/multimodal-integration, single-cell/preprocessing, single-cell/trajectory-inference at d91ed3d, as this item's README.md, batch-integration/SKILL.md, batch-integration/examples/harmony_integration.R and 56 more files | `README.md`, `batch-integration/SKILL.md`, `batch-integration/examples/harmony_integration.R`, `batch-integration/examples/harmony_integration.py`, `batch-integration/usage-guide.md`, `cell-annotation/SKILL.md`, `cell-annotation/examples/celltypist_annotation.py`, `cell-annotation/examples/singler_annotation.R`, `cell-annotation/usage-guide.md`, `cell-communication/SKILL.md`, `cell-communication/examples/cellchat_analysis.R`, `cell-communication/examples/liana_analysis.py`, `cell-communication/usage-guide.md`, `clustering/SKILL.md`, `clustering/examples/cluster_scanpy.py`, `clustering/examples/cluster_seurat.R`, `clustering/usage-guide.md`, `cnv-inference/SKILL.md`, `cnv-inference/examples/infercnv_malignant_calling.R`, `cnv-inference/usage-guide.md`, `data-io/SKILL.md`, `data-io/examples/load_10x_scanpy.py`, `data-io/examples/load_10x_seurat.R`, `data-io/usage-guide.md`, `differential-abundance/SKILL.md`, `differential-abundance/examples/milo_differential_abundance.R`, `differential-abundance/examples/sccoda_composition.py`, `differential-abundance/usage-guide.md`, `doublet-detection/SKILL.md`, `doublet-detection/examples/doubletfinder.R`, `doublet-detection/examples/scrublet_detection.py`, `doublet-detection/usage-guide.md`, `hashing-demultiplexing/SKILL.md`, `hashing-demultiplexing/examples/hashsolo_scanpy.py`, `hashing-demultiplexing/examples/htodemux_seurat.R`, `hashing-demultiplexing/usage-guide.md`, `lineage-tracing/SKILL.md`, `lineage-tracing/examples/cassiopeia_reconstruction.py`, `lineage-tracing/examples/cospar_dynamics.py`, `lineage-tracing/usage-guide.md`, `markers-annotation/SKILL.md`, `markers-annotation/examples/find_markers_scanpy.py`, `markers-annotation/examples/find_markers_seurat.R`, `markers-annotation/usage-guide.md`, `metabolite-communication/SKILL.md`, `metabolite-communication/examples/metabolite_communication.py`, `metabolite-communication/usage-guide.md`, `multimodal-integration/SKILL.md`, `multimodal-integration/examples/cite_seq_analysis.R`, `multimodal-integration/examples/cite_seq_analysis.py`, `multimodal-integration/usage-guide.md`, `preprocessing/SKILL.md`, `preprocessing/examples/preprocess_scanpy.py`, `preprocessing/examples/preprocess_seurat.R`, `preprocessing/usage-guide.md`, `trajectory-inference/SKILL.md`, `trajectory-inference/examples/monocle3_trajectory.R`, `trajectory-inference/examples/scvelo_velocity.py`, `trajectory-inference/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `machine-learning/atlas-mapping` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: machine-learning/atlas-mapping at d91ed3d, as this item's reference-mapping/SKILL.md, reference-mapping/usage-guide.md, reference-mapping/examples/scarches_annotation.py and 1 more files | `reference-mapping/SKILL.md`, `reference-mapping/usage-guide.md`, `reference-mapping/examples/scarches_annotation.py`, `reference-mapping/examples/ood_gating_demo.py` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/scrnaseq-pipeline` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/scrnaseq-pipeline at d91ed3d, as this item's single-cell-pipeline/SKILL.md, single-cell-pipeline/examples/scanpy_workflow.py, single-cell-pipeline/examples/seurat_workflow.R and 1 more file | `single-cell-pipeline/SKILL.md`, `single-cell-pipeline/examples/scanpy_workflow.py`, `single-cell-pipeline/examples/seurat_workflow.R`, `single-cell-pipeline/usage-guide.md` |  |

Changes for Biorouter: Edited: multimodal-integration/SKILL.md, multimodal-integration/usage-guide.md and preprocessing/SKILL.md. Line counts against the sources were last measured at 1.1.0 and are not restated here. Version 1.2.0 adds data-io/scripts/check_hdf5_input.py (129 lines, written for Biorouter) and a section pointing to it in README.md and in the SKILL.md of every component, reference-mapping and the moved-in single-cell-pipeline included; README.md no longer lists the removed single-cell ATAC and Perturb-seq components, their prompts or their install lines; and reference-mapping moved in from machine-learning/atlas-mapping (as single-cell-reference-mapping) with a scope section that states the split from cell-annotation. Also in 1.2.0: moved in: scrnaseq-pipeline (from workflows, now single-cell-pipeline). Version 1.3.0 adds the components single-cell-raw-to-counts and single-cell-pseudobulk-differential-state.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### batch-integration (`single-cell-batch-integration`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/batch-integration`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### cell-annotation (`single-cell-cell-annotation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/cell-annotation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### cell-communication (`single-cell-cell-communication`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/cell-communication`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### clustering (`single-cell-clustering`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/clustering`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### cnv-inference (`single-cell-cnv-inference`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/cnv-inference`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### data-io (`single-cell-data-io`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/data-io`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `data-io/scripts/check_hdf5_input.py`: a guard, written for Biorouter on 2026-12-01, that refuses an untrusted HDF5 file (.h5ad, .h5mu, .loom, 10x .h5) holding external links, external storage or virtual datasets before any reader opens it. In-house, Apache-2.0.

### differential-abundance (`single-cell-differential-abundance`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/differential-abundance`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### doublet-detection (`single-cell-doublet-detection`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/doublet-detection`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### hashing-demultiplexing (`single-cell-hashing-demultiplexing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/hashing-demultiplexing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### lineage-tracing (`single-cell-lineage-tracing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/lineage-tracing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### markers-annotation (`single-cell-markers-annotation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/markers-annotation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### metabolite-communication (`single-cell-metabolite-communication`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/metabolite-communication`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### multimodal-integration (`single-cell-multimodal-integration`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/multimodal-integration`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### perturb-seq (`single-cell-perturb-seq`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: merged into `crispr-screens/crispr-screens-perturb-seq-analysis`. Source path: `GPTomics/bioSkills:single-cell/perturb-seq`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### preprocessing (`single-cell-preprocessing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/preprocessing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### pseudobulk-differential-state (`single-cell-pseudobulk-differential-state`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

References: [Confronting false discoveries in single-cell differential expression](https://doi.org/10.1038/s41467-021-25960-2), by Jordan Squair, Gregoire Courtine and colleagues. Cite: Squair JW, Gautier M, Kathe C and colleagues. Nature Communications 12, 5692 (2021); [muscat](https://github.com/HelenaLC/muscat), by Helena Crowell, Mark Robinson and colleagues. Cite: Crowell HL, Soneson C, Germain PL and colleagues. muscat detects subpopulation-specific state transitions from multi-sample multi-condition single-cell transcriptomics data. Nature Communications 11, 6077 (2020).

### raw-to-counts (`single-cell-raw-to-counts`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

References: [STARsolo](https://github.com/alexdobin/STAR), by Alex Dobin and colleagues. Cite: Kaminow B, Yunusov D, Dobin A. STARsolo: accurate, fast and versatile mapping/quantification of single-cell and single-nucleus RNA-seq data. bioRxiv (2021). doi:10.1101/2021.05.05.442755; [alevin-fry](https://github.com/COMBINE-lab/alevin-fry), by Rob Patro and the COMBINE lab. Cite: He D, Zakeri M, Sarkar H, Soneson C, Srivastava A, Patro R. Alevin-fry unlocks rapid, accurate and memory-frugal quantification of single-cell RNA-seq data. Nature Methods 19, 316-322 (2022); [kb-python](https://github.com/pachterlab/kb_python), by Lior Pachter lab. Cite: Melsted P, Booeshaghi AS, Liu L and colleagues. Modular, efficient and constant-memory single-cell RNA-seq preprocessing. Nature Biotechnology 39, 813-818 (2021); [Cell Ranger](https://www.10xgenomics.com/support/software/cell-ranger), by 10x Genomics.

### reference-mapping (`single-cell-reference-mapping`)

Adapted from bioSkills by GPTomics (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:machine-learning/atlas-mapping`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### scatac-analysis (`single-cell-scatac-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: merged into `atac-seq/atac-seq-single-cell-atac`. Source path: `GPTomics/bioSkills:single-cell/scatac-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### single-cell-pipeline (`single-cell-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/scrnaseq-pipeline`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### trajectory-inference (`single-cell-trajectory-inference`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:single-cell/trajectory-inference`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
