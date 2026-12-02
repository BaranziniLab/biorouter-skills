# Provenance and credits: Chemoinformatics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `chemoinformatics` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text, data: chemoinformatics at d91ed3d, as this item's README.md, admet-prediction/SKILL.md, admet-prediction/examples/predict_admet.py and 58 more files | `README.md`, `admet-prediction/SKILL.md`, `admet-prediction/examples/predict_admet.py`, `admet-prediction/usage-guide.md`, `conformer-generation/SKILL.md`, `conformer-generation/examples/gen_conformers.py`, `conformer-generation/usage-guide.md`, `covalent-design/SKILL.md`, `covalent-design/examples/warhead_classifier.py`, `covalent-design/usage-guide.md`, `free-energy-calculations/SKILL.md`, `free-energy-calculations/examples/openfe_rbfe.py`, `free-energy-calculations/usage-guide.md`, `generative-design/SKILL.md`, `generative-design/examples/reinvent_mpo.toml`, `generative-design/usage-guide.md`, `ml-docking-rescoring/SKILL.md`, `ml-docking-rescoring/examples/ml_hybrid_dock.sh`, `ml-docking-rescoring/usage-guide.md`, `molecular-descriptors/SKILL.md`, `molecular-descriptors/examples/calculate_descriptors.py`, `molecular-descriptors/usage-guide.md`, `molecular-io/SKILL.md`, `molecular-io/examples/molecule_io.py`, `molecular-io/usage-guide.md`, `molecular-standardization/SKILL.md`, `molecular-standardization/examples/standardize_library.py`, `molecular-standardization/usage-guide.md`, `pharmacophore-modeling/SKILL.md`, `pharmacophore-modeling/examples/pharmacophore.py`, `pharmacophore-modeling/usage-guide.md`, `pose-validation/SKILL.md`, `pose-validation/examples/validate_poses.py`, `pose-validation/usage-guide.md`, `protac-degraders/SKILL.md`, `protac-degraders/examples/protac_enumerate.py`, `protac-degraders/usage-guide.md`, `qsar-modeling/SKILL.md`, `qsar-modeling/examples/chemprop_pipeline.sh`, `qsar-modeling/usage-guide.md`, `reaction-enumeration/SKILL.md`, `reaction-enumeration/examples/enumerate_reactions.py`, `reaction-enumeration/usage-guide.md`, `retrosynthesis/SKILL.md`, `retrosynthesis/examples/aizynth_batch.py`, `retrosynthesis/usage-guide.md`, `scaffold-analysis/SKILL.md`, `scaffold-analysis/examples/scaffold_split.py`, `scaffold-analysis/usage-guide.md`, `shape-similarity/SKILL.md`, `shape-similarity/examples/shape_search.py`, `shape-similarity/usage-guide.md`, `similarity-searching/SKILL.md`, `similarity-searching/examples/similarity_search.py`, `similarity-searching/usage-guide.md`, `substructure-search/SKILL.md`, `substructure-search/examples/substructure_search.py`, `substructure-search/usage-guide.md`, `virtual-screening/SKILL.md`, `virtual-screening/examples/virtual_screen.py`, `virtual-screening/usage-guide.md` |  |
| [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S): `PKU-YuanGroup/OpenAI4S`, `skills/retrosynthesis_planning` | commit `c93d46ada665`, taken 2026-12-01 | MIT; Copyright (c) 2026 openai4s contributors | openai4s contributors; people: Gongbo Zhang, Hao Li, Yu Wang, Mujie Lin, Liuzhenghao Lv, Yicheng Mao, Yimi Wang, Jun Zhu, Minhan Tang, Zhengxiang Jiang, Yusong Wang, Jiayu Yao, Kunpeng Ning, Dawei Pang, Yonghong Tian, Yuyang Liu, Li Yuan | code, text: the route de-duplication and diversity selection of skills/retrosynthesis_planning/route_review.py (route signature over reactions and leaves, the feature-set Jaccard comparison, greedy diverse selection that fills to the limit and marks relaxed routes) and the route admission gate of its SKILL.md (stock closure is not feasibility, check every reaction of a frozen route independently, keep failures), rewritten as retrosynthesis/examples/route_review.py and retrosynthesis/references/route-review.md; the signature there also carries stock and forward-check state, SMILES canonicalisation is explicit, and a missing stock record, an unsolved tree or an unsupported forward check holds a route | `retrosynthesis/examples/route_review.py`, `retrosynthesis/references/route-review.md` |  |

How each source asks to be cited:

- [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S): Zhang G, Li H, Wang Y, et al. OpenAI4S: Code as Action, Science as Sessions. arXiv:2609.15096 (2026). doi:10.48550/arXiv.2609.15096.

Changes for Biorouter: Written for Biorouter: ml-docking-rescoring/references/molecular-docking-diffdock.md, molecular-standardization/references/datamol-medchem.md, qsar-modeling/references/benchmarks-and-leakage.md and 1 more file; edited: ml-docking-rescoring/SKILL.md, molecular-standardization/SKILL.md, pose-validation/SKILL.md and 1 more file. Of 7104 lines taken from its sources, 7104 are kept unchanged and 0 changed; 121 lines are written for Biorouter. Version 1.2.0 adds retrosynthesis/references/route-review.md and retrosynthesis/examples/route_review.py (route review adapted from OpenAI4S route_review.py and its route admission gate, MIT, with the AND/OR solved rule from OpenBioMed as an idea) and a pointer in retrosynthesis/SKILL.md and usage-guide.md, adds the reaction-step-review component (SKILL.md, usage-guide.md, examples/step_review.py, written for Biorouter), and a README row for each; every component's SKILL.md carries the new version.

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

Adapted from bioSkills by GPTomics (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:chemoinformatics/retrosynthesis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills), [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S).

Files written for Biorouter in this component:

- `retrosynthesis/references/route-review.md`: the route review guide (recomputed solved state, evidence in the duplicate signature, verdict vocabulary, text in route files is data); written for Biorouter on 2026-12-01, with the admission gate and duplicate rules adapted from OpenAI4S as its source entry states. In-house, Apache-2.0.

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

### reaction-step-review (`reaction-step-review`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from OpenAI4S (openai4s contributors) and 1 more.

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S), a repository by openai4s contributors, with Gongbo Zhang, Hao Li, Yu Wang, Mujie Lin, Liuzhenghao Lv, Yicheng Mao, Yimi Wang, Jun Zhu, Minhan Tang, Zhengxiang Jiang, Yusong Wang, Jiayu Yao, Kunpeng Ning, Dawei Pang, Yonghong Tian, Yuyang Liu, Li Yuan (MIT): the per-reaction admission checks of the retrosynthesis_planning skill (map the reactant and product pair and flag low mapping confidence, keep complete condition beams without inventing missing slots, forward top-k comparison, keep failures and disagreement, hold a route whose critical step lacks forward support), turned into a step evidence audit with its own record and verdicts. Ideas only, no text or code taken: 0 shared six-word runs between reaction-step-review's files and skills/retrosynthesis_planning/SKILL.md at c93d46a (about 4,500 words with route_review.py), measured on 2026-12-01. Version read: c93d46ada6655c11c9e8a5cb1afd5b6b97150228.
Ideas from [OpenBioMed](https://github.com/PharMolix/OpenBioMed), a repository by Pharmolix, with Yizhen Luo, Kai Yang, Siqi Fan, Massimo Hong, Suyuan Zhao, Xinrui Chen, Zikun Nie, Wen Luo, Ailin Xie, Xing Yi Liu, Jiahuan Zhang, Yushuai Wu, Zaiqing Nie (MIT): the AND/OR route tree of skills/retrosynthesis-planning (a molecule is solved when any reaction under it is, a reaction only when all its precursors are, recomputed from the leaves) and its habit of checking each proposed step forward and each leaf against availability, restated as the solved-state rule in retrosynthesis/references/route-review.md and the evidence checks of reaction-step-review. The skill's autonomous install-and-search loop, its scripts and its report template are not used. Ideas only, no text or code taken: 0 shared six-word runs between the item's files and the skill's SKILL.md, agents/retropilot.md, assets/route_report.md, references/api_endpoints.md and scripts/route_state_manager.py at 5ddc32d (about 2,900 words), measured on 2026-12-01; nothing copied. Version read: 5ddc32de1849b3e8c41dd69c71761afc27899480. Cite: Luo Y, Yang K, Hong M, et al. Code of OpenBioMed (2023), github.com/Pharmolix/OpenBioMed, as the README asks it to be cited.

Files written for Biorouter in this component:

- `reaction-step-review/examples/step_review.py`: a stdlib step evidence reviewer that returns hold, supported-for-review or stop-and-refer, never fills a missing value and treats text in its input as data; written for Biorouter on 2026-12-01. In-house, Apache-2.0.

## Ideas

- [OpenBioMed](https://github.com/PharMolix/OpenBioMed), a repository by Pharmolix, with Yizhen Luo, Kai Yang, Siqi Fan, Massimo Hong, Suyuan Zhao, Xinrui Chen, Zikun Nie, Wen Luo, Ailin Xie, Xing Yi Liu, Jiahuan Zhang, Yushuai Wu, Zaiqing Nie (MIT): the AND/OR route tree of skills/retrosynthesis-planning (a molecule is solved when any reaction under it is, a reaction only when all its precursors are, recomputed from the leaves) and its habit of checking each proposed step forward and each leaf against availability, restated as the solved-state rule in retrosynthesis/references/route-review.md and the evidence checks of reaction-step-review. The skill's autonomous install-and-search loop, its scripts and its report template are not used. Ideas only, no text or code taken: 0 shared six-word runs between the item's files and the skill's SKILL.md, agents/retropilot.md, assets/route_report.md, references/api_endpoints.md and scripts/route_state_manager.py at 5ddc32d (about 2,900 words), measured on 2026-12-01; nothing copied. Version read: 5ddc32de1849b3e8c41dd69c71761afc27899480. Cite: Luo Y, Yang K, Hong M, et al. Code of OpenBioMed (2023), github.com/Pharmolix/OpenBioMed, as the README asks it to be cited.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
