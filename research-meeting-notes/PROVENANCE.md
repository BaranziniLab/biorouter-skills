# Provenance and credits: Research Meeting Notes

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from claude-skills (meeting skills) by Gleb Kalinin (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [claude-skills (meeting skills)](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `transcript-analyzer/SKILL.md, coaching-session-summarizer/SKILL.md, meeting-processor/SKILL.md, meeting-prep/SKILL.md` | commit `6ad40256007c`, taken 2026-12-02 | MIT; Copyright (c) 2025-2026 Gleb Kalinin | Gleb Kalinin; people: Gleb Kalinin | text: the four SKILL.md files at 6ad4025: the extraction categories of transcript-analyzer (decisions, action items, questions, terms, each with speaker and source quote), the append-only block of coaching-session-summarizer, the meeting types and ask-first flow of meeting-processor, and the prep note of meeting-prep, rewritten as this item's SKILL.md and three references files; 0 shared six-word runs between the item's current files and the four upstream files (4,392 words read), measured on 2026-12-02. Their scripts, model calls, keys, installs, bundled glossary, fuzzy term merge, automatic runs after a sync and sentiment, coaching and attendee-research parts were left out | `SKILL.md`, `references/extraction-rules.md`, `references/meeting-types.md`, `references/output-templates.md` |  |

Changes for Biorouter: Rewritten in new wording as an instruction-only skill for research and work meetings: the chat's own model reads only a file the person names, with no script, outside service, key, glossary or automatic trigger; coaching, therapy and clinical encounters are out of scope, and sensitive content needs a private chat with de-identification offered first. Identifiers are never fuzzy-merged, only true duplicates merge, every item keeps an exact quote of at most 200 characters with a timestamp, and an owner or due date not said is written as unassigned or not stated. Generated text sits between begin and end markers in a separate file by default, the transcript is never rewritten, coverage is stated, and sentiment, affect and dossier fields were dropped. Series continuity uses an exact key with candidates listed and confirmed before reading; follow-up emails are drafts only. The shared untrusted-content rule ships byte for byte and transcript text is treated as data.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
