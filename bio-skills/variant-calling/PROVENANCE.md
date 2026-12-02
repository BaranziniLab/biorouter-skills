# Provenance and credits: Variant Calling

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `variant-calling` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: variant-calling at d91ed3d, as this item's README.md, clinical-interpretation/SKILL.md, clinical-interpretation/examples/clinical_filter.py and 39 more files | `README.md`, `clinical-interpretation/SKILL.md`, `clinical-interpretation/examples/clinical_filter.py`, `clinical-interpretation/usage-guide.md`, `deepvariant/SKILL.md`, `deepvariant/examples/run_deepvariant.sh`, `deepvariant/usage-guide.md`, `filtering-best-practices/SKILL.md`, `filtering-best-practices/examples/filter_variants.sh`, `filtering-best-practices/usage-guide.md`, `joint-calling/SKILL.md`, `joint-calling/examples/joint_calling_gatk.sh`, `joint-calling/usage-guide.md`, `structural-variant-calling/SKILL.md`, `structural-variant-calling/examples/call_svs.sh`, `structural-variant-calling/examples/svlen_sign_filter.py`, `structural-variant-calling/usage-guide.md`, `variant-calling-annotation/SKILL.md`, `variant-calling-annotation/examples/annotate_vcf.sh`, `variant-calling-annotation/usage-guide.md`, `variant-calling-consensus-sequences/SKILL.md`, `variant-calling-consensus-sequences/examples/generate_consensus.sh`, `variant-calling-consensus-sequences/usage-guide.md`, `variant-calling-gatk-workflow/SKILL.md`, `variant-calling-gatk-workflow/examples/joint_calling.sh`, `variant-calling-gatk-workflow/examples/single_sample.sh`, `variant-calling-gatk-workflow/usage-guide.md`, `variant-calling-germline-calling/SKILL.md`, `variant-calling-germline-calling/examples/call_variants.sh`, `variant-calling-germline-calling/usage-guide.md`, `variant-calling-normalization/SKILL.md`, `variant-calling-normalization/examples/normalize_vcf.sh`, `variant-calling-normalization/usage-guide.md`, `variant-calling-vcf-basics/SKILL.md`, `variant-calling-vcf-basics/examples/view_vcf.py`, `variant-calling-vcf-basics/usage-guide.md`, `variant-calling-vcf-manipulation/SKILL.md`, `variant-calling-vcf-manipulation/examples/compare_vcfs.sh`, `variant-calling-vcf-manipulation/usage-guide.md`, `variant-calling-vcf-statistics/SKILL.md`, `variant-calling-vcf-statistics/examples/vcf_stats.py`, `variant-calling-vcf-statistics/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/fastq-to-variants` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/fastq-to-variants at d91ed3d, as this item's variant-calling-pipeline/SKILL.md, variant-calling-pipeline/examples/bwa_bcftools_workflow.sh, variant-calling-pipeline/examples/bwa_gatk_workflow.sh and 1 more file | `variant-calling-pipeline/SKILL.md`, `variant-calling-pipeline/examples/bwa_bcftools_workflow.sh`, `variant-calling-pipeline/examples/bwa_gatk_workflow.sh`, `variant-calling-pipeline/usage-guide.md` |  |

Changes for Biorouter: Edited: vcf-statistics/SKILL.md. Line counts against the sources were last measured at 1.1.0 and are not restated here. Version 1.2.0: clinical-interpretation is merged into clinical-databases/acmg-classification (folder removed, row kept as superseded, name never reused); README and INDEX.md updated; pointers to it now name clinical-databases/acmg-classification; moved in: fastq-to-variants (from workflows, now variant-calling-pipeline); 8 component name(s) now carry the bundle name as a prefix. Version 1.2.1: deepvariant/SKILL.md, deepvariant/usage-guide.md and deepvariant/examples/run_deepvariant.sh hold the image tag in one DV_VERSION variable and tell the agent to check the current release before a real run.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### clinical-interpretation (`variant-calling-clinical-interpretation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `clinical-databases/clinical-databases-acmg-classification`. Source path: `GPTomics/bioSkills:variant-calling/clinical-interpretation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### consensus-sequences (`consensus-sequences`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `variant-calling/variant-calling-consensus-sequences`. Source path: `GPTomics/bioSkills:variant-calling/consensus-sequences`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### deepvariant (`variant-calling-deepvariant`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/deepvariant`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### filtering-best-practices (`variant-calling-filtering-best-practices`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/filtering-best-practices`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### gatk-variant-calling (`gatk-variant-calling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `variant-calling/variant-calling-gatk-workflow`. Source path: `GPTomics/bioSkills:variant-calling/gatk-variant-calling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### joint-calling (`variant-calling-joint-calling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/joint-calling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### structural-variant-calling (`variant-calling-structural-variant-calling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/structural-variant-calling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-annotation (`variant-annotation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `variant-calling/variant-calling-annotation`. Source path: `GPTomics/bioSkills:variant-calling/variant-annotation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling (`variant-calling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: merged into `variant-calling/variant-calling-germline-calling`. Source path: `GPTomics/bioSkills:variant-calling/variant-calling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-normalization (`variant-normalization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `variant-calling/variant-calling-normalization`. Source path: `GPTomics/bioSkills:variant-calling/variant-normalization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### vcf-basics (`vcf-basics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `variant-calling/variant-calling-vcf-basics`. Source path: `GPTomics/bioSkills:variant-calling/vcf-basics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### vcf-manipulation (`vcf-manipulation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `variant-calling/variant-calling-vcf-manipulation`. Source path: `GPTomics/bioSkills:variant-calling/vcf-manipulation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### vcf-statistics (`vcf-statistics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `variant-calling/variant-calling-vcf-statistics`. Source path: `GPTomics/bioSkills:variant-calling/vcf-statistics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling-consensus-sequences (`variant-calling-consensus-sequences`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/consensus-sequences`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling-gatk-workflow (`variant-calling-gatk-workflow`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/gatk-variant-calling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling-annotation (`variant-calling-annotation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/variant-annotation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling-germline-calling (`variant-calling-germline-calling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/variant-calling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling-normalization (`variant-calling-normalization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/variant-normalization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling-vcf-basics (`variant-calling-vcf-basics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/vcf-basics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling-vcf-manipulation (`variant-calling-vcf-manipulation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/vcf-manipulation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling-vcf-statistics (`variant-calling-vcf-statistics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/vcf-statistics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-calling-pipeline (`variant-calling-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/fastq-to-variants`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
