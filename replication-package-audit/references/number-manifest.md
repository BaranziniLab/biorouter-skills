# Number manifest

A table audit that reads "looks right" is not a check. A manifest pairs every number in the paper with the output cell that produced it, so each pair can be compared by a program and re-compared after any change.

## What goes in it

Every table cell, every number in the abstract, results text, figure labels, footnotes and supplement, and the sample size of every analysis. One row per number, in a CSV the person can open:

| Column | Content |
|---|---|
| `id` | a stable name, such as `T2_r3_c2` or `text_p4_s2` |
| `where` | file, line and the words around it (table, row, column or sentence) |
| `paper_value` | the number exactly as printed, including trailing zeros (`0.035`, `12,450`, `3.2`) |
| `kind` | `count` (exact), `estimate` (rounding tolerance), `pct` (percent as printed) |
| `output_file` | the generated file that holds it, relative to the package root |
| `key_column`, `key` | for a CSV or TSV: the column that names the row, and the row's value (`term`, `treatment`) |
| `column` | the column that holds the number (`estimate`, `std.error`, `n`) |
| `pattern` | for a text output: a regular expression with one capture group around the number |
| `scale` | optional multiplier, for example `100` when the output is a proportion and the paper prints percent |
| `extra_tol` | optional finite non-negative extra tolerance for estimates and percentages, with the reason in `note` |
| `note` | anything the checker should not decide alone |

## The check

`python3 -I "$SKILL_DIR/scripts/check_number_manifest.py" manifest.csv --root <package root>` reads each output cell and compares it with the printed value:

- `count`: both values must be equal and integral.
- `estimate` and `pct`: the tolerance is half a unit in the last printed place, accounting for any exponent, plus `extra_tol`. Both `0.035` and `3.5e-2` allow 0.0345 to 0.0355 before extra tolerance. Compare against the output before rounding, since successive rounding can change the result.
- Status per row: `PASS`, `FAIL` (value differs or a count is fractional), `UNRESOLVED` (for example, a missing cell, non-numeric value or invalid extra tolerance).

It exits 1 on any FAIL, 2 on any UNRESOLVED and no FAIL, 0 when every row passes, and prints counts. It reads files under the package root only, follows no symlinks and never executes anything.

The manifest proves that a printed number matches a generated output. It does not prove the output is current: run `check_freshness.py` as well, or rerun first.

## Pitfalls that explain most mismatches

1. **Stale outputs.** The code changed after the last run, so the output files hold old numbers the paper then copied. Compare file times, or rerun.
2. **Hand-edited generated tables.** A table `\input` into the paper was then edited by hand to fix stars or rounding. Compare the file in the paper folder with the one the script wrote, byte for byte.
3. **Robust versus clustered standard errors.** The coefficients match and every standard error, t statistic and p value differs. Check the code's variance estimator against the paper's words.
4. **Join duplication.** A join on a key that repeats on the right side multiplies rows, inflates N and shrinks standard errors. Compare N before and after each join (the run log's counts).
5. **Silent missing-value drops.** A model quietly drops rows with a missing covariate, so the N used is lower than the N the paper states. Compare the model's own observation count with the paper's N.
6. **Reference-level drift.** The baseline category of a factor changes with the data order or locale, so a coefficient changes sign or meaning. Check which level is the reference.
7. **Same sample, different N.** Two tables that claim one sample report different Ns. Find the filter that differs.
8. **Percent versus percentage points, and ratio versus log ratio.** "A 5% increase" can be 0.05 or 5% of a baseline; a table of log hazard ratios can be read as hazard ratios. Check the output's scale against the words.
9. **Hard-coded numbers in the text.** A number typed into the LaTeX or Word file has no output behind it. Give it a row and find its source, or flag it.
10. **Footnote and star conventions.** Stars, bracketed values and "robust" labels that do not match what the code computed.

Report a gap as an item to verify, not an accusation.
