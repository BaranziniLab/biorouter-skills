# Provenance and credits: Workflow Management

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT) and 3 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflow-management` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text, data: workflow-management at d91ed3d, as this item's README.md, cwl-workflows/SKILL.md, cwl-workflows/examples/rnaseq.cwl and 15 more files | `README.md`, `cwl-workflows/SKILL.md`, `cwl-workflows/examples/rnaseq.cwl`, `cwl-workflows/usage-guide.md`, `nextflow-pipelines/SKILL.md`, `nextflow-pipelines/examples/rnaseq.nf`, `nextflow-pipelines/usage-guide.md`, `nf-core-pipelines/SKILL.md`, `nf-core-pipelines/examples/run_nf_core.sh`, `nf-core-pipelines/examples/samplesheet.csv`, `nf-core-pipelines/usage-guide.md`, `snakemake-workflows/SKILL.md`, `snakemake-workflows/examples/rnaseq_snakefile`, `snakemake-workflows/examples/scripts/run_deseq2.R`, `snakemake-workflows/usage-guide.md`, `wdl-workflows/SKILL.md`, `wdl-workflows/examples/rnaseq.wdl`, `wdl-workflows/usage-guide.md` |  |
| [llm-r-skills](https://github.com/jsperger/llm-r-skills): `jsperger/llm-r-skills`, `skills/targets-pipelines` | commit `7a10126fafd6`, taken 2026-11-22 | MIT; Copyright (c) 2026 John Sperger | John Sperger | code, text: skills/targets-pipelines at 7a10126, as this item's targets-pipelines/SKILL.md, targets-pipelines/references/pattern-composition.md, targets-pipelines/references/tarchetypes-functions.md and 8 more files | `targets-pipelines/SKILL.md`, `targets-pipelines/references/pattern-composition.md`, `targets-pipelines/references/tarchetypes-functions.md`, `targets-pipelines/references/targets-utilities.md`, `targets-pipelines/targetopia-packages.md`, `targets-pipelines/templates/static-branching.R`, `targets-pipelines/templates/target-factory.R`, `targets-pipelines/topic-dynamic-branching.md`, `targets-pipelines/topic-hybrid-branching.md`, `targets-pipelines/topic-static-branching.md`, `targets-pipelines/topic-target-factories.md` |  |
| [knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins): `anthropics/knowledge-work-plugins`, `bio-research/skills/nextflow-development` | commit `5e504ae11498`, taken 2026-12-01 | Apache-2.0; Anthropic, PBC (the licence appendix of the skill is unfilled and names no holder; Anthropic, PBC is the plugin author) | Anthropic, PBC; Matt Piccolella; people: Matt Piccolella | text: the gate structure (environment check, confirmed pipeline choice, a test profile that must pass, samplesheet, confirmed reference, output verification) and the per-pipeline facts of bio-research/skills/nextflow-development at 5e504ae, rewritten with corrected facts as this item's references/nfcore-runbook.md and references/pipeline-cards.md; none of its scripts is taken | `references/nfcore-runbook.md`, `references/pipeline-cards.md` |  |
| [ClawBio](https://github.com/ClawBio/ClawBio): `ClawBio/ClawBio`, `skills/nfcore-rnaseq-wrapper, skills/nfcore-sarek-wrapper, skills/nfcore-scrnaseq-wrapper` | commit `aff1e26a51ef`, taken 2026-12-01 | MIT; Copyright (c) 2026 Manuel Corpas | Manuel Corpas; ClawBio; people: Manuel Corpas | text: the preflight, resume and reproducibility practices of the three nf-core wrapper skills at aff1e26 (omit means trust the pipeline's default, the resume contract, local-first inputs, config and secret handling), distilled in new wording with the changes an independent security review asked for as this item's references/preflight-and-conduct.md; no code is copied | `references/preflight-and-conduct.md` |  |

Changes for Biorouter: Written for Biorouter: nf-core-pipelines/references/nextflow-nfcore.md; edited: README.md, nextflow-pipelines/usage-guide.md, nf-core-pipelines/usage-guide.md, nf-core-pipelines/SKILL.md and snakemake-workflows/SKILL.md. Of 3672 lines taken from its sources, 3672 are kept unchanged and 0 changed; 37 lines are written for Biorouter. Maintenance edits of 2026-12-01, written by the Baranzini Lab: README.md lists the targets pipelines component in its engine table. Version 1.1.1 removes the suggestion to pipe a remote install script into a shell from README.md, nextflow-pipelines/usage-guide.md and nf-core-pipelines/usage-guide.md. Version 1.2.0 adds to nf-core-pipelines four references written for Biorouter: a gated runbook for a standard analysis and corrected pipeline cards for rnaseq, sarek and atacseq (adapted from the nextflow-development skill of anthropics/knowledge-work-plugins, with its scripts left out and its facts corrected), a preflight and conduct checklist (distilled from the ClawBio nf-core wrapper skills, with no code taken) and a public-data and intake guide with a reference lock (ideas from the OpenAI NGS analysis plugin, no text taken), and a pointer section in nf-core-pipelines/SKILL.md. The line counts above are as of the earlier version and do not include the later edits.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### cwl-workflows (`workflow-management-cwl-workflows`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflow-management/cwl-workflows`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### nextflow-nfcore (`workflow-management-nextflow-nfcore`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: merged into `workflow-management/workflow-management-nf-core-pipelines`. Its content now lives in `workflow-management/nf-core-pipelines/references/nextflow-nfcore.md`.

Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (Apache-2.0; the K-Dense skill's own licence field; the repository LICENSE.md is MIT): the choice of library and the scope of the guide, from its nextflow skill. Ideas only, no text or code taken: read on 2026-11-27: no copied outside text; the pairing to the K-Dense skill rests on names and dates. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### nextflow-pipelines (`workflow-management-nextflow-pipelines`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflow-management/nextflow-pipelines`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### nf-core-pipelines (`workflow-management-nf-core-pipelines`)

Adapted from bioSkills by GPTomics (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:workflow-management/nf-core-pipelines`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills), [knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins), [ClawBio](https://github.com/ClawBio/ClawBio).

Files written for Biorouter in this component:

- `nf-core-pipelines/references/nextflow-nfcore.md`: written for Biorouter (the body diff matched it to no source). Ideas-derived, Apache-2.0. Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (Apache-2.0; the K-Dense skill's own licence field; the repository LICENSE.md is MIT): the choice of library and the scope of the guide, from its nextflow skill. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### snakemake-workflows (`workflow-management-snakemake-workflows`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflow-management/snakemake-workflows`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### targets-pipelines (`workflow-management-targets-pipelines`)

From llm-r-skills by John Sperger (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `jsperger/llm-r-skills:skills/targets-pipelines`.

Sources: [llm-r-skills](https://github.com/jsperger/llm-r-skills).

### wdl-workflows (`workflow-management-wdl-workflows`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflow-management/wdl-workflows`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

## Ideas

- [NGS Analysis plugin (OpenAI plugins)](https://github.com/openai/plugins), a repository by OpenAI (MIT; plugins/ngs-analysis/.codex-plugin/plugin.json declares MIT and names OpenAI as author; the repository has no licence file for this folder, so only ideas were used): the intake questions asked before a pipeline is chosen, the reference and database lock with drift report, the minimal run record and the review-only guard for outputs whose sample IDs are not in the sample sheet (references/public-data-and-intake.md, written in original wording). Ideas only, no text or code taken: no text or code was copied: the plugin was read as data at 981b02c by the 2026-11-26 triage, nothing was run, and the item was written from the methods described there; the plugin has no licence file for ngs-analysis, so only ideas were used. Version read: 981b02c0c44058b595f3b4180002c3ae3c806d40.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
