# Provenance and credits: Submission and Resubmission Logistics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from ARIS (resubmit-pipeline) by wanshuiyin (MIT) and 3 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [ARIS (resubmit-pipeline)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/resubmit-pipeline/SKILL.md` | commit `da5ccc2a6bdf`, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin (the licence file names the account wanshuiyin as holder; the repository publishes no CITATION.cff; the commit history of the file taken names Yang Ruofeng (also committed as Ruofeng Yang), who wrote nearly all of its lines) | wanshuiyin; people: Yang Ruofeng | code, text: skills/resubmit-pipeline/SKILL.md at da5ccc2: the procedure for moving a polished paper to another venue under text-only limits (a sibling folder that never overwrites the earlier submission, the five-layer anonymity scan, the concern table with stable ids, an allowed-edits list, per-round diff checks, the page-shrink order, the closing ledger and verdicts), rewritten without its tool commands as this item's references/new-venue-resubmission.md; the five layers and the self-citation pattern reappear in scripts/anonymity_scan.py | `references/new-venue-resubmission.md`, `scripts/anonymity_scan.py` |  |
| [AER-Skills (aer-submission)](https://github.com/brycewang-stanford/AER-Skills): `brycewang-stanford/AER-Skills`, `skills/aer-submission/SKILL.md, skills/aer-submission/references/final-audit-checklist.md` | commit `85eae99fe593`, taken 2026-12-01 | MIT; Copyright (c) 2026 Bryce Wang | Bryce Wang | text: skills/aer-submission/SKILL.md and its references/final-audit-checklist.md at 85eae99: the pre-submission audit (first-three-pages desk test, length accounting, cover-letter rules, disclosure and portal checklist, routing among a journal family, anti-patterns), generalised beyond one journal family as this item's references/desk-rejection-screen.md and references/economics-submission.md | `references/desk-rejection-screen.md`, `references/economics-submission.md` |  |
| [project20XXy (submission-prep)](https://github.com/quarcs-lab/project20XXy): `quarcs-lab/project20XXy`, `legacy/skills/submission-prep/SKILL.md` | commit `aaf589d9736f`, taken 2026-12-01 | MIT; Copyright (c) 2026 Carlos Mendez | Carlos Mendez | code, text: legacy/skills/submission-prep/SKILL.md at aaf589d: the pre-submission checks (word count by section, anonymisation scan, citation cross-check, placeholder scan, figure and table callouts against captions) as the design of this item's scripts/preflight_counts.py, rewritten for plain text, LaTeX, Markdown and Word sources, and as checks in references/desk-rejection-screen.md | `scripts/preflight_counts.py`, `references/desk-rejection-screen.md` |  |
| [Nature-Paper-Skills (submission-audit)](https://github.com/Boom5426/Nature-Paper-Skills): `Boom5426/Nature-Paper-Skills`, `skills/core/submission-audit/SKILL.md` | commit `c5cfe029b045`, taken 2026-12-01 | MIT; Copyright (c) 2026 Boom5426 (the licence file names the account Boom5426 as holder; the repository's NOTICE lists other components under Apache-2.0, none of them the file taken; the commit history of the file taken also names Bo li (李波), the author of three lines still in it) | Boom5426; people: Bo li (李波) | text: skills/core/submission-audit/SKILL.md at c5cfe02: the late-stage audit order (front-half alignment, figure and legend coverage, methods and supplement anchoring, terminology, venue preflight, source hygiene, reviewer-side rejection pass), its High, Medium and Low finding format and its list of common failure modes, rewritten as this item's reporting rules in SKILL.md and references/desk-rejection-screen.md | `SKILL.md`, `references/desk-rejection-screen.md` |  |

How each source asks to be cited:

- [ARIS (resubmit-pipeline)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): wanshuiyin. Auto-claude-code-research-in-sleep (ARIS). https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.
- [AER-Skills (aer-submission)](https://github.com/brycewang-stanford/AER-Skills): Bryce Wang. AER-Skills: an identification-first agent skill stack for top-5 economics manuscripts. https://github.com/brycewang-stanford/AER-Skills.
- [project20XXy (submission-prep)](https://github.com/quarcs-lab/project20XXy): Carlos Mendez. project20XXy. https://github.com/quarcs-lab/project20XXy.
- [Nature-Paper-Skills (submission-audit)](https://github.com/Boom5426/Nature-Paper-Skills): Boom5426. Nature-Paper-Skills. https://github.com/Boom5426/Nature-Paper-Skills.

Changes for Biorouter: ARIS resubmit-pipeline: tool and command names removed, the steps written for a person working by hand, the anonymity layers turned into a standalone script with tests, and the closing ledger reduced to a list of what to record. AER-Skills aer-submission: generalised from one journal family to any venue, with the journal's numbers kept only as a dated example in references/economics-submission.md. project20XXy submission-prep: rewritten as a script that reads plain text, LaTeX, Markdown, Quarto and Word files and reports counts, placeholders and caption mismatches. Nature-Paper-Skills submission-audit: the audit order and the High, Medium and Low finding format kept in SKILL.md's reporting rules. Written for Biorouter by the Baranzini Lab: the field-neutral core and venue rules sheet, the biomedical section and references/biomedical-submission.md, the economics section's structure, the revision plan and robustness appendix kept from version 1.1.0, scripts/\_textio.py and scripts/test_submission_scripts.py.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Earlier versions

- Ideas for an earlier version: [Auto-Empirical Research Skills](https://github.com/brycewang-stanford/Auto-Empirical-Research-Skills), a repository by Bryce Wang, CoPaper.AI (CC-BY-SA-4.0): the topic of version 1.0.0 (2026-07-01), a template shell; version 1.1.0 is a rewrite. Ideas only, no text or code taken: 1.1.0 says it copies no upstream text; no later version takes text from it. Cite: Bryce Wang. Auto-Empirical Research Skills (AERS).

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
