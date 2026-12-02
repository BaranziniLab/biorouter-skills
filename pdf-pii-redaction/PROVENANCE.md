# Provenance and credits: PDF PII Redaction

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from claude-skills by Gleb Kalinin (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [claude-skills](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `pii-pdf/SKILL.md, pii-pdf/references/evaluation.md` | commit `6ad40256007c`, taken 2026-12-01 | MIT; Copyright (c) 2025-2026 Gleb Kalinin | Gleb Kalinin; people: Gleb Kalinin | text: the pii-pdf skill's guidance at 6ad4025 on keeping originals and a separate output folder, checking file selection before processing, reading a finished run apart from its leak check, and judging detection and erasure separately on independent invented documents, as this item's SKILL.md and references/verification.md | `SKILL.md`, `references/verification.md` |  |
| [phi-deidentification](https://github.com/BaranziniLab/biorouter-skills): `BaranziniLab/biorouter-skills`, `phi-deidentification/scripts/safe_harbor.py` | version 1.0.1, taken 2026-12-01 | Apache-2.0; held by Baranzini Lab, University of California, San Francisco | Baranzini Lab (Wanjun Gu, UCSF); the Baranzini Lab's own work | code: the identifier patterns, the date finder and the category words of phi-deidentification 1.0.1's safe_harbor.py, copied unchanged as this item's scripts/phi_patterns.py | `scripts/phi_patterns.py` |  |

Changes for Biorouter: Written for Biorouter in new words, for an agent that never reads the documents: the agent never opens, previews or extracts a source PDF and never picks settings from one, and reads only counts, page numbers and positions. The redaction engine is new: every page is rendered with pypdfium2, identifiers found in the text layer and by OCR of every page are burnt into the pixels with blank boxes, and the file is rebuilt from page images alone, so no text layer, annotation, form, link, bookmark, structure tree, thumbnail, attachment, XFA form, script or metadata survives. Files with attachments are refused. The identifier patterns and date finder are phi-deidentification's, unchanged, so dates and birth dates, record numbers, Social Security numbers, US telephone numbers, ZIP codes and ages over 89 are covered; each value found is also removed wherever else it appears. A local leak check reads every burnt page again and withholds a file that still shows an identifier. The runtime is the skill's own, installed only after the person agrees, from a hash-locked list of wheels with a pinned OCR model, and checked before every run; the script parses PDFs only inside an operating-system sandbox with networking denied, within size and page limits, and keeps its manifest and any withheld file or review copy outside the output folder. It is stated throughout that this is not HIPAA de-identification.

## References

- [pypdfium2](https://github.com/pypdfium2-team/pypdfium2), by pypdfium2-team (Apache-2.0 OR BSD-3-Clause): the PDF renderer and text reader the redaction script runs (5.12.1, with the PDFium library it ships); installed by the person's setup from a hash-locked list, never shipped in the archive.
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract), by the Tesseract OCR contributors (Apache-2.0): the OCR program the redaction script runs; the person installs it.
- [tessdata_fast English model](https://github.com/tesseract-ocr/tessdata_fast), by the Tesseract OCR contributors (Apache-2.0): eng.traineddata at tag 4.1.0 (commit 65727574dfcd264acbb0c3e07860e4e9e9b22185), pinned by its SHA-256; downloaded or copied by the person's setup, never shipped in the archive.
- [Guidance Regarding Methods for De-identification of Protected Health Information in Accordance with the HIPAA Privacy Rule](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html), by U.S. Department of Health and Human Services, Office for Civil Rights: the Safe Harbor identifiers the coverage table is measured against; the skill states that it is not HIPAA de-identification.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
