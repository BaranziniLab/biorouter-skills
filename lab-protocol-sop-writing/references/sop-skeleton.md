# The SOP skeleton

Use these sections, in this order, for a bench or a computational SOP. A section that does not apply stays in the document with the words "Not applicable" and one line saying why, so a reader can tell it was considered. `assets/sop-template.md` is the same skeleton as a file to copy.

## Header block

Title, document number (as the lab numbers them, or `[NEEDS INPUT]`), version, status (always "Draft" from this skill), owner (the person who owns the method), author, date, and the review line: "Needs review by the person who owns the method, and by [EHS office / biosafety committee / radiation safety / other, as applicable] before use. Not validated."

## 1. Purpose

One or two sentences: what the procedure produces and why it exists. Use the source's own wording of the goal. No claims about performance that the source does not state.

## 2. Scope

What the SOP covers, what it does not (other sample types, scales, instruments), who may run it, and the competence assumed (training, authorisations, supervised or independent). A required training or authorisation that is not known is `[NEEDS INPUT]`.

## 3. Safety and PPE

Follow `safety-lines.md`. Name the hazards the source names, the PPE the source names or the person's lab requires, the containment level only if the person states it, the waste streams in the person's own words, and the office to ask. Every value here is either from the source with its location or `[NEEDS INPUT]`.

## 4. Materials

A table, one row per item: item, grade or form, supplier, catalogue number, lot, concentration or purity, storage, expiry, hazard note. Supplier, catalogue number and lot are written only when the source or the person's inventory gives them; the lot column is filled at the bench (leave "record at use"). Reagents that are prepared in the lab get their own sub-table with the recipe and the calculation (see `markers-and-units.md`).

## 5. Equipment and software

Each instrument with model, settings that matter, calibration or maintenance status (or "check log"), and the consumables it needs. For software: name, exact version, and where it runs.

## 6. Procedure

A numbered step table. One action per row.

| Step | Action | Quantity and unit | Time | Temperature | Check or critical point | Source or marker |
| --- | --- | --- | --- | --- | --- | --- |

Rules for the table:

- The action is a verb the operator can do ("Add", "Mix by inversion", "Incubate", "Transfer").
- Every quantity has a unit written out the same way throughout. A range is written as a range with the units on both ends, never "about".
- A pause point says where the sample can be held, for how long and at what temperature, or says "no pause point".
- A step that can ruin the sample or hurt the operator is marked as critical (see 7) and carries its check.
- The last column says where the row came from ("source, section 3.2") or carries a marker.
- Name the stopping condition for waits and mixes (a time, a visual state the source describes, a reading).

## 7. Critical steps

The list of step numbers that matter most and why, in the person's or source's words. If the source does not say which are critical, mark `[NEEDS INPUT]` rather than choosing for the person; you may propose candidates as `[ASSUMED: candidate]`.

## 8. Quality control and acceptance

What is checked, how, and the criterion for accepting or rejecting the result. Criteria come from the source, a control the person defines, or an instrument specification the person supplies. A numeric acceptance limit that is not given is `[NEEDS INPUT]`. This section does not claim the method is validated; validation is `regulatory-quality-systems`.

## 9. Troubleshooting

A table of observable symptom, likely cause as the source states it, and what to do or whom to ask. Do not add causes the source does not support; mark a suggestion `[ASSUMED: suggestion]` if the person asks for one.

## 10. Data recording

What is recorded, where, in what unit and with which identifier. Use study codes only (see `records-and-identifiers.md`). Name the notebook, the instrument export and the file name pattern. The analysis route points to `bench-assay-analysis` when the output is assay data.

## 11. References

The sources the draft was written from, each with enough to find it again (authors, title, year, DOI or URL, version, date read). Only sources that were actually read. A vendor manual carries its document number and revision.

## 12. Revision history

A table: version, date, author, what changed, who reviewed. The first row is this draft, with "Draft, not reviewed".

## Computational SOPs

The same sections, with the substitutions in `computational-sop.md` (inputs and outputs in place of materials, environment in place of equipment, commands in the step table).
