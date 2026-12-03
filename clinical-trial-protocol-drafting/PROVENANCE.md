# Provenance and credits: Clinical Trial Protocol Drafting

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Anthropic Life Sciences by Anthropic (Apache-2.0).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Anthropic Life Sciences](https://github.com/anthropics/life-sciences): `anthropics/life-sciences`, `clinical-trial-protocol-skill/SKILL.md, clinical-trial-protocol-skill/references` | commit `b39023a486b5`, taken 2026-12-01 | Apache-2.0; no copyright line: The upstream licence file leaves its copyright holder line blank; the repository is published by Anthropic. | Anthropic; people: Paul Yang, Danielle Chou | text: the staged approach of the clinical trial protocol skill (collect the intervention, research similar trials, draft the template's sections in order, assemble the document, resume from saved stage files), as this item's SKILL.md and references/ files, rewritten in new wording with new safety rules | `SKILL.md`, `references/intake.md`, `references/protocol-sections.md`, `references/evidence-lookups.md` |  |

Changes for Biorouter: Adapted from the staged approach of the Anthropic clinical trial protocol skill, with new wording throughout. Added: a project folder that records the chat's privacy tier and is never resumed without asking, custom templates read only from a path named in the chat, approval of the exact query text before any outside lookup and a limit to generic public terms, no installs, citations only from sources read in the run, trial contacts dropped, a gap check mode, and hand-offs of sample size and the analysis plan to clinical-biostatistics and of IRB, consent and operations to human-subjects-research-protocols. Removed: the sample size calculator and its tests, the install of an unnamed clinical trials server, the unpinned package install, the stale draft file and the fixed reference count. No scripts are shipped. Made by the Baranzini Lab (Wanjun Gu, UCSF) for its own text.

Maintained in this repository: the copy is not resynced from its source.

## Ideas

- [ToolUniverse](https://github.com/mims-harvard/ToolUniverse), a repository by Shanghua Gao, with Shanghua Gao (Apache-2.0): the split between a feasibility review and a protocol drafting step, which shaped the intake step in references/intake.md. Ideas only, no text or code taken: skills/tooluniverse-clinical-trial-protocol (SKILL.md, two references, template) read as data at 23168a5 on 2026-12-01; no text or code taken, and none lands until an independent reviewer has read those files. Version read: 23168a559128900f743be48f4094e4b99596f672. Cite: Gao S, Zhu R, Sui P, Kong Z, Aldogom S, Huang Y, Noori A, Shamji R, Parvataneni K, Tsiligkaridis T, Zitnik M. Democratizing AI scientists using ToolUniverse. arXiv:2509.23426 (2025).

## References

- [NIH and FDA clinical trial protocol template (phase 2 and 3, IND or IDE)](https://github.com/anthropics/life-sciences/blob/b39023a486b5b8ae97a5aa4cc2913dd6d5a3951c/clinical-trial-protocol-skill/assets/FDA-Clinical-Protocol-Template.md), by National Institutes of Health; U.S. Food and Drug Administration: the section order and numbering the draft follows, described in references/protocol-sections.md; the template itself is not reproduced. Note: A work of the U.S. government; its structure is described in the skill's own words. Cite: National Institutes of Health and U.S. Food and Drug Administration. Clinical trial protocol template for phase 2 and 3 IND/IDE clinical trials, as read in the anthropics/life-sciences repository at commit b39023a on 2026-12-01.
- [SPIRIT 2025 statement](https://doi.org/10.1136/bmj-2024-081477), by An-Wen Chan, Isabelle Boutron, Sally Hopewell, David Moher, Kenneth F Schulz, Gary S Collins and co-authors: the 34-item protocol checklist the skill points to for randomised trials; the checklist itself is not reproduced. Cite: Chan A-W, Boutron I, Hopewell S, Moher D, Schulz KF, Collins GS, et al. SPIRIT 2025 statement: updated guideline for protocols of randomised trials. BMJ 2025;389:e081477. doi:10.1136/bmj-2024-081477.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it for Biorouter and adapted parts of it from the source

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
