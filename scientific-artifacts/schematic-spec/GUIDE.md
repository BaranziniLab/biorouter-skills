# Schematic spec

Write the specification of a schematic before anyone draws it. A schematic is a claim in picture form, so the spec says what the claim is, which sources support every box and arrow, and how the finished figure will be checked. Then pick a drawing route and build from the spec, not from memory.

This guide is written for Biorouter. It uses no image generator: a scientific schematic is built from a specification and drawn as HTML/SVG, TikZ, Mermaid or an editable Draw.io file, so every element can be inspected and changed. Do not ask an image-generation service to draw a figure for a paper.

## 1. The spec

Copy `assets/figure-spec-template.md` and fill it in. Do not start drawing until every row has an answer or an honest "unknown".

| Field | What goes in it |
|---|---|
| Message | One sentence the reader should leave with. A schematic with two messages is two schematics. |
| Reader and venue | Who reads it, at what size (column width, slide, poster), in colour or print grey. |
| Kind | Pipeline, layered system, cohort or sample flow, mechanism or pathway, timeline, comparison, concept. |
| Elements | One row per box, node or label: its name, what it stands for, and the source that says it exists (a Methods paragraph, a dataset, a citation). |
| Relations | One row per arrow or line: from, to, what the line means (sends data, activates, inhibits, precedes), and the source. |
| Focal item | The one element or path the eye should reach first. Everything else is quiet. |
| Encoding | What each colour, line style and shape means. Colour is never the only carrier of a meaning. |
| Numbers | Every count, percentage and size on the figure, with the file or log it came from. Invented numbers in a skeleton are replaced before use. |
| Caption | First sentence states the finding or purpose. Abbreviations are defined in the caption or on the figure. |
| Accessibility | Alt text for a digital deliverable, a colour-vision-safe palette, minimum text size at final print width. |
| Out of scope | What is deliberately left off, so a reviewer does not read an omission as an error. |

Rules that catch most bad schematics:

- Every box name equals a heading, term or dataset name in the text. If the Methods call it "feature selection", the box does not say "Module B".
- Every arrow carries one meaning, and the meaning is the same everywhere in the figure.
- Delete before adding. If two boxes always travel together, they are one box. Above about nine nodes, split into two figures.
- Nothing is drawn that the source does not support. A dashed line means "optional" or "planned", and the legend says so.
- A counts figure adds up. Check that every child count sums to its parent, in code, not by eye.

## 2. Pick a route

| Need | Route |
|---|---|
| A polished standalone diagram: architecture, flowchart, sequence, state machine, ER, timeline, swimlane, pathway | `../diagram-design/GUIDE.md` (HTML/SVG, with its self-check and geometry scripts) |
| A figure that must sit in a LaTeX paper in the paper's own fonts | the TikZ skeletons below |
| A quick diagram inside Markdown | `../markdown-mermaid/GUIDE.md` |
| An existing picture of a diagram that has to become editable | `../drawio-reconstruction/GUIDE.md` |
| A data plot, a computed illustration or a figure from measurements | `python-visualization` or `ggplot-visualization`, then `figure-qa` |
| The set of figures for a whole paper, which to draw and in what order | `../references/paper-figure-plan.md` |

Computed geometry (a curve, a 3D surface, a distribution) is not a schematic: compute it in code and label toy data as schematic.

## 3. TikZ route

Four standalone skeletons in `tikz/`: `pipeline.tex` (left to right with a focal step, a branch and a feedback arrow), `layered.tex` (stacked layers with the part the paper adds), `cohort-flow.tex` (counts at each step with exclusions to the side) and `mechanism.tex` (nodes with activating and inhibiting edges and one highlighted path). Each loads `calc`, `positioning`, `arrows.meta` and the libraries it uses, and names its styles so they cannot collide with TikZ's own keys (a style called `step` fails with "The key '/tikz/step' requires a value", so the flow style is `flowstep`). Colours are the Okabe and Ito colour-vision-safe set.

To use one:

1. Copy a skeleton, replace every `[[PLACEHOLDER]]` with a name from the spec, and replace the invented counts with real ones.
2. Compile and render it, then look at the PNG:

```bash
cd "$SKILL_DIR/schematic-spec"
python3 -I scripts/render_tikz.py my-figure.tex --out out/
```

`scripts/render_tikz.py` refuses a source that asks for shell access, file writes or paths outside its folder, runs `pdflatex -no-shell-escape` in a scratch folder with file access limited to that folder, renders page 1 with `pdftoppm`, and fails while a `[[PLACEHOLDER]]` remains. Exit 3 means `pdflatex` or `pdftoppm` is missing and nothing was checked. A clean compile is not a visual check: open the PNG and look for overlaps, clipped labels and arrows that cross text.

3. Include the PDF in the paper with `\includegraphics`. Keep the `.tex` source beside it.

## 4. Check before handing over

- Every element and relation in the spec appears once, and nothing appears that the spec does not list.
- Text is at least the size the venue needs at final width.
- The figure reads in grey: print it or convert it, and confirm the focal item is still found.
- The caption's first sentence states the point, and `claim-evidence-integrity` has been run on every number and claim.
- Rendered file and source are both delivered, with the spec.

## Related

- `../diagram-design/GUIDE.md`, `../drawio-reconstruction/GUIDE.md`, `../references/paper-figure-plan.md`
- `figure-qa` for the journal-specification check on the finished figure
