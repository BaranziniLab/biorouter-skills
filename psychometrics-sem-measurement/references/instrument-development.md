# Instrument development and item writing

Use this guide when the person is building a new questionnaire or scale, or checking a draft
one. It goes from the construct to a validated score in stages and says what evidence each
stage produces. Analysis of the data (EFA, CFA, reliability, invariance) is in `SKILL.md`;
this guide is about everything before and around it.

Adapted from the scale development process in the d4 instrument developer skill of
**Diverga** (Hosung You, MIT), the survey-design skill of **research-co-pilot** (Maya Arazi,
MIT) and the questionnaire-design guide of **research-plugins** (Wentor AI, MIT), with
corrections and additions for Biorouter. See `LICENSE-UPSTREAM` and `PROVENANCE.md`. The
standard texts behind the method are DeVellis, *Scale Development* (4th ed., 2017),
Tourangeau, Rips and Rasinski, *The Psychology of Survey Response* (2000), Dillman, Smyth and
Christian, *Internet, Phone, Mail, and Mixed-Mode Surveys* (4th ed., 2014), and the AERA, APA
and NCME *Standards for Educational and Psychological Testing* (2014).

## Start by looking for an existing instrument

A validated instrument in the population of interest beats a new one. Search before writing
(PROMIS, APA PsycTests, the ETS test collection, the publications that introduced the
construct). Check three things: validated in which population and language, which score
interpretation was supported, and the licence (see `patient-reported-outcomes.md`). Use it with
its original wording. Changing an item, the response options, the recall period or the order
makes it a new instrument whose evidence has to be collected again.

## The stages

| Stage | What you do | Evidence it produces |
| --- | --- | --- |
| 1. Construct | Write a definition, the facets, who it applies to, what it is not, and how the score will be used | The blueprint every later stage is checked against |
| 2. Item pool | Write 3 to 4 times as many items as you hope to keep, covering every facet and the range from low to high standing; draw wording from the literature, experts and the target population | Content coverage |
| 3. Expert review | 5 to 10 content experts rate relevance and clarity per item; compute I-CVI and S-CVI (`scripts/content_validity.py`) | Content validity |
| 4. Cognitive interviews | 8 to 15 members of the target population think aloud and answer probes (what does this mean to you, how did you decide, was anything hard) | Response process validity |
| 5. Pilot | A sample from the target population; item analysis, floor and ceiling, missingness, EFA | Provisional structure and a shorter item set |
| 6. Validation | A new sample; CFA on the structure the pilot suggested, reliability, validity correlations, invariance when groups will be compared | Internal structure, relations to other variables |
| 7. Documentation | Scoring rules, missing-item rules, norms or reference values if any, and the limits of use | A usable, citable instrument |

Write the construct definition before looking at data, and keep a log of every item change
and the reason. The pilot and the validation sample must be different people: structure found
in a sample confirms nothing in that sample.

### Sample sizes

Published rules of thumb (5 to 10 people per item for a pilot, 10 to 20 per item for CFA) are
guides to the order of magnitude, not guarantees. For a planned CFA or SEM, simulate power and
precision of the loadings and fit (`simsem`, or `statistical-modeling-bayes`). For
cognitive interviews, stop when new interviews stop revealing new problems.

### Content validity numbers

With ratings on a 4-point relevance scale (1 not relevant, 4 highly relevant):

- **I-CVI** of an item is the share of experts who rate it 3 or 4. With five or fewer experts
  every one must agree (I-CVI 1.00); with six or more, 0.78 is the usual floor (Lynn, 1986;
  Polit and Beck, 2006).
- **S-CVI/Ave** is the mean of the I-CVIs; 0.90 or more is the usual target.
- **Modified kappa** corrects an I-CVI for the chance that experts agree by guessing. The
  script prints it beside the I-CVI.
- **Lawshe's content validity ratio**, CVR = (n_essential - N/2) / (N/2), is for panels asked
  a yes or no "is this item essential" question. The critical value depends on the panel size:
  with seven or fewer experts every expert must say essential, with ten the value is 0.80
  (Ayre and Scally, 2014, whose table corrects the 0.62 printed for ten experts in Lawshe's 1975 table). Take the value for your panel size
  from the published table; a single threshold for every size is wrong.

## Writing items

### Rules that hold for any item

- One idea per item. "Fast and accurate" is two questions; split it.
- A concrete behaviour or event beats an abstract trait or attitude when the construct allows.
- A clear referent and time frame: who, what, over which period. "In the past 7 days, on how
  many days did you ..." beats "how often do you ...".
- Plain language, no jargon or double negatives, short enough to read in one pass.
- Neutral wording: no leading phrases, no loaded words, no premise the respondent has to
  accept to answer.
- Options that are exhaustive and do not overlap. Add "not applicable", "don't know" or
  "prefer not to say" where a person could truly have no answer, and filter people who
  cannot answer.
- Vague quantifiers ("sometimes", "often") mean different things to different people; give
  counts or ranges when you can.
- Do not change the response format or direction within a scale without a reason you could
  defend to a reviewer.

### Reverse-keyed items and contrast items are different things

Mixing positively and negatively keyed items can reduce acquiescence (the tendency to agree
whatever the content). But a reverse-keyed item must state the opposite end of the same
construct on the same agreement dimension. A statement about a different construct is a
contrast item: it belongs in its own scale or in a discriminant validity check, and
reverse-scoring it adds noise to the total.

Test every item you plan to reverse-score by writing one line: "Item X is the opposite pole
of the same construct as items Y and Z, on the same agreement scale." If you cannot write that
line without naming a different construct, do not reverse-score it. Report how many items are
reverse keyed. Reverse-keyed wording is also a known source of method factors; check whether a
model with a method factor fits better before assuming the items behave like the others
(see `validity-evidence.md`).

### Recall periods

People reconstruct the past rather than read it back. A calendar window ("in the last 12
months") invites drift and telescoping (pulling old events forward). Where the sample shares a
dated event, anchor the question to it ("in the six months before the clinic opened"); where it
does not, shorten the window and name a fixed one ("in the past 7 days", "in the past month"),
or use a diary. Pick the window to match how often the event happens: a week for frequent
events, longer for rare ones.

### Response format

| Format | Use for | Notes |
| --- | --- | --- |
| Agreement or frequency categories (Likert-type) | Attitudes, symptoms, behaviours | 5 to 7 labelled points are the usual range; an odd count allows a midpoint, an even count forces a side; decide on whether a neutral answer is meaningful |
| Visual analogue or numeric 0 to 10 | Pain, mood, intensity | Treat as ordinal in the models unless you have shown otherwise |
| Yes or no | Facts, behaviours | Little information per item; needs more items for a reliable score |
| Forced choice, ranking | Preferences, reducing socially desirable answers | Ipsative scores cannot be compared across people in the usual way; check the scoring theory |
| Select all that apply | Symptom or behaviour lists | Treat each option as its own binary item |

Label every point where you can; endpoint-only labels assume equal intervals. Offer a
"prefer not to say" for sensitive items and say where the item is skippable.

### Order, length and layout

- Open with easy, engaging items; put sensitive items after rapport is built and before
  fatigue; put demographics last unless they screen.
- Group by construct, but randomise or counterbalance item order within a scale when order
  effects are a concern.
- Estimate burden honestly: a few seconds per simple closed item, more for grids and
  open-ended items. Completion falls as length grows; cut items that do not earn their place.
- Matrix grids break on phones; split them.

### Translation and adaptation

Translate forward, back-translate with a second translator who has not seen the original,
reconcile the differences with the developers, and pilot the translation with cognitive
interviews. A translated instrument is a new instrument: test its structure and test
measurement invariance (`SKILL.md`) before comparing scores across languages.

## Reliability and the minimal detectable change

Report omega per factor, with alpha for comparison, a test-retest ICC over an interval short
enough that the construct has not changed and long enough that people do not remember their
answers (often 1 to 4 weeks), and the standard error of measurement
SEM = SD x sqrt(1 - reliability). The smallest change in an individual score you can tell
from measurement error is the minimal detectable change at 95%,
MDC95 = 1.96 x sqrt(2) x SEM. This is not the minimal important difference, which is about
meaning to patients (see `patient-reported-outcomes.md`).

## Five sources of validity evidence

The *Standards* treat validity as one idea supported by five kinds of evidence, not as
separate "types" that pass or fail:

1. **Content**: the items represent the construct domain (expert review, blueprint).
2. **Response processes**: people understand and answer as intended (cognitive interviews,
   response times, DIF as a flag).
3. **Internal structure**: item relations match the intended structure (EFA, CFA, IRT,
   invariance).
4. **Relations to other variables**: convergent and discriminant patterns, known groups,
   criterion and incremental validity (`validity-evidence.md`).
5. **Consequences**: what follows from using the scores, including fairness across groups.

State which of these you have and which are missing. Fit indices and correlation thresholds
are guides; the argument for the intended score use is what matters.

## Deliverable checklist

- [ ] Construct definition and facet map written before data
- [ ] Item pool with a coverage matrix by facet; item change log
- [ ] Expert ratings with I-CVI and S-CVI/Ave; cognitive interview summary
- [ ] Pilot and validation on different samples, with sizes and how they were chosen
- [ ] Structure, reliability (omega, test-retest, SEM), validity correlations with the
      hypothesised direction and size stated beforehand
- [ ] Invariance across the groups that will be compared
- [ ] Scoring rules, missing-item rule, intended use and what the score should not be used for
