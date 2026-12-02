# Provenance and credits: Manuscript Docx Typesetting

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from officecli-academic-paper by OfficeCLI (Apache-2.0).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [officecli-academic-paper](https://github.com/iOfficeAI/OfficeCLI): `iOfficeAI/OfficeCLI`, `skills/officecli-academic-paper` | commit `fecece3ee605`, taken 2026-12-01 | Apache-2.0; Copyright 2026 OfficeCLI (https://OfficeCLI.AI) (the repository LICENSE carries this line at the pin and the skill folder has no licence or NOTICE file of its own, so the repository's applies; the NOTICE reads 'Created and maintained by goworm'; the people are the commit authors of lines of SKILL.md that are still there at the pin, credited as the history signs them (the same address signs as Waili(瓦砾) and as 瓦砾), and Claude as a co-author name on some commits is not credited); its NOTICE file ships with this item in LICENSE-UPSTREAM | OfficeCLI; people: goworm, zmworm, Waili(瓦砾), scotares | text: skills/officecli-academic-paper/SKILL.md at the pin, rewritten as this item's SKILL.md and its three references files | `SKILL.md`, `references/biorouter-commands.md`, `references/style-profiles.md`, `references/blinded-copy.md` |  |

Changes for Biorouter: The upstream academic-paper skill, a layer on its Word skill, rewritten as a self-contained skill for biomedical manuscripts built through the BiorOffice officecli tool only. The install section, the live preview server, the open and close verbs, the shell gates and the escape hatch for hand-patching file parts were removed; the delivery gates were rewritten to be computed from the tool's JSON output; the invented example citations were replaced by placeholders tied to verified records; the style rules were corrected and extended (caption position by style, spacing for biomedical submission, the current Chicago edition, Roman table numbers through a field switch, line numbers, structured abstracts, a journal profile sheet); a field-honesty section, a field allowlist, a blinded and clean copy checklist, an optional sandboxed Pandoc citeproc route written here, and handling rules for untrusted manuscripts, templates and venue pages were added.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.
LICENSE-UPSTREAM also reproduces the NOTICE file of iOfficeAI/OfficeCLI, as section 4(d) of the Apache License asks.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
