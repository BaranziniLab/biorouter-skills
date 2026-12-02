# Provenance and credits: ChIP Seq

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `chip-seq` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: chip-seq at d91ed3d, as this item's README.md, allele-specific-binding/SKILL.md, allele-specific-binding/examples/baalchip_workflow.R and 42 more files | `README.md`, `allele-specific-binding/SKILL.md`, `allele-specific-binding/examples/baalchip_workflow.R`, `allele-specific-binding/usage-guide.md`, `chip-deep-learning/SKILL.md`, `chip-deep-learning/examples/chrombpnet_variant_effect.py`, `chip-deep-learning/usage-guide.md`, `chipseq-qc/SKILL.md`, `chipseq-qc/examples/calculate_frip.sh`, `chipseq-qc/examples/chipseq_qc.py`, `chipseq-qc/examples/run_idr.sh`, `chipseq-qc/usage-guide.md`, `chipseq-visualization/SKILL.md`, `chipseq-visualization/examples/chipseeker_profile.R`, `chipseq-visualization/examples/deeptools_heatmap.sh`, `chipseq-visualization/usage-guide.md`, `chromatin-state-segmentation/SKILL.md`, `chromatin-state-segmentation/examples/chromhmm_pipeline.sh`, `chromatin-state-segmentation/usage-guide.md`, `cut-and-run-tag/SKILL.md`, `cut-and-run-tag/examples/cutandrun_pipeline.sh`, `cut-and-run-tag/usage-guide.md`, `differential-binding/SKILL.md`, `differential-binding/examples/csaw_windows_diff.R`, `differential-binding/examples/deseq2_from_counts.R`, `differential-binding/examples/diffbind_analysis.R`, `differential-binding/examples/pydeseq2_from_counts.py`, `differential-binding/usage-guide.md`, `motif-analysis/SKILL.md`, `motif-analysis/examples/motif_analysis.sh`, `motif-analysis/usage-guide.md`, `peak-annotation/SKILL.md`, `peak-annotation/examples/annotate_peaks.R`, `peak-annotation/examples/annotate_peaks.py`, `peak-annotation/usage-guide.md`, `peak-calling/SKILL.md`, `peak-calling/examples/macs3_peak_calling.sh`, `peak-calling/usage-guide.md`, `spike-in-normalization/SKILL.md`, `spike-in-normalization/examples/spikein_chiprx_diffbind.R`, `spike-in-normalization/usage-guide.md`, `super-enhancers/SKILL.md`, `super-enhancers/examples/analyze_super_enhancers.py`, `super-enhancers/examples/run_rose.sh`, `super-enhancers/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `atac-seq/deep-learning-atac` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: atac-seq/deep-learning-atac at d91ed3d, as this item's chip-deep-learning/references/atac-seq-models.md, chip-deep-learning/references/atac-seq-models-usage-guide.md, chip-deep-learning/examples/chrombpnet_pipeline.sh | `chip-deep-learning/references/atac-seq-models.md`, `chip-deep-learning/references/atac-seq-models-usage-guide.md`, `chip-deep-learning/examples/chrombpnet_pipeline.sh` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `atac-seq/allele-specific-accessibility` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: atac-seq/allele-specific-accessibility at d91ed3d, as this item's allele-specific-binding/references/allele-specific-accessibility.md, allele-specific-binding/references/allele-specific-accessibility-usage-guide.md, allele-specific-binding/examples/wasp_ase_pipeline.sh | `allele-specific-binding/references/allele-specific-accessibility.md`, `allele-specific-binding/references/allele-specific-accessibility-usage-guide.md`, `allele-specific-binding/examples/wasp_ase_pipeline.sh` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/chipseq-pipeline` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/chipseq-pipeline at d91ed3d, as this item's chip-seq-pipeline/SKILL.md, chip-seq-pipeline/examples/narrow_peak_workflow.sh, chip-seq-pipeline/examples/peak_annotation.R and 1 more file | `chip-seq-pipeline/SKILL.md`, `chip-seq-pipeline/examples/narrow_peak_workflow.sh`, `chip-seq-pipeline/examples/peak_annotation.R`, `chip-seq-pipeline/usage-guide.md` |  |

Changes for Biorouter: Edited: chip-deep-learning/SKILL.md, peak-calling/SKILL.md and super-enhancers/SKILL.md. Line counts against the sources were last measured at 1.1.0 and are not restated here. Version 1.2.0: chip-deep-learning takes in atac-seq/deep-learning-atac (references/atac-seq-models.md, examples/chrombpnet_pipeline.sh) and allele-specific-binding takes in atac-seq/allele-specific-accessibility (references/allele-specific-accessibility.md, examples/wasp_ase_pipeline.sh); both folded files are kept as written; references/rna-allele-specific-expression.md and the scope sections are written for Biorouter; moved in: chipseq-pipeline (from workflows, now chip-seq-pipeline). Version 1.2.1: peak-calling/SKILL.md, peak-calling/usage-guide.md and peak-calling/examples/macs3_peak_calling.sh lead with MACS3 (macs2 only to match an ENCODE-processed peak set; the script reads the caller from the MACS variable); the macs3 keyword was already in the row.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### allele-specific-binding (`chipseq-allele-specific-binding`)

Adapted from bioSkills by GPTomics (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/allele-specific-binding`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills), [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `allele-specific-binding/references/rna-allele-specific-expression.md`: the RNA-seq extension of the shared allele-specific component (WASP filter, DNA genotypes, overdispersed testing, imprinting, X-inactivation, RNA-editing and copy-number caveats), written for Biorouter on 2026-12-01. In-house, Apache-2.0.

### chip-deep-learning (`chipseq-chip-deep-learning`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/chip-deep-learning`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills), [bioSkills](https://github.com/GPTomics/bioSkills).

### chipseq-qc (`chipseq-qc`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/chipseq-qc`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### chipseq-visualization (`chipseq-visualization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/chipseq-visualization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### chromatin-state-segmentation (`chipseq-chromatin-state-segmentation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/chromatin-state-segmentation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### cut-and-run-tag (`chipseq-cut-and-run-tag`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/cut-and-run-tag`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### differential-binding (`chipseq-differential-binding`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/differential-binding`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### motif-analysis (`chipseq-motif-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/motif-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### peak-annotation (`chipseq-peak-annotation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/peak-annotation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### peak-calling (`chipseq-peak-calling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/peak-calling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### spike-in-normalization (`chipseq-spike-in-normalization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/spike-in-normalization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### super-enhancers (`chipseq-super-enhancers`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chip-seq/super-enhancers`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### chip-seq-pipeline (`chip-seq-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/chipseq-pipeline`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
