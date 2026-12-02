<!-- Adapted for Biorouter from Yuan1z0825/nature-skills skills/nature-statistics/references/figure-statistics.md and the panel-by-panel audit table in skills/nature-figure/references/qa-contract.md (Apache-2.0, commit 96a89bc7ef78e3bece9a50bb9ad08ddea4dc0e1e). Changes: rewritten in Biorouter's words and reordered by what a reviewer can see in the rendered figure; forest and survival rows, the severity words and the report format added; the AUTHOR_INPUT_NEEDED placeholder convention replaced with a plain "ask the author" step. See LICENSE-UPSTREAM. -->

# Plot-type checks

Use this in step 4 of the skill (the words that go with the figure), after you know what kind of plot each panel is. It lists, for each common plot type, what the rendered panel and its caption have to show before a reader can trust it. Formal checks (size, DPI, fonts) are in `publication-checklist.md`; this page is about what each mark means.

Never fill a gap yourself. If the caption does not say what `n` counts, or which test was run, report the gap and ask the author. A number you guessed is worse than a blank.

## What every quantitative panel owes the reader

For each panel, or each group of panels that share a design, the caption or legend says:

- what each mark, bar, box, line or shaded band stands for;
- what `n` counts: independent animals, donors, patients, cultures, experiments, simulations, fields, cells or technical repeats. Repeats of one sample are not independent units;
- the summary shown: mean with SD, mean with SEM, median with IQR, range, a confidence interval or a model estimate;
- the test or model, whether the design is paired or repeated, and the correction when several comparisons are shown;
- what the significance symbols mean, with the thresholds, or the exact p values;
- where the underlying values are (a source-data file), and whether it holds the independent values or only summaries.

A caption that only says "* p < 0.05, ** p < 0.01" without the test, the correction and the unit of `n` is incomplete. Write the gap down as a finding with the missing item named.

## By plot type

| Plot | The risk | What the panel and caption must show |
| --- | --- | --- |
| Bar of means | A bar hides the sample size and the spread; a few points can look like a solid result. | Each independent point drawn over the bar when there are few; otherwise the error type and the `n` for that panel. Bars start at zero. |
| Box plot | Readers assume different whisker rules. | The median line, what the box spans, the whisker rule, how outliers are drawn, and `n` per box. |
| Violin or density | A smooth shape can look like more data than there is; dense per-cell violins read as many experiments. | What the points are, the smoothing choice when it changes the shape, and the independent unit. A violin of cells from three animals is three animals. |
| Scatter | Overplotting and a fitted line that looks like proof. | `n` and independence of the points, the correlation or model coefficient with its uncertainty, and whether the fit is description or inference. Transparent or binned points when they overlap. |
| Time course or paired lines | Treating every time point of the same unit as independent. | Whether the same units are followed, one line per unit or a summary with its interval, and a model that allows for repeated measures in the stated test. |
| Heat map or omics panel | Post hoc row choice and a colour scale that invents contrast. | How values were normalised or scaled, the clustering distance and linkage when rows or columns are ordered, whether the shown features were chosen after looking, and the multiple-testing treatment for any highlighted feature. A colour bar with a label and unit. |
| Forest or effect-size plot | Intervals without a reference line, or a scale that changes between rows. | The reference value marked (zero or one), one scale, the interval type, and the weights or `n` per row. |
| Survival or cumulative curve | Censoring and numbers at risk missing. | Censor marks, the number at risk under the axis, the test and the hazard-ratio interval when quoted. |

## Overall figure checks

- Cover each panel in turn. If the argument still stands, the panel adds nothing; ask whether to merge or remove it.
- Compare panels that repeat a design: same uncertainty definition, same axis meaning, same colour for the same group.
- When error bars or bands are drawn, an arrow, bracket or fill that marks the same gap in the same place is redundant. Remove one.
- Stars with no definition, bars with no `n`, and fits with no uncertainty are findings of medium severity; a caption that is complete but a panel that cannot be traced to a source file is a finding of medium severity too.

## Report format

For each problem, give one entry:

```text
Panel:
What the caption or panel says now:
Why it is a risk:
What it needs:
Wording the author could use (only from facts the author supplied):
```

## Related documentation

- `publication-checklist.md` for the formal and semantic checks.
- `figure-contract.md` for the form to fill in before the figure is checked.
