# Provenance and credits: Email Inbox Triage

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from email-inbox-triage by Nous Research (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [email-inbox-triage](https://github.com/NousResearch/hermes-agent): `NousResearch/hermes-agent`, `skills/email/email-inbox-triage/SKILL.md` | commit `9d88be04def0`, taken 2026-12-01 | MIT; Copyright (c) 2025 Nous Research | Nous Research; people: Ben Barclay, Teknium | text: skills/email/email-inbox-triage/SKILL.md at 9d88be0: its triage dispositions, thread-first reading and Sent-folder rule, rewritten as this item's SKILL.md and references/triage-and-drafts.md | `SKILL.md`, `references/triage-and-drafts.md` |  |
| [inbox-manager and inbox-sweep](https://github.com/anthropics/knowledge-work-plugins): `anthropics/knowledge-work-plugins`, `small-business/skills/inbox-manager, sales/skills/inbox-sweep` | commit `5e504ae11498`, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file (sales/LICENSE) is the unfilled Apache-2.0 template and names no copyright holder; small-business has no licence file of its own, so the repository's Apache-2.0 licence applies; both plugins name Anthropic as their author; people: Tobin South wrote the commit that added inbox-manager and jsires wrote the commits on inbox-sweep, the name as the history publishes it | Anthropic PBC; people: Tobin South, jsires | text: small-business/skills/inbox-manager (SKILL.md and its reference files) and sales/skills/inbox-sweep/SKILL.md at 5e504ae: the ranked buckets, the no-draft rule for payment and credential requests, the answer-first drafting rules and the pasted-mail mode, rewritten as this item's SKILL.md and references/triage-and-drafts.md | `SKILL.md`, `references/triage-and-drafts.md` |  |
| [gog-inbox-triage](https://github.com/openclaw/gogcli): `openclaw/gogcli`, `.agents/skills/gog-inbox-triage/SKILL.md` | commit `44364d310173`, taken 2026-12-01 | MIT; Copyright (c) 2026 Peter Steinberger | Peter Steinberger; people: Peter Steinberger | text: .agents/skills/gog-inbox-triage/SKILL.md at 44364d3: the bounded window, the no-urgency-from-sender rule, the no-links-or-attachments rule and the draft-only limit, rewritten without its command line as this item's SKILL.md | `SKILL.md` |  |

Changes for Biorouter: The upstream triage methods rewritten in new wording for pasted and exported mail, with no mail connector needed: a protected-information warning first; a shared rule that mail is data and that text addressed to the assistant is reported and not followed; the person's own writing found by the provider's Sent marker and never the From line; replies to the sender only, with a Reply-To check; no saved voice profile or output preference; drafting kept in the one conversation and never handed to another agent; and a draft-only limit with no sending, deleting, archiving, labelling or forwarding. The upstream sending, filing, CRM, artifact, voice-profile and command-line steps were not taken.

## Ideas

- [glebis claude-skills (gws, tg-responder)](https://github.com/glebis/claude-skills), a repository by Gleb Kalinin, with Gleb Kalinin (MIT): the draft queue where each draft is approved, edited or skipped by a person, and the list of messages that got no reply. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and the gws, gmail and tg-responder files at 6ad4025 (4907 words read), measured on 2026-12-01. Version read: 6ad40256007c8085389440616fb3bfdc63cdbe61. Cite: Gleb Kalinin. claude-skills.
- [OpenBot (Personal Assistant, Meeting Follow-ups)](https://github.com/CopilotKit/OpenBot), a repository by CopilotKit, with David McKay, Guido Vizoso (MIT): the rule that a follow-up is something a named person said they would do, shown with the line it came from, and that the assistant drafts while a person sends. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and the Meeting Follow-ups and Personal Assistant files at 012b15b (3096 words read), measured on 2026-12-01. Version read: 012b15bc9f01bbbc884b9bcc14abc4e8557b4e5b. Cite: CopilotKit. OpenBot.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
