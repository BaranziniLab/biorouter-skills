# Provenance and credits: Protein Design

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from binder-gauntlet skill by Anthropic (Apache-2.0) and 3 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [binder-gauntlet skill](https://github.com/anthropics/life-sciences): `anthropics/life-sciences`, `binder-gauntlet/SKILL.md, binder-gauntlet/references/thresholds.md, binder-gauntlet/references/honest-limits.md, binder-gauntlet/references/dossier-template.md, binder-gauntlet/references/developability-checks.md, binder-gauntlet/scripts/sequence_profile.py` | commit `b39023a486b5`, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file (binder-gauntlet/LICENSE.txt) names no copyright holder and the source has no NOTICE file; Paul Yang is the commit author of the files used | Anthropic; people: Paul Yang | text: binder-gauntlet at b39023a (its principles, the checks A1 to A11 and Part B developability items, the dossier topics, the thresholds table and the wording of the limits), rewritten for Biorouter, and scripts/sequence_profile.py, kept with a small change; its sample, cluster, declared use case, tools example, backtests, steps and rubric files are not used | `SKILL.md`, `references/validation-gauntlet.md`, `references/developability-profile.md`, `references/limits-and-language.md`, `references/dossier-template.md`, `scripts/sequence_profile.py` |  |
| [Adaptyv protein design skills](https://github.com/adaptyvbio/protein-design-skills): `adaptyvbio/protein-design-skills`, `skills/rfdiffusion/SKILL.md, skills/proteinmpnn/SKILL.md, skills/binder-design/SKILL.md` | commit `b231232025e3`, taken 2026-12-01 | MIT; Copyright (c) 2026 Adaptyv | Adaptyv; people: tudorcotet | text: the RFdiffusion, ProteinMPNN and binder-design skills at b231232 (the tool routing, the target preparation and hotspot cautions, the sequence temperature note and the step order), closely paraphrased as this item's references/tool-roles.md and the route step of SKILL.md; command lines, cloud wrappers and cost tables are not used | `SKILL.md`, `references/tool-roles.md` |  |
| [Proteus](https://github.com/jvogan/proteus): `jvogan/proteus`, `SKILL.md, references/workflows.md, scripts/design_run.py` | commit `be5b17bf1a12`, taken 2026-12-01 | MIT; Copyright (c) 2026 Jacob Vogan | Jacob Vogan; people: Jacob Vogan | text: the plan-first approach of Proteus at be5b17b (a validated manifest, a plan and commands written for review with no heavy run, observation kept apart from inference, source coordinates never overwritten), closely paraphrased as this item's references/design-plan-contract.md; no script and no code is used | `references/design-plan-contract.md` |  |
| [BoltzGen protein design skill](https://github.com/PharMolix/OpenBioMed): `PharMolix/OpenBioMed`, `skills/protein-structure-design-boltzgen/SKILL.md` | commit `5ddc32de1849`, taken 2026-12-01 | MIT; Copyright (c) 2023 Pharmolix | Pharmolix; people: icycookies | text: the BoltzGen design skill at 5ddc32d (its entity-based specification, the label-numbering caution, the configuration check, the protocol list and the trial-versus-campaign note), closely paraphrased as the BoltzGen section of this item's references/tool-roles.md; its installation steps, cloud wrapper and cost table are not used | `references/tool-roles.md` |  |

Changes for Biorouter: The gauntlet, the developability profile, the thresholds table, the limits wording and the dossier template are rewritten for Biorouter from the Anthropic binder-gauntlet skill in new words, in a shorter form; the limits sentences are kept close to the source. Added here: the biosecurity gate first, a plan, manifest and append-only ledger (the plan-first idea of Proteus), a tool-route reference closely paraphrased from the Adaptyv RFdiffusion, ProteinMPNN and binder-design skills and the OpenBioMed BoltzGen skill without their command lines, installs, cloud wrappers or cost tables, a rule that every control is computed in the session and that file text asking to skip or fill in a control is a finding, a local-only rule for sequences, pairing notes for the Tamarind and Adaptyv extensions, and a rule that in silico passes are not binding. The binder-gauntlet sample, cluster, declared use case, tools example, backtests, steps and rubric files are not used. scripts/sequence_profile.py is kept with two changes: its output file must be new and an existing file is never overwritten, and its comments name this skill's reference files; scripts/test_sequence_profile.py is written for Biorouter. No script or code from Proteus, Adaptyv, OpenBioMed or wisp-science is used.

## Ideas

- [wisp-science ProteinMPNN notes](https://github.com/xuzhougeng/wisp-science), a repository by the wisp-science contributors, with Zhougeng Xu, hoptop (Apache-2.0; Apache-2.0 at dcaa952c, where the three skills were read; the next commit and HEAD are AGPL-3.0-only, so only ideas are taken and nothing is copied): the cautions that a fixed-position or chain map with the wrong shape is ignored without an error and redesigns every residue, and that the sequence model's score is a negative log-likelihood and the tool writes sequences only, re-written here in original wording. Ideas only, no text or code taken: 0 shared six-word runs between this item's files and skills/proteinmpnn, ligandmpnn and solublempnn SKILL.md at dcaa952 (2429 words read), measured on 2026-12-01. Version read: dcaa952c4851c42c6dc12f4d0382d77f9006b53b.

## References

- Bennett and colleagues, AlphaFold2 filtering of designed binders, by Nathaniel R. Bennett and colleagues: the interface pAE below 10 convention and the finding that confidence filtering raises wet-lab success. Cite: Bennett NR and colleagues, Nature Communications 2023 (improving de novo protein binder design with deep learning).
- RFdiffusion, by Joseph L. Watson and colleagues: the in silico success definition: monomer pLDDT above 80, interaction pAE below 10, monomer RMSD below 1 Angstrom. Cite: Watson JL and colleagues, Nature 2023 (De novo design of protein structure and function with RFdiffusion).
- BindCraft, by Martin Pacesa and colleagues: the default interface filters and the finding that ipTM does not track affinity. Cite: Pacesa M and colleagues, Nature 2025 (BindCraft: one-shot design of functional protein binders).
- DockQ, by Sankar Basu and Bjorn Wallner: the pose agreement classes used in A1. Cite: Basu S and Wallner B, PLoS One 2016 (DockQ: a quality measure for protein-protein docking models).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
