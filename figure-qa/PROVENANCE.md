# Provenance and credits: Figure QA

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from research-skills by Seyed (Yahya) Shirazi (BSD-3-Clause) and 3 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [research-skills](https://github.com/neuromechanist/research-skills): `neuromechanist/research-skills`, `plugins/figures/skills/figure-qa/references/figure-qa-procedure.md, plugins/figures/agents/figure-qa-scripts/check_raster.py, plugins/figures/agents/figure-qa-scripts/check_svg.py, plugins/figures/agents/figure-qa-scripts/check_plot_script.py` | commit `1bbc83827112`, taken 2026-11-22 | BSD-3-Clause; Copyright (c) 2026, Seyed (Yahya) Shirazi | Seyed (Yahya) Shirazi | code, text: plugins/figures/skills/figure-qa/references/figure-qa-procedure.md, plugins/figures/agents/figure-qa-scripts/check_raster.py, plugins/figures/agents/figure-qa-scripts/check_svg.py, plugins/figures/agents/figure-qa-scripts/check_plot_script.py at 1bbc838, as this item's references/figure-qa-procedure.md, scripts/check_plot_script.py, scripts/check_raster.py and 1 more file | `references/figure-qa-procedure.md`, `scripts/check_plot_script.py`, `scripts/check_raster.py`, `scripts/check_svg.py` |  |
| [scipilot-figure-skill](https://github.com/Haojae/scipilot-figure-skill): `Haojae/scipilot-figure-skill`, `references/publication_checklist.md, references/journal_specs.md, scripts/check_figure.py, scripts/visual_qa.py` | commit `43098ddb9e6a`, taken 2026-11-22 | MIT; Copyright (c) 2026 Haojae | Haojae | code, text: references/publication_checklist.md, references/journal_specs.md, scripts/check_figure.py, scripts/visual_qa.py at 43098dd, as this item's references/journal-specs.md, references/publication-checklist.md, scripts/check_figure.py and 1 more file | `references/journal-specs.md`, `references/publication-checklist.md`, `scripts/check_figure.py`, `scripts/visual_qa.py` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/scientific-visualization/scripts/palette_audit.py, skills/scientific-visualization/scripts/image_metadata.py, skills/scientific-visualization/scripts/_common.py` | commit `ec59a29a03d5`, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code: skills/scientific-visualization/scripts/palette_audit.py, skills/scientific-visualization/scripts/image_metadata.py, skills/scientific-visualization/scripts/\_common.py at ec59a29, as this item's scripts/\_common.py, scripts/image_metadata.py and scripts/palette_audit.py | `scripts/_common.py`, `scripts/image_metadata.py`, `scripts/palette_audit.py` |  |
| [posit-dev/skills](https://github.com/posit-dev/skills): `alt-text/SKILL.md, alt-text/references/pkgdown.md, alt-text/references/quarto.md` | commit `951959403f4e`, taken 2026-11-22 | MIT; Copyright (c) 2025 Posit PBC | Posit PBC; people: Emil Hvitfeldt | text: alt-text/SKILL.md, alt-text/references/pkgdown.md, alt-text/references/quarto.md at 9519594, as this item's references/alt-text-pkgdown.md, references/alt-text-quarto.md and references/alt-text.md | `references/alt-text-pkgdown.md`, `references/alt-text-quarto.md`, `references/alt-text.md` |  |

How each source asks to be cited:

- [research-skills](https://github.com/neuromechanist/research-skills): Seyed Yahya Shirazi. Research Skills. doi:10.5281/zenodo.20696515.
- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: neuromechanist/research-skills: the figure-qa procedure and three check scripts copied; the script location rewritten for Biorouter and a note added about the plugin's image-generation tools, which are not shipped here. Haojae/scipilot-figure-skill: translated from Chinese to English; references to scipilot scripts not shipped here replaced with plain matplotlib settings; check_figure.py reads the font descriptor of Type0 composite fonts from their descendant font, so subset-embedded TrueType fonts are no longer reported as not embedded. K-Dense-AI/scientific-agent-skills: palette_audit.py, image_metadata.py and \_common.py copied unchanged. posit-dev/skills: alt-text copied as references; frontmatter removed. Version 1.0.2: references/export-production-checks.md is written for Biorouter from the topics of the retired reporting/figure-export component, and SKILL.md points to it.

## Ideas

- [bioSkills](https://github.com/GPTomics/bioSkills), a repository by GPTomics (MIT): the list of export problems a production desk finds (dense layers drawn as vector marks, Type 3 fonts, EPS transparency, CMYK conversion, JPEG on line art, unstable PDFs), from the former reporting/figure-export component. Ideas only, no text or code taken: restated in new words and extended by Biorouter; the journal specification tables were not carried over. Version read: d91ed3d. Cite: GPTomics. bioSkills, reporting/figure-export, commit d91ed3d (MIT).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT AND BSD-3-Clause.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
