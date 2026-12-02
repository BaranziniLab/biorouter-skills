# Provenance and credits: Exploratory Data Analysis

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From Scientific Agent Skills by K-Dense Inc. (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/exploratory-data-analysis` | commit `ec59a29a03d5`, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text: skills/exploratory-data-analysis at ec59a29, as this item's SKILL.md, assets/report_template.md, references/bioinformatics_genomics_formats.md and 18 more files | `SKILL.md`, `assets/report_template.md`, `references/bioinformatics_genomics_formats.md`, `references/chemistry_molecular_formats.md`, `references/general_scientific_formats.md`, `references/microscopy_imaging_formats.md`, `references/proteomics_metabolomics_formats.md`, `references/spectroscopy_analytical_formats.md`, `scripts/__init__.py`, `scripts/_capabilities.py`, `scripts/_common.py`, `scripts/_structured.py`, `scripts/_tabular.py`, `scripts/capability_manifest.py`, `scripts/distribution_sensitivity.py`, `scripts/eda_analyzer.py`, `scripts/image_inspector.py`, `scripts/missingness_leakage_audit.py`, `scripts/report_scaffold.py`, `scripts/sequence_inspector.py`, `scripts/tabular_profile.py` |  |
| [Knowledge Work Plugins](https://github.com/anthropics/knowledge-work-plugins): `anthropics/knowledge-work-plugins`, `data/skills/explore-data` | commit `5e504ae11498`, taken 2026-12-01 | Apache-2.0; no copyright line: The licence file keeps the unfilled Apache template line and names no holder, so no copyright line exists to carry; the plugin is credited to Anthropic PBC and its commit authors. | Anthropic PBC; people: Matt Piccolella | text: the data-quality framework of the explore-data skill (data/skills/explore-data/SKILL.md at 5e504ae): its completeness bands, the placeholder, consistency, referential-integrity, timeliness and round-number checks and its idea of a database route, rewritten in new words as references/quality_screens.md, references/database_route.md and the quality_screens.py and sql_route.py tools, with no sentence copied (0 shared six-word runs with the upstream file, measured on 2026-12-01) and the unsafe parts (value listings, full minimum and maximum, per-table COUNT loops, lineage tracing, example values, unquoted names) replaced by count-only rules | `references/quality_screens.md`, `references/database_route.md`, `scripts/quality_screens.py`, `scripts/sql_route.py` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: Version 1.0.0: K-Dense-AI/scientific-agent-skills: frontmatter rewritten for Biorouter; the text was otherwise kept. Version 1.0.1 edits SKILL.md, references/general_scientific_formats.md and six scripts (\_common.py, \_tabular.py, distribution_sensitivity.py, eda_analyzer.py, sequence_inspector.py and tabular_profile.py) so that CSV and TSV profiles and the distribution screen omit observed extrema, withhold means, spreads and quantiles that could reveal one row's value or the value every row shares, and name data values only by tokens keyed with a secret drawn for each run. Version 1.0.1 removes the vendor self-citation block that the source skill ended with. Version 1.1.0 edits SKILL.md and scripts/\_common.py (a size-limit switch for the pointer) and adds, written for Biorouter by the Baranzini Lab (Apache-2.0): scripts/\_screens.py, scripts/quality_screens.py, scripts/control_chart.py, scripts/base_rate_check.py, scripts/file_pointer.py and scripts/sql_route.py, with references/quality_screens.md and references/database_route.md, plus scripts/check_hdf5_input.py, a copy of the guard the single-cell skill carries. Made by the Baranzini Lab (Wanjun Gu, UCSF). Counted on version 1.1.0: of 5020 lines taken from its sources, 4973 are kept unchanged and 47 changed; 2017 lines are written for Biorouter.

## Ideas

- [Open Science Desktop](https://github.com/ai4s-research/open-science), a repository by The Open Science Desktop Contributors (AI4S Workbench), with noahbenjamin1994 (MIT): the idea of referencing a large file through a small pointer (size, format, shape) and reading only named slices afterwards, from the large-file skill (runtime/skills/core/large-file at 44b66dd; the file the plan named, large_file_pointer.py, does not exist there, and large_file_probe.py is the nearest); rewritten as scripts/file_pointer.py under this skill's local I/O contract, with no sample rows, no value and no format reader beyond the registered ones. Ideas only, no text or code taken: scripts/file_pointer.py shares 1 distinct six-word run with large_file_probe.py and SKILL.md of the large-file skill, the Python main-guard line, and no sentence or rule; the other new files share 0 to 3, all of them Python boilerplate (a main guard and an open call); measured on 2026-12-01 at 44b66dd (3077 words read). Version read: 44b66dda6742b7154feb5f71c5af09c8bbf5580d.
- [sciagent](https://github.com/smestern/sciagent), a repository by smestern, with smestern (no licence file (MIT is declared in metadata only); the repository has no LICENSE file anywhere, so only ideas were taken and nothing is copied): the idea of screening a numeric column for zero variance, all zeros and implausible smoothness before analysis, written as the constant-column, flatline, instrument-limit and step-to-spread checks of scripts/quality_screens.py. Ideas only, no text or code taken: 0 shared six-word runs between the item's files and src/sciagent/guardrails/validator.py at ece5fdf (541 words read), measured on 2026-12-01. Version read: ece5fdfc9c62601883e21dc6e29939d38052e00f.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
