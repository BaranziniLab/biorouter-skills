# Disclosure control for equity tables

A table of rates can give a person away even when no row is shown. Four ways it happens, each
closed by a rule below: a small cell, a total that lets you subtract, a rate that lets you
multiply back to a count, and a figure that carries its data.

## The rule

1. **Threshold.** A count may be shown only if it is at least the threshold. The data steward
   sets it. Use 11 as the default and the data source's own rule when it is stricter. Say which.
   There is no threshold that proves de-identification; this is a safeguard on outputs.
2. **Which counts.** Check three counts for each cell: the group size, the events and the
   non-events. A group of 400 with 3 events has a small cell. Zero counts are suppressed too
   unless the steward allows them to be shown (`--report-zero`), because "none of the 50" is
   information.
3. **Coarsen first.** Merge sparse categories (age bands, small ethnic groups, rare regions) into
   meaningful larger ones before you compute. Say how you merged them.
4. **Complementary suppression in both directions.** If exactly one cell in a row, a column or
   the totals is hidden, it can be recovered by subtraction. Hide a second cell in that line, and
   repeat until no line has exactly one hidden cell. This must cover every margin, every level of
   a second stratifier and the grand total. A check that only looks along one row is not enough.
5. **Derived values follow the cell.** If a cell is hidden, so is every value computed from it:
   rate, interval, difference, ratio, index contribution, map shade, label. A rate with its
   denominator gives the count back, and for small n an interval's width does too.
6. **Extremes.** Never print an individual's maximum or minimum or a top-coded value. Report a top
   or bottom share, or a percentile ratio, only when the tail holds at least the threshold number
   of people. With weights, count the fewest rows whose weights reach the tail's share of the total
   weight, not the unweighted row count times the share, because one heavily weighted person can be
   a whole tail.
7. **Figures and maps.** Send hidden cells to a plotting call as missing or the word
   "suppressed", never as the true value under a visual mask or in a tooltip. A figure's data
   travel with it into the transcript, exports and shared chats. Suppress small areas on maps.
8. **Every file.** The rule applies to each saved CSV, PNG, Markdown file and chat message, and
   to a second release of the same table (a later release can be differenced against the first).
9. **Do not describe a suppressed cell.** "Group E: 6 people" is a disclosure. "Group E:
   suppressed" is not.

## Using the script

`scripts/equity_table.py` implements rules 1, 2, 4, 5 and part of 8 for counts. It builds the
margins itself, hides small cells, adds complementary cells until no line is solvable, and
computes rates and comparisons only from cells that stay visible. It labels each hidden cell
"suppressed (small)" or "suppressed (complementary)". It refuses a file that looks person-level.
It does not coarsen categories (rule 3) and it cannot see a second table you publish later
(rule 8); those are yours.

## What the data source adds

Some sources forbid more than a threshold: for example, CDC WONDER's data-use restrictions bar
presenting death counts of 9 or fewer, or rates based on them, in tables, graphs and maps. When
a source's rule is stricter than the skill's, apply the stricter one. Record the rule you applied
in the report.
