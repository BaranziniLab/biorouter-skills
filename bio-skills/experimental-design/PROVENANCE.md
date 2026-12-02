# Provenance and credits: Experimental Design

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `experimental-design` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: experimental-design at d91ed3d, as this item's README.md, batch-design/SKILL.md, batch-design/examples/batch_design.R and 13 more files | `README.md`, `batch-design/SKILL.md`, `batch-design/examples/batch_design.R`, `batch-design/usage-guide.md`, `multiple-testing/SKILL.md`, `multiple-testing/examples/multiple_testing_correction.R`, `multiple-testing/usage-guide.md`, `power-analysis/SKILL.md`, `power-analysis/examples/rnaseq_power.R`, `power-analysis/usage-guide.md`, `randomization-blocking/SKILL.md`, `randomization-blocking/examples/randomization_blocking.R`, `randomization-blocking/usage-guide.md`, `sample-size/SKILL.md`, `sample-size/examples/sample_size_estimation.R`, `sample-size/usage-guide.md` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/experimental-design` | version v2.72.0, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text: skills/experimental-design at c21d13b: its scripts (doe_designs.py, randomization.py), four references and the design decision tree and mistakes list of its SKILL.md, as this bundle's doe-designs component | `doe-designs/SKILL.md`, `doe-designs/scripts/doe_designs.py`, `doe-designs/scripts/randomization.py`, `doe-designs/references/design_types.md`, `doe-designs/references/factorial_and_doe.md`, `doe-designs/references/randomization_and_blocking.md`, `doe-designs/references/sequential_and_adaptive.md` |  |
| [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): `K-Dense-AI/k-dense-byok`, `server/src/agent/subagents.ts` | commit `6a55f5ce6f4b`, taken 2026-12-01 | MIT; Copyright (c) 2026 K-Dense | K-Dense; people: Aubrey M. Brueckner, Darshil Patel, Yuhuan He, Timothy Kassis | text: the experiment-designer persona and its evidence rule at 6a55f5c, rewritten and extended as this bundle's prospective-experiment-plan and planning-next-experiments components | `prospective-experiment-plan/SKILL.md`, `planning-next-experiments/SKILL.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.
- [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): Aubrey M. Brueckner, Darshil Patel, Yuhuan He and Timothy Kassis. K-Dense BYOK: An Open-Source AI Research Assistant That Runs Locally and Keeps a Hash-Chained Lab Notebook. arXiv:2610.00074 (2026). doi:10.48550/arXiv.2610.00074.

Changes for Biorouter: Packaging only for the bioSkills components: front matter rewritten for Biorouter. Version 1.2.0: power-analysis and sample-size are merged into one component (power-analysis, now also holding ssizeRNA sample size, pilot dispersions, replicate versus technical replicate, donors versus cells, assay floors and the sample-size failure modes); sample-size folder removed and its row kept as superseded. Version 1.3.0 adds four components. doe-designs is adapted from K-Dense Scientific Agent Skills (its two scripts, four references and decision tree): seeds are drawn from secrets.randbits unless given, the fractional-factorial generator string is checked before pydoe sees it, schedules and designs are written only as new owner-only files with a seed sidecar, the scripts print counts and never rows, and the packages are pinned by a hash-locked requirements file. prospective-experiment-plan and planning-next-experiments are adapted from the K-Dense BYOK experiment-designer persona, rewritten and extended. ablation-sensitivity-register is written for Biorouter with ideas from The AI Scientist-v2 (no text or code taken). The older bioSkills components are unchanged apart from their version.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### batch-design (`experimental-design-batch-design`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:experimental-design/batch-design`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### multiple-testing (`experimental-design-multiple-testing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:experimental-design/multiple-testing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### power-analysis (`experimental-design-power-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:experimental-design/power-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### randomization-blocking (`experimental-design-randomization-blocking`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:experimental-design/randomization-blocking`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### sample-size (`experimental-design-sample-size`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `experimental-design/experimental-design-power-analysis`. Source path: `GPTomics/bioSkills:experimental-design/sample-size`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### doe-designs (`experimental-design-doe-designs`)

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `K-Dense-AI/scientific-agent-skills:skills/experimental-design`.

Sources: [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills).

Files written for Biorouter in this component:

- `doe-designs/requirements.txt`: hash-locked requirements for numpy, pandas, scipy, pydoe 1.5.0 and their dependencies, generated from the package index on 2026-12-01. In-house, Apache-2.0.
- `doe-designs/tests/test_doe_scripts.py`: standard-library tests of the two scripts on invented factors, written for Biorouter on 2026-12-01. In-house, Apache-2.0.

### prospective-experiment-plan (`experimental-design-prospective-experiment-plan`)

Adapted from K-Dense BYOK by K-Dense (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `K-Dense-AI/k-dense-byok:server/src/agent/subagents.ts`.

Sources: [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok).

Files written for Biorouter in this component:

- `prospective-experiment-plan/references/plan-template.md`: the plan template, written for Biorouter on 2026-12-01. In-house, Apache-2.0.

### planning-next-experiments (`experimental-design-planning-next-experiments`)

Adapted from K-Dense BYOK by K-Dense (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `K-Dense-AI/k-dense-byok:server/src/agent/subagents.ts`.

Sources: [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok).

### ablation-sensitivity-register (`experimental-design-ablation-sensitivity-register`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from The AI Scientist-v2 (Sakana AI).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [The AI Scientist-v2](https://github.com/SakanaAI/AI-Scientist-v2), a repository by Sakana AI, with kotama7, runopti (AI Scientist Source Code License 1.0; LICENSE at the pin is Sakana AI's custom AI Scientist Source Code License 1.0, which restricts use, so only ideas were taken): the practice of ablating one component at a time, of keeping track of which ablations are done and which failed, and of testing more than one dataset (ablation-sensitivity-register, written in original wording). Ideas only, no text or code taken: 0 shared six-word runs between the component's files and ai_scientist/treesearch/parallel_agent.py at 96bd516, measured on 2026-12-01. Version read: 96bd51617cfdbb494a9fc283af00fe090edfae48.

Files written for Biorouter in this component:

- `ablation-sensitivity-register/references/register-template.csv`: the register's column header, written for Biorouter on 2026-12-01. In-house, Apache-2.0.
- `ablation-sensitivity-register/references/worked-example.md`: a worked register on invented numbers, written for Biorouter on 2026-12-01. In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
