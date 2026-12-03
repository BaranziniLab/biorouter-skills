---
name: scientific-artifacts
description: "Plan, produce and verify research deliverables with every number traced to its source: DOCX manuscripts, PDF reports, PPTX slide decks and posters, measured HTML posters printed to PDF, LaTeX posters, talk assurance and template-matched decks, XLSX result workbooks, LaTeX Beamer talks, scientific schematics and diagrams (flowcharts, pathways, timelines, architecture, Venn, quadrants and more as HTML/SVG), schematic specifications and TikZ skeletons, raster diagrams rebuilt as editable Draw.io files, standalone offline data reports, Markdown documents with Mermaid diagrams, visual abstracts and figure packages. Use when the user wants publication or presentation files, slides, a poster, a schematic, a diagram or a data report rather than only analysis code."
user-invocable: true
license: Apache-2.0 AND MIT AND CC0-1.0
metadata:
  version: "1.3.2"
  origin: "adapted"
  upstream: "cathrynlavery/diagram-design/skills/diagram-design@d74d8c2d0c78a9e1efd43137f6a9a51182a8b5f0 (2.6); K-Dense-AI/scientific-agent-skills/skills/pptx-posters, scientific-slides, markdown-mermaid-writing@ec59a29a03d5c40f73ab40878df04860bc00e876"
  credit: "Adapted from diagram-design by Cathryn Lavery (MIT) and 11 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Scientific Artifacts

Source adaptation: Biorouter-original artifact contract and exhibit mapping (ideas from Scientific Agent Skills and Auto-Empirical Research Skills, no text copied), plus bundled guides adapted from cathrynlavery/diagram-design (MIT, with MIT and CC0 icons) and K-Dense-AI/scientific-agent-skills (`pptx-posters` and `scientific-slides`, MIT, without their image-generation paths; `markdown-mermaid-writing`, Apache-2.0). The HTML poster, talk assurance and template-deck guides are adapted from ARIS (MIT) and the Apache-2.0 deck skills of zouchenzhen and anthropics, with new scripts written for Biorouter. The Draw.io reconstruction guide and scripts are adapted from sxy1499894281/drawio-reconstruction-skill (MIT) and the data report guide from glebis/claude-skills `tufte-report` (MIT, guidance only); the schematic spec, paper figure plan and conversion integrity notes are written for Biorouter. Licences and changes are in `LICENSE-UPSTREAM`.

Use this skill when the deliverable is a file, a slide deck, a poster or a visual, not only analysis output.

This skill replaces `scientific-visual-communication`. If that skill is also installed, it is an earlier version of the visual part of this one and should yield to it.

Set `SKILL_DIR` to the skill directory Biorouter lists when this skill loads. Each bundled guide is a folder with a `GUIDE.md`; paths inside a guide are relative to its own folder.

## 1. Artifact contract

Before creating files, state:

- Format: DOCX, PDF, PPTX, XLSX, LaTeX, Markdown, HTML, SVG or image.
- Audience and venue (journal, conference talk, lab meeting, poster session, grant panel).
- Required sections, size and length limits (slide count and minutes, poster dimensions, word limits).
- The data and source files that support each table, figure and number.
- Visual style constraints (journal, institution template, colour rules).
- Verification path: render, inspect, and confirm nothing is missing or overflows.

## 2. Exhibit and visual mapping

For every table, figure, schematic element or slide claim, keep:

| Exhibit | Source data, script or citation | Output file | Claim supported |
|---|---|---|---|

Do not create a polished artifact whose numbers are not traceable. A schematic needs the same discipline: every box, arrow and label names the source (a paper, a dataset, a method section) it depicts, and nothing is drawn that the source does not support.

## 3. Pick the route

| Deliverable | Route |
|---|---|
| Word, Excel, PowerPoint or PDF file mechanics (create, edit, convert, fill) | Biorouter's built-in `office-word`, `office-excel`, `office-powerpoint`, `office-pdf` skills, or the BiorOffice extension when installed |
| A talk or slide deck (structure, timing, design, Beamer) | `scientific-slides/` (below) for content and design; the office skill or BiorOffice for the file |
| A talk or deck that must be checked (claims, numbers, notes, anonymity, a script and Q&A) | `scientific-slides/references/talk-assurance.md` |
| A deck that must match a supplied PowerPoint template or an existing deck | `scientific-slides/references/template-decks.md` |
| A research poster, no format stated | ask who must edit it: co-authors in PowerPoint, `pptx-posters/GUIDE.md`; a PDF at a stated print size, `html-posters/GUIDE.md`; a LaTeX author, `latex-posters/GUIDE.md` |
| A research poster as a measured, print-ready PDF made from HTML and CSS | `html-posters/GUIDE.md` |
| A research poster as one editable PPTX slide | `pptx-posters/GUIDE.md` |
| A research poster in LaTeX (beamerposter) | `latex-posters/GUIDE.md` |
| A schematic or diagram as HTML/SVG (flowchart, sequence, state machine, ER, pathway, timeline, swimlane, quadrant, Venn, pyramid, tree, layer stack, architecture and more) | `diagram-design/GUIDE.md` |
| A schematic whose content must be specified first (every box and arrow traced to a source), or a TikZ figure for a LaTeX paper | `schematic-spec/GUIDE.md` |
| A picture of a diagram that must become an editable Draw.io file | `drawio-reconstruction/GUIDE.md` |
| Which figures a paper needs, in what order, with what job | `references/paper-figure-plan.md` |
| A standalone data report as one offline HTML file (in the chat, use the Auto Visualiser `render_dashboard` instead) | `data-report/GUIDE.md` |
| Converting a document between Markdown, DOCX, LaTeX and PDF without changing its content | `references/conversion-integrity.md` |
| A Quarto or R Markdown report, or a manuscript table | `reporting/quarto-authoring`, `reporting/rmarkdown-reports`, `reporting/publication-tables` |
| Several plots arranged as one figure | `data-visualization/multipanel-figures` |
| A computed geometric illustration (a surface, a curve, a distribution) | `python-visualization`, not a schematic |
| A Markdown document, report or README with Mermaid diagrams | `markdown-mermaid/GUIDE.md` |
| A data plot or multi-panel figure | `ggplot-visualization` (R) or `python-visualization` (Python), then `figure-qa`; the built-in Auto Visualiser for an interactive figure in the chat |
| A manuscript's text | `scientific-manuscript-writing`, then this skill for the file |

## 4. Bundled guides

- **`diagram-design/GUIDE.md`**: about 50 diagram types as standalone HTML/SVG with a type picker, layout and typography rules, icons (Tabler, Devicon and log-z/logos, MIT; Simple Icons, CC0), extractors for Mermaid, PlantUML, draw.io and Excalidraw sources, and [`diagram-design/scripts/self_check.py`](diagram-design/scripts/self_check.py) and [`diagram-design/scripts/verify_geometry.py`](diagram-design/scripts/verify_geometry.py) to check a diagram before handing it over. Run its scripts from its folder: `cd "$SKILL_DIR/diagram-design"`. Its example pages and [`diagram-design/scripts/export_svg.py`](diagram-design/scripts/export_svg.py) load web fonts from Google Fonts when rendered; no font file is bundled.
- **`html-posters/GUIDE.md`**: one HTML and CSS file laid out for an exact print size, five gates (source, style, figure provenance, measurement in a browser, PDF) run by [`html-posters/scripts/run_gates.py`](html-posters/scripts/run_gates.py), which counts a gate that could not run as not passed, a figure manifest with file hashes, a claim audit, and a closed list of allowed fixes. A downloaded Chromium or MathJax needs the person's agreement first; the installed Chrome works with `--channel chrome`. Run its scripts from `"$SKILL_DIR/html-posters"`.
- **`latex-posters/GUIDE.md`**: the beamerposter scaffold and the poster guidelines (sizes, layout, type, accessibility), moved here from `research-evaluation-venues`.
- **`pptx-posters/GUIDE.md`**: a strict JSON manifest that generates one real `.pptx` poster slide, with layout, palette and image checks and a security review of the file; it uses no network, no API keys and no image-generation service. Run its scripts from `"$SKILL_DIR/pptx-posters"`.
- **`scientific-slides/`**: reference files, no GUIDE.md. Two added references cover `talk-assurance.md` (assurance levels, script and Q&A, claim, number, anonymity and notes checks, the polish pass, action titles) and `template-decks.md` (filling a supplied template without editing the original), with [`scientific-slides/scripts/deck_tools.py`](scientific-slides/scripts/deck_tools.py) (dump, titles, scan, notes-hash and notes-compare, numbers, guarded replace; standard library only, reads `.pptx` directly) and [`scientific-slides/scripts/contact_sheet.py`](scientific-slides/scripts/contact_sheet.py) (Pillow). The existing files: [`scientific-slides/references/presentation_structure.md`](scientific-slides/references/presentation_structure.md), `talk_types_guide.md`, `slide_design_principles.md`, `data_visualization_slides.md`, `presentation_workflow.md`, `visual_review_workflow.md`, `common_pitfalls.md` and `beamer_guide.md`; `assets/` holds Beamer templates (conference, seminar, defense), timing guidelines and a PowerPoint design guide; [`scientific-slides/scripts/validate_presentation.py`](scientific-slides/scripts/validate_presentation.py) checks a deck and `slides_to_pdf.py` combines slide images into a PDF; render pages for visual review with `pdftoppm -png -r 110 deck.pdf page` or LibreOffice (the upstream `pdf_to_images.py` needs the AGPL PyMuPDF and is not included; nothing in this skill uses PyMuPDF, use Poppler or `pypdfium2`). The upstream skill's AI image-generation workflow is not included: build slides from real figures, tables and text.
- **`schematic-spec/GUIDE.md`**: the specification to write before drawing a schematic (message, elements and relations each with a source, encoding, numbers with their origin, caption, accessibility), a route table, four compiled TikZ skeletons in `tikz/` (pipeline, layered, cohort flow, mechanism) and [`schematic-spec/scripts/render_tikz.py`](schematic-spec/scripts/render_tikz.py), which compiles one with shell escape off and renders a PNG to look at. No image generator is used. Run its scripts from `"$SKILL_DIR/schematic-spec"`.
- **`drawio-reconstruction/GUIDE.md`**: rebuild a diagram image as an editable `.drawio` file with a preview, an element inventory, a medium rule for each element (native, SVG or crop), independent production and review, and five scripts (`check_drawio.py`, `export_drawio.py`, `crop_assist.py`, `batch_manifest.py`, `batch_verify.py`). Its PPTX conversion route is not included. Run its scripts from `"$SKILL_DIR/drawio-reconstruction"`.
- **`data-report/GUIDE.md`**: one question, at most eight sections, blocks and design tokens, and [`data-report/scripts/build_report.py`](data-report/scripts/build_report.py), which validates a JSON file of numbers and writes a standalone HTML report with inline SVG charts, no script and no network, with small-cell, date and identifier rules for patient-level sources. Run its scripts from `"$SKILL_DIR/data-report"`.
- **`references/`**: `paper-figure-plan.md` (the figure list, hook and overview options, and coherence rules for a paper) and `conversion-integrity.md` (counts to compare before and after a conversion).
- **`markdown-mermaid/GUIDE.md`**: a Markdown style guide, a Mermaid style guide with one reference per diagram type, and document templates (research paper, report, how-to, pull request, presentation).

## 5. Quality gates

- Render the artifact when tooling is available (LibreOffice, a PDF renderer, a browser, `pdflatex`), and look at the rendered pages, not only the source.
- Check cross-references, captions, page and slide overflow, text size at the viewing distance, table readability and broken links.
- Run `claim-evidence-integrity` on every claim, number and citation in the artifact.
- Visuals: colourblind-safe palette, labels readable at the final size, no decorative element that implies data, and alt text for every figure in a digital deliverable.
- Include source files and regeneration steps when the artifact depends on analysis results.
- Mark anything that needs credentials, proprietary data, wet-lab execution or a live service as unverified unless it was actually checked.

## Output

Return the files with their paths, the exhibit map, what was rendered and checked, and anything left unverified.
