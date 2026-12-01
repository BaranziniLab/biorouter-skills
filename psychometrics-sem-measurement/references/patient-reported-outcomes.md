# Patient-reported outcomes: COSMIN, PROMIS, meaningful change and licensing

Use this guide for health outcome measures answered by patients or participants (symptoms,
function, quality of life), whether choosing an existing instrument, building one, adapting
one, or reading a published validation. Research use only: choice of an instrument for
clinical decisions, labelling claims or a regulatory submission needs the instrument's
developer, the study team and, where relevant, the regulator's own guidance.

Written for Biorouter from the published standards named below, with the structure of the
assessment-design guide of **research-plugins** (Wentor AI, MIT) as a starting point for the
IRT and item-bank parts. See `LICENSE-UPSTREAM`. The COSMIN and PROMIS descriptions are
summaries; read the originals before relying on a detail.

## COSMIN: what to show and how to appraise it

COSMIN (COnsensus-based Standards for the selection of health Measurement INstruments, Mokkink
et al.) names the measurement properties of a patient-reported outcome measure (PROM) and
gives standards for studies of them. Use its taxonomy to plan a study and to appraise a
published one.

| Domain | Property | The question |
| --- | --- | --- |
| Validity | Content validity | Are the items relevant, comprehensive and understandable for this construct, population and use? This is judged first and carries the most weight |
| Validity | Structural validity | Does the internal structure (factor or IRT model) fit the intended scoring? |
| Validity | Hypotheses testing for construct validity | Do scores relate to other measures and differ between groups as predicted? |
| Validity | Cross-cultural validity, measurement invariance | Does the translated or adapted version work the same? |
| Validity | Criterion validity | Does it agree with a gold standard, if one exists? |
| Reliability | Internal consistency | Do the items of a unidimensional (sub)scale hang together? Only interpretable once structure is shown |
| Reliability | Reliability | Are scores stable over repeated measurements of stable people (ICC)? |
| Reliability | Measurement error | What is the SEM and the smallest detectable change? |
| Responsiveness | Responsiveness | Do scores change as expected when people truly change? |

Two COSMIN documents do most of the work. The *Risk of Bias* checklist rates the quality of
each study of a property, and the *COSMIN methodology for systematic reviews of PROMs*
(Prinsen et al., 2018) pools the evidence and grades it against criteria for good
measurement properties (Terwee et al., 2018). When asked "is this PROM good enough", say what
the evidence is for each property and how certain it is, rather than a single verdict.

## PROMIS

The Patient-Reported Outcomes Measurement Information System (PROMIS) provides calibrated
item banks for physical, mental and social health, built with item response theory (a graded
response model) and linked to a reference population. Practical points:

- **Scores** are reported as T-scores, T = 50 + 10 z, where 50 and 10 describe a reference
  population for that domain (often a general-population sample), so a 60 means one SD above
  that reference on the domain's scale. Higher means more of what is measured: more fatigue
  is worse, more physical function is better.
- **Forms.** A bank can be given as a fixed short form, a computer adaptive test (CAT) or a
  custom set of items. Scores from different sets of items from the same bank are on the same
  metric because of the IRT calibration; raw sum scores are converted through the published
  scoring tables or the HealthMeasures scoring service, not averaged by hand.
- **Do not mix** items from different banks or change item wording and then use the published
  conversion; the calibration no longer applies.
- **Check the version** (the bank, the form, the recall period, the language) and cite it.
- **Sample sizes** for a new calibration are far larger than for a pilot; for local use,
  take the calibrated scores and check that they behave in your population (`irt-cat-dif.md`
  for the checks).

## Meaningful change

Three different ideas are often mixed up.

| Quantity | Question | How |
| --- | --- | --- |
| Smallest detectable change (MDC) | Is a change beyond measurement error? | MDC95 = 1.96 x sqrt(2) x SEM from a test-retest study |
| Minimal important difference (MID or MCID) | Is a change big enough to matter to patients? | Anchor-based: the mean change in people who say they are "a little better" on an independent global rating; distribution-based values (0.3 to 0.5 SD, 1 SEM) are supporting evidence only |
| Responder definition | Who counts as improved in a trial? | A pre-specified individual-level threshold, at or above the MDC, with an anchor-based justification |

An MID is a property of an instrument in a population and a context, not a constant of the
instrument. A group mean change at the MID does not mean most individuals changed that much.
Report the change as it is, then the proportion above the threshold, with intervals. A MID
borrowed from another population is a hypothesis in yours.

## Interpreting scores

- Give a score with its measurement error (standard error of theta or the SEM), not as a
  bare number.
- Cut points need evidence: a threshold for "probable depression" or "severe" comes from a
  validation against a reference standard in a population like the one you study, with
  sensitivity and specificity. Do not apply a published cut to a translated or differently
  scored version without checking.
- Ceiling and floor effects (more than about 15 percent at an extreme) limit the ability to
  detect improvement or decline; IRT information plots (`irt-cat-dif.md`) show where the
  scale measures well.
- Missing items: use the instrument's own rule (for example a score only if at least half the
  items are answered), or a model-based method; do not mean-impute silently.

## Licensing and use terms

Many clinical, cognitive and quality-of-life instruments are copyrighted. Some are free for
non-commercial research with registration, some need a licence and a fee (the EQ-5D and the
SF-36 are examples that do), and some prohibit modification or translation without
permission. PROMIS instruments are available through HealthMeasures under their terms of use.

Before using an instrument:

1. Find the owner and read the current terms for your use (research, commercial, clinical,
   translation, electronic delivery).
2. Do not paste licensed items into files, prompts or reports unless the terms allow it. A
   description of the construct and the citation is enough in most write-ups.
3. Keep the licence or the registration confirmation with the project.
4. If the terms are unclear, ask the owner; do not infer permission from the item being
   searchable online.

## Writing up

State the construct, population and intended use; the instrument, version and language; the
properties established, in COSMIN terms, with the sample and method for each and what is
missing; the scoring and missing-item rule; the MID or MDC used and where it came from; and the
licence. Mark anything untested in your population as a limitation.
