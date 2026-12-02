# Quality gate

Run this before the report goes to anyone: `python3 -I scripts/check_audit.py RUN_DIR`. It fails with a reason for each hard gate. Fix the step that owns the failure and run it again. Do not soften a gate to finish.

## Hard gates

| Gate | Checks |
|---|---|
| G1 | `input_manifest.md` exists and has a section named "Attempted but blocked" (or "Not examined"); write "none" if nothing was blocked. |
| G2 | Each track (`findings/numbers`, `findings/images`) holds at least one file: a finding, `_clean.md` (it ran and found nothing, with what was run) or `_inapplicable.md` (its tools do not apply, with what was checked instead). An empty folder fails. A `_clean.md` for a check that was not run fails by being dishonest, not by the script: do not write one. |
| G3 | Every finding has the parts in `evidence-grading.md` (paper, location, source artefact, what was observed, why this matters, closest benign explanation, requested raw data, one `Level: N` line) plus `## Recomputation` for numbers or `## Transformation` for images. A Level 2 or higher finding names raw data. An older level spelling fails. |
| G4 | `audit_report.md` has the template's sections and its no-contact statement. |
| G5 | Every finding the report cites exists. |
| G6 | The headline level equals the highest finding level. No findings means no headline level. |
| G7 | No verdict language (fraud, fabrication, falsified, intentional, deliberate, and similar) in the report or any finding. |
| G8 | `dispositions.md` lines have the form `DATE | finding | decision | by whom`, and the list only grows. |

## Soft checks (the script warns; you decide)

- **S1** A track holds both `_clean.md` and `_inapplicable.md`. A track either ran or it did not apply.
- **S2** A Level 3 or 4 finding names specific raw data, not "the data".
- **S3** `dispositions.md` exists once the person has decided anything about a finding.
- **S4** Each numeric finding records the actual arithmetic under Recomputation: formula, inputs, result.
- **S5** The "Not audited" section is filled in. Confidence in a quiet result is limited by what could be examined.

Also keep related findings together by hand: several missing catalogue numbers are one finding, not many. The script cannot judge that.

## If a gate cannot honestly be cleared

Say so. For example: "The numbers track found no reported values to check because the paper prints no summary statistics; recorded as `_inapplicable.md`." Writing a `_clean.md` to pass G2 for a track that did not run is the one thing that is not allowed.

## Final message to the person

State the paper, the tracks run, the number of findings per track, the highest level, which tracks are clean and which inapplicable, the raw data requested, the gate result, and that the output is a draft for a qualified reader and has not been sent to anyone.
