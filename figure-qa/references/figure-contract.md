<!-- Adapted for Biorouter from ai4s-research/ai4s-skills skills/experiment-suite/references/04a-figure-contract.md, 04b-figure-qa.md and figure_examples/FIGURE_CONTRACT_TEMPLATE.md (MIT, Copyright (c) 2026 ai4s-research, commit 2519e8d11fd49429fb41d39c2f35b7d453814b11). Changes: turned from a plan made before plotting into a briefing form for checking a finished figure; the 7 pt text rule and the plotting-code requirements were not carried over, so the journal numbers stay in journal-specs.json; reviewer-risk prompts reworded and extended. See LICENSE-UPSTREAM. -->

# Figure contract

A figure is an argument. A check can only say whether the argument is carried by the picture if it knows what the argument is. Fill this form in step 1 of the skill, from the author's words, the script and the caption. When the author made the figure with a contract of their own, read that instead and fill only the gaps. If a field cannot be filled, write "not stated" and say so in the report; do not invent it.

```text
Core conclusion (one sentence with a verb):
Figure type: quantitative grid | schematic-led composite | image plate with quantification | mixed-modality
Target journal and final size (mm or inches):
Output files and the script that draws them:
Panel map:
  a: the question this panel answers
  b:
  c:
Evidence hierarchy:
  hero evidence (the panel the conclusion rests on):
  validation evidence:
  controls and robustness:
Statistics needed (n and its unit, centre, interval, test, correction):
Source data (file or table behind each quantitative panel):
Data provenance: measured | simulated | illustrative
Reviewer risk (the strongest objection a sceptical reader would raise):
```

## How to use it

- The conclusion must be one sentence. If the author cannot give one, the figure may be trying to make several points; say so (one figure, one main point).
- Each panel answers a different question. A panel whose removal changes nothing is a finding.
- The hero panel is the clearest in the figure. Controls and robustness panels are quieter. After rendering, check that the visual weight follows this order.
- Types that need extra records: an image plate needs the raw file, crop, brightness and contrast handling, a calibrated scale bar and whether pseudo-colour was applied, for each image.
- A figure drawn from simulated or illustrative numbers carries a visible marker saying so, and carries it only then. A marker on a measured figure, or none on a simulated one, is a high finding.
- A generic flowchart, mind-map or diagram-editor screenshot is not a scientific schematic. For a schematic-led figure the text should be live (editable) and its step names should match the Methods.

## Reviewer-risk prompts

Ask these before the visual review, and write the answers into the report:

- Are the groups comparable, or were they split, measured or filtered differently?
- Is every interval or error bar defined, and is it the same definition in every panel that compares them?
- Could a sceptical reader say the examples were picked? What shows they were not (all units drawn, a random draw, a stated rule)?
- Do the numbers on the figure match the source table or the script's output?
- Would a simpler chart carry the same claim?

## Export bundle to expect

For each figure, in a journal workflow: a vector file for the paper (PDF), an editable-text SVG when the journal or an editor will touch the labels, a TIFF when the journal asks for one, and the script that draws it as the source of truth. When one cannot be made, the PDF stays and the gap is noted. Sizes, DPI and font minimums come from `journal-specs.json`, never from this page.

## Related documentation

- `plot-type-checks.md` for what each plot type owes the reader.
- `publication-checklist.md` and `figure-qa-procedure.md` for the checks and the report shape.
