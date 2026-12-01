# Provenance and credits: Figure QA

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from research-skills by Seyed (Yahya) Shirazi (BSD-3-Clause) and 3 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [research-skills](https://github.com/neuromechanist/research-skills): `neuromechanist/research-skills`, `plugins/figures/skills/figure-qa/references/figure-qa-procedure.md, plugins/figures/agents/figure-qa-scripts/check_raster.py, plugins/figures/agents/figure-qa-scripts/check_svg.py, plugins/figures/agents/figure-qa-scripts/check_plot_script.py` | commit `1bbc83827112`, taken 2026-11-22 | BSD-3-Clause; Copyright (c) 2026, Seyed (Yahya) Shirazi | Seyed (Yahya) Shirazi | code, text: plugins/figures/skills/figure-qa/references/figure-qa-procedure.md, plugins/figures/agents/figure-qa-scripts/check_raster.py, plugins/figures/agents/figure-qa-scripts/check_svg.py, plugins/figures/agents/figure-qa-scripts/check_plot_script.py at 1bbc838, as this item's references/figure-qa-procedure.md, scripts/check_plot_script.py, scripts/check_raster.py and 1 more file | `references/figure-qa-procedure.md`, `scripts/check_plot_script.py`, `scripts/check_raster.py`, `scripts/check_svg.py` |  |
| [scipilot-figure-skill](https://github.com/Haojae/scipilot-figure-skill): `Haojae/scipilot-figure-skill`, `references/publication_checklist.md, references/journal_specs.md, scripts/check_figure.py, scripts/visual_qa.py` | commit `43098ddb9e6a`, taken 2026-11-22 | MIT; Copyright (c) 2026 Haojae | Haojae | code, text: references/publication_checklist.md, references/journal_specs.md, scripts/check_figure.py, scripts/visual_qa.py at 43098dd, as this item's references/journal-specs.md, references/publication-checklist.md, scripts/check_figure.py and 1 more file | `references/journal-specs.md`, `references/publication-checklist.md`, `scripts/check_figure.py`, `scripts/visual_qa.py` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/scientific-visualization/scripts/palette_audit.py, skills/scientific-visualization/scripts/image_metadata.py, skills/scientific-visualization/scripts/_common.py, skills/scientific-visualization/assets/color_palettes.py` | commit `ec59a29a03d5`, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code: skills/scientific-visualization/scripts/palette_audit.py, skills/scientific-visualization/scripts/image_metadata.py, skills/scientific-visualization/scripts/\_common.py, skills/scientific-visualization/assets/color_palettes.py at ec59a29, as this item's assets/color_palettes.py, scripts/\_common.py, scripts/image_metadata.py and 1 more file | `scripts/_common.py`, `scripts/image_metadata.py`, `scripts/palette_audit.py`, `assets/color_palettes.py` |  |
| [posit-dev/skills](https://github.com/posit-dev/skills): `alt-text/SKILL.md, alt-text/references/pkgdown.md, alt-text/references/quarto.md` | commit `951959403f4e`, taken 2026-11-22 | MIT; Copyright (c) 2025 Posit PBC | Posit PBC; people: Emil Hvitfeldt | text: alt-text/SKILL.md, alt-text/references/pkgdown.md, alt-text/references/quarto.md at 9519594, as this item's references/alt-text-pkgdown.md, references/alt-text-quarto.md and references/alt-text.md | `references/alt-text-pkgdown.md`, `references/alt-text-quarto.md`, `references/alt-text.md` |  |

How each source asks to be cited:

- [research-skills](https://github.com/neuromechanist/research-skills): Seyed Yahya Shirazi. Research Skills. doi:10.5281/zenodo.20696515.
- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: neuromechanist/research-skills: the figure-qa procedure and three check scripts copied; the script location rewritten for Biorouter and a note added about the plugin's image-generation tools, which are not shipped here; check_plot_script.py no longer counts a missing transparent or bbox_inches option as an issue (savefig settings are reported as observations), reports text.usetex with a sans family, and reads its journal minimums from references/journal-specs.json; check_raster.py reads its DPI and point-size minimums from the same file. Haojae/scipilot-figure-skill: translated from Chinese to English; references to scipilot scripts not shipped here replaced with plain matplotlib settings; check_figure.py reads the font descriptor of Type0 composite fonts from their descendant font, so subset-embedded TrueType fonts are no longer reported as not embedded; journal-specs.md points to the data file and its Science and Cell Press widths are corrected; the checklist gains an added section of semantic checks written for Biorouter. K-Dense-AI/scientific-agent-skills: palette_audit.py, image_metadata.py, \_common.py and assets/color_palettes.py copied unchanged (palette_audit.py needs the palette file, which the first release left out). posit-dev/skills: alt-text copied as references; frontmatter removed. Written for Biorouter by the Baranzini Lab: references/journal-specs.json, scripts/semantic_checks.py, the boundary with reporting/figure-export in SKILL.md, and the added checklist section.

## Ideas

- [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep), a repository by wanshuiyin (MIT): the ideas of testing a caption or claim against every plotted group, comparing only conditions measured the same way, and anchoring a subjective score on known good and bad examples (publication-checklist.md, written in original wording). Ideas only, no text or code taken: 0 shared six-word runs between the item's changed files and the two ARIS files read at da5ccc2a (2702 words read), measured on 2026-12-01. Version read: da5ccc2a6bdf560631c0236c4902797a5a30c37a. Cite: wanshuiyin. Auto-claude-code-research-in-sleep (ARIS), skills/paper-figure and skills/shared-references/taste-calibration.
- [Supervisor-Skills](https://github.com/HKUSTDial/Supervisor-Skills), a repository by HKUSTDial (Yuyu Luo and contributors) (CC-BY-NC-SA-4.0): the ideas of checking a figure's text and labels against the paper and of stating which direction is better on a comparison plot (publication-checklist.md, written in original wording; no CC BY-NC-SA text was copied). Ideas only, no text or code taken: 0 shared six-word runs between the item's changed files and the three figure-designer files read at 364d9623 (2474 words read), measured on 2026-12-01. Version read: 364d96236dab51eacbeb45bcfb56ebd7e3938d5c. Cite: HKUSTDial. Supervisor-Skills, skills/figure-designer.
- claude-code easel, a proprietary plugin by Anthropic PBC with credit to Ohad Dahan (no licence granted to reuse): the idea of checking that plotted data and the stated axis limits agree, which semantic_checks.py limits and caption-groups cover in original wording. Ideas only, no text or code taken. Recorded from the item's plan record; the plugin was not read for this item.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT AND BSD-3-Clause.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
