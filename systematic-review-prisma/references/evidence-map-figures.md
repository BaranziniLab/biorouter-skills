# Landscape and evidence-gap-map figures

> Original wording. The idea of showing field growth and an evidence map as figures comes from the
> ChenLiu-1996 figures4papers project, which is licensed CC BY-NC 4.0, so nothing is copied and
> only the idea is used (see `LICENSE-UPSTREAM`).

A map says how much evidence exists and where it is missing. A bad map says something the data
do not say. These rules keep it honest.

## Build from the charting table, never by hand

Every number in a figure is a count taken from the extraction or charting table by a script you
can rerun. Keep the script with the review. The figure caption names the table and the date.

## Rules

- **Mark the search date** on the figure ("searched to 12 March 2026"). The most recent year is
  incomplete if the search ended mid-year; draw it differently (hatched bar or a note) and do
  not read a drop as a trend.
- **Show shares as well as raw counts** when comparing groups of different size, and say which
  you plotted. Use the raw count for the bubble or the cell label, the share for the colour.
- **Show zeros.** An empty cell in an evidence-gap map is the finding. Never drop a row or column
  because it is empty; draw it, with a different fill and the label "0".
- **Totals reconcile.** The studies in the map equal the studies included in the PRISMA flow. If
  a study counts in several cells, say so and show the number of distinct studies beside the
  number of cells.
- **One scale per figure** for colour and size. Do not rescale panels to make small groups look
  large.
- **Name the unit** (studies, reports, participants). Do not mix them.
- **No effect direction.** A scoping map shows presence of evidence. Colour must not imply that
  more evidence means a better intervention.
- **Mark certainty only if you appraised.** If no appraisal was done, say so on the figure.

## Typical figures

| Figure | Data | Check |
| --- | --- | --- |
| Studies per year | Year of publication | Last year partial, search date marked |
| Studies by country or setting | Country coded from the report | Unknown coded as its own bar |
| Evidence-gap map | Rows are interventions or concepts, columns are outcomes or contexts, cells hold study counts | Zeros drawn, distinct-study total reconciles |
| Design mix | Design by group or year | Shares and counts both visible |
| Growth of a field | Counts per year of a stated search | Search string and date in the caption |

Use `ggplot-visualization` (R) or `python-visualization` for drawing, and `figure-qa` before
release.

## Accessibility

Use colour-blind safe palettes, direct labels where possible, and a table of the plotted counts
in the supplement for readers who cannot see the figure.
