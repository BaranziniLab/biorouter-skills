# Provenance and credits: Superpowers Collection

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From superpowers by Jesse Vincent (MIT) and 3 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [superpowers](https://github.com/obra/superpowers): `obra/superpowers`, `skills/brainstorming, skills/dispatching-parallel-agents, skills/executing-plans, skills/finishing-a-development-branch, skills/receiving-code-review, skills/requesting-code-review, skills/subagent-driven-development, skills/systematic-debugging, skills/test-driven-development, skills/using-git-worktrees, skills/verification-before-completion, skills/writing-plans, skills/writing-skills/SKILL.md, skills/writing-skills/references/bulletproofing.md, skills/writing-skills/references/discovery.md, skills/writing-skills/references/flowcharts.md, skills/writing-skills/references/graphviz-conventions.dot, skills/writing-skills/references/persuasion-principles.md, skills/writing-skills/references/testing-skills-with-subagents.md, skills/writing-skills/render-graphs.js` | version v7.0.2, taken 2026-11-22 | MIT; Copyright (c) 2025 Jesse Vincent | Jesse Vincent; people: Stefan Otte, Mike Harrison, Joshua Shanks, coltwindy, Drew Ritter, jesse, savvyinsight, Blaž Čulina, voidborne-d, Richard Luo, leonsong09, YuXiang Hong, Sathvik Gilakamsetty, Rahul, Nick Galatis, nestorluiscamachopaz, Matt Van Horn, Ada Sen, dev_Hakaze, arimu1, Kattni, Georgii Perepechko, Caio Lopes, Mark Rada, kumarabd, Gaurav Dubey, GoldJohnKing, 落尘, m2dumpling, Klemens Flöge, citizen204, KaiyiQuan, aruizcu1989, tugrulguner, t0domanh, pepijn-blom, TwotNguyenVN, Twot, Tugrul Guner, Serge ARADJ, willow, Aashish, hzxxxx, tianma-if | code, text: skills/brainstorming, skills/dispatching-parallel-agents, skills/executing-plans, skills/finishing-a-development-branch, skills/receiving-code-review, skills/requesting-code-review, skills/subagent-driven-development, skills/systematic-debugging, skills/test-driven-development, skills/using-git-worktrees, skills/verification-before-completion, skills/writing-plans, skills/writing-skills/SKILL.md, skills/writing-skills/references/bulletproofing.md, skills/writing-skills/references/discovery.md, skills/writing-skills/references/flowcharts.md, skills/writing-skills/references/graphviz-conventions.dot, skills/writing-skills/references/persuasion-principles.md, skills/writing-skills/references/testing-skills-with-subagents.md, skills/writing-skills/render-graphs.js at 22f0b46 (13 of its 15 skills; using-superpowers and diagnosing-superpowers are left out), as this item's brainstorming/SKILL.md, brainstorming/builder-check-prompt.md, brainstorming/scripts/frame-template.html and 47 more files | `brainstorming/SKILL.md`, `brainstorming/builder-check-prompt.md`, `brainstorming/scripts/frame-template.html`, `brainstorming/scripts/helper.js`, `brainstorming/scripts/server.cjs`, `brainstorming/scripts/start-server.sh`, `brainstorming/scripts/stop-server.sh`, `brainstorming/visual-companion.md`, `dispatching-parallel-agents/SKILL.md`, `executing-plans/SKILL.md`, `executing-plans/scripts/task-done`, `executing-plans/scripts/task-start`, `finishing-a-development-branch/SKILL.md`, `receiving-code-review/SKILL.md`, `requesting-code-review/SKILL.md`, `requesting-code-review/code-reviewer.md`, `subagent-driven-development/SKILL.md`, `subagent-driven-development/implementer-prompt.md`, `subagent-driven-development/re-review-prompt.md`, `subagent-driven-development/references/batching.md`, `subagent-driven-development/references/cannot-verify.md`, `subagent-driven-development/references/final-review.md`, `subagent-driven-development/references/fix-loop.md`, `subagent-driven-development/references/handling-reports.md`, `subagent-driven-development/references/preflight.md`, `subagent-driven-development/references/resuming.md`, `subagent-driven-development/scripts/review-package`, `subagent-driven-development/scripts/sdd-repo`, `subagent-driven-development/scripts/sdd-workspace`, `subagent-driven-development/scripts/task-brief`, `subagent-driven-development/task-reviewer-prompt.md`, `systematic-debugging/SKILL.md`, `systematic-debugging/condition-based-waiting-example.ts`, `systematic-debugging/condition-based-waiting.md`, `systematic-debugging/defense-in-depth.md`, `systematic-debugging/find-polluter.sh`, `systematic-debugging/root-cause-tracing.md`, `test-driven-development/SKILL.md`, `test-driven-development/writing-good-tests.md`, `using-git-worktrees/SKILL.md`, `verification-before-completion/SKILL.md`, `writing-plans/SKILL.md`, `writing-skills/SKILL.md`, `writing-skills/references/bulletproofing.md`, `writing-skills/references/discovery.md`, `writing-skills/references/flowcharts.md`, `writing-skills/references/graphviz-conventions.dot`, `writing-skills/references/persuasion-principles.md`, `writing-skills/references/testing-skills-with-subagents.md`, `writing-skills/render-graphs.mjs` |  |
| [Codex (goal continuation and plan prompts)](https://github.com/openai/codex): `openai/codex`, `codex-rs/ext/goal/templates/goals/continuation.md, codex-rs/collaboration-mode-templates/templates/plan.md` | commit `b9e830fb986a`, taken 2026-12-01 | Apache-2.0; Copyright 2025 OpenAI (the repository NOTICE reads "OpenAI Codex, Copyright 2025 OpenAI" and also carries a Ratatui notice for the terminal interface, which this item does not use; Adam Perry moved the continuation prompt to its current folder in commit ba2b67f9cda9 without changing its text); its NOTICE file ships with this item in LICENSE-UPSTREAM | OpenAI; people: Eric Traut, jif-oai, Dylan Hurd, Ahmed Ibrahim, rhan-oai | text: the goal continuation prompt (completion audit, fidelity, refusal and no-progress rules) and the plan prompt (two kinds of unknowns, assumptions and defaults, replacement of a revised plan), reworded for Biorouter as the completion audit, refusal and evidence sections of verification-before-completion, the assumptions block and replacement rule of writing-plans, and the discoverable-facts, default-fallback and before-approval sections of brainstorming; no tool names, statuses, tags, budget fields or code are used | `verification-before-completion/SKILL.md`, `writing-plans/SKILL.md`, `brainstorming/SKILL.md` |  |
| [opencode (codemode-agents guide)](https://github.com/anomalyco/opencode): `anomalyco/opencode`, `packages/core/src/tool/plugin/codemode-agents.md` | commit `449c128a5b22`, taken 2026-12-01 | MIT; Copyright (c) 2025 opencode | opencode; people: Adam Hearn | text: the patterns of the guide (fan out then verify by refuting, several lenses, several attempts then a judge, loop until nothing new, partial results, stop after a rate limit, separate files per agent), reworded for the subagent tool as dispatching-parallel-agents/patterns-beyond-one-agent.md; its script functions, concurrency numbers and loader code are not used | `dispatching-parallel-agents/patterns-beyond-one-agent.md` |  |
| [claude-skills (tdd, feature-factory, herdr-orchestrator, peer-agent-collaboration, handoff)](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `tdd/SKILL.md, feature-factory/SKILL.md, feature-factory/assets/goal-contract.md, feature-factory/references/semantic-preservation.md, feature-factory/references/stack-discovery.md, herdr-orchestrator/SKILL.md, peer-agent-collaboration/SKILL.md, skills/handoff/SKILL.md` | commit `6ad40256007c`, taken 2026-12-01 | MIT; Copyright (c) 2025-2026 Gleb Kalinin (the commit history of the files taken names the account glebis, which the licence holder line identifies as Gleb Kalinin) | Gleb Kalinin; people: Gleb Kalinin | text: the context-isolated roles, red-validity checks and smell scan of tdd, the size and risk ladders, goal contract caps, verify-command discovery and rewrite guard of feature-factory, the worker brief and shared-checkout rules of herdr-orchestrator and peer-agent-collaboration, and the collect checklist of skills/handoff, rewritten for Biorouter as test-driven-development/isolated-roles.md, brainstorming/sizing-and-risk.md, dispatching-parallel-agents/patterns-beyond-one-agent.md, finishing-a-development-branch/delegated-work.md and short sections of verification-before-completion, finishing-a-development-branch and writing-skills; none of their scripts, state files, terminal-multiplexer steps, tracker commands or outside model audits are used | `test-driven-development/isolated-roles.md`, `brainstorming/sizing-and-risk.md`, `dispatching-parallel-agents/patterns-beyond-one-agent.md`, `finishing-a-development-branch/delegated-work.md`, `verification-before-completion/SKILL.md`, `finishing-a-development-branch/SKILL.md`, `writing-skills/SKILL.md` |  |

Changes for Biorouter: Edited: verification-before-completion, writing-plans, brainstorming, systematic-debugging, dispatching-parallel-agents, test-driven-development, finishing-a-development-branch and writing-skills; written for Biorouter from the added sources: brainstorming/sizing-and-risk.md, dispatching-parallel-agents/patterns-beyond-one-agent.md, test-driven-development/isolated-roles.md, finishing-a-development-branch/delegated-work.md and systematic-debugging/prior-reports.md; the obra/superpowers text is otherwise kept as published (v7.0.2).

## Written for Biorouter

### brainstorming (`brainstorming`)

From superpowers by Jesse Vincent (MIT) and 2 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/brainstorming`.

Sources: [superpowers](https://github.com/obra/superpowers), [Codex (goal continuation and plan prompts)](https://github.com/openai/codex), [claude-skills (tdd, feature-factory, herdr-orchestrator, peer-agent-collaboration, handoff)](https://github.com/glebis/claude-skills).

### dispatching-parallel-agents (`dispatching-parallel-agents`)

From superpowers by Jesse Vincent (MIT) and 2 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/dispatching-parallel-agents`.

Sources: [superpowers](https://github.com/obra/superpowers), [opencode (codemode-agents guide)](https://github.com/anomalyco/opencode), [claude-skills (tdd, feature-factory, herdr-orchestrator, peer-agent-collaboration, handoff)](https://github.com/glebis/claude-skills).

### executing-plans (`executing-plans`)

From superpowers by Jesse Vincent (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/executing-plans`.

Sources: [superpowers](https://github.com/obra/superpowers).

### finishing-a-development-branch (`finishing-a-development-branch`)

From superpowers by Jesse Vincent (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/finishing-a-development-branch`.

Sources: [superpowers](https://github.com/obra/superpowers), [claude-skills (tdd, feature-factory, herdr-orchestrator, peer-agent-collaboration, handoff)](https://github.com/glebis/claude-skills).

### receiving-code-review (`receiving-code-review`)

From superpowers by Jesse Vincent (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/receiving-code-review`.

Sources: [superpowers](https://github.com/obra/superpowers).

### requesting-code-review (`requesting-code-review`)

From superpowers by Jesse Vincent (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/requesting-code-review`.

Sources: [superpowers](https://github.com/obra/superpowers).

### subagent-driven-development (`subagent-driven-development`)

From superpowers by Jesse Vincent (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/subagent-driven-development`.

Sources: [superpowers](https://github.com/obra/superpowers).

### systematic-debugging (`systematic-debugging`)

From superpowers by Jesse Vincent (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/systematic-debugging`.

Sources: [superpowers](https://github.com/obra/superpowers).

### test-driven-development (`test-driven-development`)

From superpowers by Jesse Vincent (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/test-driven-development`.

Sources: [superpowers](https://github.com/obra/superpowers), [claude-skills (tdd, feature-factory, herdr-orchestrator, peer-agent-collaboration, handoff)](https://github.com/glebis/claude-skills).

### using-git-worktrees (`using-git-worktrees`)

From superpowers by Jesse Vincent (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/using-git-worktrees`.

Sources: [superpowers](https://github.com/obra/superpowers).

### verification-before-completion (`verification-before-completion`)

Adapted from superpowers by Jesse Vincent (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/verification-before-completion`.

Sources: [superpowers](https://github.com/obra/superpowers), [Codex (goal continuation and plan prompts)](https://github.com/openai/codex), [claude-skills (tdd, feature-factory, herdr-orchestrator, peer-agent-collaboration, handoff)](https://github.com/glebis/claude-skills).

### writing-plans (`writing-plans`)

From superpowers by Jesse Vincent (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/writing-plans`.

Sources: [superpowers](https://github.com/obra/superpowers), [Codex (goal continuation and plan prompts)](https://github.com/openai/codex).

### writing-skills (`writing-skills`)

From superpowers by Jesse Vincent (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `obra/superpowers:skills/writing-skills`.

Sources: [superpowers](https://github.com/obra/superpowers), [claude-skills (tdd, feature-factory, herdr-orchestrator, peer-agent-collaboration, handoff)](https://github.com/glebis/claude-skills).

## Ideas

- [ARIS (web-debug-search)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep), a repository by wanshuiyin, with 3mom3 (MIT): the idea of searching issue trackers, release notes and community pages for prior reports of a failure before patching, with bounded queries, a record of what was tried and the rule that pages found are data (written fresh as systematic-debugging/prior-reports.md). Ideas only, no text or code taken: no text was copied: the page was written from scratch for Biorouter, with its own steps and rules for keeping private text out of searches. Version read: da5ccc2a6bdf560631c0236c4902797a5a30c37a. Cite: wanshuiyin. Auto-claude-code-research-in-sleep (ARIS), skills/web-debug-search/SKILL.md. https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.
LICENSE-UPSTREAM also reproduces the NOTICE file of openai/codex, as section 4(d) of the Apache License asks.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
