# Provenance and credits: Spreadsheet Audit

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Anthropic Financial Services by Anthropic PBC (Apache-2.0).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Anthropic Financial Services](https://github.com/anthropics/financial-services): `anthropics/financial-services`, `plugins/vertical-plugins/financial-analysis/skills/audit-xls, plugins/vertical-plugins/financial-analysis/skills/clean-data-xls` | commit `3e32c2287dcb`, taken 2026-12-01 | Apache-2.0; no copyright line: The licence file keeps the unfilled Apache template line and names no holder, so no copyright line exists to carry; the skills are credited to Anthropic and their commit author. | Anthropic PBC; people: Nicholas Lin | text: the audit and clean-up methods of audit-xls and clean-data-xls at 3e32c22 (scope, formula and model checks, severity tiers, report table, detect and propose steps), rewritten for research workbooks in this item's SKILL.md and references | `SKILL.md`, `references/formula-checks.md`, `references/model-integrity.md`, `references/report-and-independence.md`, `references/cleaning-copy.md` |  |

Changes for Biorouter: Rewritten in Biorouter's words for research workbooks. The repair phase writes a new workbook instead of editing the source and never inserts or deletes rows or columns. Added: a bounded read-only checker, a typed-text writer, privacy rules for a workbook that may hold personal data, no live Excel or Copilot use, no link resolution, no recalculation and a not-verified result. Removed: the selection and active-sheet scopes and finance-only wording. The commands and tests were written for this skill and are not taken from the source.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted and packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
