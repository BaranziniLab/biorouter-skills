# Provenance and credits: Scientific Research

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from ARIS by wanshuiyin (MIT) and 4 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/shared-references/fan-out-pattern.md, skills/shared-references/output-composition.md, skills/shared-references/resumable-runs.md, skills/shared-references/external-cadence.md, skills/shared-references/acceptance-gate.md, templates/RESEARCH_BRIEF_TEMPLATE.md, templates/RESEARCH_CONTRACT_TEMPLATE.md` | commit `da5ccc2a6bdf`, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin | wanshuiyin; people: Yang Ruofeng, Dennis-Huangm, LukeLin, 3mom3, SyntaxSmith, JingxuanKang | text: the ARIS shared references and templates at da5ccc2 (fan-out pattern, output composition, resumable runs, external cadence, acceptance gate, research brief and research contract templates): the done versus accepted split, resume at the first unaccepted phase, one canonical report with an explicit composed signal, read-only fan-out leaves with a coverage receipt, and the rule that a heartbeat redirects but never acquits, rewritten as this item's references/long-run-discipline.md. Reviewer backends, Claude-specific agent types, helper scripts and paths were left out. | `references/long-run-discipline.md` |  |
| [define-goal](https://github.com/openai/skills): `openai/skills`, `skills/.curated/define-goal/SKILL.md` | commit `49f948faa925`, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file (skills/.curated/define-goal/LICENSE.txt) keeps the unfilled template line and names no holder; the source has no NOTICE file | OpenAI; people: richardopenai | text: skills/.curated/define-goal/SKILL.md at 49f948f: the goal quality bar (outcome, evidence, threshold, scope, stop-and-ask), the weak-goal repair and the rule against activity-only goals, rewritten as the Stage 1 goal and done criterion of this item's SKILL.md. The goal tool calls were left out. | `SKILL.md` |  |
| [discernment-nudge](https://github.com/anthropics/skills): `anthropics/skills`, `skills/discernment-nudge/SKILL.md` | commit `e4bb5d960d87`, taken 2026-12-01 | Apache-2.0; Copyright 2026 Anthropic, PBC. | Anthropic, PBC; people: Kswan | text: skills/discernment-nudge/SKILL.md at e4bb5d9: when to offer the closing note, when to stay silent, the once-per-conversation limit and the two or three specific follow-up questions with their lead-in line, shortened for research results as section 4 of this item's references/closing-and-ai-use-record.md | `references/closing-and-ai-use-record.md` |  |
| [research-manager](https://github.com/Orchestra-Research/AI-Research-SKILLs): `Orchestra-Research/AI-Research-SKILLs`, `22-agent-native-research-artifact/research-manager/SKILL.md, 22-agent-native-research-artifact/research-manager/references/event-taxonomy.md, 22-agent-native-research-artifact/research-manager/references/provenance-tags.md` | commit `773a52944ba4`, taken 2026-12-01 | MIT; Copyright (c) 2025 Claude AI Research Skills Contributors | Orchestra Research and the AI Research Skills contributors; people: zechenzhangAGI | text: the research-manager skill (ara-research-manager) at 773a529: the event types, the provenance tags and the rule that a tag is never upgraded, open threads, pending suggestions and promotion of observations as proposals, rewritten as references/decision-log.md. Its always-on mode, automatic folder creation, hidden comment tags and author inference were left out. | `references/decision-log.md` |  |
| [decision-to-delivery](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `decision-to-delivery/SKILL.md` | commit `6ad40256007c`, taken 2026-12-01 | MIT; Copyright (c) 2025-2026 Gleb Kalinin | Gleb Kalinin; people: Gleb Kalinin | text: the decision-to-delivery skill at 6ad4025: the four routes for an unknown (evidence, experiment, commitment, preference), the fields of a material decision, and the close and reopen rules, rewritten for research as part of this item's references/decision-log.md. Its mail and calendar reading, contact-by-default and skill-creation steps were left out. | `references/decision-log.md` |  |

How each source asks to be cited:

- [research-manager](https://github.com/Orchestra-Research/AI-Research-SKILLs): Orchestra Research. AI Research Skills Library, version 1.4.0 (2025).

Changes for Biorouter: Version 1.2.0 rewrites SKILL.md around one routing table with one owner per stage, a goal and done criterion, checkpoints where only the person's own turn decides, an untrusted-text and transmission rule, delegation tiering and a refreshed data-access table, and adds three references: long-run-discipline.md, decision-log.md and closing-and-ai-use-record.md. All outside text was rewritten in Biorouter's words and shortened; the lab-written 1.1.0 skeleton (the six stages, the no-fabrication rule and the anti-patterns) is kept in shortened form. Left out of every source: reviewer backends, shell helpers, agent-type names, always-on logging, automatic file creation, mail and calendar reading, contact by default and every installer or goal-tool call. Version 1.2.1: the data-access paragraph names literature-landscape-review for search, landscape, novelty and monitoring.

## Ideas

- [academic-research-skills-codex (academic-pipeline)](https://github.com/Imbad0202/academic-research-skills-codex), a repository by Cheng-I Wu, with Cheng-I Wu (CC-BY-NC-4.0): the idea of named human checkpoints, an integrity pass before review and again at the end, and a human-AI process record, behind the checkpoint rules in SKILL.md and the AI-use record in references/closing-and-ai-use-record.md. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and the academic-research-suite SKILL.md and the academic-pipeline folder at d300ddc (103400 words read), measured on 2026-12-01. Version read: d300ddcccb3d0de6ea76c27b41b1c3da775e3d4b. Cite: Imbad0202. academic-research-skills-codex, the academic-pipeline files of the academic-research-suite skill.
- [hermes-agent](https://github.com/NousResearch/hermes-agent), a repository by Nous Research (MIT): the idea of resuming forward to where trusted progress landed, which ARIS credits to hermes-agent and which references/long-run-discipline.md restates through ARIS's version. Ideas only, no text or code taken: hermes-agent was not read; the idea reaches this item only through the ARIS resumable-runs text, which names it, and 0 hermes-agent words were copied. Version read: 9d88be04def04247afa3ce4561a0b18a10a669cf. Cite: Nous Research. hermes-agent.

## References

- [The Last Human-Written Paper: Agent-Native Research Artifacts](https://arxiv.org/abs/2604.24658). Cite: Jiachen Liu et al. The Last Human-Written Paper: Agent-Native Research Artifacts. arXiv:2604.24658 (2026).
- [Agent-Native Research Artifact (ARA-Labs/Agent-Native-Research-Artifact)](https://github.com/ARA-Labs/Agent-Native-Research-Artifact). Cite: The ARA repository (MIT) behind the Orchestra skill; contributors AmberLJC, ShokuhouMisak1, EYH0602, JeremyJC67, jintao-h, ktwu01 and zechenzhangAGI as the triage record names them. Credited for the idea; the repository was not read for this item.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it and adapted outside material into it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
