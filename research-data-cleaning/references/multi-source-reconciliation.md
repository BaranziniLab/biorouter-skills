<!-- Adapted for Biorouter from anthropics/claude-plugins-official (plugins/claude-for-manufacturing/skills/data-consolidate and its reference/join-keys.md and reference/mismatch-classes.md, plus shared/absent-is-not-zero.md and skills/root-cause-capa/reference/time-alignment.md, commit 0fbfda5a91f4), Apache-2.0, Anthropic PBC; authors credited by the source: Alex Becker. Changes: rewritten in Biorouter's words; manufacturing systems replaced with EHR, LIMS, plate-reader, REDCap and registry exports; the eight mismatch classes, the normalisation ladder, the approval rule and the time-alignment rule kept in substance; expression-matrix section added. See LICENSE-UPSTREAM. -->

# Multi-source reconciliation

Read this when you must combine two or more sources that describe the same things under different
identifiers: an EHR extract and a LIMS export, a REDCap project and a registry file, a plate-reader file and
a sample sheet, an expression matrix and its sample metadata. The aim is one working dataset in which every
unmatched record is explained, and no fix is applied that the person did not see.

## Why this is its own step

A study has no single database. The same specimen carries a different identifier in each system, exports
arrive on different schedules, and a failed join looks exactly like an absence. A confident number built on a
failed join is wrong in the direction that hides the problem.

> Specimen `S-04471-B` in the LIMS, `4471B` on the plate reader, `4471-B Rev 2` in the REDCap export, and
> "Plasma, 4471" in the freezer inventory. All four are one specimen. None matches as written.

## Order of work

1. **Inventory and freshness.** For every source, record what it is, who exported it, when, and the window
   it covers. Say so before any join. An export that stopped refreshing weeks ago is the normal failure.
   A timestamp later than the run time is a finding: that source's clock or contents cannot be trusted.
2. **Window overlap.** Compare coverage windows first. Rows outside the shared window have no possible
   partner and will pose as thousands of key mismatches. If the windows overlap only partly, state the
   overlap in dates and offer exactly two choices: narrow the join to the overlap, or wait for the next
   export. Never narrow silently, and label every total that follows as scoped to the window.
3. **Source of truth.** Decide, for each key, which system is authoritative (usually the system that creates
   the identifier: the LIMS for specimen IDs, the registration system for participant IDs). Normalise
   toward it, not toward whichever file has more rows.
4. **Normalise keys** up the ladder below, logging every rule that fires, and keep the original value in a
   `_verbatim` column. A person who searches for the identifier a system prints must find it.
5. **Check cardinality** (`scripts/join_check.py`), then join, then recount.
6. **Classify every unmatched key** into one class below, with counts and row numbers (never the rows themselves), and propose a fix
   for each class that has one.
7. **Ask before applying.** A fix is applied only after the person says yes to what they were shown.

## When a connector and a file cover the same entity

Check key overlap before joining them. Zero or low overlap means they are not two views of one system.
Ask which is authoritative, join only that one, and name the other as set aside. Never merge the two, and
never report every record of one as unmatched against the other.

## The normalisation ladder

Apply in order. Each rung is more aggressive than the last, so stopping early is safer.

| Rung | Change | Notes |
|---|---|---|
| 1 | Trim leading and trailing spaces | Manual exports carry them constantly |
| 2 | Fold case, for comparison only | |
| 3 | Fold punctuation: `S-04471-B`, `S_04471_B`, `S04471B` | A lost prefix (`4471B` against `S-04471-B`) collapses only where exactly one record on the authoritative side matches once the prefix is dropped. If two would match, match none and list both candidates |
| 4 | Restore lost leading zeros | `451` matches `00451` only when a padded variant exists on the other side. Test for it; never pad blindly |
| 5 | Strip a revision suffix | `4471-B` matches `4471-B Rev 2`. Keep the stripped revision in its own column and say that revision data existed on one side only |

Rungs 1 to 3 are safe to propose as automatic. Rungs 4 and 5 change meaning and carry their own proposal.
**Compare on the normalised form, store the original verbatim, and log every normalisation applied** with the
number of records it touched and one invented before-and-after example of the pattern (this skill never prints a real row).

## The eight mismatch classes

Report each class separately, with counts, row numbers and the shape of the offending keys (for example "nine digits, leading zero lost"), never the values. A count on its own is not a finding: "298 of
the 312 unmatched specimens fall on three days the plate-reader export does not cover" tells the person to
re-run tomorrow.

Check the date-window class first, because it manufactures mismatches across every key at once.

1. **Orphan record.** A key with no partner after every rung. Either an unauthorised run, a deleted
   parent record, or two exports from different dates. No automatic fix: report with quantities and dates
   and say which explanation the evidence supports. A result for a specimen that the sample manifest does
   not hold is an orphan.
2. **Format drift.** Same entity, different punctuation. Rungs 1 to 3. Propose the normalisation.
3. **Leading-zero loss.** A spreadsheet stripped the zeros. Rung 4, only where the padded partner exists.
   Report the width used.
4. **Revision suffix.** Rung 5. **For a protocol, assay or form version there is no automatic fix:** a
   result generated under version 1 of an assay does not become a version 2 result by deleting the suffix.
5. **Case and whitespace.** Rungs 1 and 2.
6. **Genuine one-sided record.** A participant enrolled but never sampled, an instrument in the inventory
   that ran no plates. Usually nothing is wrong; report without alarm, and keep it apart from orphans.
   If another source records the very activity whose absence made the record one-sided (an adverse-event
   report citing a visit with no data), keep the class and name the contradicting source and record, and
   treat the record as an exception.
7. **Date-window mismatch.** Records outside the intersection of the sources' windows. Two options for the
   person, as in the order of work.
8. **Duplicate key.** A key repeated where it should be unique at the table's grain. **No automatic fix,
   ever.** Give the row numbers and the columns that differ, never the rows, and let the person open the source and say which is real. Never pick one, never sum.
   Count a duplicate by the rows that collide at the grain, not by the number of rows the key has: one
   participant with a baseline and a follow-up row is not a duplicate in a visit-level table.

## What an unmatched key means, and how to say it

Orphans, one-sided records and duplicates are questions, not formatting problems. Present each with the
evidence that bears on it and do not fold them into a blanket "apply the fixes".

## Approval

- Show every class with its rule, its count and its row numbers before applying anything.
- "Apply them all" applies the classes already shown in this conversation with those details, and no others.
- Classes with no automatic fix are never applied by any yes.
- Say which classes you applied, with the count each, and that the verbatim values are kept so any of it can
  be undone.
- Save the approved rules (rule, both spellings, who agreed, date) so the next run applies those and only
  those, and does not ask again.

## Absent is not zero, and stale is not current

Before reporting any figure, ask what would make it look like this if the study were fine, and what would
make it look like this if the data were broken. If you cannot tell, say so.

- An empty section reads as good news. "No adverse events in the export" and "the adverse-event export
  was not loaded" are different statements; say which one it is.
- No searchable history is not the absence of a problem, and no earlier record is not evidence of a first
  occurrence.
- A constrained or paginated call describes its own slice. Totals come from an unconstrained source or are
  labelled partial.
- When a payload offers both a summary and the rows it was computed from, total the rows.
- Zero and not collected are different facts, and most systems store both as blank.
- Two counts that disagree by an order of magnitude are a finding: one measures something else.
- Never narrow scope to make a number look better. When traceability is incomplete (no lot, no batch, no
  collection time), the suspect set gets wider.
- Units: each against box of twelve, mg against mcg, mmol/L against mg/dL. Detect the unit column and flag a
  conflict instead of summing across it. Do not compute a conversion until the person states what the
  unit means.
- Never hard-fail on a custom field that a project does not have; report what could not be read and carry on.

## Time alignment

Cross-system timestamps are the highest-risk correctness issue in a reconciliation: a misaligned clock is a
hole that looks like a value.

| Source | How it usually records time |
|---|---|
| EHR | Local time, posted at the time of entry or verification, not of the event |
| LIMS | Collection time, receipt time, and result time as three separate fields |
| Plate reader or instrument | Often the instrument's clock, frequently UTC or zone-less |
| REDCap | The server's zone, or the date the form was saved |
| Registry | Often a date with no time |

- Put every source on one zone-aware timeline and name the zone. Date-only values stay date-only; do not
  invent a time.
- Use the right event: specimen collection time for a biological question, result time only for a
  turnaround question. Joining a collection time to a result time makes samples look hours older.
- Verify alignment with an event visible in two sources and state the remaining uncertainty ("aligned to
  within about two minutes"; "aligned" alone says nothing).
- When alignment cannot be verified, refuse to correlate across those sources and say what still holds
  without the clocks. A daylight-saving hour is the classic hidden offset.
- A clock skew found along the way is itself a finding to report to whoever runs the system.
- A cross-midnight shift belongs to one day under a rule the study states; state the rule.

## Expression matrices and sample sheets

A matrix of features by samples is joined to its sample sheet by sample ID, never by column position.
Four things go wrong, and `scripts/expression_join_check.py` counts each without changing anything:

1. **IDs changed on one side.** R's `make.names` turns `12-A` into `X12.A`; a spreadsheet drops leading
   zeros; one side is upper case. Propose the repair, with its count, and apply it to the sheet to match the
   matrix as it came from the pipeline.
2. **Same IDs, different order.** Models that assume the columns line up with the sheet are silently wrong.
   Reorder the sheet to the matrix by ID and check it.
3. **Feature IDs damaged by a spreadsheet.** Gene symbols such as `SEPT2` and `MARCH1` become dates. If the
   feature column holds date-like symbols, recover the symbols from the source file or the pipeline output,
   not by guessing. Ensembl IDs may carry version suffixes (`ENSG00000141510.17`); strip them only if the
   annotation you join to has none, and say so.
4. **Repeated IDs.** Technical replicates, or two files concatenated. Decide before joining.

After the join, recount: the number of samples with metadata equals the number of matrix samples you kept,
and the exclusions are in the log.

## Reporting shape

Every class that fired gets its own block: its plain-language name; how many records it affects and how
many would join if the fix were applied; one invented example of the pattern, written in the same shape, and the row numbers it covers, never real rows; the proposed
correction or an explicit statement that this class has no automatic fix; and one line on what it means for
the study. Write for the investigator, not the engineer: they have to read it and know what to go and fix.
