# Provenance and credits: Machine Learning

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `machine-learning` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: machine-learning at d91ed3d, as this item's README.md, atlas-mapping/SKILL.md, atlas-mapping/examples/ood_gating_demo.py and 21 more files | `README.md`, `atlas-mapping/SKILL.md`, `atlas-mapping/examples/ood_gating_demo.py`, `atlas-mapping/examples/scarches_annotation.py`, `atlas-mapping/usage-guide.md`, `biomarker-discovery/SKILL.md`, `biomarker-discovery/examples/boruta_feature_selection.py`, `biomarker-discovery/examples/lasso_biomarker.py`, `biomarker-discovery/usage-guide.md`, `model-validation/SKILL.md`, `model-validation/examples/nested_cv_biomarker.py`, `model-validation/usage-guide.md`, `omics-classifiers/SKILL.md`, `omics-classifiers/examples/logistic_regression.py`, `omics-classifiers/examples/rf_xgboost_classifier.py`, `omics-classifiers/usage-guide.md`, `prediction-explanation/SKILL.md`, `prediction-explanation/examples/lime_explanation.py`, `prediction-explanation/examples/shap_omics_classifier.py`, `prediction-explanation/usage-guide.md`, `survival-analysis/SKILL.md`, `survival-analysis/examples/competing_risks_cif.py`, `survival-analysis/examples/cox_regression.py`, `survival-analysis/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/biomarker-pipeline` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/biomarker-pipeline at d91ed3d, as this item's machine-learning-pipeline/SKILL.md, machine-learning-pipeline/examples/biomarker_pipeline.py and machine-learning-pipeline/usage-guide.md | `machine-learning-pipeline/SKILL.md`, `machine-learning-pipeline/examples/biomarker_pipeline.py`, `machine-learning-pipeline/usage-guide.md` |  |

Changes for Biorouter: Written for Biorouter: prediction-explanation/references/model-explainability-shap.md; edited: prediction-explanation/SKILL.md. Line counts against the sources were last measured at 1.1.0 and are not restated here. Version 1.2.0 retires causal-ml-dml into causal-heterogeneity-policy-learning, so its folder holds only the redirect stub, written for Biorouter; edits the related-skills line of prediction-explanation/references/model-explainability-shap.md; and moves atlas-mapping to single-cell/reference-mapping (folder removed, row kept as superseded, name never reused); README updated. Also in 1.2.0: moved in: biomarker-pipeline (from workflows, now machine-learning-pipeline).

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### atlas-mapping (`machine-learning-atlas-mapping`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `single-cell/single-cell-reference-mapping`. Source path: `GPTomics/bioSkills:machine-learning/atlas-mapping`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### biomarker-discovery (`machine-learning-biomarker-discovery`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:machine-learning/biomarker-discovery`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### causal-ml-dml (`machine-learning-causal-ml-dml`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: merged into `causal-heterogeneity-policy-learning`. Its content now lives in `causal-heterogeneity-policy-learning`.

References: [EconML](https://github.com/py-why/EconML), by Microsoft Research ALICE, now PyWhy; Double/debiased machine learning, by Victor Chernozhukov and colleagues. Cite: Double/debiased machine learning for treatment and structural parameters. The Econometrics Journal 21, C1-C68 (2018).

### model-explainability-shap (`machine-learning-model-explainability-shap`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: merged into `machine-learning/machine-learning-prediction-explanation`. Its content now lives in `machine-learning/prediction-explanation/references/model-explainability-shap.md`.

Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (MIT): the choice of library and the scope of the guide, from its shap skill. Ideas only, no text or code taken: read on 2026-11-27: no copied outside text; the pairing to the K-Dense skill rests on names and dates. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### model-validation (`machine-learning-model-validation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:machine-learning/model-validation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### omics-classifiers (`machine-learning-omics-classifiers`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:machine-learning/omics-classifiers`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### prediction-explanation (`machine-learning-prediction-explanation`)

Adapted from bioSkills by GPTomics (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:machine-learning/prediction-explanation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `prediction-explanation/references/model-explainability-shap.md`: written for Biorouter (the body diff matched it to no source). Ideas-derived, Apache-2.0. Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (MIT): the choice of library and the scope of the guide, from its shap skill. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### survival-analysis (`machine-learning-survival-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:machine-learning/survival-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### machine-learning-pipeline (`machine-learning-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/biomarker-pipeline`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
