# Provenance and credits: Psychometrics, SEM, and Measurement

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Diverga by Hosung You (MIT) and 3 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Diverga](https://github.com/HosungYou/Diverga): `HosungYou/Diverga`, `skills/d4` | commit `2d3013f01c2d`, taken 2026-12-01 | MIT; Copyright (c) 2026 Hosung You | Hosung You; people: Hosung You | text: the staged scale development process, content validity steps and five sources of validity evidence of the d4 instrument developer skill (skills/d4/SKILL.md at 2d3013f), rewritten and corrected as references/instrument-development.md and the validity parts of references/validity-evidence.md | `references/instrument-development.md`, `references/validity-evidence.md` |  |
| [research-co-pilot](https://github.com/Marazii/research-co-pilot): `Marazii/research-co-pilot`, `skills/survey-design` | commit `404dd5836da5`, taken 2026-12-01 | MIT; Copyright (c) 2026 Maya Arazi | Maya Arazi; people: Maya Arazi | text: the item-writing checklist, common pitfalls, response scale choice, ordering, pilot and translation steps of the survey-design skill (skills/survey-design/SKILL.md at 404dd58), rewritten as the item-writing and response-format sections of references/instrument-development.md | `references/instrument-development.md` |  |
| [research-methods](https://github.com/phdemotions/research-methods): `phdemotions/research-methods`, `.claude/skills/process-model` | commit `08aa5c418f3e`, taken 2026-12-01 | MIT; Copyright (c) 2026 Josh Gonzales / Opus Vita | Josh Gonzales / Opus Vita; people: Josh Gonzales | text: the mapping of Hayes model numbers to explicit lavaan syntax, the reporting checklist and the verification habit of the process-model skill (.claude/skills/process-model at 08aa5c4), rewritten and corrected as references/process-models.md and scripts/process_models.R | `references/process-models.md`, `scripts/process_models.R` |  |
| [research-plugins](https://github.com/wentorai/research-plugins): `wentorai/research-plugins`, `skills/analysis/wrangling/questionnaire-design-guide, skills/domains/education/assessment-design-guide` | commit `bf44b3cd617f`, taken 2026-12-01 | MIT; Copyright (c) 2026 Wentor AI | Wentor AI; people: SylvanL | text: the scale construction steps of the questionnaire-design guide and the IRT model table, validity framework and adaptive testing outline of the assessment-design guide (skills/analysis/wrangling/questionnaire-design-guide and skills/domains/education/assessment-design-guide at bf44b3c), rewritten as parts of references/instrument-development.md, references/irt-cat-dif.md and references/validity-evidence.md | `references/instrument-development.md`, `references/irt-cat-dif.md`, `references/validity-evidence.md`, `references/patient-reported-outcomes.md` |  |

Changes for Biorouter: SKILL.md is written for Biorouter and now routes to five new guides; written for Biorouter from the sources named here: references/instrument-development.md (staged scale development, expert and cognitive review, item-writing rules, reverse-keyed versus contrast items, recall periods, response formats, content validity numbers, with corrected Lawshe values and parallel analysis in place of the eigenvalue rule), references/process-models.md and scripts/process_models.R (Hayes models 1, 4, 6, 7, 8, 14, 15 and 21 as lavaan syntax with product terms as data columns, conditional effects defined in the syntax, percentile bootstrap in place of the source's BCa preference, index of moderated mediation, Johnson-Neyman region, checks against ordinary regressions), references/validity-evidence.md and scripts/validity_indices.R (AVE, composite reliability, Fornell-Larcker, HTMT, method-effect checks, modification index rules), references/patient-reported-outcomes.md (COSMIN, PROMIS, meaningful change, licensing), references/irt-cat-dif.md and scripts/irt_dif_example.R (graded response model, information, CAT design, DIF with anchor purification), scripts/latent_moderation_example.R (multi-group path comparison and a latent interaction) and scripts/content_validity.py (I-CVI, S-CVI, modified kappa, Lawshe CVR). All scripts were run on invented data.

## Ideas

- [Academic Research Skills (Codex)](https://github.com/Imbad0202/academic-research-skills-codex), a repository by Cheng-I Wu, with Cheng-I Wu (CC-BY-NC-4.0; LICENSE at the pin is CC BY-NC 4.0 (Copyright (c) 2026 Cheng-I Wu), which allows non-commercial use only, so only ideas were used): the distinction between a true reverse-keyed item and a contrast item, and event-anchored recall periods (references/instrument-development.md, written in original wording). Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and skills/academic-research-suite/ars/shared/references/psychometric_terminology_glossary.md at d300ddc (1,181 words read), measured on 2026-12-01. Version read: d300ddcccb3d0de6ea76c27b41b1c3da775e3d4b.

## References

- Introduction to Mediation, Moderation, and Conditional Process Analysis (3rd ed.), by Andrew F. Hayes. Cite: Andrew F. Hayes. Introduction to Mediation, Moderation, and Conditional Process Analysis, 3rd ed. Guilford Press (2022). The model numbering used in references/process-models.md is Hayes's; the PROCESS macro and the book are separate works and nothing is copied from them.
- COSMIN taxonomy and risk of bias checklist, by COSMIN initiative. Cite: Mokkink LB et al. COSMIN Risk of Bias checklist for systematic reviews of Patient-Reported Outcome Measures. Qual Life Res 27:1171 (2018); Prinsen CAC et al. COSMIN guideline for systematic reviews of patient-reported outcome measures. Qual Life Res 27:1147 (2018); summarised in references/patient-reported-outcomes.md.
- Standards for Educational and Psychological Testing, by AERA, APA and NCME. Cite: AERA, APA and NCME. Standards for Educational and Psychological Testing (2014); the five sources of validity evidence in references/instrument-development.md follow it.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Earlier versions

- Ideas for an earlier version: [Auto-Empirical Research Skills](https://github.com/brycewang-stanford/Auto-Empirical-Research-Skills), a repository by Bryce Wang, CoPaper.AI (CC-BY-SA-4.0): the topic of version 1.0.0 (2026-07-01), a template shell; version 1.1.0 is a rewrite. Ideas only, no text or code taken: 1.1.0 says it copies no upstream text; see the current evidence below; current files: 0 shared six-word runs between the item's current files and Auto-Empirical Research Skills at e0f6130 (4746508 words read), measured on 2026-11-27. Cite: Bryce Wang. Auto-Empirical Research Skills (AERS).

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
