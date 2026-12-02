# Provenance and credits: Independent Review Loop

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from K-Dense BYOK by K-Dense (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): `K-Dense-AI/k-dense-byok`, `server/src/agent/subagents.ts, server/src/agent/subagent-prompts.ts` | commit `6a55f5ce6f4b`, taken 2026-12-01 | MIT; Copyright (c) 2026 K-Dense | K-Dense; people: Aubrey M. Brueckner, Darshil Patel, Yuhuan He, Timothy Kassis | text: the reviewer evidence, severity and report contracts, the handoff fields, the rule for reading several candidate results side by side and the verified, excluded and attempted ledger, at 6a55f5c, as this item's references/reviewer-brief.md and references/state-and-log.md and the severity and judging rules in SKILL.md | `SKILL.md`, `references/reviewer-brief.md`, `references/state-and-log.md` |  |
| [Auto-claude-code-research-in-sleep](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/auto-review-loop/SKILL.md, skills/auto-paper-improvement-loop/SKILL.md, skills/shared-references/acceptance-gate.md, skills/shared-references/external-cadence.md, skills/shared-references/injection-hygiene.md, skills/shared-references/experiment-integrity.md, skills/shared-references/reviewer-independence.md` | commit `da5ccc2a6bdf`, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin | wanshuiyin; people: Ruofeng Yang, Yuchen Fan, Jianyang Zhang, kiren | text: the review, fix and re-review loop, its round budget, stop rule, human checkpoint, strictness levels, memory and rebuttal steps, the rule that a loop may drive but not acquit, the schedule-the-wait rule, the edit-preserving manuscript revision rules and the reviewer independence rules, at da5ccc2, as this item's SKILL.md and references | `SKILL.md`, `references/research-and-manuscript-fixes.md`, `references/reviewer-brief.md`, `references/state-and-log.md` |  |
| [OpenScience](https://github.com/synthetic-sciences/openscience): `synthetic-sciences/openscience`, `backend/cli/src/agent/prompt/critique.txt` | commit `79c26bc770f2`, taken 2026-12-01 | Apache-2.0; Copyright 2025 Synthetic Sciences; its NOTICE file ships with this item in LICENSE-UPSTREAM | Synthetic Sciences; people: ishaan1124 | text: the critique checklists for data integrity, claims, statistics, method, consistency, training configuration and output integrity, at 79c26bc, as this item's references/checklists.md | `references/checklists.md` |  |

How each source asks to be cited:

- [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): Aubrey M. Brueckner, Darshil Patel, Yuhuan He and Timothy Kassis. K-Dense BYOK: An Open-Source AI Research Assistant That Runs Locally and Keeps a Hash-Chained Lab Notebook. arXiv:2610.00074 (2026). doi:10.48550/arXiv.2610.00074.

Changes for Biorouter: Written for Biorouter in new words. The two review loops of the Auto-claude-code-research-in-sleep project were merged into one skill, and the reviewer contracts of K-Dense BYOK and the critique checklists of OpenScience were rewritten as plain guidance for Biorouter's read-only subagents. Every reviewer transport, remote host and compute deployment, messaging hook, silent-write rule and command-line key was left out, as were K-Dense's persona files and verifier-model routing. Added for Biorouter: a fresh reviewer subagent each round on a different model family when the chat's privacy tier allows one, a labelled same-model provisional fallback, a severity floor for patient data, credentials and biological harm, text addressed to the reviewer treated as a finding, and the hand-off to claim-evidence-integrity and replication-package-audit.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.
LICENSE-UPSTREAM also reproduces the NOTICE file of synthetic-sciences/openscience, as section 4(d) of the Apache License asks.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
