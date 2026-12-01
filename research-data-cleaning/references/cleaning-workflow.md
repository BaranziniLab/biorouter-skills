<!-- Adapted for Biorouter from phdemotions/research-methods (data-clean, commit 08aa5c418f3e), MIT, Copyright (c) 2026 Josh Gonzales / Opus Vita, and zirui-song/claude-skills (data-doc.md, commit 63c5e72c81a2), MIT, Copyright (c) 2026 Zirui Song. Changes: rewritten for biomedical study data; psychology-survey steps cut to the checks that carry over; sentinel recoding made per column; decision log, join and identifier steps added. See LICENSE-UPSTREAM. -->

# Cleaning workflow

Read this when you are about to write cleaning code or plan the order of steps.

## The order

Plan the whole sequence and show it to the person before any code runs. A later step may
never undo an earlier one without a logged reason.

1. **Freeze the raw data.** Record the file's SHA-256 and row count. Raw files stay where they are,
   read-only. Everything below writes to a derived path. `scripts/clean_table.py` records the
   hash before and after and stops if they differ.
2. **Types and identifiers.** Parse dates in one stated format and zone. Read identifiers as text so
   `00123` and FIPS codes such as `06075` keep their zeros. Fix encoding. Record units per column
   and convert only with a stated factor, never by guessing from the size of a number.
3. **Sentinel and missing codes.** Recode per column from a written map (next section).
4. **Exclusions.** Apply pre-specified criteria in order. One rule per step, one decision-log entry
   per rule, N before and after each.
5. **Joins.** State the expected cardinality first, check it (`scripts/join_check.py`), then join, then
   check the row count again. See `multi-source-reconciliation.md` when more than one source is involved.
6. **Reverse coding and composites.** Reverse items from the instrument's documentation, then check that
   they now correlate in the direction of their scale. Report reliability before building a composite.
7. **Derived variables.** Keep the source column next to every derived one and name derived columns so
   the transformation shows (`log_crp`, `z_age`). Record the formula in the codebook.
8. **Final validation.** Run `scripts/validate_table.py` on the derived file with the rules you wrote
   before cleaning, then generate the codebook from the derived file.

## Missing is not one thing

Name which kind you have before choosing a treatment.

- **Structural missingness.** The question never applied (pregnancy status for a male participant,
  follow-up visit for a participant who died). Keep it as missing with the reason recorded; do not
  impute and do not count it as nonresponse.
- **Item nonresponse.** The question applied and was not answered.
- **Sentinel codes.** `-99`, `999`, `9`, `N/A` and blank-with-space written by an instrument or export.
  A sentinel is a code that stands for missing, refused, not applicable or below detection.
  Cleaning turns it into a real missing value and keeps the reason in the codebook.
- **Censored or below the limit of detection.** A lab value reported as `<0.5` is not missing. Keep the
  flag and the limit; the analysis decides how to treat it.

**Recode per column, never globally.** `-99` can be missing in `age` and a legitimate value in a
change-from-baseline column. Write the map first:

```json
{"age": ["-99", "999"], "systolic_bp": ["-1"], "smoking_pack_years": ["-9"]}
```

Say what each code meant in the decision log. A code that is common in the data but missing from the
map is a question for the person, not something to guess: `table_profile.py` flags numeric columns whose
minimum or maximum is a familiar code (`-99`, `999`, `9999`).

## Exclusions

- Use the pre-registered or protocol criteria when they exist, in the stated order. If none exist,
  write the criteria down before looking at any outcome and record them as if they had been registered.
- One criterion per step. A step that removes nothing is still logged: it shows the rule was applied.
- A row whose value is missing is kept by a comparison rule and removed only by an explicit "is missing"
  rule. `filter(!(age < 18))` silently drops the rows with a missing age; `filter_out(age < 18)` in
  dplyr 1.2 and `clean_table.py` do not.
- Do not exclude on the outcome or on anything the analysis will test. If a rule depends on results
  (for example removing outliers that weaken an effect), stop and record it as a researcher degree of
  freedom for the person to decide.
- Outliers are flagged and reported first. Remove them only under a rule fixed in advance, and keep a
  sensitivity analysis with and without.
- Report the flow as a table from the log (`cleaning_log.py flow`): step, criterion, N before, N removed,
  percent of the starting N, N after. Report the same flow in the methods text.

## The decision log

Append-only, one entry per subjective choice: what was decided, the alternatives considered, the reason,
and whether the choice was pre-specified. `cleaning_log.py decide` appends; nothing edits an entry. Each
line stores the hash of the one before, so `cleaning_log.py verify` shows a line that was changed,
removed or reordered. Start a new log for each run, because a step must start at the N the previous step
ended at.

## Dates, units and identifiers

- Dates: one ISO format in the derived file. Say whether a date is a collection, result, entry or
  visit date; the order checks (`date_order` in the rules file) depend on it.
- Time zones: convert to one zone, state it, and keep the original column. A one-hour daylight-saving
  gap is invisible half the year.
- Units: one unit per column. Two units for one analyte is a finding, not something to average across.
- Identifiers: text, fixed width where the system pads. Check width with the `width` and `digits` rules.
  An identifier read as a number has already lost information; go back to the raw file and read it as text.

## Reverse coding and scales

- Reverse with `(max + min) - value` using the instrument's stated range, not the observed range.
- After reversing, check that the item correlates positively with the rest of its scale. A reversed item
  that now correlates negatively was reversed twice or should not have been.
- Report Cronbach's alpha (and McDonald's omega where available) and item-total correlations before
  averaging items into a composite. A low alpha is reported, not repaired by dropping items without a log
  entry.

## Records for the next person

Before you hand the dataset over, the record holds: the raw file hash; the derived file hash; the
decision log; the exclusion flow; the sentinel map; the rules file; the codebook; the commands that were
run. A person who deletes the derived folder and reruns the commands on the raw file gets the same
derived file.
