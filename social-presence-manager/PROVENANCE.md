# Provenance and credits: Social Presence Manager

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from xurl (secret-safety rules) by Nous Research (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [xurl (secret-safety rules)](https://github.com/NousResearch/hermes-agent): `NousResearch/hermes-agent`, `skills/social-media/xurl/SKILL.md` | commit `9d88be04def0`, taken 2026-12-02 | MIT; Copyright (c) 2025 Nous Research (the file's author line reads "xdevplatform + openclaw + Hermes Agent" and its attribution section names the X developer platform team's xurl (xdevplatform/xurl) and the OpenClaw skill it derives from (openclaw/openclaw, skills/xurl/SKILL.md), with the safety guardrails kept verbatim from them; OpenClaw's own repository was not read at a pin, so its licence text is not shipped) | Nous Research; people: Teknium, Julien Talbot | text: skills/social-media/xurl/SKILL.md at 9d88be0, lines 39 to 44 and 396 to 401: the secret-safety rules (never read the credential file, never ask for credentials in chat, no inline secrets, no verbose mode, check sign-in only by a status answer), the stop-when-sign-in-is-missing rule, the confirm-before-any-write rule and the rule that only the provider's own answer proves a write, rewritten in new wording as the section "Signing in and posting tools" in SKILL.md | `SKILL.md` |  |
| [xurl](https://github.com/xdevplatform/xurl): `xdevplatform/xurl`, `SKILL.md` | version 1.3.4, taken 2026-12-02 | MIT; Copyright (c) 2024 Santiago Medina Rolong | Santiago Medina Rolong; people: Marat Khairullin, Santiago Medina Rolong | text: SKILL.md at 18dcb44, lines 18 to 30: the Secret Safety block (never read the credential folder or a key file, never print a live token, no pin or secret on a command line, no credential pasted into chat, sign-in checked only by a status answer), rewritten in new wording and without the tool's commands as part of the section "Signing in and posting tools" in SKILL.md | `SKILL.md` |  |

Changes for Biorouter: Only the secret-safety and write-confirmation rules of the upstream skills were taken, rewritten in new wording for a drafting skill and for a person who signs in themselves: never read or print a credential store, never ask for credentials in chat, no secret on a command line, no verbose mode, sign-in checked only by a status answer, stop when sign-in is missing, an explicit yes for each write after the exact text, media, account and audience are shown, and only the provider's own answer proves a write. Written for Biorouter: the drafts-only method, one network at a time, the protected-information check on text and images, the platform rules and the LinkedIn, Google Scholar and ResearchGate checklists in references/platforms.md, and the shared untrusted-content rule shipped byte for byte from untrusted-content-reading. The X command-line tool, its raw API mode, direct messages, follow, block and mute commands, search-and-engage workflow and plain-file token store were not taken.

## Ideas

- [OpenBot (approvals)](https://github.com/CopilotKit/OpenBot), a repository by CopilotKit (MIT): the rule that the person is shown exactly what would be sent, posted or deleted, and that an allow given for one kind of action does not cover the next (the section "Signing in and posting tools", written in original wording). Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and docs/approvals.md at 012b15b (1669 words read), measured on 2026-12-02. Version read: 012b15bc9f01bbbc884b9bcc14abc4e8557b4e5b. Cite: CopilotKit. OpenBot.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
