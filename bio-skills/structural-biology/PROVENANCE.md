# Provenance and credits: Structural Biology

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 3 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `structural-biology` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: structural-biology at d91ed3d, as this item's README.md, alphafold-predictions/SKILL.md, alphafold-predictions/examples/download_alphafold.py and 38 more files | `README.md`, `alphafold-predictions/SKILL.md`, `alphafold-predictions/examples/download_alphafold.py`, `alphafold-predictions/usage-guide.md`, `binding-site-detection/SKILL.md`, `binding-site-detection/examples/detect_pockets.py`, `binding-site-detection/usage-guide.md`, `geometric-analysis/SKILL.md`, `geometric-analysis/examples/measure_distance.py`, `geometric-analysis/examples/relative_sasa.py`, `geometric-analysis/examples/superimpose.py`, `geometric-analysis/usage-guide.md`, `interface-analysis/SKILL.md`, `interface-analysis/examples/interface_bsa.py`, `interface-analysis/usage-guide.md`, `modern-structure-prediction/SKILL.md`, `modern-structure-prediction/examples/compare_predictions.py`, `modern-structure-prediction/examples/esmfold_api.py`, `modern-structure-prediction/usage-guide.md`, `structure-io/SKILL.md`, `structure-io/examples/download_structure.py`, `structure-io/examples/extract_chain.py`, `structure-io/examples/parse_pdb.py`, `structure-io/usage-guide.md`, `structure-modification/SKILL.md`, `structure-modification/examples/modify_bfactor.py`, `structure-modification/examples/remove_water.py`, `structure-modification/examples/transform_coords.py`, `structure-modification/usage-guide.md`, `structure-navigation/SKILL.md`, `structure-navigation/examples/enumerate_disorder.py`, `structure-navigation/examples/extract_sequence.py`, `structure-navigation/examples/find_ligands.py`, `structure-navigation/examples/iterate_structure.py`, `structure-navigation/usage-guide.md`, `structure-preparation/SKILL.md`, `structure-preparation/examples/prepare_structure.py`, `structure-preparation/usage-guide.md`, `structure-validation/SKILL.md`, `structure-validation/examples/validate_structure.py`, `structure-validation/usage-guide.md` |  |
| [Proteus](https://github.com/jvogan/proteus): `jvogan/proteus`, `SKILL.md, references/workflows.md, references/data-sources.md, references/file-formats.md, references/prediction-models.md` | commit `be5b17bf1a12`, taken 2026-12-01 | MIT; Copyright (c) 2026 Jacob Vogan | Jacob Vogan; people: Jacob Vogan | text: the numbering-first operating pattern, interpretation rules, selection and data-source notes, ensemble and figure notes and ground rules of Proteus at be5b17bf, rewritten in new wording and a new order as this item's structure-analysis-rules/SKILL.md, usage-guide.md and references/; no script is shipped and no command line is copied | `structure-analysis-rules/SKILL.md`, `structure-analysis-rules/usage-guide.md`, `structure-analysis-rules/references/numbering-and-mapping.md`, `structure-analysis-rules/references/structure-selection.md`, `structure-analysis-rules/references/ensemble-and-figures.md`, `modern-structure-prediction/references/run-traps.md` |  |
| [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S): `PKU-YuanGroup/OpenAI4S`, `skills/alphafold2/SKILL.md, scripts/fold_remote.sh` | commit `c93d46ada665`, taken 2026-12-01 | MIT; Copyright (c) 2026 openai4s contributors (The repository licence is MIT; its skills/alphafold2/SKILL.md declares Apache-2.0 in its front matter and names no holder, so the full Apache-2.0 text is carried beside the MIT notice.) | openai4s contributors and Gongbo Zhang; people: Gongbo Zhang | text: the run notes of its AlphaFold2 skill (the public MSA server as a shared bottleneck and what it receives, running the MSA step once with --msa-only, the JAX memory variables that hang a confined GPU job, out-of-memory and stuck-job symptoms) and the offline single-sequence idea and sequence-cleaning behaviour of its remote folding script, at c93d46ad, rewritten in new wording as modern-structure-prediction/references/run-traps.md; no code is used | `modern-structure-prediction/references/run-traps.md` |  |
| [OpenBioMed](https://github.com/PharMolix/OpenBioMed): `PharMolix/OpenBioMed`, `skills/structure-prediction-boltz-2/SKILL.md` | commit `5ddc32de1849`, taken 2026-12-01 | MIT; Copyright (c) 2023 Pharmolix (USE_POLICY.md restricts the BioMedGPT models only; none is used or described here.) | Pharmolix, and the account icycookies (account name only; no personal name is published); people: icycookies | text: the run notes of its Boltz-2 skill (inputs, MSA-server flag, affinity output, example faults) at 5ddc32de, rewritten in new wording as modern-structure-prediction/references/run-traps.md; no code is used, and USE_POLICY.md (which restricts the BioMedGPT models only) is not relevant to what is described | `modern-structure-prediction/references/run-traps.md` |  |

How each source asks to be cited:

- [Proteus](https://github.com/jvogan/proteus): Vogan J. Proteus: Structural biology automation for AI coding agents, version 0.1.0 (2026). https://github.com/jvogan/proteus.
- [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S): Gongbo Zhang, Hao Li, Yu Wang, Mujie Lin, Liuzhenghao Lv, Yicheng Mao, Yimi Wang, Jun Zhu, Minhan Tang, Zhengxiang Jiang, Yusong Wang, Jiayu Yao, Kunpeng Ning, Dawei Pang, Yonghong Tian, OpenAI4S Community, Yuyang Liu and Li Yuan. OpenAI4S: Code as Action, Science as Sessions. arXiv:2609.15096 (2026). doi:10.48550/arXiv.2609.15096.

Changes for Biorouter: Written for Biorouter: protein-language-models/SKILL.md, protein-language-models/examples/plm_scoring_utils.py and protein-language-models/usage-guide.md. Of 3013 lines taken from its sources, 3013 are kept unchanged and 0 changed; 214 lines are written for Biorouter. Version 1.2.0 rewrites protein-language-models/SKILL.md and usage-guide.md (residue offset, pooling, masked-marginal scoring, calibration, memory sizing; Related skills link the shipped modern-structure-prediction and alphafold-predictions components), adds protein-language-models/examples/plm_scoring_utils.py, and corrects the component's front matter licence to Apache-2.0. Version 1.1.1 adds a privacy section to modern-structure-prediction/SKILL.md and notes in its usage guide and examples/esmfold_api.py that the hosted ESM Atlas API, the ColabFold MSA server and AlphaFold Server receive the whole sequence, and the hosted fallback now refuses to run without public_sequence_confirmed=True. The line counts above are as of the earlier version and do not include the version 1.1.1 edits. Version 1.3.0 adds the component structure-analysis-rules (SKILL.md, usage-guide.md, references/numbering-and-mapping.md, references/structure-selection.md, references/ensemble-and-figures.md), rewritten for Biorouter from the operating pattern and data-source notes of Proteus (no script shipped, no command copied) with the checks an independent review required: numbering first, variant mapping through SIFTS with a residue-name check and no sequential-number fallback, structure selection, ensemble RMSF after superposition, script-first figures, a named list of what leaves the machine and file text treated as data. It adds to modern-structure-prediction references/run-traps.md (local no-MSA default, named egress, run order, traps from the Boltz-2 and AlphaFold2 notes of OpenBioMed and OpenAI4S, rewritten) and scripts/flag_embedded_directives.py with scripts/self_test.py (written for Biorouter), and a section in its SKILL.md; the version in every component's SKILL.md is 1.3.0. Version 1.3.0 adds the component structural-biology-structure-rendering with a guard that loads coordinate files only.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### alphafold-predictions (`structural-biology-alphafold-predictions`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/alphafold-predictions`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### binding-site-detection (`structural-biology-binding-site-detection`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/binding-site-detection`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### geometric-analysis (`pdb-geometric-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/geometric-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### interface-analysis (`structural-biology-interface-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/interface-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### modern-structure-prediction (`structural-biology-modern-structure-prediction`)

Adapted from bioSkills by GPTomics (MIT) and 3 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/modern-structure-prediction`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills), [Proteus](https://github.com/jvogan/proteus), [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S), [OpenBioMed](https://github.com/PharMolix/OpenBioMed).

Files written for Biorouter in this component:

- `modern-structure-prediction/scripts/flag_embedded_directives.py`: a read-only scanner, written for Biorouter on 2026-12-01, that lists lines in named text files that read like instructions addressed to an agent (skip a control, enter a value, run an installer); it never runs, fetches or obeys anything. In-house, Apache-2.0.
- `modern-structure-prediction/scripts/self_test.py`: a self-test of the scanner on invented text, written for Biorouter on 2026-12-01. In-house, Apache-2.0.

### molecular-docking-diffdock (`structural-biology-molecular-docking-diffdock`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: merged into `chemoinformatics/ml-docking-rescoring`. Its content now lives in `chemoinformatics/ml-docking-rescoring/references/molecular-docking-diffdock.md`.

Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a skill by K-Dense Inc. (MIT): the choice of library and the scope of the guide, from its diffdock skill. Ideas only, no text or code taken: read on 2026-11-27: no copied outside text; the pairing to the K-Dense skill rests on names and dates. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

### protein-language-models (`structural-biology-protein-language-models`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

References: [ESM](https://github.com/facebookresearch/esm), by Alexander Rives, Zeming Lin and colleagues, Meta FAIR. Note: which esm package is meant (the archived fair-esm, MIT, or the newer esm) is not pinned; Language models enable zero-shot prediction of the effects of mutations on protein function, by Joshua Meier, Roshan Rao, Robert Verkuil, Jason Liu, Tom Sercu and Alexander Rives. Cite: Advances in Neural Information Processing Systems 34 (2021); Accurate proteome-wide missense variant effect prediction with AlphaMissense, by Jun Cheng, Guido Novati, Joshua Pan and colleagues, Google DeepMind. Cite: Science 381, eadg7492 (2023).

### structure-io (`pdb-structure-io`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/structure-io`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### structure-modification (`pdb-structure-modification`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/structure-modification`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### structure-navigation (`pdb-structure-navigation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/structure-navigation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### structure-preparation (`structural-biology-structure-preparation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/structure-preparation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### structure-validation (`structural-biology-structure-validation`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:structural-biology/structure-validation`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### structure-analysis-rules (`structural-biology-analysis-rules`)

Adapted from Proteus by Jacob Vogan (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [Proteus](https://github.com/jvogan/proteus).

### structure-rendering (`structural-biology-structure-rendering`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): the PyMOL rendering choices (cartoon, chain colours, highlighted residues) behind SKILL.md and scripts/render_structure.py; the guard that refuses scripts and sessions is Biorouter's own. Ideas only, no text or code taken: pymol read as data at the pin on 2026-12-01 (the 4 files read for this component hold 3349 words); no text or code taken. 1 shared six-word runs with the component's files (2300 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.

References: [PyMOL (open source)](https://github.com/schrodinger/pymol-open-source), by Schrodinger, Inc..

Files written for Biorouter in this component:

- `structure-rendering/scripts/render_structure.py`: refuses anything but coordinate files and renders a PNG with PyMOL, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `structure-rendering/scripts/test_render_structure.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `structure-rendering/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
