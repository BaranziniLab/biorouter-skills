# Provenance and credits: Econometrics Toolkit

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from pyfixest by py-econometrics (The PyFixest Authors) (MIT) and 5 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [pyfixest](https://github.com/py-econometrics/pyfixest): `py-econometrics/pyfixest`, `pyfixest/skills/pyfixest` | version 53349e6, taken 2026-12-01 | MIT; Copyright (c) 2022 pyfixest authors (the skill sits inside the package tree under the repository's LICENSE.md; its front matter has no licence key of its own; CITATION.cff names 'The PyFixest Authors') | py-econometrics (The PyFixest Authors); people: Alexander Fischer | text: pyfixest/skills/pyfixest (SKILL.md and references/formula-syntax.md, inference.md, coming-from-fixest.md, migrating-to-0.70.md) at 53349e6, rewritten as this item's references/python-pyfixest.md | `references/python-pyfixest.md` |  |
| [event-studies](https://github.com/dariia-m/my_claude_skills): `dariia-m/my_claude_skills`, `event-studies` | version 4ad3aac, taken 2026-12-01 | MIT; Copyright (c) 2026 Dariia Mykhailyshyna (the folder holds a lowercase skill.md whose front matter name is event-study; the repository has no per-folder licence, so the root MIT applies) | Dariia Mykhailyshyna; people: Dariia Mykhailyshyna | text: event-studies (skill.md, traditional-event-study.md, modern-extensions.md, diagnostics-and-testing.md) at 4ad3aac, as the decision order, estimator sections and diagnostics of this item's references/event-studies-r.md | `references/event-studies-r.md` |  |
| [CausalPy](https://github.com/pymc-labs/CausalPy): `pymc-labs/CausalPy`, `causalpy/skills` | version 70104ad, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file names no copyright holder (it is the unfilled Apache template) and the repository has no NOTICE file; pyproject.toml names Ben Vincent as author; the README asks to be cited as PyMC Labs | PyMC Labs; people: Benjamin T. Vincent, Carlos Trujillo | code, text: causalpy/skills (choosing-causalpy-methods, running-causalpy-experiments and running-placebo-analysis) at 70104ad, as the capability table, workflow, two constructor examples and the check list of this item's references/causalpy.md | `references/causalpy.md` |  |
| [AER-Skills](https://github.com/brycewang-stanford/AER-Skills): `brycewang-stanford/AER-Skills`, `skills/aer-tables-figures, skills/aer-statspai, skills/aer-robustness` | version 1.5.0, taken 2026-12-01 | MIT; Copyright (c) 2026 Bryce Wang (the repository's own README notes that its aer-replication skill and references/aea-package-checklist.md take a different template; those files are not used) | Bryce Wang; people: Bryce Wang | text: skills/aer-tables-figures (SKILL.md and references/exhibit-cookbook.md), skills/aer-statspai (SKILL.md) and skills/aer-robustness (references/robustness-menu.md) at 85eae99, as the table, figure and note conventions, the cross-check advice and the robustness-table advice of this item's references/exhibits.md | `references/exhibits.md` |  |
| [compound-science](https://github.com/James-Traina/compound-science): `James-Traina/compound-science`, `agents/review/econometric-reviewer.md` | version 1ddb81f, taken 2026-12-01 | MIT; Copyright (c) 2026 James Traina (the source's README says the plugin follows the compound-engineering pattern of Every; no text of that plugin is included) | James Traina; people: James Traina | text: agents/review/econometric-reviewer.md at 1ddb81f, as the review order and checklists of this item's references/review-checklist.md, with four statements corrected | `references/review-checklist.md` |  |
| [edgartools](https://github.com/dgunning/edgartools): `dgunning/edgartools`, `edgar/ai/skills` | version fcf847e, taken 2026-12-01 | MIT; Copyright (c) 2022-present Dwight Gunning \<dgunning@gmail.com\> | Dwight Gunning; people: Dwight Gunning | code, text: edgar/ai/skills (core, financials and xbrl skill.yaml and sharp-edges.yaml, and core/SKILL.md) at fcf847e, rewritten as the sharp-edges guide references/edgar-edgartools.md | `references/edgar-edgartools.md` |  |

How each source asks to be cited:

- [CausalPy](https://github.com/pymc-labs/CausalPy): PyMC Labs. CausalPy: Causal inference for quasi-experiments in Python (2026).
- [AER-Skills](https://github.com/brycewang-stanford/AER-Skills): Bryce Wang. AER-Skills: an identification-first agent skill stack for top-5 economics manuscripts (v1.5.0, 2026).

Changes for Biorouter: SKILL.md is rewritten for Biorouter and every guide under references/ is written for Biorouter, with the structure and some wording of the sources above adapted; the K-Dense statsmodels guide taken in 1.1.0 is replaced by a pointer to the statistical-modeling-bayes skill, which holds the one copy. Corrections made on the way: the not-yet-treated pitfall (the problem is already-treated controls), the permutation test for staggered designs, the 104.7 attribution (Lee, McCrary, Moreira and Porter, not Montiel Olea and Pflueger), the claim that the omitted event period should be re-examined, the pyfixest variance spelling and the IV class names. Added without an upstream: guides on Stata correctness, dynamic panels, Mundlak, shift-share designs, log and asinh outcomes, decompositions and the series specification card; three scripts with tests. Made by the Baranzini Lab (Wanjun Gu, UCSF): the parts without an upstream.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
