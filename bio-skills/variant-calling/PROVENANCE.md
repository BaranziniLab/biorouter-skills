# Provenance and credits: Variant Calling

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `variant-calling` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: variant-calling at d91ed3d, as this item's README.md, clinical-interpretation/SKILL.md, clinical-interpretation/examples/clinical_filter.py and 39 more files | `README.md`, `clinical-interpretation/SKILL.md`, `clinical-interpretation/examples/clinical_filter.py`, `clinical-interpretation/usage-guide.md`, `deepvariant/SKILL.md`, `deepvariant/examples/run_deepvariant.sh`, `deepvariant/usage-guide.md`, `filtering-best-practices/SKILL.md`, `filtering-best-practices/examples/filter_variants.sh`, `filtering-best-practices/usage-guide.md`, `joint-calling/SKILL.md`, `joint-calling/examples/joint_calling_gatk.sh`, `joint-calling/usage-guide.md`, `structural-variant-calling/SKILL.md`, `structural-variant-calling/examples/call_svs.sh`, `structural-variant-calling/examples/svlen_sign_filter.py`, `structural-variant-calling/usage-guide.md`, `variant-calling-annotation/SKILL.md`, `variant-calling-annotation/examples/annotate_vcf.sh`, `variant-calling-annotation/usage-guide.md`, `variant-calling-consensus-sequences/SKILL.md`, `variant-calling-consensus-sequences/examples/generate_consensus.sh`, `variant-calling-consensus-sequences/usage-guide.md`, `variant-calling-gatk-workflow/SKILL.md`, `variant-calling-gatk-workflow/examples/joint_calling.sh`, `variant-calling-gatk-workflow/examples/single_sample.sh`, `variant-calling-gatk-workflow/usage-guide.md`, `variant-calling-germline-calling/SKILL.md`, `variant-calling-germline-calling/examples/call_variants.sh`, `variant-calling-germline-calling/usage-guide.md`, `variant-calling-normalization/SKILL.md`, `variant-calling-normalization/examples/normalize_vcf.sh`, `variant-calling-normalization/usage-guide.md`, `variant-calling-vcf-basics/SKILL.md`, `variant-calling-vcf-basics/examples/view_vcf.py`, `variant-calling-vcf-basics/usage-guide.md`, `variant-calling-vcf-manipulation/SKILL.md`, `variant-calling-vcf-manipulation/examples/compare_vcfs.sh`, `variant-calling-vcf-manipulation/usage-guide.md`, `variant-calling-vcf-statistics/SKILL.md`, `variant-calling-vcf-statistics/examples/vcf_stats.py`, `variant-calling-vcf-statistics/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/fastq-to-variants` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/fastq-to-variants at d91ed3d, as this item's variant-calling-pipeline/SKILL.md, variant-calling-pipeline/examples/bwa_bcftools_workflow.sh, variant-calling-pipeline/examples/bwa_gatk_workflow.sh and 1 more file | `variant-calling-pipeline/SKILL.md`, `variant-calling-pipeline/examples/bwa_bcftools_workflow.sh`, `variant-calling-pipeline/examples/bwa_gatk_workflow.sh`, `variant-calling-pipeline/usage-guide.md` |  |

Changes for Biorouter: Edited: vcf-statistics/SKILL.md. Line counts against the sources were last measured at 1.1.0 and are not restated here. Version 1.2.0: clinical-interpretation is merged into clinical-databases/acmg-classification (folder removed, row kept as superseded, name never reused); README and INDEX.md updated; pointers to it now name clinical-databases/acmg-classification; moved in: fastq-to-variants (from workflows, now variant-calling-pipeline); 8 component name(s) now carry the bundle name as a prefix. Version 1.2.1: deepvariant/SKILL.md, deepvariant/usage-guide.md and deepvariant/examples/run_deepvariant.sh hold the image tag in one DV_VERSION variable and tell the agent to check the current release before a real run. Version 1.3.0 adds the components variant-calling-somatic-variant-calling, variant-calling-repeat-expansions and variant-calling-regulatory-variant-effect, the last with a gate script that sends nothing and refuses a private chat or private variants.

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

### regulatory-variant-effect (`variant-calling-regulatory-variant-effect`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): the way a prediction is planned and read (tissue by ontology term, raw and quantile scores, stated limits) behind SKILL.md and the checks in scripts/variant_gate.py. Ideas only, no text or code taken: alphagenome_single_variant_analysis read as data at the pin on 2026-12-01 (the 13 files read for this component hold 29367 words); no text or code taken. 6 shared six-word runs with the component's files (1839 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.
Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): the recommended variant scorers and the batch scoring of a few variants, used as a method description only. Ideas only, no text or code taken: alphagenome_variant_impact_score read as data at the pin on 2026-12-01 (the 13 files read for this component hold 29367 words); no text or code taken. 6 shared six-word runs with the component's files (1839 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.

References: [AlphaGenome](https://deepmind.google/science/alphagenome/), by Google DeepMind: the model whose predictions this component plans and reads; its terms allow non-commercial use. Cite: Avsec Z and colleagues, Google DeepMind. AlphaGenome: advancing regulatory variant effect prediction with a unified DNA sequence model. bioRxiv (2025).

Files written for Biorouter in this component:

- `regulatory-variant-effect/scripts/variant_gate.py`: checks variants and the chat standing before any regulatory variant-effect request and prints the plan; it sends nothing, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `regulatory-variant-effect/scripts/test_variant_gate.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `regulatory-variant-effect/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

### repeat-expansions (`variant-calling-repeat-expansions`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

References: [ExpansionHunter](https://github.com/Illumina/ExpansionHunter), by Egor Dolzhenko and Illumina. Cite: Dolzhenko E, van Vugt JJFA, Shaw RJ and colleagues. Detection of long repeat expansions from PCR-free whole-genome sequence data. Genome Research 27, 1895-1903 (2017); [STRling](https://github.com/quinlan-lab/STRling), by Harriet Dashnow, Brent Pedersen, Aaron Quinlan and colleagues. Cite: Dashnow H, Pedersen BS, Hiatt L and colleagues. STRling: a k-mer counting approach that detects short tandem repeat expansions at known and novel loci. Genome Biology 23, 257 (2022); [TRGT](https://github.com/PacificBiosciences/trgt), by Pacific Biosciences.

### somatic-variant-calling (`variant-calling-somatic-variant-calling`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

References: [GATK Mutect2](https://gatk.broadinstitute.org/), by Broad Institute. Cite: Benjamin D, Sato T, Cibulskis K, Getz G, Stewart C, Lichtenstein L. Calling somatic SNVs and indels with Mutect2. bioRxiv (2019). doi:10.1101/861054; [Strelka2](https://github.com/Illumina/strelka), by Illumina and the Strelka2 authors. Cite: Kim S, Scheffler K, Halpern AL and colleagues. Strelka2: fast and accurate calling of germline and somatic variants. Nature Methods 15, 591-594 (2018); [DeepSomatic](https://github.com/google/deepsomatic), by Google LLC.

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

### variant-calling-annotation (`variant-calling-annotation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:variant-calling/variant-annotation`.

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

### variant-calling-pipeline (`variant-calling-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/fastq-to-variants`.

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

## Data and services

- [AlphaGenome API](https://deepmind.google/science/alphagenome/), a service by Google DeepMind. Terms: Not read in full: the service is for non-commercial use under its own terms and receives the variants sent to it; Biorouter uses it only from a public-tier chat on public variants. How it is used: run through the official client only after the checks of the regulatory-variant-effect component.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
