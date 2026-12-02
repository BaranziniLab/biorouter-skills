# Review checklist

Run this last, then give the person the answers that are not "yes" first.

## Content

- [ ] Every section of the skeleton is present, or says "Not applicable" and why.
- [ ] Every number has a unit; units are spelled one way; percentages say w/v, v/v or w/w; centrifugation is in x g with the rotor.
- [ ] Every quantity, time and temperature is from a source (location in the last column) or carries a marker.
- [ ] Every preparation calculation is shown with inputs, sources and a check; hazardous quantities carry `[CHECK BY SECOND PERSON]`.
- [ ] No catalogue number, supplier, lot, citation or URL appears that was not read from a source.
- [ ] Critical steps and acceptance criteria come from the source or the person, or are `[NEEDS INPUT]`.
- [ ] No step, scale, route or condition was added that the person's documented method lacks.

## Safety

- [ ] The safety section names the roles to ask and carries no inferred value.
- [ ] No safety-critical value is `[ASSUMED]`.
- [ ] The dual-use gate ran for any biological agent, and the chemical and radiological stop list was applied.
- [ ] The draft says it is not validated and not approved, and names the reviews it needs.

## Privacy and secrets

- [ ] Sample labels, file names and record columns are coded; no identifier or real patient data appears.
- [ ] No credential, token, connection string or identifiable path appears.
- [ ] Outgoing queries held only generic terms and were shown to the person.

## Mechanics

- [ ] `scripts/sop_lint.py` ran and every finding is fixed or explained.
- [ ] The file is in the working folder, no existing file was overwritten and nothing was posted elsewhere.
- [ ] The revision history has the first row; the open-marker list is at the end of the hand-over.
