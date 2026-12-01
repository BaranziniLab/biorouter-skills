---
name: neuropsychological-assessment
description: "Plan which neuropsychological tests to use in a research protocol or cohort study. Goes from the research question to cognitive domains, a core and an extended battery, norm and premorbid-estimate choices, practice effects, performance validity and condition-specific hypotheses, with a corrected multiple sclerosis section (BICAMS, MACFIMS, BRB-N, SDMT). Research planning only: never a clinical assessment, never a diagnosis, never a reading of one person's scores. Use when choosing or reviewing a cognitive battery for a study; do not use to score, interpret or label an individual."
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.0.0"
  origin: "adapted"
  upstream: "NeuroAIHub/awesome_cognitive_and_neuroscience_skills/skills/neuropsych-battery-selector@7034c3549c9a9b2efd22839ed60f27986a8842f2"
  credit: "Adapted from awesome_cognitive_and_neuroscience_skills by Awesome Cognitive Science Skills Contributors (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Neuropsychological Assessment: Battery Planning for Research

This skill helps a research team choose and assemble a neuropsychological battery for a study. It is a planning aid. It is not a clinical assessment, it gives no diagnosis, and it never interprets the scores of an individual person.

Source adaptation: rewritten for Biorouter from the `neuropsych-battery-selector` skill of NeuroAIHub/awesome_cognitive_and_neuroscience_skills (MIT; see `LICENSE-UPSTREAM`). Its multiple sclerosis section was corrected and extended, its citations were rechecked, and its per-test cutoffs were removed.

## Scope rules

These hold in every use of the skill.

1. **Research and battery planning only.** Help choose tests, order them, pick norms and plan the analysis of a group. Do not diagnose, label a person as impaired, or say what a person's score means for their care. Tell anyone who asks for that to take the question to a licensed clinician.
2. **Never apply a threshold to patient records.** Do not run a cutoff, a z-score rule or an impairment rule over rows from a clinical data warehouse, a registry or an electronic record to flag people. A cohort analysis uses the study's own pre-specified analysis plan.
3. **Participant-level data is PHI.** Test scores, testing dates, ages with dates, and clinical history about identifiable people stay in a chat that runs on a private model, and cohort pulls go through the private data extensions. Run `phi-deidentification` before any such text reaches a model that is not private. Planning from the question alone needs none of this data.
4. **Never reproduce test material.** Name instruments and cite published facts. Do not write out test items, stimuli, answer keys, scoring rules or the norm tables of a manual. Most of these instruments are copyrighted and sold by their publishers, and some are restricted to trained users.
5. **Every number here is an orientation value.** Times, group means and published cutoffs are starting points. Check each against the current manual or the cited paper, and prefer demographically corrected norms to any single figure.
6. **A battery is chosen by the question, not by habit.** If the planning facts below are missing (population, language, age range, setting, time budget), ask for them first.

## Step 1: State the research question

Write down, in a few lines before choosing any test:

- the question and the population (condition, age range, education range, languages);
- the outcome the battery has to measure (a group difference, a change over time, a screening step, a covariate);
- the time and fatigue budget per visit, and whether sessions are in clinic, at home or remote;
- who will administer and score the tests, and whether that person is trained for each instrument;
- what the analysis will need from the scores (raw, scaled, normed, change scores).

Testing should answer a question that behavioural tasks, imaging or a questionnaire cannot answer more cheaply. If it cannot, say so.

## Step 2: Map the question to domains

Every general cognitive battery covers at least these domains. Add or drop others for the population.

| Domain | What it covers | Typical instruments (names only) |
|---|---|---|
| Attention and processing speed | Sustained attention, speed, working memory span | SDMT, Trail Making Test part A, WAIS-IV Coding and Symbol Search, Digit Span, PASAT, CPT-3 |
| Executive function | Set shifting, inhibition, planning, fluency | Trail Making Test part B, Stroop, WCST, D-KEFS subtests, verbal fluency (letter and category) |
| Verbal memory | Learning, delayed recall, recognition | CVLT-II or CVLT-3, RAVLT, WMS-IV Logical Memory |
| Visual memory | Visuospatial learning and recall | BVMT-R, Rey Complex Figure recall |
| Language | Naming, comprehension, fluency | Boston Naming Test, Token Test, WAB-R when aphasia is suspected |
| Visuospatial | Perception and construction | Judgment of Line Orientation, Block Design, Rey Complex Figure copy |
| Motor | Speed and dexterity | Grooved Pegboard, finger tapping |
| Premorbid estimate | Ability before illness | TOPF, WTAR, demographic estimates |
| Performance validity | Whether the testing reflects true ability | See `references/battery-assembly.md` |

Times, assembly rules, fatigue ordering and the core and extended batteries are in `references/battery-assembly.md`.

## Step 3: Assemble the battery

Read `references/battery-assembly.md`. In short:

- Start from the core battery and adapt it. Use one verbal list-learning test, not two that overlap. Schedule delayed recall around non-memory tests, put demanding tests early, and offer breaks.
- Include a performance validity measure in the protocol. Choose it from the current literature and the setting. Do not rely on a single cutoff quoted from memory.
- Prefer instruments with alternate forms or published reliable change data when the design repeats testing.
- Match the battery to what the team can administer. A brief validated battery given well beats a long one given badly.

## Step 4: Choose norms and covariates

- Match age, and use education-corrected or demographically corrected norms where they exist. Language and cultural background change what a score means, so use norms from a comparable population.
- Estimate premorbid ability when the question depends on decline, and state the limits of the estimate. Reading-based estimates are biased at the extremes.
- For a group analysis, decide beforehand whether to use raw scores with covariates or normed scores, and say why. Normed scores hide the covariate structure that raw scores keep.
- Record the covariates that change scores: mood, fatigue, sleep, sensory acuity, medication, and time since any acute event.

## Step 5: Plan for repeat testing

- Practice effects are real and measurable. A meta-analysis of repeat testing found gains that vary by test, interval and form (Calamia, Markon and Tranel, 2012). Plan alternate forms, a comparison group tested on the same schedule, or a model that estimates the effect.
- Judge individual change in a study with a reliable change index or a regression-based change model fitted on a suitable reference sample (Jacobson and Truax, 1991; Chelune et al., 1993). This is a design choice for the protocol, not a reading of one person.
- The American Academy of Clinical Neuropsychology position on serial assessment is a useful checklist (Heilbronner et al., 2010).
- Watch for ceiling effects in high-functioning samples and floor effects in advanced disease, and pick harder or easier substitutes in the protocol.
- Test scores relate only modestly to everyday functioning. If everyday function is the outcome, add a functional measure instead of inferring it.

## Step 6: Condition hypotheses

When the population has a known condition, `references/condition-hypotheses.md` lists the usual cognitive pattern and what to add to or drop from the core battery. Treat each profile as a hypothesis the study tests, not as a diagnostic rule.

Multiple sclerosis has its own reference, `references/ms-cognition.md`, because the common errors in battery advice cluster there. It covers BICAMS, MACFIMS and the Brief Repeatable Battery, the oral SDMT, the real memory deficit, timing, confounds and licensing.

## Related skills

- `psychometrics-sem-measurement` for reliability, invariance and scoring of test data.
- `bio-skills` clinical biostatistics skills for analysing outcomes.
- `phi-deidentification` before participant-level text goes to a model that is not private.
- `science-superpowers` for pre-registration and planning gates.
- `bids-neuroimaging` when the study pairs behaviour with imaging data.

## Key references

- Lezak, M. D., Howieson, D. B., Bigler, E. D., and Tranel, D. (2012). *Neuropsychological Assessment* (5th ed.). Oxford University Press.
- Strauss, E., Sherman, E. M. S., and Spreen, O. (2006). *A Compendium of Neuropsychological Tests* (3rd ed.). Oxford University Press.
- Mitrushina, M., Boone, K. B., Razani, J., and D'Elia, L. F. (2005). *Handbook of Normative Data for Neuropsychological Assessment* (2nd ed.). Oxford University Press.
- Calamia, M., Markon, K., and Tranel, D. (2012). Scoring higher the second time around: meta-analyses of practice effects in neuropsychological assessment. *The Clinical Neuropsychologist*, 26, 543-570.
- Heilbronner, R. L., et al. (2010). Official position of the American Academy of Clinical Neuropsychology on serial neuropsychological assessments. *The Clinical Neuropsychologist*, 24, 1267-1278.
- Jacobson, N. S., and Truax, P. (1991). Clinical significance: a statistical approach to defining meaningful change in psychotherapy research. *Journal of Consulting and Clinical Psychology*, 59, 12-19.
- Chelune, G. J., Naugle, R. I., Luders, H., Sedlak, J., and Awad, I. A. (1993). Individual change after epilepsy surgery: practice effects and base-rate information. *Neuropsychology*, 7, 41-52.
