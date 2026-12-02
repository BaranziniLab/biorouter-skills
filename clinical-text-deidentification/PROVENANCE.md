# Provenance and credits: Clinical Text De-identification

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from confide (Gleb Kalinin).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [phi-deidentification](https://github.com/BaranziniLab/biorouter-skills): `BaranziniLab/biorouter-skills`, `phi-deidentification/scripts/safe_harbor.py` | version 1.0.2, taken 2026-12-01 | Apache-2.0; held by Baranzini Lab, University of California, San Francisco | Baranzini Lab (Wanjun Gu, UCSF); the Baranzini Lab's own work | code: the identifier patterns, the date finder and the category words of phi-deidentification's safe_harbor.py, copied unchanged (the same text in versions 1.0.1 and 1.0.2) as this item's scripts/phi_patterns.py | `scripts/phi_patterns.py` |  |
| [pdf-pii-redaction](https://github.com/BaranziniLab/biorouter-skills): `BaranziniLab/biorouter-skills`, `pdf-pii-redaction/scripts/detect.py` | version 1.0.0, taken 2026-12-01 | Apache-2.0; held by Baranzini Lab, University of California, San Francisco | Baranzini Lab (Wanjun Gu, UCSF); the Baranzini Lab's own work | code: the way pdf-pii-redaction's detect.py applies phi-deidentification's patterns in the Scrubber's order and maps each replacement back to the original characters, rewritten for free text as this item's scripts/text_detect.py | `scripts/text_detect.py` |  |

## Ideas

- [confide](https://github.com/glebis/claude-skills), a repository by Gleb Kalinin, with Gleb Kalinin (MIT): the reversible-map design of the confide anon, rehydrate, view, audit and annotate skills: typed placeholders, the same exact value getting the same placeholder, a structured key file that records the digest of the placeholder copy, and restoring only after a check that the key and the copy are a pair. The sentinel grammar, key schema, detectors, review page and every script here are new. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files (SKILL.md, references, scripts, word lists and tests; not scripts/phi_patterns.py, the lab's own copied file) and the 17 confide files read (anon, rehydrate, view, audit and annotate SKILL.md and scripts, shared/confide_core.py, annotate assets and references, README.md; 23323 words read against 26196 here) at 6ad4025, measured on 2026-12-01. Version read: 6ad40256007c8085389440616fb3bfdc63cdbe61.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: curated it

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The material it ships from its sources owes no licence text beyond the archive's LICENSE.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
