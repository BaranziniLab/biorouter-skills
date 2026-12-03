# Numbers to raw outputs

Use this when a manuscript, report or slide states a number that your own analysis produced, and
the question is whether the text matches what the analysis wrote to disk. It checks the author's
numbers against the author's raw outputs. Checking a number against someone else's paper is the
claims ledger (`claims-ledger.md`). Recomputing statistics from the numbers themselves (GRIM,
p from a test statistic, confidence interval symmetry) belongs to `research-integrity-forensics`
when it is installed; hand those off and keep this guide for the trace from text to file.

The idea of a reader who sees only the text and the raw outputs, and the chain of statuses below,
are adapted from the paper-claim-audit skill of Auto-claude-code-research-in-sleep (MIT); the
pre-check script is adapted from its evidence_check.py. See `LICENSE-UPSTREAM`.

## 1. Who reads what

The auditor reads the manuscript text and the raw outputs (metrics files, result tables,
logs, notebooks' saved outputs, the saved configuration). It does not read the analysis agent's
summary, the project notes, an earlier audit or the conversation that produced the numbers. A
summary carries the same expectations that made the error, and an auditor that has read it will
find the numbers it expects. When a second Biorouter subagent does the audit, start it with no
extensions and give it only the two file lists. Say so in the report if you could not.

## 2. Statuses, and no silent skip

Every run ends in one of these, written to the report even when nothing was checked:

| Status | Meaning |
| --- | --- |
| `NOT_APPLICABLE` | The document states no numbers that come from an analysis. |
| `BLOCKED` | It states such numbers, but no raw output is available to check them against. Name what is missing. |
| `PASS` | Every traced number matches its raw output at the precision shown. |
| `WARN` | Only rounding drift, or numbers that could not be mapped to one place. |
| `FAIL` | At least one number, count, comparison or scope statement does not match. |

`scripts/evidence_precheck.py` prints `NOT_APPLICABLE` and `BLOCKED` as its `audit_state` when
the batch is empty or no source file resolves. A skipped audit that says nothing is the failure
this section prevents.

## 3. The failures to look for in biomedical work

1. The best fold, split, seed, subgroup or timepoint reported as the result. Say which summary
   the raw outputs support (mean, median, best) and check the text names it.
2. The claimed n against the rows. Count rows after the exclusions the methods describe; a
   cohort count that matches the file before exclusions is a mismatch.
3. Arms or methods compared on different cohorts, splits, folds, assays or follow-up.
4. Absolute change reported as relative change or the reverse, and percentage points called
   percent. Recompute every stated change from the two raw values.
5. A number in a caption or a figure that differs from the table it summarises.
6. A model or test set that overlaps training data, found because the raw split files disagree
   with the text.
7. A rounded value used in a later calculation, so a derived figure drifts from the file.
8. A unit or scale change (fraction versus percent, log versus linear, per person-year versus
   per 1,000) between the file and the text.
9. A count of events, patients or samples that was not reduced by the stated exclusions.
10. A p value, interval or effect size taken from a different model run than the one saved.

## 4. The deterministic pre-check

Run it before any judgement. It answers one question only: is the cited number in the cited place.
It cannot say the number supports the claim.

```bash
python3 "$SKILL_DIR/scripts/evidence_precheck.py" . --inventory          # what raw outputs exist (counts only)
python3 "$SKILL_DIR/scripts/evidence_precheck.py" . --batch claims.json  # one row per number
```

Each claim is `{"id", "value", "source", "key", "row", "decimals"}`. Bind a key whenever you can: a
JSON path such as `metrics.auc` or `folds[2].auc`, or a CSV or TSV column with a `row` selector. A
bound claim is verified only at that place. The same number found under a different key is
`mismatch` with `found_elsewhere: true`, which is the usual signature of a wrong mapping. Rounding
to the precision the text shows gives `rounded_match`; a fraction against a percent does not match
and must be converted by hand with the factor written in the ledger.

Statuses: `verified`, `rounded_match`, `mismatch`, `value_not_found`, `key_missing`,
`row_missing`, `row_ambiguous`, `path_missing`, `outside_root`, `too_large`, `unreadable`,
`unparseable`. Anything other than the first two goes to a reader. The script reads only under the
project root, refuses links that leave it, and never prints a file value unless you pass
`--show-raw`; use that only for aggregate result files, never for a table of people.

The inventory lists each file with its size, a SHA-256, and row and column counts for tables. It
prints no value and no column name, so it is safe to run on a folder that also holds
patient-level data; do not open those files for this audit.

## 5. Trace one headline number end to end

Pick the number the paper's conclusion rests on and follow it the whole way, writing each hop in
the ledger: the sentence, the table or figure cell, the script and the line that wrote it, the
input file with its checksum, the filters that produced the rows, and the raw output. Stop at the
first hop you cannot reproduce. Then repeat for two other numbers chosen at random, so the audit
does not only confirm the one the author expects you to check.

## 6. Failures that hide

- A copy of a number passed between agents or notes can change at each step. Trace from the file,
  not from the previous message.
- A step that fails quietly (an empty filter, a join that drops rows, a model that did not
  converge, a fallback that substitutes a default) leaves a clean-looking output. Check row counts
  before and after each filter, and read the logs for warnings and fallbacks.
- A saved file from an earlier run can sit beside the current one. Compare timestamps and the
  configuration saved with the output.

## 7. The Figures block

Every report that states a number ends its findings with a Figures block, written from code that
was run in this session. One row per figure the report or the manuscript quotes.

| Figure | Value | Computed from (file, script or cell) | Filter or query | Method |
| --- | --- | --- | --- | --- |
| Rows after exclusions | 412 | The project’s cohort data file via its table-generation script | `excluded == 0` | computed |
| Treated, n | 60 | `results/arms.csv` | `arm == "treated"` | computed |
| Arms listed in Figure 2 | 3 | `figures/fig2.pdf` | read by eye | counted by reading, not computed |

Rules, all of which fail the report when broken:

1. Each number in the prose, a table or a headline appears in the block with the same value.
2. A ratio or difference is computed in the same step as its parts, never divided by hand.
3. A subtotal reconciles to its total inside the block.
4. A negative claim ("no event recorded", "not in the file") cites the query that returned nothing.
   If the search tool may be incomplete, list the folder instead, or write "not found by search".
5. A count made by reading says "counted by reading, not computed, verify before relying on it".
   Never present a hand count as computed.

The block is adapted from the computed-figures rule of the claude-for-manufacturing plugin
(Apache-2.0, Anthropic PBC), changed to name the file, script, filter and method of each figure.
