# Provenance and credits: Pharmacometrics PK/PD

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/pkpd-modeling` | commit `c21d13b3cc28`, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis | code, text: skills/pkpd-modeling at c21d13b: its 11 scripts, 2 assets and 13 reference pages, as this item's scripts/\_common.py, scripts/\_models.py, scripts/nca.py and 23 more files; its SKILL.md, whose workflow this item's SKILL.md follows in new wording | `scripts/_common.py`, `scripts/_models.py`, `scripts/allometry_and_fih.py`, `scripts/bioequivalence.py`, `scripts/check_popk_dataset.py`, `scripts/ddi_static.py`, `scripts/exposure_response.py`, `scripts/fit_compartmental.py`, `scripts/nca.py`, `scripts/simulate_regimen.py`, `scripts/tdm_bayes.py`, `assets/nca-reporting-checklist.md`, `assets/popk-analysis-plan.md`, `references/bioequivalence.md`, `references/dataset-standards.md`, `references/ddi-and-qt.md`, `references/nca-conventions.md`, `references/pbpk.md`, `references/pd-and-exposure-response.md`, `references/population-pk.md`, `references/regulatory-guidance.md`, `references/software-ecosystem.md`, `references/special-populations.md`, `references/structural-models.md`, `references/tdm-research-only.md`, `references/tmdd-and-biologics.md` |  |
| [ToolUniverse](https://github.com/mims-harvard/ToolUniverse): `mims-harvard/ToolUniverse`, `skills/tooluniverse-pharmacokinetics` | version 1.5.11, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file's appendix reads "Copyright \[2025\] \[ToolUniverse team\]", a template line that names no holder; the repository has no NOTICE file; people: Shanghua Gao is the commit author of 41b0f04 (2026-06-03), the only commit on the folder's SKILL.md and script | ToolUniverse team (Shanghua Gao and colleagues; lead Marinka Zitnik); people: Shanghua Gao | text: skills/tooluniverse-pharmacokinetics at 23168a5: its SKILL.md, rewritten as this item's references/nca-interpretation-and-bioavailability.md (the data-preparation table, the reading table, the bioavailability definition and the quality traps); its scripts/nca_from_csv.py was read for comparison and no code was taken | `references/nca-interpretation-and-bioavailability.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.
- [ToolUniverse](https://github.com/mims-harvard/ToolUniverse): Shanghua Gao, Richard Zhu, Pengwei Sui, Zhenglun Kong, Sufian Aldogom, Yepeng Huang, Ayush Noori, Reza Shamji, Krishna Parvataneni, Theodoros Tsiligkaridis and Marinka Zitnik. Democratizing AI scientists using ToolUniverse. arXiv:2509.23426 (2025).

Changes for Biorouter: SKILL.md is written for Biorouter after the upstream's workflow; scripts/bioavailability.py, scripts/test_pkpd.py, references/nca-interpretation-and-bioavailability.md and references/evidence-and-limits.md are new. Every script gained pinned numpy and scipy in its header and an isolated-mode import path; exposure_response.py takes the logistic covariance from the exact observed information instead of a quasi-Newton estimate; tdm_bayes.py refuses to run without --research-only, prints no dose and reports a target-to-model AUC ratio in place of a daily dose; allometry_and_fih.py treats the maturation constants as placeholders and raises a finding while they are used, and one rule-of-exponents sentence is corrected; check_popk_dataset.py reports non-numeric and split IDs once; the reference pages say which facts are the upstream's own review; references/antimicrobial-and-tdm.md became references/tdm-research-only.md; the upstream citing section and its reference to a test folder outside the skill were removed; em dashes were replaced. Of 5694 lines taken from its sources, 5602 are kept unchanged and 92 changed.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
