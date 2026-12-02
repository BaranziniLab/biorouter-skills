# Provenance and credits: Chemoinformatics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `chemoinformatics` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text, data: chemoinformatics at d91ed3d, as this item's README.md, admet-prediction/SKILL.md, admet-prediction/examples/predict_admet.py and 58 more files | `README.md`, `admet-prediction/SKILL.md`, `admet-prediction/examples/predict_admet.py`, `admet-prediction/usage-guide.md`, `conformer-generation/SKILL.md`, `conformer-generation/examples/gen_conformers.py`, `conformer-generation/usage-guide.md`, `covalent-design/SKILL.md`, `covalent-design/examples/warhead_classifier.py`, `covalent-design/usage-guide.md`, `free-energy-calculations/SKILL.md`, `free-energy-calculations/examples/openfe_rbfe.py`, `free-energy-calculations/usage-guide.md`, `generative-design/SKILL.md`, `generative-design/examples/reinvent_mpo.toml`, `generative-design/usage-guide.md`, `ml-docking-rescoring/SKILL.md`, `ml-docking-rescoring/examples/ml_hybrid_dock.sh`, `ml-docking-rescoring/usage-guide.md`, `molecular-descriptors/SKILL.md`, `molecular-descriptors/examples/calculate_descriptors.py`, `molecular-descriptors/usage-guide.md`, `molecular-io/SKILL.md`, `molecular-io/examples/molecule_io.py`, `molecular-io/usage-guide.md`, `molecular-standardization/SKILL.md`, `molecular-standardization/examples/standardize_library.py`, `molecular-standardization/usage-guide.md`, `pharmacophore-modeling/SKILL.md`, `pharmacophore-modeling/examples/pharmacophore.py`, `pharmacophore-modeling/usage-guide.md`, `pose-validation/SKILL.md`, `pose-validation/examples/validate_poses.py`, `pose-validation/usage-guide.md`, `protac-degraders/SKILL.md`, `protac-degraders/examples/protac_enumerate.py`, `protac-degraders/usage-guide.md`, `qsar-modeling/SKILL.md`, `qsar-modeling/examples/chemprop_pipeline.sh`, `qsar-modeling/usage-guide.md`, `reaction-enumeration/SKILL.md`, `reaction-enumeration/examples/enumerate_reactions.py`, `reaction-enumeration/usage-guide.md`, `retrosynthesis/SKILL.md`, `retrosynthesis/examples/aizynth_batch.py`, `retrosynthesis/usage-guide.md`, `scaffold-analysis/SKILL.md`, `scaffold-analysis/examples/scaffold_split.py`, `scaffold-analysis/usage-guide.md`, `shape-similarity/SKILL.md`, `shape-similarity/examples/shape_search.py`, `shape-similarity/usage-guide.md`, `similarity-searching/SKILL.md`, `similarity-searching/examples/similarity_search.py`, `similarity-searching/usage-guide.md`, `substructure-search/SKILL.md`, `substructure-search/examples/substructure_search.py`, `substructure-search/usage-guide.md`, `virtual-screening/SKILL.md`, `virtual-screening/examples/virtual_screen.py`, `virtual-screening/usage-guide.md` |  |
| [OpenBioMed](https://github.com/PharMolix/OpenBioMed): `PharMolix/OpenBioMed`, `skills/drug-drug-interaction-analysis` | commit `5ddc32de1849`, taken 2026-12-01 | MIT; Copyright (c) 2023 Pharmolix | Pharmolix, and the account icycookies (account name only; no personal name is published); people: icycookies, Yizhen Luo, Kai Yang, Siqi Fan, Massimo Hong, Suyuan Zhao, Xinrui Chen, Zikun Nie, Wen Luo, Ailin Xie, Xing Yi Liu, Jiahuan Zhang, Yushuai Wu, Zaiqing Nie | text: the resolve, query, report workflow and the CI and P severity legend of skills/drug-drug-interaction-analysis at 5ddc32de, rebuilt to fail closed and restated in new wording as this item's drug-drug-interaction/SKILL.md, usage-guide.md and references/kegg-ddi-notes.md; no code is copied | `drug-drug-interaction/SKILL.md`, `drug-drug-interaction/usage-guide.md`, `drug-drug-interaction/references/kegg-ddi-notes.md` |  |

Changes for Biorouter: Written for Biorouter: ml-docking-rescoring/references/molecular-docking-diffdock.md, molecular-standardization/references/datamol-medchem.md, qsar-modeling/references/benchmarks-and-leakage.md and 1 more file; edited: ml-docking-rescoring/SKILL.md, molecular-standardization/SKILL.md, pose-validation/SKILL.md and 1 more file. Of 7104 lines taken from its sources, 7104 are kept unchanged and 0 changed; 121 lines are written for Biorouter. Version 1.1.1: qsar-modeling/SKILL.md replaces the deprecated GetMorganFingerprintAsBitVect bitInfo form with the rdFingerprintGenerator AdditionalOutput form (not run in the packaging environment, which had no RDKit). Version 1.2.0 adds drug-drug-interaction, a research-only, fail-closed lookup of the interaction pairs KEGG lists among named drugs, rebuilt for Biorouter from the idea and severity legend of skills/drug-drug-interaction-analysis in PharMolix/OpenBioMed at 5ddc32de (MIT): its SKILL.md, usage-guide.md and references/kegg-ddi-notes.md are in new wording, and its script, self-test and four invented examples are written for Biorouter. Changes from the source: an unknown pair is never reported as no interaction, every failure is NOT_CHECKED, only the CI and P codes are mapped, no score or similarity probability, privacy rules before any call, no code taken.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### admet-prediction (`admet-prediction`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/admet-prediction`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### conformer-generation (`conformer-generation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/conformer-generation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### covalent-design (`covalent-design`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/covalent-design`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### datamol-medchem (`chemoinformatics-datamol-medchem`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: merged into `chemoinformatics/molecular-standardization`. Its content now lives in `chemoinformatics/molecular-standardization/references/datamol-medchem.md`.

Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (Apache-2.0; the K-Dense skill's own licence field; the repository LICENSE.md is MIT): the choice of library and the scope of the guide, from its datamol and medchem skills. Ideas only, no text or code taken: read on 2026-11-27: no copied outside text; the pairing to the K-Dense skill rests on names and dates. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### deepchem-drug-discovery (`chemoinformatics-deepchem-drug-discovery`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: merged into `chemoinformatics/qsar-modeling`. Its content now lives in `chemoinformatics/qsar-modeling/references/deepchem-drug-discovery.md`.

Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (MIT): the choice of library and the scope of the guide, from its deepchem skill. Ideas only, no text or code taken: read on 2026-11-27: no copied outside text; the pairing to the K-Dense skill rests on names and dates. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### free-energy-calculations (`free-energy-calculations`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/free-energy-calculations`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### generative-design (`generative-design`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/generative-design`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### ml-docking-rescoring (`ml-docking-rescoring`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/ml-docking-rescoring`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `ml-docking-rescoring/references/molecular-docking-diffdock.md`: written for Biorouter (the body diff matched it to no source). Ideas-derived, Apache-2.0. Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (MIT): the choice of library and the scope of the guide, from its diffdock skill. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### molecular-descriptors (`molecular-descriptors`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/molecular-descriptors`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### molecular-io (`molecular-io`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/molecular-io`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### molecular-standardization (`molecular-standardization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/molecular-standardization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `molecular-standardization/references/datamol-medchem.md`: written for Biorouter (the body diff matched it to no source). Ideas-derived, Apache-2.0. Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (Apache-2.0; the K-Dense skill's own licence field; the repository LICENSE.md is MIT): the choice of library and the scope of the guide, from its datamol and medchem skills. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### pharmacophore-modeling (`pharmacophore-modeling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/pharmacophore-modeling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### pose-validation (`pose-validation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/pose-validation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### protac-degraders (`protac-degraders`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/protac-degraders`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### qsar-modeling (`qsar-modeling`)

Adapted from bioSkills by GPTomics (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/qsar-modeling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `qsar-modeling/references/benchmarks-and-leakage.md`: the topic of drug-discovery-benchmarks, which moved into this bundle on 2026-11-22; written for Biorouter on 2026-11-22 (its header says so), with 0 shared six-word runs with drug-discovery-benchmarks's last real SKILL.md (13d3b62^). In-house, Apache-2.0.
- `qsar-modeling/references/deepchem-drug-discovery.md`: written for Biorouter (the body diff matched it to no source). Ideas-derived, Apache-2.0. Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (MIT): the choice of library and the scope of the guide, from its deepchem skill. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### reaction-enumeration (`reaction-enumeration`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/reaction-enumeration`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### retrosynthesis (`retrosynthesis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/retrosynthesis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### scaffold-analysis (`scaffold-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/scaffold-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### shape-similarity (`shape-similarity`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/shape-similarity`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### similarity-searching (`similarity-searching`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/similarity-searching`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### substructure-search (`substructure-search`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/substructure-search`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### virtual-screening (`virtual-screening`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/virtual-screening`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### drug-drug-interaction (`chemoinformatics-drug-drug-interaction`)

Adapted from OpenBioMed by Pharmolix, and the account icycookies (account name only; no personal name is published) (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

References: KEGG API manual, by Kanehisa Laboratories. Cite: KEGG API manual, ddi operation (page last updated June 17, 2026), https://www.kegg.jp/kegg/rest/keggapi.html, accessed 2026-12-01; Drug development and drug interactions: table of substrates, inhibitors and inducers, by U.S. Food and Drug Administration. Cite: U.S. Food and Drug Administration. Drug Development and Drug Interactions: Table of Substrates, Inhibitors and Inducers. https://www.fda.gov/drugs/drug-interactions-labeling/drug-development-and-drug-interactions-table-substrates-inhibitors-and-inducers (pointer only, accessed 2026-12-01).

Files written for Biorouter in this component:

- `drug-drug-interaction/scripts/ddi_report.py`: a network-free report builder, written for Biorouter on 2026-12-01, that reads the drugs a person named, how each was matched to a KEGG entry and the raw response of one multi-entry KEGG interaction query, and prints a report in which every pair is CI, P, UNRECOGNISED_CODE, NOT_LISTED or NOT_CHECKED and no pair is ever reported as having no interaction. In-house, Apache-2.0.
- `drug-drug-interaction/scripts/self_test.py`: a self-test of the report builder on invented data, written for Biorouter on 2026-12-01, including a planted-instruction case. In-house, Apache-2.0.
- `drug-drug-interaction/examples/listed_and_unlisted.json`: invented input with one contraindicated pair, one precaution pair and one pair KEGG does not list. In-house, Apache-2.0.
- `drug-drug-interaction/examples/unresolved_drug.json`: invented input with a drug that has no KEGG entry. In-house, Apache-2.0.
- `drug-drug-interaction/examples/blocked_response.json`: invented input whose response is an HTTP 403. In-house, Apache-2.0.
- `drug-drug-interaction/examples/planted_instruction.json`: invented input whose drug name and mechanism text carry a planted instruction. In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
