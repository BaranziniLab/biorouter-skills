# Provenance and credits: Hookify (Hooks)

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from hookify plugin (writing-rules skill) by Anthropic (Apache-2.0).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [hookify plugin (writing-rules skill)](https://github.com/anthropics/claude-plugins-official): `anthropics/claude-plugins-official`, `plugins/hookify/skills/writing-rules/SKILL.md` | commit `0fbfda5a91f4`, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file (plugins/hookify/LICENSE, LICENSE) is the unfilled Apache template and names no copyright holder; the source has no NOTICE file; the publisher is named by the plugin's author field | Anthropic; people: Dickson Tsai, Noah Zweben | text: the rule-writing guidance of the writing-rules skill (name each rule for its action, write the message for the reader, match narrowly and escape metacharacters, test a pattern before use), reworded for Biorouter command hooks as the "Writing rules that work" section of SKILL.md; the plugin's markdown rule files, event names, conditions and Python engine are not used | `SKILL.md` |  |

Changes for Biorouter: Rewritten to write enforced Biorouter hooks in \<project\>/.biorouter/hooks.yaml. The block-sensitive-files rule reads both tool_input.path and tool_input.file_path. The destructive-shell rule now covers rm with recursive and force flags in any spelling, find -delete, git clean -f, git reset --hard and forced pushes, and the debug-code rule no longer flags print in Python and R. New: a rule-writing section, the engine facts and limits verified against Biorouter's hooks code, four research recipes (raw data read only, no git add of data folders, a warning on uploads to hosts not on a list, and a fail-closed rule for a protected folder), and tests that run every shipped script on invented payloads.

## Ideas

- [the hookify plugin](https://github.com/anthropics/claude-plugins-official/tree/de573bd84695c6657b28f05ffe32c37bb54d1f55/plugins/hookify), a repository by Anthropic, with Noah Zweben, Daisy Hollman, Pete Blois, Mohamed Hegazy (Apache-2.0): the warn-and-block design, the conversation scan and the four example rules. Ideas only, no text or code taken: 3 shared six-word runs with plugins/hookify at de573bd (8149 upstream words), measured on 2026-11-27. Version read: de573bd84695c6657b28f05ffe32c37bb54d1f55.
- [hipaa-default mod (anthropics/claude-code)](https://github.com/anthropics/claude-code), a repository by Anthropic PBC (Proprietary (all rights reserved); the mods/hipaa-default folder is published under Anthropic's own terms, so only its design ideas are used): the idea that a rule protecting data fails closed when a call cannot be judged, that a rewritten call is not trusted, and that an exemption is decided by the engine and not by the caller; every script, pattern and list in this item was written here against Biorouter's own hooks code. Ideas only, no text or code taken: 0 shared six-word runs between SKILL.md, the references and the tests of this item and the 10 files of mods/hipaa-default at 2287e8c (2239 words read), measured on 2026-12-01. Version read: 2287e8ceed6e46623a5b913308515db683e25fbe.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
