# Provenance and credits: Chemoinformatics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `chemoinformatics` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text, data: chemoinformatics at d91ed3d, as this item's README.md, admet-prediction/SKILL.md, admet-prediction/examples/predict_admet.py and 58 more files | `README.md`, `admet-prediction/SKILL.md`, `admet-prediction/examples/predict_admet.py`, `admet-prediction/usage-guide.md`, `conformer-generation/SKILL.md`, `conformer-generation/examples/gen_conformers.py`, `conformer-generation/usage-guide.md`, `covalent-design/SKILL.md`, `covalent-design/examples/warhead_classifier.py`, `covalent-design/usage-guide.md`, `free-energy-calculations/SKILL.md`, `free-energy-calculations/examples/openfe_rbfe.py`, `free-energy-calculations/usage-guide.md`, `generative-design/SKILL.md`, `generative-design/examples/reinvent_mpo.toml`, `generative-design/usage-guide.md`, `ml-docking-rescoring/SKILL.md`, `ml-docking-rescoring/examples/ml_hybrid_dock.sh`, `ml-docking-rescoring/usage-guide.md`, `molecular-descriptors/SKILL.md`, `molecular-descriptors/examples/calculate_descriptors.py`, `molecular-descriptors/usage-guide.md`, `molecular-io/SKILL.md`, `molecular-io/examples/molecule_io.py`, `molecular-io/usage-guide.md`, `molecular-standardization/SKILL.md`, `molecular-standardization/examples/standardize_library.py`, `molecular-standardization/usage-guide.md`, `pharmacophore-modeling/SKILL.md`, `pharmacophore-modeling/examples/pharmacophore.py`, `pharmacophore-modeling/usage-guide.md`, `pose-validation/SKILL.md`, `pose-validation/examples/validate_poses.py`, `pose-validation/usage-guide.md`, `protac-degraders/SKILL.md`, `protac-degraders/examples/protac_enumerate.py`, `protac-degraders/usage-guide.md`, `qsar-modeling/SKILL.md`, `qsar-modeling/examples/chemprop_pipeline.sh`, `qsar-modeling/usage-guide.md`, `reaction-enumeration/SKILL.md`, `reaction-enumeration/examples/enumerate_reactions.py`, `reaction-enumeration/usage-guide.md`, `retrosynthesis/SKILL.md`, `retrosynthesis/examples/aizynth_batch.py`, `retrosynthesis/usage-guide.md`, `scaffold-analysis/SKILL.md`, `scaffold-analysis/examples/scaffold_split.py`, `scaffold-analysis/usage-guide.md`, `shape-similarity/SKILL.md`, `shape-similarity/examples/shape_search.py`, `shape-similarity/usage-guide.md`, `similarity-searching/SKILL.md`, `similarity-searching/examples/similarity_search.py`, `similarity-searching/usage-guide.md`, `substructure-search/SKILL.md`, `substructure-search/examples/substructure_search.py`, `substructure-search/usage-guide.md`, `virtual-screening/SKILL.md`, `virtual-screening/examples/virtual_screen.py`, `virtual-screening/usage-guide.md` |  |
| [OpenBioMed](https://github.com/PharMolix/OpenBioMed): `PharMolix/OpenBioMed`, `skills/drug-drug-interaction-analysis` | commit `5ddc32de1849`, taken 2026-12-01 | MIT; Copyright (c) 2023 Pharmolix | Pharmolix, and the account icycookies (account name only; no personal name is published); people: icycookies, Yizhen Luo, Kai Yang, Siqi Fan, Massimo Hong, Suyuan Zhao, Xinrui Chen, Zikun Nie, Wen Luo, Ailin Xie, Xing Yi Liu, Jiahuan Zhang, Yushuai Wu, Zaiqing Nie | text: the resolve, query, report workflow and the CI and P severity legend of skills/drug-drug-interaction-analysis at 5ddc32de, rebuilt to fail closed and restated in new wording as this item's drug-drug-interaction/SKILL.md, usage-guide.md and references/kegg-ddi-notes.md; no code is copied | `drug-drug-interaction/SKILL.md`, `drug-drug-interaction/usage-guide.md`, `drug-drug-interaction/references/kegg-ddi-notes.md` |  |
| [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S): `PKU-YuanGroup/OpenAI4S`, `skills/retrosynthesis_planning` | commit `c93d46ada665`, taken 2026-12-01 | MIT; Copyright (c) 2026 openai4s contributors | openai4s contributors; people: Gongbo Zhang, Hao Li, Yu Wang, Mujie Lin, Liuzhenghao Lv, Yicheng Mao, Yimi Wang, Jun Zhu, Minhan Tang, Zhengxiang Jiang, Yusong Wang, Jiayu Yao, Kunpeng Ning, Dawei Pang, Yonghong Tian, Yuyang Liu, Li Yuan | code, text: the route de-duplication and diversity selection of skills/retrosynthesis_planning/route_review.py (route signature over reactions and leaves, the feature-set Jaccard comparison, greedy diverse selection that fills to the limit and marks relaxed routes) and the route admission gate of its SKILL.md (stock closure is not feasibility, check every reaction of a frozen route independently, keep failures), rewritten as retrosynthesis/examples/route_review.py and retrosynthesis/references/route-review.md; the signature there also carries stock and forward-check state, SMILES canonicalisation is explicit, and a missing stock record, an unsolved tree or an unsupported forward check holds a route | `retrosynthesis/examples/route_review.py`, `retrosynthesis/references/route-review.md` |  |
| [OpenBioMed](https://github.com/PharMolix/OpenBioMed): `PharMolix/OpenBioMed`, `skills/chembl-query, skills/drug-lead-analysis, skills/protein-ligand-binding-analysis-plip, skills/target-drug-report, skills/target-based-lead-design, skills/binding-affinity-prediction-prodigy` | commit `5ddc32de1849`, taken 2026-12-01 | MIT; Copyright (c) 2023 Pharmolix | Pharmolix; people: Yizhen Luo, Kai Yang, Siqi Fan, Massimo Hong, Suyuan Zhao, Xinrui Chen, Zikun Nie, Wen Luo, Ailin Xie, Xing Yi Liu, Jiahuan Zhang, Yushuai Wu, Zaiqing Nie | text: the steps, query types, output fields, reading tables and report sections of six OpenBioMed skills at 5ddc32de (chembl-query, drug-lead-analysis, protein-ligand-binding-analysis-plip, target-drug-report, target-based-lead-design, binding-affinity-prediction-prodigy), restated in new wording as the SKILL.md, usage guide and ChEMBL reference of four components, with new checks, controls, failure modes and fail-closed rules; the code, example scripts, HTML template, evals and the model-driven design workflow were not taken, and neither were the market and investment sections nor the built-in-knowledge fallback of the target drug report | `ligand-docking-poses/SKILL.md`, `ligand-docking-poses/usage-guide.md`, `compound-screen-analysis/SKILL.md`, `compound-screen-analysis/usage-guide.md`, `compound-screen-analysis/references/chembl-activity-queries.md`, `drug-target-assessment/SKILL.md`, `drug-target-assessment/usage-guide.md`, `drug-landscape-report/SKILL.md`, `drug-landscape-report/usage-guide.md` |  |

How each source asks to be cited:

- [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S): Zhang G, Li H, Wang Y, et al. OpenAI4S: Code as Action, Science as Sessions. arXiv:2609.15096 (2026). doi:10.48550/arXiv.2609.15096.
- [OpenBioMed](https://github.com/PharMolix/OpenBioMed): Luo Y, Yang K, Fan S, Hong M, Zhao S, Chen X, Nie Z, Luo W, Xie A, Liu XY, Zhang J, Wu Y, Nie Z. Code of OpenBioMed. 2023. https://github.com/Pharmolix/OpenBioMed.

Changes for Biorouter: Written for Biorouter: ml-docking-rescoring/references/molecular-docking-diffdock.md, molecular-standardization/references/datamol-medchem.md, qsar-modeling/references/benchmarks-and-leakage.md and 1 more file; edited: ml-docking-rescoring/SKILL.md, molecular-standardization/SKILL.md, pose-validation/SKILL.md and 1 more file. Of 7104 lines taken from its sources, 7104 are kept unchanged and 0 changed; 121 lines are written for Biorouter. Version 1.1.1: qsar-modeling/SKILL.md replaces the deprecated GetMorganFingerprintAsBitVect bitInfo form with the rdFingerprintGenerator AdditionalOutput form (not run in the packaging environment, which had no RDKit). Version 1.2.0 adds drug-drug-interaction, a research-only, fail-closed lookup of the interaction pairs KEGG lists among named drugs, rebuilt for Biorouter from the idea and severity legend of skills/drug-drug-interaction-analysis in PharMolix/OpenBioMed at 5ddc32de (MIT): its SKILL.md, usage-guide.md and references/kegg-ddi-notes.md are in new wording, and its script, self-test and four invented examples are written for Biorouter. Changes from the source: an unknown pair is never reported as no interaction, every failure is NOT_CHECKED, only the CI and P codes are mapped, no score or similarity probability, privacy rules before any call, no code taken. Version 1.2.0 adds the component chemoinformatics-bioactivity-data-curation with a curation script, and corrects the claim that ChEMBL cannot be queried by PubMed id. Version 1.2.0 adds retrosynthesis/references/route-review.md and retrosynthesis/examples/route_review.py (route review adapted from OpenAI4S route_review.py and its route admission gate, MIT, with the AND/OR solved rule from OpenBioMed as an idea) and a pointer in retrosynthesis/SKILL.md and usage-guide.md, adds the reaction-step-review component (SKILL.md, usage-guide.md, examples/step_review.py, written for Biorouter), and a README row for each; every component's SKILL.md carries the new version. Version 1.2.0 adds four components, ligand-docking-poses, compound-screen-analysis, drug-target-assessment and drug-landscape-report. Their SKILL.md, usage guides and the ChEMBL reference restate in new wording the steps, query types and reading tables of six OpenBioMed skills, with controls, failure modes and fail-closed rules added; each ships a standard-library example script written for Biorouter. The other components are unchanged apart from their version.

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

Sources: [bioSkills](https://github.com/GPTomics/bioSkills), [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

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

### bioactivity-data-curation (`chemoinformatics-bioactivity-data-curation`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from research-superpower (checking-chembl) (Kurt Thorn).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [research-superpower (checking-chembl)](https://github.com/kthorn/research-superpower), a skill by Kurt Thorn, with Kurt Thorn (MIT): the idea of checking whether a paper is in ChEMBL before reading its tables, behind the document check in SKILL.md and scripts/bioactivity_curate.py; the upstream claim that ChEMBL cannot be queried by PubMed id is wrong and is corrected here. Ideas only, no text or code taken: checking-chembl read as data at the pin on 2026-12-01 (the 7 files read for this component hold 11223 words); no text or code taken. 8 shared six-word runs with the component's files (3399 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 2affbfea08b584465207680b906e208de52c4669.
Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a repository by K-Dense Inc., with Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner (MIT): the choice of Therapeutics Data Commons benchmark tasks and splits named in SKILL.md. Ideas only, no text or code taken: pytdc read as data at the pin on 2026-12-01 (the 7 files read for this component hold 11223 words); no text or code taken. 8 shared six-word runs with the component's files (3399 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: c21d13b3cc2894680229ba9959a53281acb9200e. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

References: [ChEMBL](https://www.ebi.ac.uk/chembl/), by EMBL-EBI. Cite: Zdrazil B, Felix E, Hunter F and colleagues. The ChEMBL Database in 2023: a drug discovery platform spanning multiple bioactivity data types and time periods. Nucleic Acids Research 52, D1180-D1192 (2024); [Therapeutics Data Commons](https://tdcommons.ai/), by Kexin Huang, Marinka Zitnik and colleagues. Cite: Huang K, Fu T, Gao W and colleagues. Therapeutics Data Commons: Machine Learning Datasets and Tasks for Drug Discovery and Development. NeurIPS Datasets and Benchmarks (2021).

Files written for Biorouter in this component:

- `bioactivity-data-curation/scripts/bioactivity_curate.py`: plans bounded ChEMBL document and activity queries and curates a saved activity export offline with every drop counted, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `bioactivity-data-curation/scripts/test_bioactivity_curate.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `bioactivity-data-curation/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

### reaction-step-review (`reaction-step-review`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from OpenAI4S (openai4s contributors) and 1 more.

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S), a repository by openai4s contributors, with Gongbo Zhang, Hao Li, Yu Wang, Mujie Lin, Liuzhenghao Lv, Yicheng Mao, Yimi Wang, Jun Zhu, Minhan Tang, Zhengxiang Jiang, Yusong Wang, Jiayu Yao, Kunpeng Ning, Dawei Pang, Yonghong Tian, Yuyang Liu, Li Yuan (MIT): the per-reaction admission checks of the retrosynthesis_planning skill (map the reactant and product pair and flag low mapping confidence, keep complete condition beams without inventing missing slots, forward top-k comparison, keep failures and disagreement, hold a route whose critical step lacks forward support), turned into a step evidence audit with its own record and verdicts. Ideas only, no text or code taken: 0 shared six-word runs between reaction-step-review's files and skills/retrosynthesis_planning/SKILL.md at c93d46a (about 4,500 words with route_review.py), measured on 2026-12-01. Version read: c93d46ada6655c11c9e8a5cb1afd5b6b97150228.
Ideas from [OpenBioMed](https://github.com/PharMolix/OpenBioMed), a repository by Pharmolix, with Yizhen Luo, Kai Yang, Siqi Fan, Massimo Hong, Suyuan Zhao, Xinrui Chen, Zikun Nie, Wen Luo, Ailin Xie, Xing Yi Liu, Jiahuan Zhang, Yushuai Wu, Zaiqing Nie (MIT): the AND/OR route tree of skills/retrosynthesis-planning (a molecule is solved when any reaction under it is, a reaction only when all its precursors are, recomputed from the leaves) and its habit of checking each proposed step forward and each leaf against availability, restated as the solved-state rule in retrosynthesis/references/route-review.md and the evidence checks of reaction-step-review. The skill's autonomous install-and-search loop, its scripts and its report template are not used. Ideas only, no text or code taken: 0 shared six-word runs between the item's files and the skill's SKILL.md, agents/retropilot.md, assets/route_report.md, references/api_endpoints.md and scripts/route_state_manager.py at 5ddc32d (about 2,900 words), measured on 2026-12-01; nothing copied. Version read: 5ddc32de1849b3e8c41dd69c71761afc27899480. Cite: Luo Y, Yang K, Hong M, et al. Code of OpenBioMed (2023), github.com/Pharmolix/OpenBioMed, as the README asks it to be cited.

Files written for Biorouter in this component:

- `reaction-step-review/examples/step_review.py`: a stdlib step evidence reviewer that returns hold, supported-for-review or stop-and-refer, never fills a missing value and treats text in its input as data; written for Biorouter on 2026-12-01. In-house, Apache-2.0.

### ligand-docking-poses (`ligand-docking-poses`)

Adapted from OpenBioMed by Pharmolix, and the account icycookies (account name only; no personal name is published) (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `PharMolix/OpenBioMed:skills/protein-ligand-binding-analysis-plip`.

Sources: [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

Files written for Biorouter in this component:

- `ligand-docking-poses/examples/pose_interactions.py`: a standard-library summary of a protein-ligand contact table per pose, with named key residues contacted or missing, written for Biorouter on 2026-12-01; it reads one CSV and writes new files only. Made by the Baranzini Lab (Wanjun Gu, UCSF). In-house, Apache-2.0.

### compound-screen-analysis (`compound-screen-analysis`)

Adapted from OpenBioMed by Pharmolix, and the account icycookies (account name only; no personal name is published) (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `PharMolix/OpenBioMed:skills/chembl-query`.

Sources: [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

Files written for Biorouter in this component:

- `compound-screen-analysis/examples/screen_enrichment.py`: a standard-library ROC AUC, enrichment factor and BEDROC calculator with a seeded bootstrap interval, written for Biorouter on 2026-12-01; it reads one CSV and writes new files only. Made by the Baranzini Lab (Wanjun Gu, UCSF). In-house, Apache-2.0.

### drug-target-assessment (`drug-target-assessment`)

Adapted from OpenBioMed by Pharmolix, and the account icycookies (account name only; no personal name is published) (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `PharMolix/OpenBioMed:skills/chembl-query`.

Sources: [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

Files written for Biorouter in this component:

- `drug-target-assessment/examples/target_scorecard.py`: a standard-library scorecard writer that grades evidence by dimension, marks gaps as not assessed and gives no composite score, written for Biorouter on 2026-12-01; it reads one JSON file and writes a new Markdown file only. Made by the Baranzini Lab (Wanjun Gu, UCSF). In-house, Apache-2.0.

### drug-landscape-report (`drug-landscape-report`)

Adapted from OpenBioMed by Pharmolix, and the account icycookies (account name only; no personal name is published) (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `PharMolix/OpenBioMed:skills/target-drug-report`.

Sources: [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

Files written for Biorouter in this component:

- `drug-landscape-report/examples/trial_ledger.py`: a standard-library trial-registry export tabulator that removes repeated trial numbers and flags an incomplete export, written for Biorouter on 2026-12-01; it reads one CSV and writes a new Markdown file only. Made by the Baranzini Lab (Wanjun Gu, UCSF). In-house, Apache-2.0.

## Ideas

- [OpenBioMed](https://github.com/PharMolix/OpenBioMed), a repository by Pharmolix, with Yizhen Luo, Kai Yang, Siqi Fan, Massimo Hong, Suyuan Zhao, Xinrui Chen, Zikun Nie, Wen Luo, Ailin Xie, Xing Yi Liu, Jiahuan Zhang, Yushuai Wu, Zaiqing Nie (MIT): the AND/OR route tree of skills/retrosynthesis-planning (a molecule is solved when any reaction under it is, a reaction only when all its precursors are, recomputed from the leaves) and its habit of checking each proposed step forward and each leaf against availability, restated as the solved-state rule in retrosynthesis/references/route-review.md and the evidence checks of reaction-step-review. The skill's autonomous install-and-search loop, its scripts and its report template are not used. Ideas only, no text or code taken: 0 shared six-word runs between the item's files and the skill's SKILL.md, agents/retropilot.md, assets/route_report.md, references/api_endpoints.md and scripts/route_state_manager.py at 5ddc32d (about 2,900 words), measured on 2026-12-01; nothing copied. Version read: 5ddc32de1849b3e8c41dd69c71761afc27899480. Cite: Luo Y, Yang K, Hong M, et al. Code of OpenBioMed (2023), github.com/Pharmolix/OpenBioMed, as the README asks it to be cited.

## Data and services

- [ChEMBL web services](https://www.ebi.ac.uk/chembl/api/data), a service by EMBL-EBI. Terms: Not read in full: ChEMBL data are released under CC BY-SA 3.0 (a share-alike licence) and the web services under EMBL-EBI terms of use. How it is used: called at run time by the bioactivity-data-curation component (document and activity queries). Cite: Zdrazil B and colleagues. Nucleic Acids Research 52, D1180-D1192 (2024).
- [PubChem BioAssay](https://pubchem.ncbi.nlm.nih.gov/), a service by NCBI, National Library of Medicine. Terms: Not read in full: PubChem records carry the terms of the depositing source, and NCBI's data use policy applies. How it is used: named as a source in the bioactivity-data-curation component; the bundled script does not call it.
- [BindingDB](https://www.bindingdb.org/), a service by BindingDB (Michael K. Gilson and colleagues, University of California San Diego). Terms: Not read in full: BindingDB states its own data licence and asks for citation; read it before redistributing a derived table. How it is used: named as a source in the bioactivity-data-curation component; the bundled script does not call it.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
