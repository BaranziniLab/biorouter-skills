# Provenance and credits: Epitranscriptomics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `epitranscriptomics` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: epitranscriptomics at d91ed3d, as this item's README.md, m6a-differential/SKILL.md, m6a-differential/examples/differential_m6a.R and 16 more files | `README.md`, `m6a-differential/SKILL.md`, `m6a-differential/examples/differential_m6a.R`, `m6a-differential/usage-guide.md`, `m6a-peak-calling/SKILL.md`, `m6a-peak-calling/examples/exomepeak2_peaks.R`, `m6a-peak-calling/examples/macs3_peaks.sh`, `m6a-peak-calling/usage-guide.md`, `m6anet-analysis/SKILL.md`, `m6anet-analysis/examples/m6anet_workflow.py`, `m6anet-analysis/usage-guide.md`, `merip-preprocessing/SKILL.md`, `merip-preprocessing/examples/align_merip.sh`, `merip-preprocessing/examples/merip_qc.py`, `merip-preprocessing/usage-guide.md`, `modification-visualization/SKILL.md`, `modification-visualization/examples/deeptools_metagene.sh`, `modification-visualization/examples/guitar_metagene.R`, `modification-visualization/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `clip-seq/m6a-clip` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: clip-seq/m6a-clip at d91ed3d, as this item's m6a-clip/SKILL.md, m6a-clip/usage-guide.md, m6a-clip/examples/run_miclip2.sh | `m6a-clip/SKILL.md`, `m6a-clip/usage-guide.md`, `m6a-clip/examples/run_miclip2.sh` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/merip-pipeline` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/merip-pipeline at d91ed3d, as this item's epitranscriptomics-pipeline/SKILL.md, epitranscriptomics-pipeline/examples/merip_full_pipeline.sh and epitranscriptomics-pipeline/usage-guide.md | `epitranscriptomics-pipeline/SKILL.md`, `epitranscriptomics-pipeline/examples/merip_full_pipeline.sh`, `epitranscriptomics-pipeline/usage-guide.md` |  |

Changes for Biorouter: Edited: modification-visualization/SKILL.md and modification-visualization/usage-guide.md. Line counts against the sources were last measured at 1.1.0 and are not restated here. Version 1.2.0 edits m6a-peak-calling/SKILL.md and m6a-peak-calling/usage-guide.md to name the shipped clip-seq/clip-peak-calling and epitranscriptomics/m6a-clip components, and m6a-clip moved in from clip-seq (as epitranscriptomics-m6a-clip) with a scope section that records the boundary to m6a-peak-calling, m6a-differential, m6anet-analysis and the clip-seq bundle. Also in 1.2.0: moved in: merip-pipeline (from workflows, now epitranscriptomics-pipeline). Version 1.2.1: m6a-differential/SKILL.md, m6a-differential/usage-guide.md and m6a-differential/examples/differential_m6a.R (rewritten, with a self test on invented counts) make featureCounts on one merged peak set with a DESeq2 condition-by-fraction interaction the primary differential route and mark exomePeak2 as legacy (deprecated in Bioconductor 3.19, removed in 3.20); epitranscriptomics-pipeline/SKILL.md, its usage-guide.md and examples/merip_full_pipeline.sh follow (the former workflows/merip-pipeline now points here). m6a-peak-calling/SKILL.md, usage-guide.md and examples/exomepeak2_peaks.R make MACS3 broad plus MeTPeak the primary route and mark exomePeak2 as legacy; m6a-clip, merip-preprocessing and the bundle README stop naming exomePeak2 as the default. Version 1.3.0 adds the rna-editing-and-nanopore-modifications component written for Biorouter, a README table row and example prompt, and raises metadata.version in the other SKILL.md files.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### m6a-differential (`epitranscriptomics-m6a-differential`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:epitranscriptomics/m6a-differential`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### m6a-peak-calling (`epitranscriptomics-m6a-peak-calling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:epitranscriptomics/m6a-peak-calling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### m6anet-analysis (`epitranscriptomics-m6anet-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:epitranscriptomics/m6anet-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### merip-preprocessing (`epitranscriptomics-merip-preprocessing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:epitranscriptomics/merip-preprocessing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### modification-visualization (`epitranscriptomics-modification-visualization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:epitranscriptomics/modification-visualization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### m6a-clip (`epitranscriptomics-m6a-clip`)

Adapted from bioSkills by GPTomics (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:clip-seq/m6a-clip`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### epitranscriptomics-pipeline (`epitranscriptomics-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/merip-pipeline`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### rna-editing-and-nanopore-modifications (`epitranscriptomics-rna-editing-and-nanopore-modifications`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

Files written for Biorouter in this component:

- `rna-editing-and-nanopore-modifications/SKILL.md`: written for Biorouter on 2026-12-01: A-to-I editing calling and non-m6A nanopore modification rules, controls and validation. In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
