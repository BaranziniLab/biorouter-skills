# Provenance and credits: Office Toolkit

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Anthropic Agent Skills (docx and xlsx validators) by Anthropic, PBC (Apache-2.0) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Anthropic Agent Skills (docx and xlsx validators)](https://github.com/anthropics/skills): `anthropics/skills`, `skills/docx/scripts/office/validators/base.py, skills/docx/scripts/office/validators/docx.py, skills/docx/scripts/office/validators/pptx.py, skills/docx/scripts/office/validators/redlining.py, skills/xlsx/scripts/recalc.py` | commit `e4bb5d960d87`, taken 2026-12-03 | Apache-2.0; no copyright line: these skills carry the Apache License from commit 2c5958ecac on, and nothing is taken from an earlier commit; the licence file leaves its appendix copyright line as the template and names no holder, and there is no NOTICE file; the holder is taken to be the repository owner, Anthropic, PBC | Anthropic, PBC; people: Peter Lai, Keith Lazuka | code: the package, Word and PowerPoint checks of the validators, the redline comparison of redlining.py and the cached error scan of recalc.py, rewritten for the Python standard library on an in-memory package in scripts/\_ooxml.py, scripts/office_check.py and scripts/redline_check.py | `scripts/_ooxml.py`, `scripts/office_check.py`, `scripts/redline_check.py` |  |
| [AIPOCH Open Science (pptx-generation)](https://github.com/aipoch/open-science): `aipoch/open-science`, `resources/skills/pptx-generation/kernel.py` | commit `d50562b5b961`, taken 2026-12-03 | Apache-2.0; Copyright 2026 AIPOCH | AIPOCH; people: cyj1116 | code: the off-slide shape, small font and placeholder text checks of lint_pptx, rewritten for the Python standard library on the slide XML in scripts/office_check.py | `scripts/office_check.py` |  |

Changes for Biorouter: Rewritten for the Python standard library: every check reads the file in memory under hard limits, refuses a document type declaration in any encoding, never repairs, starts no program and contacts no network. Added a risk inventory (macros, ActiveX, embedded objects, external targets, Word fields, Excel functions that call out in cells, defined names, conditional formats and data validation, hidden content and properties), a zip member reader that checks each member against its headers, stated size and checksum, author and settings checks in the redline comparison, a PDF structure scan, a rule that no document text is printed unless asked, and tests on invented files. Made by the Baranzini Lab (Wanjun Gu, UCSF): the parts without an upstream, which are scripts/pdf_check.py, SKILL.md, the tests and test file builder under tests/, and the member limits, member reader and risk inventory in scripts/\_ooxml.py and scripts/office_check.py.

## Ideas

- [OpenWork workbook reader (different-ai/openwork)](https://github.com/different-ai/openwork), a repository by Different AI, Inc., with ben, Pooja Gosika, Suvrakamal Das, Jalil (MIT): the idea of hard caps on sheets, cells and output while a workbook is read, the report of hidden sheets and the 31-character sheet name limit, behind the limits and sheet checks of scripts/office_check.py. Ideas only, no text or code taken: the TypeScript reader shares no code with the Python commands, which were written from the file format; read at de0f88b5 on 2026-12-03. Version read: de0f88b56ee7f26d0093c80c08d0a9934bb06efe.
- [PDF skill of anthropics/skills](https://github.com/anthropics/skills), a repository by Anthropic, PBC, with Keith Lazuka, ant-andi (Apache-2.0): the idea of listing a PDF's form fields before it is filled, behind the form field count of scripts/pdf_check.py. Ideas only, no text or code taken: the source calls third-party PDF libraries and pdf_check.py uses none, so no code is shared; read at e4bb5d96 on 2026-12-03. Version read: e4bb5d960d87126ff3b3a8af1a104b7db67560ba.
- [inspect_pdf of aipoch/open-science (pdf-generation)](https://github.com/aipoch/open-science), a repository by AIPOCH, with cyj1116 (Apache-2.0): the idea of reporting encryption, the form field count and fonts without an embedded program, behind those checks of scripts/pdf_check.py. Ideas only, no text or code taken: the source calls a third-party PDF library and pdf_check.py reads the file structure itself, so no code is shared; read at d50562b5 on 2026-12-03. Version read: d50562b5b9611b5a324f653d7e4063cb3ab102f2.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter and wrote its PDF check, tests and SKILL.md

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
