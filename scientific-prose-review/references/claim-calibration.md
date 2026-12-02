<!-- Biorouter addition: written for this skill, not part of sciwrite. The
     wording is original; no phrase list from the Manchester Academic
     Phrasebank or any other phrase bank was used. -->

# Claim calibration by study design

A sentence can be well built and still claim more, or less, than the study can
support. This check compares the strength of each claim with what the design
allows. It does not change a claim. It finds the mismatch and offers the
author a choice: weaken the verb, or say what evidence the stronger verb
would need.

## Step 1: name the design

Find the design from the Methods and the abstract, in the author's own words:
randomized trial, cohort, case-control, cross-sectional survey, case series,
mendelian randomization, in vitro experiment, animal experiment, computational
benchmark, simulation, qualitative study, systematic review, and so on. If it
is unclear, ask, or say that you are reviewing the verbs against general
conventions and name the design you assumed.

## Step 2: the ladder of verbs

Strength rises as you go down. A claim should sit at or below the rung its
design reaches.

| Rung | Typical wording | What the evidence has to be |
|---|---|---|
| 1. Observed | "we observed", "we measured", "was higher in" | A direct measurement in this sample |
| 2. Associated | "was associated with", "co-occurred with", "correlated with" | A statistical relationship, direction and size reported |
| 3. Consistent with | "is consistent with", "suggests", "may reflect" | A pattern that fits an explanation but does not exclude others |
| 4. Predicts | "predicts", "discriminates" | Held-out or prospective performance |
| 5. Contributes to | "contributes to", "is involved in" | Perturbation or intervention evidence in a relevant system |
| 6. Causes | "causes", "leads to", "reduces", "prevents" | Randomization, or a design and analysis that justify causal reading, with the assumptions stated |
| 7. Establishes | "demonstrates", "proves", "establishes" | Replicated, converging evidence from independent designs |

## Step 3: what each design reaches

| Design | Usually reaches | Needs more for rung 6 |
|---|---|---|
| Randomized trial | up to 6 for the randomized contrast and its measured outcome | The effect in other groups or on other outcomes is rung 3 |
| Prospective cohort | 2, sometimes 4 | A causal reading needs stated confounding control and, usually, other designs |
| Case-control, cross-sectional | 2 | Direction of effect is not established |
| Case report or series | 1 | No comparison group |
| Mendelian randomization | 3 to 5 | Rests on stated instrument assumptions; say them |
| Cell or organoid experiment | 5 for that system | Statements about patients are rung 3 |
| Animal experiment | 5 for that model | Statements about humans are rung 3 |
| Computational benchmark | 4 on the data used | Generalization to other data needs external data |
| Simulation | 1 for the simulated world | Statements about the real world are rung 3 |
| Qualitative study | describes themes in the sample | Frequencies and causes are out of scope |
| Systematic review | strength of the pooled evidence | Quality of the included studies caps the claim |

## Step 4: also check

- **Scope words.** A bounded result ("in this cohort", "at 24 weeks", "in
  mice") must stay bounded in the abstract and the conclusion.
- **Population and setting.** "Patients" in the conclusion when the sample was
  one hospital.
- **Significance versus size.** "Significant" with no effect size or interval.
- **Absence of evidence.** "No effect" from a study that was not powered to
  detect one.
- **Novelty and priority.** "First", "novel", "unprecedented" without a search
  that supports them.
- **Mechanism words in the title or abstract** that the Results never test.

## Step 5: report

For each mismatch give the location, the original, the rung it sits on, the
rung the design reaches, and two options: a weaker wording, or what the
author would have to show for the stronger one. Tag it MAJOR when the abstract
or conclusion claims more than the design allows, MINOR in other places. Never
apply the change yourself (see polish-mode.md, Class 2).
