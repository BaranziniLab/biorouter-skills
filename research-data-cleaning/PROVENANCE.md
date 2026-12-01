# Provenance and credits: Research Data Cleaning

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Knowledge Work Plugins by Anthropic PBC (Apache-2.0) and 4 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Knowledge Work Plugins](https://github.com/anthropics/knowledge-work-plugins): `anthropics/knowledge-work-plugins`, `data/skills/validate-data` | commit `5e504ae11498`, taken 2026-12-01 | Apache-2.0; no copyright line: The licence file keeps the unfilled Apache template line and names no holder, so no copyright line exists to carry; the plugin is credited to Anthropic and its commit authors. | Anthropic PBC; people: Matt Piccolella | text: the pre-share analysis review (data/skills/validate-data at 5e504ae), rewritten as this item's references/pre-share-qa.md | `references/pre-share-qa.md` |  |
| [Claude Plugins (official)](https://github.com/anthropics/claude-plugins-official): `anthropics/claude-plugins-official`, `plugins/claude-for-manufacturing/skills/data-consolidate, plugins/claude-for-manufacturing/shared/absent-is-not-zero.md, plugins/claude-for-manufacturing/skills/root-cause-capa/reference/time-alignment.md` | commit `0fbfda5a91f4`, taken 2026-12-01 | Apache-2.0; no copyright line: The licence file keeps the unfilled Apache template line and names no holder, so no copyright line exists to carry; the plugin is credited to Anthropic and its commit authors. | Anthropic PBC; people: Alex Becker | text: the multi-source reconciliation method (data-consolidate with its join-keys and mismatch-classes references, absent-is-not-zero and the time-alignment protocol at 0fbfda5), rewritten as this item's references/multi-source-reconciliation.md | `references/multi-source-reconciliation.md` |  |
| [Research Methods](https://github.com/phdemotions/research-methods): `phdemotions/research-methods`, `.claude/skills/data-validate, .claude/skills/data-clean` | commit `08aa5c418f3e`, taken 2026-12-01 | MIT; Copyright (c) 2026 Josh Gonzales / Opus Vita | Josh Gonzales / Opus Vita; people: Josh Gonzales | text: the cleaning and validation rubrics (data-clean, data-validate and the exclusion-flow template at 08aa5c4), rewritten for biomedical study data in this item's cleaning-workflow, validation-checks and codebook references | `references/cleaning-workflow.md`, `references/validation-checks.md`, `references/codebook-and-documentation.md` |  |
| [Claude Skills](https://github.com/zirui-song/claude-skills): `zirui-song/claude-skills`, `data-doc.md` | commit `63c5e72c81a2`, taken 2026-12-01 | MIT; Copyright (c) 2026 Zirui Song | Zirui Song; people: Zirui Song | text: the dataset documentation template (data-doc.md at 63c5e72), shortened into this item's codebook-and-documentation and cleaning-workflow references | `references/cleaning-workflow.md`, `references/codebook-and-documentation.md` |  |
| [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): `K-Dense-AI/k-dense-byok`, `server/src/agent/subagents.ts` | commit `6a55f5ce6f4b`, taken 2026-12-01 | MIT; Copyright (c) 2026 K-Dense | K-Dense; people: Aubrey M. Brueckner, Darshil Patel, Yuhuan He, Timothy Kassis | text: the data-validator persona (server/src/agent/subagents.ts at 6a55f5c): key, duplicate, conflicting-key, referential-integrity and attrition checks, rewritten in this item's validation-checks reference | `references/validation-checks.md` |  |

How each source asks to be cited:

- [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): Aubrey M. Brueckner, Darshil Patel, Yuhuan He and Timothy Kassis. K-Dense BYOK: An Open-Source AI Research Assistant That Runs Locally and Keeps a Hash-Chained Lab Notebook. arXiv:2610.00074 (2026). doi:10.48550/arXiv.2610.00074.

Changes for Biorouter: Rewritten in Biorouter's words for biomedical study data: the cleaning, validation, documentation, pre-share review and reconciliation methods of the five sources, with business and survey examples replaced by clinical and laboratory ones. The commands, tests and R recipes were written for this skill and are not taken from any source.

## Ideas

- [claude-code-r-skills](https://github.com/ab604/claude-code-r-skills), a repository by ab604, with ab604 (MIT; The licence file reads 'Copyright (c) 2025' with no holder, and the README says the R skills build on a third-party guide with no licence, so no text or code was taken.): declaring join cardinality, failing on unmatched keys, and keeping rows with a missing value when dropping by a condition. Ideas only, no text or code taken: 0 shared six-word runs between the item's files and .claude/skills/tidyverse-patterns/SKILL.md at 529de4f (1622 words read), measured on 2026-12-01. Version read: 529de4fcfe68fcc7c30cc56388bb625e8ddf37f0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted and packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
