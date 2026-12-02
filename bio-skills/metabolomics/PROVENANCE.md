# Provenance and credits: Metabolomics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT) and 2 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `metabolomics` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: metabolomics at d91ed3d, as this item's README.md, isotope-tracing/SKILL.md, isotope-tracing/examples/isotope_correction.py and 26 more files | `README.md`, `isotope-tracing/SKILL.md`, `isotope-tracing/examples/isotope_correction.py`, `isotope-tracing/usage-guide.md`, `lipidomics/SKILL.md`, `lipidomics/examples/lipidomics_workflow.R`, `lipidomics/usage-guide.md`, `metabolite-annotation/SKILL.md`, `metabolite-annotation/examples/annotate_features.py`, `metabolite-annotation/usage-guide.md`, `msdial-preprocessing/SKILL.md`, `msdial-preprocessing/examples/process_msdial_output.R`, `msdial-preprocessing/usage-guide.md`, `normalization-qc/SKILL.md`, `normalization-qc/examples/normalize_data.R`, `normalization-qc/usage-guide.md`, `pathway-mapping/SKILL.md`, `pathway-mapping/examples/pathway_analysis.R`, `pathway-mapping/usage-guide.md`, `statistical-analysis/SKILL.md`, `statistical-analysis/examples/metabolomics_differential.py`, `statistical-analysis/examples/metabolomics_stats.R`, `statistical-analysis/usage-guide.md`, `targeted-analysis/SKILL.md`, `targeted-analysis/examples/targeted_quantification.R`, `targeted-analysis/usage-guide.md`, `xcms-preprocessing/SKILL.md`, `xcms-preprocessing/examples/xcms_workflow.R`, `xcms-preprocessing/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/metabolomics-pipeline` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/metabolomics-pipeline at d91ed3d, as this item's metabolomics-pipeline/SKILL.md, metabolomics-pipeline/examples/metabolomics_workflow.R and metabolomics-pipeline/usage-guide.md | `metabolomics-pipeline/SKILL.md`, `metabolomics-pipeline/examples/metabolomics_workflow.R`, `metabolomics-pipeline/usage-guide.md` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/nmrglue` | commit `c21d13b3cc28`, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text, data: skills/nmrglue at c21d13b, as this item's nmr-metabolomics/SKILL.md (rewritten and extended), references/acquisition-and-validation.md (one clause changed), scripts/process_1d.py and assets/processing.json (unchanged) | `nmr-metabolomics/SKILL.md`, `nmr-metabolomics/references/acquisition-and-validation.md`, `nmr-metabolomics/scripts/process_1d.py`, `nmr-metabolomics/assets/processing.json` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/13c-metabolic-flux` | commit `c21d13b3cc28`, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text, data: skills/13c-metabolic-flux at c21d13b, as this item's 13c-metabolic-flux/SKILL.md (frontmatter and notes changed, one paragraph reworded), its references, scripts and assets (unchanged) | `13c-metabolic-flux/SKILL.md`, `13c-metabolic-flux/assets/branch-fluxes.json`, `13c-metabolic-flux/assets/branch-identifiable.json`, `13c-metabolic-flux/assets/branch-model.json`, `13c-metabolic-flux/assets/branch-unresolved.json`, `13c-metabolic-flux/assets/mfapy-license.txt`, `13c-metabolic-flux/assets/requirements.txt`, `13c-metabolic-flux/assets/tca-fluxes.json`, `13c-metabolic-flux/assets/tca-model.json`, `13c-metabolic-flux/assets/tca-reference-mdv.json`, `13c-metabolic-flux/assets/tca-tracer.json`, `13c-metabolic-flux/references/inference.md`, `13c-metabolic-flux/references/input-contract.md`, `13c-metabolic-flux/scripts/_mfa_fit.py`, `13c-metabolic-flux/scripts/_mfa_model.py`, `13c-metabolic-flux/scripts/mfa.py` |  |
| [mfapy](https://github.com/fumiomatsuda/mfapy): `fumiomatsuda/mfapy`, `example files adapted into assets/tca-model.json (notice as shipped in assets/mfapy-license.txt)` | version 0.6.3, taken 2026-12-01 | MIT; Copyright (c) 2018 Fumio Matsuda | Fumio Matsuda; people: Fumio Matsuda | data: the TCA network example that K-Dense adapted from mfapy's MIT-licensed example files, carried in 13c-metabolic-flux/assets/tca-model.json with the licence notice; mfapy itself is a dependency installed from the pinned revision, not shipped; this item did not read mfapy's repository, only the notice K-Dense ships | `13c-metabolic-flux/assets/tca-model.json`, `13c-metabolic-flux/assets/mfapy-license.txt` | `K-Dense-AI/scientific-agent-skills` |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: Packaging only: front matter rewritten for Biorouter. Version 1.2.0: moved in: metabolomics-pipeline (from workflows, now metabolomics-pipeline). Version 1.3.0 adds nmr-metabolomics and 13c-metabolic-flux, adapted from the nmrglue and 13c-metabolic-flux skills of K-Dense-AI/scientific-agent-skills at c21d13b (MIT): scripts and assets are kept unchanged, SKILL.md files are reframed for Biorouter, and one clause of references/acquisition-and-validation.md names the upstream repository instead of this one; README.md gains 2 table rows and 2 example prompts and metadata.version is raised in the other SKILL.md files. The bundle's LICENSE-UPSTREAM gains the K-Dense and mfapy notices.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### isotope-tracing (`metabolomics-isotope-tracing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:metabolomics/isotope-tracing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### lipidomics (`metabolomics-lipidomics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:metabolomics/lipidomics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### metabolite-annotation (`metabolomics-metabolite-annotation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:metabolomics/metabolite-annotation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### msdial-preprocessing (`metabolomics-msdial-preprocessing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:metabolomics/msdial-preprocessing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### normalization-qc (`metabolomics-normalization-qc`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:metabolomics/normalization-qc`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### pathway-mapping (`metabolomics-pathway-mapping`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:metabolomics/pathway-mapping`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### statistical-analysis (`metabolomics-statistical-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:metabolomics/statistical-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### targeted-analysis (`metabolomics-targeted-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:metabolomics/targeted-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### xcms-preprocessing (`metabolomics-xcms-preprocessing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:metabolomics/xcms-preprocessing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### metabolomics-pipeline (`metabolomics-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/metabolomics-pipeline`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### nmr-metabolomics (`metabolomics-nmr`)

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills).

Files written for Biorouter in this component:

- `nmr-metabolomics/SKILL.md`: written for Biorouter on 2026-12-01: the section "For a metabolomics study" (referencing, solvent region, binning or profiling, quantitation, downstream skills and the data-text rule), the frontmatter, the run command with an install note and three paragraphs that no longer cite the upstream test suite. In-house, Apache-2.0.

### 13c-metabolic-flux (`metabolomics-13c-flux`)

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), [mfapy](https://github.com/fumiomatsuda/mfapy).

Files written for Biorouter in this component:

- `13c-metabolic-flux/SKILL.md`: written for Biorouter on 2026-12-01: the frontmatter, a "Biorouter notes" section (placement, the data-text rule, throwaway install, output files, research use) and one paragraph that no longer cites the upstream test suite. In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
