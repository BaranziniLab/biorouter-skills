# Provenance and credits: Causal Identification Gates

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from everyday-causal-skills by Robson Tigre (MIT) and 4 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [everyday-causal-skills](https://github.com/RobsonTigre/everyday-causal-skills): `RobsonTigre/everyday-causal-skills`, `skills/causal-planner/SKILL.md, skills/causal-auditor/SKILL.md` | version 40cb9c1, taken 2026-12-01 | MIT; Copyright (c) 2026 Robson Tigre | Robson Tigre; people: Robson Tigre | text: skills/causal-planner and skills/causal-auditor at 40cb9c1: the interview-first flow (state the design at once, ask one deciding question) and the audit order, reworded as SKILL.md's gate flow and the phase order of references/design-checklists.md; its lessons file that edits itself and its weak-instrument line are not carried over | `SKILL.md`, `references/design-checklists.md` |  |
| [clo-author](https://github.com/hsantanna88/clo-author): `hsantanna88/clo-author`, `.claude/agents/strategist-critic.md, .claude/skills/strategize, .claude/skills/review/templates/causal-audit-4-phases.md` | version 142c9f7, taken 2026-12-01 | MIT; Copyright (c) 2026 Hugo Sant'Anna (the licence file adds that portions are derived from claude-code-my-workflow, Copyright (c) 2026 Pedro H. C. Sant'Anna, used under the MIT License; both lines are kept) | Hugo Sant'Anna; people: Hugo Sant'Anna, Pedro H. C. Sant'Anna | text: the strategist-critic agent and strategize skill at 142c9f7: the four phases with an early stop and one checklist per design, reduced to the reduced-form designs and reworded as references/design-checklists.md and the early-stop rule in SKILL.md; the agent protocol, scoring rubric and structural branches are not used | `SKILL.md`, `references/design-checklists.md` |  |
| [claude-code-my-workflow](https://github.com/pedrohcgs/claude-code-my-workflow): `pedrohcgs/claude-code-my-workflow`, `.claude` | version fe70774, taken 2026-12-01 | MIT; Copyright (c) 2026 Pedro H. C. Sant'Anna (named in the licence file of clo-author; credited here so both copyright lines ship) | Pedro H. C. Sant'Anna; people: Pedro H. C. Sant'Anna | text: the scaffold that clo-author carries portions of; reached through clo-author, no file of this repository was taken separately | `references/design-checklists.md` | `hsantanna88/clo-author` |
| [compound-science](https://github.com/James-Traina/compound-science): `James-Traina/compound-science`, `agents/review/identification-critic.md` | version 1ddb81f, taken 2026-12-01 | MIT; Copyright (c) 2026 James Traina (the source's README says the plugin follows the compound-engineering pattern of Every; no text of that plugin is included) | James Traina; people: James Traina | text: agents/review/identification-critic.md at 1ddb81f: the questions an identification argument has to answer (exclusion, functional form, support, monotonicity, point against set identification), reduced and reworded as references/assumptions.md and the instrument and bounds notes of references/design-checklists.md; the structural and equilibrium sections and the agent setup are not used | `references/assumptions.md`, `references/design-checklists.md` |  |
| [baygent-skills](https://github.com/Learning-Bayesian-Statistics/baygent-skills): `Learning-Bayesian-Statistics/baygent-skills`, `causal-inference/` | version 18ab0de, taken 2026-12-01 | MIT; Copyright (c) 2026 Learning Bayesian Statistics | Learning Bayesian Statistics; people: Alexandre Andorra | text: causal-inference at 18ab0de: the rule to confirm the graph and the untestable assumptions with the person, the reading of refutation results as pass, marginal or fail, and the rule never to re-run a check until it passes, reworded as references/assumptions.md and references/dag-in-code.md; the Bayesian steps, the CausalPy recipes and the rules of thumb are not used | `references/assumptions.md`, `references/dag-in-code.md`, `scripts/gate_record.py` |  |

Changes for Biorouter: SKILL.md is rewritten for Biorouter as an interview-first gate with phases and an early stop; written for Biorouter: references/design-checklists.md, references/biases.md, references/assumptions.md, references/dag-in-code.md and scripts/gate_record.py with its tests; structure and wording adapted in references/design-checklists.md, references/assumptions.md and references/dag-in-code.md; corrections made on the way: the 104.7 first-stage threshold for a valid 5 percent t test belongs to Lee, McCrary, Moreira and Porter (2022), F above 10 is never the rule for instruments, a non-significant pre-trend test does not establish parallel trends, and two-way fixed effects with staggered adoption uses already-treated units as controls; the lessons file that edited itself is removed and the script reads and writes only an allowlisted record.

## Ideas

- [AER-Skills (aer-identification)](https://github.com/brycewang-stanford/AER-Skills), a repository by Bryce Wang, with Bryce Wang (MIT; LICENSE at the pin is MIT, Copyright (c) 2026 Bryce Wang): the pointers to weak-instrument-robust inference, to the pre-trend caution and to the shift-share routes; the decision tree was not used. Its rules on the first-stage F statistic are not carried over. Ideas only, no text or code taken: 6 shared six-word runs between the item's current files and skills/aer-identification at 85eae99 (4,125 words read), measured on 2026-12-01; all are author-year citations of published papers (Lee, McCrary, Moreira and Porter 2022; Goldsmith-Pinkham, Sorkin and Swift 2020; de Chaisemartin and D'Haultfoeuille 2020) or the phrases 'use already treated units as controls' and 'a high order global polynomial'. Version read: 85eae99fe5935c79c209f597a56c88899082a090.
- [Auto-Empirical Research Skills](https://github.com/brycewang-stanford/Auto-Empirical-Research-Skills), a repository by Bryce Wang, CoPaper.AI (CC-BY-SA-4.0): the original idea of a design gate before estimation, as in version 1.1.1 and still the starting point. Ideas only, no text or code taken: 213 shared six-word runs between the item's current files and the whole repository at e0f6130 (5,112,563 words read), measured on 2026-12-01; the longest run is 11 words, a list of two author-year citations, and the rest are citations of published papers, Python argument-parser boilerplate and common method phrases; no passage was copied. Version read: e0f6130670da4e442cec96745342c5a2d6455e2b. Cite: Bryce Wang. Auto-Empirical Research Skills (AERS).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Earlier versions

- Ideas for an earlier version: [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a repository by K-Dense Inc. (MIT): the statistics and tooling patterns behind version 1.1.1. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and Scientific Agent Skills at ec59a29 (2888174 words read), measured on 2026-11-27. Version read: ec59a29a03d5c40f73ab40878df04860bc00e876. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
