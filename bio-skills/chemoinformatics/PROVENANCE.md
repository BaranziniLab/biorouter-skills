# Provenance and credits: Chemoinformatics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `chemoinformatics` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text, data: chemoinformatics at d91ed3d, as this item's README.md, admet-prediction/SKILL.md, admet-prediction/examples/predict_admet.py and 58 more files | `README.md`, `admet-prediction/SKILL.md`, `admet-prediction/examples/predict_admet.py`, `admet-prediction/usage-guide.md`, `conformer-generation/SKILL.md`, `conformer-generation/examples/gen_conformers.py`, `conformer-generation/usage-guide.md`, `covalent-design/SKILL.md`, `covalent-design/examples/warhead_classifier.py`, `covalent-design/usage-guide.md`, `free-energy-calculations/SKILL.md`, `free-energy-calculations/examples/openfe_rbfe.py`, `free-energy-calculations/usage-guide.md`, `generative-design/SKILL.md`, `generative-design/examples/reinvent_mpo.toml`, `generative-design/usage-guide.md`, `ml-docking-rescoring/SKILL.md`, `ml-docking-rescoring/examples/ml_hybrid_dock.sh`, `ml-docking-rescoring/usage-guide.md`, `molecular-descriptors/SKILL.md`, `molecular-descriptors/examples/calculate_descriptors.py`, `molecular-descriptors/usage-guide.md`, `molecular-io/SKILL.md`, `molecular-io/examples/molecule_io.py`, `molecular-io/usage-guide.md`, `molecular-standardization/SKILL.md`, `molecular-standardization/examples/standardize_library.py`, `molecular-standardization/usage-guide.md`, `pharmacophore-modeling/SKILL.md`, `pharmacophore-modeling/examples/pharmacophore.py`, `pharmacophore-modeling/usage-guide.md`, `pose-validation/SKILL.md`, `pose-validation/examples/validate_poses.py`, `pose-validation/usage-guide.md`, `protac-degraders/SKILL.md`, `protac-degraders/examples/protac_enumerate.py`, `protac-degraders/usage-guide.md`, `qsar-modeling/SKILL.md`, `qsar-modeling/examples/chemprop_pipeline.sh`, `qsar-modeling/usage-guide.md`, `reaction-enumeration/SKILL.md`, `reaction-enumeration/examples/enumerate_reactions.py`, `reaction-enumeration/usage-guide.md`, `retrosynthesis/SKILL.md`, `retrosynthesis/examples/aizynth_batch.py`, `retrosynthesis/usage-guide.md`, `scaffold-analysis/SKILL.md`, `scaffold-analysis/examples/scaffold_split.py`, `scaffold-analysis/usage-guide.md`, `shape-similarity/SKILL.md`, `shape-similarity/examples/shape_search.py`, `shape-similarity/usage-guide.md`, `similarity-searching/SKILL.md`, `similarity-searching/examples/similarity_search.py`, `similarity-searching/usage-guide.md`, `substructure-search/SKILL.md`, `substructure-search/examples/substructure_search.py`, `substructure-search/usage-guide.md`, `virtual-screening/SKILL.md`, `virtual-screening/examples/virtual_screen.py`, `virtual-screening/usage-guide.md` |  |
| [OpenBioMed](https://github.com/PharMolix/OpenBioMed): `PharMolix/OpenBioMed`, `skills/chembl-query, skills/drug-lead-analysis, skills/protein-ligand-binding-analysis-plip, skills/target-drug-report, skills/target-based-lead-design, skills/binding-affinity-prediction-prodigy` | commit `5ddc32de1849`, taken 2026-12-01 | MIT; Copyright (c) 2023 Pharmolix | Pharmolix; people: Yizhen Luo, Kai Yang, Siqi Fan, Massimo Hong, Suyuan Zhao, Xinrui Chen, Zikun Nie, Wen Luo, Ailin Xie, Xing Yi Liu, Jiahuan Zhang, Yushuai Wu, Zaiqing Nie | text: the steps, query types, output fields, reading tables and report sections of six OpenBioMed skills at 5ddc32de (chembl-query, drug-lead-analysis, protein-ligand-binding-analysis-plip, target-drug-report, target-based-lead-design, binding-affinity-prediction-prodigy), restated in new wording as the SKILL.md, usage guide and ChEMBL reference of four components, with new checks, controls, failure modes and fail-closed rules; the code, example scripts, HTML template, evals and the model-driven design workflow were not taken, and neither were the market and investment sections nor the built-in-knowledge fallback of the target drug report | `ligand-docking-poses/SKILL.md`, `ligand-docking-poses/usage-guide.md`, `compound-screen-analysis/SKILL.md`, `compound-screen-analysis/usage-guide.md`, `compound-screen-analysis/references/chembl-activity-queries.md`, `drug-target-assessment/SKILL.md`, `drug-target-assessment/usage-guide.md`, `drug-landscape-report/SKILL.md`, `drug-landscape-report/usage-guide.md` |  |

How each source asks to be cited:

- [OpenBioMed](https://github.com/PharMolix/OpenBioMed): Luo Y, Yang K, Fan S, Hong M, Zhao S, Chen X, Nie Z, Luo W, Xie A, Liu XY, Zhang J, Wu Y, Nie Z. Code of OpenBioMed. 2023. https://github.com/Pharmolix/OpenBioMed.

Changes for Biorouter: Written for Biorouter: ml-docking-rescoring/references/molecular-docking-diffdock.md, molecular-standardization/references/datamol-medchem.md, qsar-modeling/references/benchmarks-and-leakage.md and 1 more file; edited: ml-docking-rescoring/SKILL.md, molecular-standardization/SKILL.md, pose-validation/SKILL.md and 1 more file. Of 7104 lines taken from its sources, 7104 are kept unchanged and 0 changed; 121 lines are written for Biorouter. Version 1.2.0 adds four components, ligand-docking-poses, compound-screen-analysis, drug-target-assessment and drug-landscape-report. Their SKILL.md, usage guides and the ChEMBL reference restate in new wording the steps, query types and reading tables of six OpenBioMed skills, with controls, failure modes and fail-closed rules added; each ships a standard-library example script written for Biorouter. The other components are unchanged apart from their version.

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

### ligand-docking-poses (`ligand-docking-poses`)

Adapted from OpenBioMed by Pharmolix (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `PharMolix/OpenBioMed:skills/protein-ligand-binding-analysis-plip`.

Sources: [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

Files written for Biorouter in this component:

- `ligand-docking-poses/examples/pose_interactions.py`: a standard-library summary of a protein-ligand contact table per pose, with named key residues contacted or missing, written for Biorouter on 2026-12-01; it reads one CSV and writes new files only. Made by the Baranzini Lab (Wanjun Gu, UCSF). In-house, Apache-2.0.

### compound-screen-analysis (`compound-screen-analysis`)

Adapted from OpenBioMed by Pharmolix (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `PharMolix/OpenBioMed:skills/chembl-query`.

Sources: [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

Files written for Biorouter in this component:

- `compound-screen-analysis/examples/screen_enrichment.py`: a standard-library ROC AUC, enrichment factor and BEDROC calculator with a seeded bootstrap interval, written for Biorouter on 2026-12-01; it reads one CSV and writes new files only. Made by the Baranzini Lab (Wanjun Gu, UCSF). In-house, Apache-2.0.

### drug-target-assessment (`drug-target-assessment`)

Adapted from OpenBioMed by Pharmolix (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `PharMolix/OpenBioMed:skills/chembl-query`.

Sources: [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

Files written for Biorouter in this component:

- `drug-target-assessment/examples/target_scorecard.py`: a standard-library scorecard writer that grades evidence by dimension, marks gaps as not assessed and gives no composite score, written for Biorouter on 2026-12-01; it reads one JSON file and writes a new Markdown file only. Made by the Baranzini Lab (Wanjun Gu, UCSF). In-house, Apache-2.0.

### drug-landscape-report (`drug-landscape-report`)

Adapted from OpenBioMed by Pharmolix (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `PharMolix/OpenBioMed:skills/target-drug-report`.

Sources: [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

Files written for Biorouter in this component:

- `drug-landscape-report/examples/trial_ledger.py`: a standard-library trial-registry export tabulator that removes repeated trial numbers and flags an incomplete export, written for Biorouter on 2026-12-01; it reads one CSV and writes a new Markdown file only. Made by the Baranzini Lab (Wanjun Gu, UCSF). In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
