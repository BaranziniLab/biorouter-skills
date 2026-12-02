# Provenance and credits: RALPH

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from ralph by snarktank (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [ralph](https://github.com/snarktank/ralph): `snarktank/ralph`, `skills/prd, skills/ralph, prompt.md` | commit `6c53cb0b831e`, taken 2026-11-22 | MIT; Copyright (c) 2026 snarktank | snarktank; people: Ryan Carson, S1M0N38 | text: skills/prd, skills/ralph, prompt.md at 6c53cb0, as this item's SKILL.md, agent-instructions.md and prd.json.example | `SKILL.md`, `agent-instructions.md`, `prd.json.example` |  |
| [Codex (goal continuation prompt)](https://github.com/openai/codex): `openai/codex`, `codex-rs/ext/goal/templates/goals/continuation.md` | commit `b9e830fb986a`, taken 2026-12-01 | Apache-2.0; Copyright 2025 OpenAI (the repository NOTICE reads "OpenAI Codex, Copyright 2025 OpenAI" and also carries a Ratatui notice for the terminal interface, which this item does not use; Adam Perry moved the continuation prompt to its current folder in commit ba2b67f9cda9 without changing its text); its NOTICE file ships with this item in LICENSE-UPSTREAM | OpenAI; people: Eric Traut, jif-oai, Dylan Hurd | text: the no-progress check, the blocked audit and the completion evidence rules of the goal continuation prompt, reworded for Biorouter as the blocked, no-progress and evidence rules of agent-instructions.md and SKILL.md; its tool names, statuses, token budget fields and its instruction never to pause are not used | `agent-instructions.md`, `SKILL.md` |  |
| [opencode (goal loop prompts)](https://github.com/anomalyco/opencode): `anomalyco/opencode`, `packages/core/src/plugin/goal/continuation.txt, packages/core/src/plugin/goal/judge.txt, packages/core/src/plugin/goal/kickoff.txt` | commit `449c128a5b22`, taken 2026-12-01 | MIT; Copyright (c) 2025 opencode (the prompts were written by Filip Hejmowski (commit author Filip, account neriousy) and edited by Aiden Cline (account rekram1-node)) | opencode; people: Filip Hejmowski | text: the stop rules of the goal loop (blocked means only a person can unblock it, slow progress is not a blocker, the assistant claiming the goal is met is not evidence, evidence a later reader can check), reworded for Biorouter in agent-instructions.md; the untrusted-objective tag, the system-update tag and the instruction not to stop to ask are not used | `agent-instructions.md` |  |

Changes for Biorouter: Edited: SKILL.md, agent-instructions.md and prd.json.example; 2 files renamed from their source names. Added in 1.2.0: a blocked field and stop rules, evidence and refusal rules, browser verification through the Biorouter Browser, research acceptance criteria and a loop that runs in the person's own terminal with scripts/prd_status.py (written for Biorouter, with its tests).

## References

- [the Ralph pattern](https://ghuntley.com/ralph/), by Geoffrey Huntley: the loop-until-done agent pattern snarktank/ralph is based on (its README at 6c53cb0: "Based on Geoffrey Huntley's Ralph pattern"; the skill's own SKILL.md header names it too).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.
LICENSE-UPSTREAM also reproduces the NOTICE file of openai/codex, as section 4(d) of the Apache License asks.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
