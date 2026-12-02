# Source-data screening

Supplementary source data (a workbook or table of the values behind a figure) can be screened for patterns that independent measurement does not produce. The scripts report patterns. They do not say why a pattern exists, and several ordinary processes produce them.

```
uv run --with defusedxml==0.7.1 python3 -I scripts/source_data_sweep.py decimals data.xlsx --json results/decimals.json
uv run --with defusedxml==0.7.1 python3 -I scripts/source_data_sweep.py aggregate a.xlsx b.xlsx
uv run --with defusedxml==0.7.1 python3 -I scripts/magnitude_consistency.py --text supplement.txt --data data.xlsx
```

Delimited text (`.csv`, `.tsv`) needs no extra package.

## Limits

A workbook is a zip of XML. The reader refuses more than 1,000 members, a member that expands past 64 MB, more than 256 MB in total, a compression ratio above 100 on a large member, more than 100 sheets and more than 3 million cells. XML is read with defusedxml only, so entity expansion and external references are refused. A refused file ends the run with exit status 2 and a message. Nothing is opened in a spreadsheet program and no formula is calculated.

## The decimals sweep

Under independent measurement at a fixed number of decimals, the last two digits of a value are close to uniform over the 100 possible pairs. A pattern is a pair of digits that many distinct values share. The sweep:

1. reads each value as the text the file stores, so `1.10` keeps its zero, and keeps values that have exactly the chosen number of decimals;
2. counts the cells per last-two-digit signature in each sheet;
3. gives each signature an exact binomial tail probability against 1/100, using the sheet's number of eligible values;
4. corrects the whole run with Holm over every signature of every sheet tested (100 per sheet), and flags only a signature whose corrected p is below 0.01, with at least 8 cells and at least 6 distinct values.

The family is every signature tested, not only the ones that look large. A rule that flags a signature whose count is a few times the average will flag about two random signatures in a 200-cell sheet, because the largest of 100 counts is always well above average. The corrected test does not.

**Known sources of false patterns. Read these before you write anything down.**

- Means of a few values. The mean of four whole numbers can only end in .00, .25, .50 or .75. A sheet whose values sit on multiples of 1/m for a small m (2 to 12) is skipped and reported as such.
- A coarse instrument or fixed-step scale: a pipette, a balance that reads to fixed steps, a unit conversion of whole numbers.
- Trailing zeros dropped by the spreadsheet. If a sheet has fewer than 2 percent of values ending in 0, the real number of signatures is 90, not 100. The sweep then also tests against 90 and flags only what passes both.
- Values computed from a small set of inputs by arithmetic (normalised ratios, back-calculated values).
- One template or one instrument writing the whole column.

When a signature is flagged, look at the cells it names. Then ask what generated the column. The finding is "this pattern is present and these cells carry it", and the raw data requested is the instrument or analysis output the column came from.

## The aggregate sweep

When two tables in one paper carry the same quantity, their sums over the shared row labels should agree. The sweep reads columns that have a header and a label column, pairs columns from different sheets or files that share a header word and the same unit in the header, need at least 5 shared labels and at least 50 percent overlap, and reports pairs whose sums differ by between 0.1 and 5 percent. A difference with every row on the same side (SYSTEMATIC) is the strongest signal, because noise does not push every row the same way. It usually points to different scope or filtering between two analysis stages. Ask which pipeline each table came from.

## The magnitude check (optional)

`magnitude_consistency.py` looks for a row label on a line of text that also holds a number with a unit, and compares it with the cell in the source data. The unit table covers mg/kg, ug/mL, mg/dL, g/L, ng/mL, molar units, cells/uL, IU, U/L, kb, Mb, percent and fold, and common time and volume units. `nt` is a nucleotide count and is never read as a mass. Two outputs: UNIT-CONFUSION (the same number under a different unit, so the text and the table disagree by a power of ten) and SCALE-MISMATCH (a clean power-of-ten gap in the same unit). Start with `--min-value 100`; smaller numbers give many coincidental matches. This check needs text you have already extracted from the PDF.
