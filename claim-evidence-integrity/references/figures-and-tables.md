# Figures and tables: caption fidelity

Check each figure and table against the text that cites it and the data behind it. The aim is that
a reader who sees only the figure and its caption is not misled. This guide is original to
Biorouter; the caption-linkage idea and the data-nature fields are ideas from
Imbad0202/academic-research-skills-codex (CC BY-NC 4.0) written here in new words, with nothing
copied. For the rendered file itself (resolution, fonts, colour) use `figure-qa`.

## 1. Forward and reverse linkage

- Forward: every figure and table is cited in the text, in order, and each citation says what to
  look for ("Figure 2B shows the dose response"). A panel that no sentence points to is a finding.
- Reverse: every statement in the text that names a figure or table is true of that figure or
  table. Open the item and check the number, the direction, the arms, the unit and the panel
  letter. A sentence that says "significantly higher (Figure 3)" needs the interval or test on or
  beside Figure 3, not only in a supplement.
- Caption versus content: the caption names the same groups, n, units, axes and summary (mean and
  interval, median and range, individual points) as the figure shows.
- Caption versus table: numbers in the caption equal the numbers in the table cells and in the
  prose. Compare all three.

## 2. Limitation visibility

A limitation that changes how a figure should be read belongs in its caption or legend, not only in
the discussion: a small n in one arm, a truncated axis, a log scale, a smoothed curve, a subset of
samples, imputed values, a different cohort for one panel, or an exploratory subgroup. Check that
the figure shows what the text claims about uncertainty, with a visible interval or individual
points when n is small.

## 3. Two fields for every figure and table

Add these to the figure fact sheet or the ledger. They stop the commonest silent mismatches.

- `data_nature`: what the plotted values are. One of `raw observations`, `summary statistic`,
  `model estimate`, `model prediction`, `simulated`, `illustrative example`.
- `comparison_basis`: what each comparison is made on. State whether groups share a cohort and a
  split, whether the comparison is paired, adjusted or unadjusted, and what is held fixed.

A caption that says "performance of methods A and B" with `comparison_basis` showing different
test sets fails here, whatever the numbers are.

## 4. Figure fact sheets

When the figure came from code, the `python-visualization` skill writes a fact sheet beside it
(the plotted values, the script, the data file and its checksum, the filters, the summary
statistics). Audit from the sheet: every number in the caption and the text appears on the sheet
with the same value, and each sheet value was produced by the named script from the named data. If
there is no sheet, ask for the script and treat the figure as unchecked until the plotted values
are recomputed.

## 5. The unreported-output reverse check

Open the folder of raw outputs and list what was produced: metrics, tables, panels, sensitivity
analyses, subgroups, models. For each output the manuscript does not mention, decide whether the
omission changes the reading. A strong result reported from one of five analysed endpoints, or
the best of several model variants, is a finding even if every reported number is correct. List
the unreported outputs in the report without opening any file that holds patient-level rows; use
`scripts/evidence_precheck.py --inventory`, which prints counts only.

## 6. What to write in the report

For each item: figure or table id, `data_nature`, `comparison_basis`, each text claim that cites
it with a status (`matches`, `partial`, `mismatch`, `not shown`), caption versus content result,
and whether a visible limitation is missing. Numbers go into the Figures block described in
`numbers-to-raw-outputs.md`.
