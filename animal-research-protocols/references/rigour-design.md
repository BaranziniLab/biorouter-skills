# Rigour in the design

> **What this is.** Randomisation, blinding, allocation concealment, the experimental unit and number statements, in the form a protocol and a manuscript need.
> **Status:** Current, 2026-12-01.
> **Audience:** the agent and the investigator.

These map to ARRIVE 2.0 items 1 to 7 (see `arrive-mapping.md`). Sample size calculation itself
belongs to `experimental-design`.

## The experimental unit

The unit is the smallest thing that can be assigned a treatment independently: an animal, a cage
when treatment goes in the water or feed or when cage mates influence each other, or a litter when
treatment is given to the dam. Statistics treat the unit as the replicate. Count animals measured
within a unit as repeated observations of it. A protocol that gives one treatment to a whole cage
and then analyses animals as independent has a unit problem to fix before the study.

## Number statement

State per experiment: the unit, the number of units per group, the total, the pilot and attrition
allowance, the calculation (effect size and its source, variance and its source, alpha, power),
and the reason the total is no larger than needed. State sex as a biological variable: both sexes
or a reason for one (NIH NOT-OD-15-102).

## Inclusion and exclusion

Write the criteria before the experiment: health and baseline measures for entry, and rules for
removing an animal or a data point (for example, a failed injection or a humane endpoint reached).
An exclusion applied after seeing results is a deviation that goes in the report, with the number
excluded per group and the reason.

## Randomisation

Say how (a computer list from a seeded generator, with the seed and method recorded; not "haphazard"
or by order of capture), what was randomised (assignment to group, and also order of treatment,
measurement and cage position when they matter), whether stratified or blocked, and by whom.
`scripts/randomise.py` makes a blocked, optionally stratified allocation from a seed and writes a
concealed sheet and a separate key. Record the seed in the protocol or study log. A different seed
gives a different allocation by design.

## Allocation concealment

Concealment protects the moment of assignment: the person enrolling an animal should not know or
influence what group it joins. Keep the key with someone who does not enrol, dose or score, and
give the dosing team coded labels. State who holds the key, when it opens and what unmasks early
(for example, a safety event the veterinarian needs to understand).

## Blinding

State, for each stage (allocation, dosing, outcome scoring, analysis), who is masked and how. Where
masking is impossible, say so and give the objective or automated measure used in its place. A
treatment with a visible effect can unmask a scorer; say what limits that, such as scoring from
coded video by someone who did not see the animals. Report who was aware at each stage.

## Control groups

Name each control (vehicle, sham, untreated, positive) and what it controls for. If there is no
control, say why. Shared controls across experiments are fine when allocated and run
concurrently, and are stated.

## Related documentation

- `../SKILL.md`
- `arrive-mapping.md`
- `sources.md`
