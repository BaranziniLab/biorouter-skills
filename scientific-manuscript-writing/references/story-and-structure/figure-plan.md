<!-- Added in 1.1.0 (story and structure track). Adapted in part from yuan1z0825/nature-skills nature-figure (Apache-2.0); the figures4papers assets in that repository are not used. See LICENSE-UPSTREAM. -->
# Paper figure plan

Which figures the story needs, and in what order. This file plans; it does not draw. Drawing goes
to python-visualization or ggplot-visualization, and checking goes to figure-qa. The evidence rules
in SKILL.md apply: a planned figure names the data and analysis behind it, and no figure shows a
number the record does not hold.

## Start from the figure-level claim

For each candidate figure write:

```text
Results-level question:
Figure-level claim (one sentence with a verb):
What could overturn it:
Decisive evidence (result ID, claim ID):
Panels:
  a: question | evidence role | needed comparison
  b: question | evidence role | needed comparison
Destination of material this figure displaces: main figure | other figure | supplement
Statistics shown: estimate, interval, n, test, analysis population
Source data: file and version
Image-integrity notes (processing, cropping, permissions):
```

Group results by the claim they support before assigning figures. Several tables can serve one
figure; one table can serve several panels. A figure with a panel that could be removed without
weakening the argument has a redundant panel.

## Order the figures to follow the story

Follow the skeleton (`argument-skeleton.md`) and the Results order (`contribution-first-narrative.md`):

1. Overview: the study design, cohort flow or method pipeline.
2. Validation: the data or assay can be trusted.
3. The primary result, which in confirmatory work is the prespecified primary outcome.
4. Comparison with the baseline or standard practice.
5. Mechanism, diagnostic or explanation.
6. Generalisation, stress test or failure region.

One figure normally carries one major claim. Panels play different roles: hero evidence,
validation, controls and robustness. The strongest evidence gets the clearest axis and the most
space; the order of panels follows the order of inference.

## Which figures a paper needs

- Fewer, better figures. A figure that restates a table adds nothing unless the pattern is the
  point.
- Reporting-guideline displays are required, not optional (participant flow for a trial, the
  study selection diagram for a review).
- Harms and prespecified secondary outcomes get their place in the main text or the supplement
  according to the venue and the guideline, never dropped for tidiness.

## Planning checks

1. Every main-text figure is cited, in order of first use.
2. Every panel answers a question the text asks.
3. Each figure's numbers appear in the consistency manifest and match the text.
4. Alt text and non-colour cues are planned (`figures_tables.md`).
5. The final print size and the minimum legible text size are stated before drawing.

## Handoffs

- python-visualization or ggplot-visualization: draw each planned figure from the stated source data.
- figure-qa: check the drawn figures for legibility, accuracy and consistency with the text.
- `references/figures_tables.md` in this skill: provenance and accessibility rules for retained displays.
