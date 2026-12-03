# Provenance and credits: Evidence Argument Map

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from awesome-copilot by GitHub, Inc. (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [awesome-copilot](https://github.com/github/awesome-copilot): `github/awesome-copilot`, `skills/build-evidence-map` | version 93fc8b9, taken 2026-12-02 | MIT; Copyright GitHub, Inc. | GitHub, Inc.; people: Oleg Alshaev | text, code: skills/build-evidence-map at 93fc8b9: the workflow, the four node types and four edge relations, the source-region and edge tests and the quality gates, reworded as SKILL.md, references/evidence-ladder.md and references/map-schema.md, and the validator ported from JavaScript to Python as scripts/validate_map.py | `SKILL.md`, `references/evidence-ladder.md`, `references/map-schema.md`, `scripts/validate_map.py` |  |
| [doubt](https://github.com/alsoleg89/doubt): `alsoleg89/doubt`, `skills/doubt/scripts/validate.mjs, skills/doubt/scripts/contract.mjs` | version v0.8.0, taken 2026-12-02 | MIT; Copyright (c) 2026 Oleg Alshaev (the awesome-copilot copy of the validator is identical to these two files) | Oleg Alshaev; people: Oleg Alshaev | code: the validator's rules in validate.mjs and contract.mjs at v0.8.0, ported to Python as scripts/validate_map.py with different safety rules | `scripts/validate_map.py` | `github/awesome-copilot` |

Changes for Biorouter: SKILL.md, references/evidence-ladder.md and references/map-schema.md are the source's workflow, tests and format reworded for Biorouter, with routing to claim-evidence-integrity and literature-landscape-review, privacy rules for private chats and a rule that third-party maps and every excerpt are untrusted data. The validator is ported to Python (standard library) and now caps the file and every list before analysis, walks the graph without recursion, refuses a verification record, credentials in a source address, absolute and parent-folder paths, and a file outside the working folder, prints a fixed message when the file does not parse, truncates the identifiers it echoes, calls its output a content fingerprint, and prints a notice for wording addressed to an assistant. The file suffix and contract string are renamed. The source's command-line renderer and source checker are not used. Written for Biorouter: references/re-verification.md, tests/test_validate_map.py. references/untrusted-content.md is the shared file of untrusted-content-reading, byte for byte.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
