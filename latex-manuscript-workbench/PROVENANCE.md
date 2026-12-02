# Provenance and credits: LaTeX Manuscript Workbench

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Auto-claude-code-research-in-sleep (ARIS) by wanshuiyin (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Auto-claude-code-research-in-sleep (ARIS)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/paper-compile/SKILL.md, skills/overleaf-sync/SKILL.md, tools/overleaf_audit.sh` | commit `da5ccc2a6bdf`, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin | wanshuiyin; people: Ruofeng Yang, ypd, thejesh23, Jeremy-xuan | text: the compile loop, error diagnosis, page and font checks, and the Overleaf pull, push, divergence and token rules, rewritten in Biorouter's words as this item's references/build-and-logs.md, references/build-gate-and-render-check.md and references/overleaf-sync.md (the scripts are new code and the token scan follows the idea of tools/overleaf_audit.sh only) | `references/build-and-logs.md`, `references/build-gate-and-render-check.md`, `references/overleaf-sync.md` |  |
| [christopherkenny/skills](https://github.com/christopherkenny/skills): `skills/latex-to-typst` | commit `4682938542db`, taken 2026-12-01 | MIT; Copyright (c) 2026 Christopher T. Kenny | Christopher T. Kenny; people: Christopher T. Kenny | text: the LaTeX to Typst mapping tables and conversion workflow, condensed and extended in this item's references/latex-to-typst.md (the converter is new code) | `references/latex-to-typst.md` |  |
| [Typst](https://github.com/typst/typst): `typst/typst`, `docs/content/guides/for-latex-users.typ` | version 0.15.1, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file is the unmodified Apache-2.0 text with its appendix template unfilled, so it names no copyright holder; CITATION.cff names Laurenz Mädje, Martin Haug and The Typst Project Developers; the NOTICE file lists third-party components of the compiler only and does not relate to the documentation | The Typst Project Developers; people: Laurenz Mädje, Martin Haug | text: the LaTeX-user guide's package table, the settings for a LaTeX-like look and the list of limits, summarised and rewritten in this item's references/typst-authoring.md | `references/typst-authoring.md` |  |

Changes for Biorouter: Made by the Baranzini Lab (Wanjun Gu, UCSF) for its own text, scripts and tests. The compile loop, Overleaf rules, LaTeX to Typst tables and Typst guidance adapted in references/build-and-logs.md, references/build-gate-and-render-check.md, references/overleaf-sync.md, references/latex-to-typst.md and references/typst-authoring.md were rewritten in the skill's own words. Changes from the sources: every build runs in an operating system sandbox that fails closed; the Overleaf push needs a confirmation id for the exact change; the macOS keychain, package-manager and codex rescue steps were left out; and the gates report NOT_RUN and NOT_CHECKED instead of passing. Seven scripts (sandbox wrapper, build gate, source pre-flight, anonymity sweep, Overleaf guard, LaTeX to Typst converter and Typst static check) and a test file on invented fixtures were written new.

Maintained in this repository: the copy is not resynced from its source.

## Ideas

- [MathModelAgent](https://github.com/jihe520/MathModelAgent), a repository by jihe520, with jihe520 (NOASSERTION (custom non-commercial notice, no licence file at the pin)): that a final verification pass over structure, numbers, placeholders and files that should not ship belongs after drafting and before the build, and that Typst syntax should be checked against the documentation rather than memory (the pre-flight, the residue gate and typst_check.py are written from scratch). Ideas only, no text or code taken: 2 shared six-word runs between the item's current files and the two skills read (1,639 words, skills/typst-author/SKILL.md and skills/6verity/SKILL.md at 03f4eb3), both a Typst font setting, 'set text font New Computer Modern', that is also in the Typst documentation; measured on 2026-12-01. Version read: 03f4eb388b3862b7bde55b508dceaf3d6b39d5ac.
- [Supervisor-Skills](https://github.com/HKUSTDial/Supervisor-Skills), a repository by Yuyu Luo and contributors, with Yuyu Luo (CC-BY-NC-SA-4.0): that LaTeX hygiene (a non-breaking space before a citation or reference, a prefix on every label, every numbered equation referenced, a figure mentioned before it appears, vector figures, complete bibliography entries) is worth checking before submission; the checks, messages and code are the item's own. Ideas only, no text or code taken: 1 shared six-word run between the item's current files and the two files read (2,454 words, skills/pre-submission-reviewer/SKILL.md and references/latex-rules.md at 364d962), the licence name 'CC BY NC SA 4 0' in the item's own source list; measured on 2026-12-01. Version read: 364d96236dab51eacbeb45bcfb56ebd7e3938d5c.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it for Biorouter and adapted parts of it from the sources

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
