# Provenance and credits: Playground

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from playground plugin by Anthropic (Apache-2.0).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [playground plugin](https://github.com/anthropics/claude-plugins-official): `anthropics/claude-plugins-official`, `plugins/playground/skills` | commit `de573bd84695`, taken 2026-06-09 | Apache-2.0; no copyright line: the licence file (plugins/playground/LICENSE, LICENSE) names no copyright holder; the source has no NOTICE file | Anthropic; people: Thariq Shihipar | text: plugins/playground/skills at de573bd (the six templates are identical at 0fbfda5), as this item's SKILL.md and templates/\*.md | `SKILL.md`, `templates/code-map.md`, `templates/concept-map.md`, `templates/data-explorer.md`, `templates/design-playground.md`, `templates/diff-review.md`, `templates/document-critique.md` |  |

Changes for Biorouter: SKILL.md kept close to the upstream skill with Claude replaced by Biorouter; a defaults object, an empty-state prompt and a copy button pattern added. Maintenance edits of 2026-12-01, written by the Baranzini Lab: the six upstream templates (templates/\*.md) are restored and SKILL.md points to them, replacing the condensed section; the browser step names the open command for macOS, Linux and Windows and says what to do when none works; an Escaping untrusted text section and an esc helper are added, and the templates that build markup (data-explorer, diff-review, document-critique, code-map, concept-map) now escape file names, diff lines, document text and comments before they reach innerHTML, attributes or script blocks; the copy pattern gains a fallback for pages where the clipboard API is blocked.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
