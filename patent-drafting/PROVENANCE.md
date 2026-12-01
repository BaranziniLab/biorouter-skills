# Provenance and credits: Patent Drafting

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Auto-claude-code-research-in-sleep by wanshuiyin (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Auto-claude-code-research-in-sleep](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/patent-pipeline, skills/invention-structuring, skills/prior-art-search, skills/patent-novelty-check, skills/claims-drafting, skills/specification-writing, skills/embodiment-description, skills/figure-description, skills/patent-review, skills/shared-references/patent-format-cn.md, skills/shared-references/patent-format-ep.md, skills/shared-references/patent-format-us.md, skills/shared-references/patent-writing-principles.md, skills/shared-references/prior-art-databases.md, templates/INVENTION_BRIEF_TEMPLATE.md, templates/PATENT_CLAIMS_TEMPLATE.md` | commit `da5ccc2a6bdf`, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin | wanshuiyin; people: cjy4979 | text: the seven-phase patent drafting structure, the problem-solution-advantage and core, supporting and optional feature split, the anticipation and combination matrices, the claim hierarchy and antecedent-basis practice, the claim-support map, the variation language, the examiner-style review with severity triage and the intake and claims worksheets, at da5ccc2, rewritten for biomedical inventions as this item's SKILL.md, references and assets | `SKILL.md`, `references/stop-and-check.md`, `references/invention-disclosure.md`, `references/prior-art.md`, `references/patentability.md`, `references/claims.md`, `references/specification.md`, `references/statute-map.md`, `references/handoff.md`, `assets/invention-disclosure-form.md`, `assets/claims-worksheet.md`, `assets/search-log.md` |  |
| [OpenScience](https://github.com/synthetic-sciences/openscience): `synthetic-sciences/openscience`, `backend/cli/skills/research/patent-mining/SKILL.md` | commit `fea7c5e8c5b7`, taken 2026-12-01 | Apache-2.0 (The repository's LICENSE is the Apache License 2.0 and the skill's own front matter declares MIT; both permit the adaptation, and the Apache NOTICE is carried.); Copyright 2026 InkVell Inc. (Synthetic Sciences); its NOTICE file ships with this item in LICENSE-UPSTREAM | Synthetic Sciences; people: Ishaan Gangwani | text: the patent kind-code, family, date, classification, claim, assignee and legal-status conventions, the Markush caveat, the rule of reporting a count as documents matching a query in a source on a date, and the search workflow checklist, at fea7c5e, rewritten as this item's references/prior-art.md and assets/search-log.md | `references/prior-art.md`, `assets/search-log.md` |  |

Changes for Biorouter: Written for Biorouter in new words for biomedical inventions. The ten ARIS patent skills and five shared references were merged into one skill with seven phases and a confidentiality check first, and OpenScience's patent search conventions became its prior-art mode. Added: private-chat and search-confidentiality rules, a disclosure log, funding and agreement checks, inventorship facts, biomedical sources, eligibility analysis for the US, the EPC and China, biomedical claim forms, working-example and sequence-listing guidance and a corrected statute map. Replaced: the rule that no experimental results belong in a specification, the claim that the EP two-part form is mandatory, absolute novelty without grace periods, a rigid motivation test for obviousness and the review statute map. The reviewer slots, model routing, state files, Chinese phrase glossary and document compiler were not taken. scripts/claims_lint.py is written for Biorouter.

## Data and services

- [EPO Open Patent Services](https://www.epo.org/en/searching-for-patents/data/web-services/ops), a service by European Patent Office. Terms: free for registered users up to 4 GB a week, with the EPO's fair use charter, per the EPO's service pages read 2026-12-01. How it is used: a source the person may query with a registered account; the skill sends only queries the person approved.
- [Lens](https://www.lens.org), a service by Cambia and Queensland University of Technology (the Lens). Terms: not read; the person uses it under its own terms. How it is used: a patent and scholarly search source the person may query; unpublished sequences are never sent.
- [WIPO PATENTSCOPE](https://patentscope.wipo.int), a service by World Intellectual Property Organization. Terms: not read; the person uses it under its own terms. How it is used: a PCT and national patent search source the person may query.
- [SureChEMBL](https://www.surechembl.org), a service by EMBL-EBI. Terms: not read; the person uses it under its own terms. How it is used: a chemistry-in-patents search source the person may query.

## References

- [Manual of Patent Examining Procedure](https://www.uspto.gov/web/offices/pac/mpep/index.html), by United States Patent and Trademark Office: the US eligibility, written description and sequence listing practice the references point to.
- [European Patent Convention and Guidelines for Examination](https://www.epo.org/en/legal/epc), by European Patent Office: the EPC articles and rules and the problem-solution approach the references name.
- [Patent Law of the People's Republic of China (2020)](https://www.wipo.int/wipolex/en/legislation/details/21027), by WIPO Lex, English translation: the Chinese articles on confidentiality examination, grace period, exclusions and disclosure the references name.
- [37 CFR 401.14, standard patent rights clause](https://www.ecfr.gov/current/title-37/chapter-IV/part-401/section-401.14), by United States Government: the sponsor disclosure, election and filing periods named in phase 0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.
LICENSE-UPSTREAM also reproduces the NOTICE file of synthetic-sciences/openscience, as section 4(d) of the Apache License asks.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
