# Provenance and credits: Autoskill Workflow Discovery

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from ARIS (capture-antipatterns) by wanshuiyin (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [ARIS (capture-antipatterns)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/shared-references/capture-antipatterns.md` | commit `da5ccc2a6bdf`, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin (the licence file names the account wanshuiyin as holder; the repository publishes no CITATION.cff; the commit that wrote the file taken names Ruofeng Yang) | wanshuiyin; people: Ruofeng Yang | text: the four classes of operational noise not to capture (one machine's failures, transient errors, claims that a tool cannot do something, stories about one run) and the store-the-fix rule, reworded and shortened for Biorouter as references/capture-antipatterns.md; its filter script and tool references are not used | `references/capture-antipatterns.md` |  |
| [hermes-agent (background review list of what not to capture)](https://github.com/NousResearch/hermes-agent): `NousResearch/hermes-agent` | commit `9d88be04def0`, taken 2026-12-01 | MIT; Copyright (c) 2025 Nous Research (reached through the ARIS file, which names this list as its source; the list was not read at its own source) | Nous Research | text: the list of what a background review must not capture, as adapted in ARIS capture-antipatterns.md and reworded in references/capture-antipatterns.md | `references/capture-antipatterns.md` | `wanshuiyin/Auto-claude-code-research-in-sleep` |
| [claude-skills (the-goal, automation-advisor, retrospective)](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `the-goal/SKILL.md, automation-advisor/prompt.md, retrospective/SKILL.md` | commit `6ad40256007c`, taken 2026-12-01 | MIT; Copyright (c) 2025-2026 Gleb Kalinin (the commit history of the files taken names the account glebis, which the licence holder line identifies as Gleb Kalinin) | Gleb Kalinin; people: Gleb Kalinin | text: the Five Focusing Steps method of the-goal (references/constraint-first.md), the seven stop checks, four validation patterns and break-even idea of automation-advisor (references/automation-gates.md) and the session retrospective steps of retrospective (SKILL.md), reworded with gates first and consent, tier and approval rules added; the scoring script is written fresh; their scripts, panel mode, server, report writers, transcript scanning and memory or tracker writes are not used | `references/constraint-first.md`, `references/automation-gates.md`, `SKILL.md`, `scripts/score_constraints.py` |  |
| [skill-studio (interview phases and forces framework)](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `skill-studio/SKILL.md, skill-studio/src/skill_studio/interview/phases.py, skill-studio/src/skill_studio/interview/modes.py, skill-studio/src/skill_studio/interview/frameworks/forces.yaml` | commit `6ad40256007c`, taken 2026-12-01 | MIT; Copyright (c) 2026 skill-studio contributors (the package carries its own licence file, separate from the repository licence) | skill-studio contributors | text: the eight interview phases, the forces of progress framing, the interview styles and depth levels, rewritten as plain guidance with new wording and landing criteria in references/design-interview.md; its command-line tool, coverage tracking, voice mode, session analysis and files are not used | `references/design-interview.md` |  |

How each source asks to be cited:

- [ARIS (capture-antipatterns)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): wanshuiyin. Auto-claude-code-research-in-sleep (ARIS). https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.

Changes for Biorouter: SKILL.md is rewritten: the description drops its screen-history promise, the sources are Biorouter chats (with consent) and files the person points to, an evidence threshold of three occasions, a pattern record, evidence rules for proposals and a session retrospective are added, and authoring is handed to develop-biorouter-skill. Written for Biorouter: references/pattern-record.md, references/design-interview.md and scripts/score_constraints.py; reworded from the sources: references/capture-antipatterns.md, references/constraint-first.md and references/automation-gates.md.

## Ideas

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a repository by K-Dense Inc. (MIT): the idea of discovering repeated work and turning it into a skill, from the K-Dense autoskill skill (skills/autoskill, paired by name). Ideas only, no text or code taken: 7 shared six-word runs between the item's current files and Scientific Agent Skills at ec59a29 (2888174 words read), measured on 2026-11-27; most in skills/bulk-rnaseq/SKILL.md (3). Version read: ec59a29a03d5c40f73ab40878df04860bc00e876. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
