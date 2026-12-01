# Disease-model worked examples

> **What this is.** Three structure examples on invented data, showing how scoring, endpoints, supportive care and blinding fit together.
> **Status:** Current, 2026-12-01.
> **Audience:** the agent and the investigator.

These are illustrations of how to organise a section, not approved practice. Every scale, number,
agent and threshold shown belongs to an invented study. The institution's approved scale, the
attending veterinarian and the IACUC govern what a real protocol says. No doses are given here.

## Example 1: experimental autoimmune encephalomyelitis (EAE) in mice

Invented study: two groups of mice, vehicle and treated, scored for paralysis after immunisation.

**Clinical score.** Use the scale the institution or the model's published method approved. A
common structure is a graded 0 to 5 scale from no sign, through a limp tail, to hind limb weakness,
hind limb paralysis, and a moribund state, with half points allowed. Write the exact wording of each
grade in the protocol, since scorers must agree on it.

| Score (structure only) | What is observed | Action tier |
|---|---|---|
| 0 | No sign | Routine monitoring |
| 1 | Weak tail | Daily scoring and weight |
| 2 | Hind limb weakness | Daily scoring, moistened food and water access at floor level |
| 3 | Hind limb paralysis | Veterinary consultation the same day, supportive care, twice daily checks |
| 4 and above | Paralysis with forelimb involvement, or moribund | Removal from study per the approved endpoint |

**Weight.** Record baseline weight before immunisation, then at each scoring. Whatever percentage
fall from baseline the institution sets as an action point and as an endpoint goes in the sheet
as two numbers the veterinarian gave you.

**Supportive care.** Easier access to food and water, bedding that does not trap limbs, and checks
for bladder and skin, as the veterinarian specifies.

**Blinding.** The scorer sees coded cage cards from `scripts/randomise.py`'s sheet and does not know
the group. Scoring from the same two people, with a short calibration session on invented practice
cases before the study, limits drift. Report inter-scorer agreement if it was measured.

**Invented data check.** Eight mice per group, one died before scoring: report the number analysed
in each group (8 and 7) and the reason, per ARRIVE item 10.

## Example 2: subcutaneous tumour model

Invented study: tumour cells injected under the skin of mice, size measured by callipers.

- **Endpoints** combine tumour size limits (a single maximum diameter and an ulceration criterion),
  body weight loss and body condition. Each limit is the institution's number.
- **Measurement.** Callipers on a fixed schedule by a scorer unaware of group. A tumour that
  ulcerates, or interferes with movement or feeding, triggers veterinary consultation.
- **Cumulative burden.** A mouse near several limits at once is brought to the veterinarian even
  if none is reached.
- **Unit.** The mouse, unless more than one tumour per animal is used; if so state whether the
  tumour or the animal is the unit and analyse accordingly.

## Example 3: survival surgery with supportive care

Invented study: a rat model with a single survival surgery under anaesthesia.

- **Plan.** Pre-operative checks, anaesthesia and analgesia as the veterinarian specifies,
  aseptic technique, warmth and fluids as the facility specifies, recovery monitoring until
  the animal is ambulatory, then daily wound and weight checks.
- **Major survival surgery.** One major survival operation per animal unless justified in writing
  (9 CFR 2.31(d)(1)(x)); note whether this procedure counts as major in the institution's terms.
- **Post-operative sheet.** Date, time, who checked, weight, wound state, activity, analgesia given
  and by whom, and any action.
- **Blinding.** The outcome assessor is unaware of the surgery group where sham and operated animals
  are compared; the surgeon cannot be masked, and the report says so.

## Related documentation

- `../SKILL.md`
- `humane-endpoints-and-monitoring.md`
- `rigour-design.md`
