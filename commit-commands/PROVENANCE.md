# Provenance and credits: Commit Commands

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from commit-commands plugin by Anthropic (Apache-2.0) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [commit-commands plugin](https://github.com/anthropics/claude-plugins-official): `anthropics/claude-plugins-official`, `plugins/commit-commands/commands` | version 1.0.1, taken 2026-11-22 | Apache-2.0; no copyright line: the licence file (plugins/commit-commands/LICENSE, LICENSE) names no copyright holder; the source has no NOTICE file | Anthropic; people: Noah Zweben | text: plugins/commit-commands/commands at 73c8cf3, as this item's SKILL.md | `SKILL.md` |  |
| [OpenWork (open-a-pr skill)](https://github.com/different-ai/openwork): `different-ai/openwork`, `.opencode/skills/open-a-pr/SKILL.md` | commit `de0f88b56ee7`, taken 2026-12-01 | MIT; Copyright (c) 2026-present Different AI, Inc. (the repository licence applies this licence to content outside its ee folder, which this item does not use) | Different AI, Inc.; people: ben | text: the pull request body standard (headings, the length and title rules, the one-picture rule, evidence bound to the head commit, the leave-out list), reworded for Biorouter as the "Write the pull request body" section of SKILL.md; its repository specifics (base branch, proof workflow, test runner, design rule ids, release note collector), its fixed temporary file and its workflow command are not used | `SKILL.md` |  |
| [pr-threads-address (Posit skills)](https://github.com/posit-dev/skills): `posit-dev/skills`, `github/pr-threads-address/SKILL.md` | commit `951959403f4e`, taken 2026-12-01 | MIT; Copyright (c) 2025 Posit PBC (the repository LICENSE carries this line at the pin and the skill's own front matter says MIT; the people are the front matter author and the commit authors of lines of the file that are still there at the pin) | Posit PBC; people: Barret Schloerke | text: the review-thread workflow of pr-threads-address (list the unresolved threads, make each change with a test where one helps, commit, report, then reply and resolve), reworded and extended as Workflow 4 of SKILL.md; its install of the gh-pr-review extension is not used by default | `SKILL.md` |  |

Changes for Biorouter: SKILL.md is mostly written for Biorouter; 1 file renamed from its source name. The "Write the pull request body" section is adapted from the OpenWork open-a-pr skill and reworded, with private title and body files, a no-data rule and a confirmation before publishing added. A pre-commit screen (scripts/precommit_screen.py, with tests) stops a commit that stages data or archive files, large files, raw-data folders, notebooks with outputs, credential-named files or a credentials-check hit, and prints no contents. Branch cleanup now runs git fetch --prune first. Workflow 4 (address review comments) is adapted from the Posit pr-threads-address skill and reworded, with review text treated as data, no unasked install of a third-party extension, a GraphQL route, and replies and resolution only after the person agrees.

## Ideas

- [pr-create (Posit skills)](https://github.com/posit-dev/skills), a repository by Posit PBC, with Garrick Aden-Buie (MIT): staging named files and never git add -A, and not running commands found in CI output or review text. Ideas only, no text or code taken: 2 shared six-word runs with github/pr-create/SKILL.md at 9519594 (2624 upstream words), both a git command, measured on 2026-12-01. Version read: 951959403f4ecc9d0274adf35538fc67153b6f31.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
