# Provenance and credits: Differential Expression

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `differential-expression` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: differential-expression at d91ed3d, as this item's README.md, batch-correction/SKILL.md, batch-correction/examples/batch_correction_workflow.R and 24 more files | `README.md`, `batch-correction/SKILL.md`, `batch-correction/examples/batch_correction_workflow.R`, `batch-correction/usage-guide.md`, `de-results/SKILL.md`, `de-results/examples/annotate_results.R`, `de-results/examples/export_excel.R`, `de-results/examples/filter_results.R`, `de-results/usage-guide.md`, `de-visualization/SKILL.md`, `de-visualization/examples/heatmap.R`, `de-visualization/examples/pca_plot.R`, `de-visualization/examples/volcano_plot.R`, `de-visualization/usage-guide.md`, `deseq2-basics/SKILL.md`, `deseq2-basics/examples/basic_workflow.R`, `deseq2-basics/examples/batch_correction.R`, `deseq2-basics/examples/multi_condition.R`, `deseq2-basics/usage-guide.md`, `edger-basics/SKILL.md`, `edger-basics/examples/basic_workflow.R`, `edger-basics/examples/batch_correction.R`, `edger-basics/examples/contrasts.R`, `edger-basics/usage-guide.md`, `timeseries-de/SKILL.md`, `timeseries-de/examples/timeseries_limma.R`, `timeseries-de/usage-guide.md` |  |
| [scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/pydeseq2` | commit `c21d13b3cc28`, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis | text: skills/pydeseq2 at c21d13b3 (its SKILL.md and four reference files), as the choices and cautions of this item's pydeseq2/SKILL.md and usage-guide.md, restated in new words | `pydeseq2/SKILL.md`, `pydeseq2/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/rnaseq-to-de` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/rnaseq-to-de at d91ed3d, as this item's differential-expression-pipeline/SKILL.md, differential-expression-pipeline/examples/salmon_deseq2_workflow.R, differential-expression-pipeline/examples/star_deseq2_workflow.sh and 1 more file | `differential-expression-pipeline/SKILL.md`, `differential-expression-pipeline/examples/salmon_deseq2_workflow.R`, `differential-expression-pipeline/examples/star_deseq2_workflow.sh`, `differential-expression-pipeline/usage-guide.md` |  |
| [GenoMAS](https://github.com/Liu-Hy/GenoMAS): `Liu-Hy/GenoMAS`, `tools/preprocess.py, prompts/action_units/base` | commit `2d934e122f66`, taken 2026-12-02 | MIT; Copyright (c) 2025 Haoyang Liu, Yijiang Li, Haohan Wang | Haoyang Liu, Yijiang Li, Haohan Wang; people: Haoyang Liu, Yijiang Li, Haohan Wang | text: the cohort-by-cohort flow of the GenoMAS preprocessing and statistician action units at 2d934e12 (gate each cohort, link trait and covariates, analyze, use passing cohorts; the two-step prediction of a missing covariate), as the framing of this item's processed-matrix-limma and expression-meta-analysis; the limma test and the pooling statistics are standard methods written for Biorouter, and no code or prompt text is copied | `processed-matrix-limma/SKILL.md`, `processed-matrix-limma/usage-guide.md`, `expression-meta-analysis/SKILL.md`, `expression-meta-analysis/usage-guide.md` |  |

How each source asks to be cited:

- [GenoMAS](https://github.com/Liu-Hy/GenoMAS): Liu H, Li Y, Wang H. GenoMAS: Guided Multi-Agent Programming for Scientific Discovery from Genomic Data. Findings of the Association for Computational Linguistics: EMNLP 2026. arXiv:2507.21035.

Changes for Biorouter: At 1.1.0, pydeseq2/SKILL.md and pydeseq2/usage-guide.md were written for Biorouter. Line counts against the sources were last measured at 1.1.0 and are not restated here. Version 1.2.0: pydeseq2 is rewritten in Biorouter words from K-Dense-AI/scientific-agent-skills skills/pydeseq2 at c21d13b3 (MIT; its notice is added), resolves the likelihood-ratio-test statement (PyDESeq2 0.5.4 provides Wald tests only), and adds examples/pydeseq2_minimal.py, run on invented counts; de-results defers the FDR method choice to experimental-design/multiple-testing, de-visualization defers the volcano to data-visualization/volcano-and-ma-plots, and timeseries-de defers clustering to temporal-genomics/temporal-clustering; moved in: rnaseq-to-de (from workflows, now differential-expression-pipeline). Version 1.3.0 adds processed-matrix-limma and expression-meta-analysis, written for Biorouter (the cohort flow is framed after the GenoMAS preprocessing and statistician action units, Liu-Hy/GenoMAS at 2d934e12, MIT; its notice is added), each with a script, and two rows in README.md. Version 1.3.1 adds a research-only scope line to expression-meta-analysis.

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

### processed-matrix-limma (`differential-expression-processed-matrix-limma`)

Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [GenoMAS](https://github.com/Liu-Hy/GenoMAS).

References: Linear models and empirical Bayes methods for assessing differential expression in microarray experiments, by Gordon K. Smyth. Cite: Smyth GK. Linear models and empirical Bayes methods for assessing differential expression in microarray experiments. Statistical Applications in Genetics and Molecular Biology 3, Article 3 (2004); limma powers differential expression analyses for RNA-sequencing and microarray studies, by Matthew E. Ritchie and colleagues. Cite: Ritchie ME et al. limma powers differential expression analyses for RNA-sequencing and microarray studies. Nucleic Acids Research 43, e47 (2015).

Files written for Biorouter in this component:

- `processed-matrix-limma/examples/processed_limma.R`: an R script, written for Biorouter on 2026-12-02, that tests a processed log-scale matrix for a trait with limma (variance trend, robust fit), stops on a linear-looking matrix, and writes logFC, moderated SE and adjusted p-values to a new CSV. In-house, Apache-2.0.

### expression-meta-analysis (`differential-expression-expression-meta-analysis`)

Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [GenoMAS](https://github.com/Liu-Hy/GenoMAS).

References: Meta-analysis in clinical trials, by Rebecca DerSimonian and Nan Laird. Cite: DerSimonian R, Laird N. Meta-analysis in clinical trials. Controlled Clinical Trials 7, 177-188 (1986); Quantifying heterogeneity in a meta-analysis, by Julian P. T. Higgins and Simon G. Thompson. Cite: Higgins JPT, Thompson SG. Quantifying heterogeneity in a meta-analysis. Statistics in Medicine 21, 1539-1558 (2002); A refined method for the meta-analysis of controlled clinical trials with binary outcome, by Joachim Hartung and Guido Knapp. Cite: Hartung J, Knapp G. A refined method for the meta-analysis of controlled clinical trials with binary outcome. Statistics in Medicine 20, 3875-3889 (2001); The Hartung-Knapp-Sidik-Jonkman method for random effects meta-analysis is straightforward and considerably outperforms the standard DerSimonian-Laird method, by Joanna IntHout, John P. A. Ioannidis and George F. Borm. Cite: IntHout J, Ioannidis JPA, Borm GF. The Hartung-Knapp-Sidik-Jonkman method for random effects meta-analysis is straightforward and considerably outperforms the standard DerSimonian-Laird method. BMC Medical Research Methodology 14, 25 (2014).

Files written for Biorouter in this component:

- `expression-meta-analysis/examples/meta_combine.py`: a script, written for Biorouter on 2026-12-02, that pools per-cohort logFC and SE tables by fixed-effect and DerSimonian-Laird random-effects inverse variance with Cochran Q, I-squared, Knapp-Hartung p, sign agreement and leave-one-out, and writes a new CSV. In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
