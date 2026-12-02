# Provenance and credits: Differential Expression

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `differential-expression` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: differential-expression at d91ed3d, as this item's README.md, batch-correction/SKILL.md, batch-correction/examples/batch_correction_workflow.R and 24 more files | `README.md`, `batch-correction/SKILL.md`, `batch-correction/examples/batch_correction_workflow.R`, `batch-correction/usage-guide.md`, `de-results/SKILL.md`, `de-results/examples/annotate_results.R`, `de-results/examples/export_excel.R`, `de-results/examples/filter_results.R`, `de-results/usage-guide.md`, `de-visualization/SKILL.md`, `de-visualization/examples/heatmap.R`, `de-visualization/examples/pca_plot.R`, `de-visualization/examples/volcano_plot.R`, `de-visualization/usage-guide.md`, `deseq2-basics/SKILL.md`, `deseq2-basics/examples/basic_workflow.R`, `deseq2-basics/examples/batch_correction.R`, `deseq2-basics/examples/multi_condition.R`, `deseq2-basics/usage-guide.md`, `edger-basics/SKILL.md`, `edger-basics/examples/basic_workflow.R`, `edger-basics/examples/batch_correction.R`, `edger-basics/examples/contrasts.R`, `edger-basics/usage-guide.md`, `timeseries-de/SKILL.md`, `timeseries-de/examples/timeseries_limma.R`, `timeseries-de/usage-guide.md` |  |
| [scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/pydeseq2` | commit `c21d13b3cc28`, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis | text: skills/pydeseq2 at c21d13b3 (its SKILL.md and four reference files), as the choices and cautions of this item's pydeseq2/SKILL.md and usage-guide.md, restated in new words | `pydeseq2/SKILL.md`, `pydeseq2/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/rnaseq-to-de` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/rnaseq-to-de at d91ed3d, as this item's differential-expression-pipeline/SKILL.md, differential-expression-pipeline/examples/salmon_deseq2_workflow.R, differential-expression-pipeline/examples/star_deseq2_workflow.sh and 1 more file | `differential-expression-pipeline/SKILL.md`, `differential-expression-pipeline/examples/salmon_deseq2_workflow.R`, `differential-expression-pipeline/examples/star_deseq2_workflow.sh`, `differential-expression-pipeline/usage-guide.md` |  |

Changes for Biorouter: At 1.1.0, pydeseq2/SKILL.md and pydeseq2/usage-guide.md were written for Biorouter. Line counts against the sources were last measured at 1.1.0 and are not restated here. Version 1.2.0: pydeseq2 is rewritten in Biorouter words from K-Dense-AI/scientific-agent-skills skills/pydeseq2 at c21d13b3 (MIT; its notice is added), resolves the likelihood-ratio-test statement (PyDESeq2 0.5.4 provides Wald tests only), and adds examples/pydeseq2_minimal.py, run on invented counts; de-results defers the FDR method choice to experimental-design/multiple-testing, de-visualization defers the volcano to data-visualization/volcano-and-ma-plots, and timeseries-de defers clustering to temporal-genomics/temporal-clustering; moved in: rnaseq-to-de (from workflows, now differential-expression-pipeline).

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### batch-correction (`differential-expression-batch-correction`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:differential-expression/batch-correction`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### de-results (`de-results`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:differential-expression/de-results`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### de-visualization (`de-visualization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:differential-expression/de-visualization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### deseq2-basics (`de-deseq2-basics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:differential-expression/deseq2-basics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### edger-basics (`de-edger-basics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:differential-expression/edger-basics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### pydeseq2 (`differential-expression-pydeseq2`)

Adapted from scientific-agent-skills by K-Dense Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills).

References: PyDESeq2, by Boris Muzellec, Maria Teleńczuk, Vincent Cabeli, Mathieu Andreux; Owkin. Cite: PyDESeq2: a python package for bulk RNA-seq differential expression analysis. Bioinformatics (2023); DESeq2, by Michael I. Love, Wolfgang Huber, Simon Anders. Cite: Moderated estimation of fold change and dispersion for RNA-seq data with DESeq2. Genome Biology 15, 550 (2014).

Files written for Biorouter in this component:

- `pydeseq2/examples/pydeseq2_minimal.py`: a script written for Biorouter on 2026-12-01 that simulates invented negative-binomial counts, then validates inputs, fits PyDESeq2 0.5.4, tests one contrast with the Wald test and shrinks the matching single coefficient; run on that invented data. In-house, Apache-2.0.

### timeseries-de (`differential-expression-timeseries-de`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:differential-expression/timeseries-de`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### differential-expression-pipeline (`differential-expression-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/rnaseq-to-de`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
