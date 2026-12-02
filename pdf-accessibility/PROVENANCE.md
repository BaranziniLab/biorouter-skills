# Provenance and credits: PDF Accessibility

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from ada-pdf-compliance by Anita Srinivasan; anitasrinivasan (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [ada-pdf-compliance](https://github.com/anitasrinivasan/ada-pdf-compliance): `anitasrinivasan/ada-pdf-compliance`, `skills/ada-compliance/SKILL.md, skills/ada-compliance/references/compliance-checklist.md, skills/ada-compliance/scripts/pdf_accessibility_audit.py, skills/ada-compliance/scripts/pdf_metadata_fix.py` | version 1.1.0, taken 2026-12-01 | MIT; Copyright (c) 2026 Anita Srinivasan | Anita Srinivasan; anitasrinivasan; people: Anita Srinivasan, anitasrinivasan | text, code: the plugin's list of accessibility checks and its remediation instructions per issue type at 698a26e, as this item's references/checklist.md and references/remediation-paths.md, and the features its audit and metadata scripts read, re-implemented as this item's scripts/a11y_common.py, scripts/audit_pdf.py and scripts/apply_fixes.py | `references/checklist.md`, `references/remediation-paths.md`, `scripts/a11y_common.py`, `scripts/audit_pdf.py`, `scripts/apply_fixes.py` |  |

Changes for Biorouter: Written for Biorouter in new words and new code. The plugin's list of accessibility checks and its remediation instructions per issue type are the model for the checklist, the audit and the metadata fix; the audit and fix scripts are new code that read the same features (document title and language, the tagged flag, the title-display flag, heading levels, figure alt text, table headers, list structure, link text, embedded fonts, bookmarks) and share no lines with the plugin's scripts. What differs: the scripts never hide their errors and report only what a read-back of the output confirmed; an encrypted file is refused, so no restriction is dropped; the tagged flag and the PDF/UA identifier are never written; alt text is keyed to a page and figure position a person can find, is applied only to figures the file already tags, and is refused if it looks like it holds an identifier; every string read from a PDF is treated as untrusted, cleaned and capped; the scripts run under file size, page and time limits with a hash-locked pypdf 7.2.0 and never overwrite a file or follow a symbolic link; no command is built by pasting a path into a shell string; and the agent is told to ask before viewing any page in a chat on a non-private model, to keep identifiers out of the file, and to fix accessibility after de-identification. The plugin's structure tree generator, its regression script, its tool allowances and its instruction to view every page without asking were not taken, and the skill points untagged files to the source document or Acrobat tagging.

## References

- [pypdf](https://github.com/py-pdf/pypdf), by the pypdf contributors (BSD-3-Clause): the PDF reader and writer the scripts run (7.2.0); installed by the person's setup from a hash-locked list, never shipped in the archive.
- [Web Content Accessibility Guidelines (WCAG) 2.1](https://www.w3.org/TR/WCAG21/), by World Wide Web Consortium: the success criteria the checklist's checks relate to; the skill does not claim conformance.
- [PDF/UA (ISO 14289-1)](https://www.iso.org/standard/64599.html), by International Organization for Standardization: the structure requirements behind the tagged-PDF checks; the skill never writes a PDF/UA claim.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
