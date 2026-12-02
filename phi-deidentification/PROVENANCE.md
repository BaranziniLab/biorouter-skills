# Provenance and credits: PHI De-identification

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from medsci-skills by Aperivue (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [medsci-skills](https://github.com/Aperivue/medsci-skills): `Aperivue/medsci-skills`, `skills/deidentify/SKILL.md, skills/deidentify/deidentify.py, skills/deidentify/locales, skills/deidentify/references, skills/deidentify/tests` | commit `7e9d133dd021`, taken 2026-11-25 | MIT; Copyright (c) 2026 Aperivue (https://aperivue.com) | Aperivue; people: Yoojin Nam, Jinhoon Jeong, Namkug Kim, Raphael Malikian, Wu Shuwen | code, text, data: skills/deidentify/SKILL.md, skills/deidentify/deidentify.py, skills/deidentify/locales, skills/deidentify/references, skills/deidentify/tests at 7e9d133, as this item's SKILL.md, references/date_shift_guide.md, references/hipaa_18_identifiers.md and 23 more files | `SKILL.md`, `references/date_shift_guide.md`, `references/hipaa_18_identifiers.md`, `references/korean_phi_patterns.md`, `scripts/deidentify.py`, `scripts/locales/_template.json`, `scripts/locales/au.json`, `scripts/locales/ca.json`, `scripts/locales/cn.json`, `scripts/locales/de.json`, `scripts/locales/es.json`, `scripts/locales/fr.json`, `scripts/locales/in.json`, `scripts/locales/it.json`, `scripts/locales/jp.json`, `scripts/locales/kr.json`, `scripts/locales/uk.json`, `scripts/locales/us.json`, `tests/run_tests.sh`, `tests/upstream/README.md`, `tests/upstream/test_clean.csv`, `tests/upstream/test_deidentify_scan.sh`, `tests/upstream/test_edge_cases.csv`, `tests/upstream/test_phi_italian.csv`, `tests/upstream/test_phi_korean.csv`, `tests/upstream/test_phi_spanish.csv` |  |

How each source asks to be cited:

- [medsci-skills](https://github.com/Aperivue/medsci-skills): Yoojin Nam, Jinhoon Jeong and Namkug Kim. Deterministic Integrity Gates for LLM-Assisted Clinical Manuscript Preparation: An Auditable Biomedical Informatics Architecture. arXiv:2606.09500 (2026).

Changes for Biorouter: deidentify.py, its locale packs, references and tests copied (the test now points at scripts/); SKILL.md rewritten for an agent that never sees raw data; safe_harbor.py added, a non-interactive HIPAA Safe Harbor mode with a residual check and no network calls.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
