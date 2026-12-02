# Landscape mode

Write a narrative account of what a field knows: what is established, what is contested, what is missing. It starts from a Search run (see [search.md](search.md)) and keeps its log and ledger. The rules in `SKILL.md` apply.

## 1. Brief

Write a short brief and show it to the person before searching:

- **Two or three research questions** the landscape must answer, each answerable from the literature.
- **A stop condition**: what "enough" looks like (for example "the established mechanisms, the main disagreement, and the three largest cohorts or datasets").
- The window, the audience and the size of the result.

A landscape without answerable questions grows without end. If the person's topic is one idea to test, use Novelty mode. If they want a reproducible protocol-driven review, hand over to `systematic-review-prisma`.

## 2. Plan perspectives, then search each

A single search finds the mainstream. Plan one search per perspective, and run them as separate subagent tasks when subagents are available (each given only its perspective and the question, so the findings stay independent); otherwise run them one after another and keep their results apart:

1. **Mainstream**: the field's own account.
2. **Critics**: papers that disagree, failed replications, null results, retractions.
3. **Adjacent fields**: where the same question is asked in other words or other organisms.
4. **Methodological critiques**: confounding, measurement, or statistical objections to the common approach.
5. **Translation and regulation**: clinical trials, guidelines, approvals, standards, where relevant (route guidelines through `clinical-decision-support-review`).

Then a **blind-spot pass**: ask what a reviewer from outside the field would say is missing, and run one search for each answer. Keep every perspective's queries in the log.

## 3. Extract one card per work

For each work that carries part of the account, fill a card from the full text where open and the abstract otherwise (state which). Do not summarise from a snippet.

| Field | Content |
|---|---|
| Citation and identifier | DOI or PMID, version read (preprint, accepted, published) |
| Objective | The question or hypothesis, in the authors' terms |
| Design and evidence level | In vitro, animal, observational human, randomised trial, review, computational; the registration number when it is a trial |
| Population or system | Species, cell system, cohort, and **n** |
| Method | The core technique, one or two sentences |
| Result | The main quantitative outcome with its uncertainty and conditions |
| Limitations | Those the authors state, and any you see |
| Authors' claim vs evidence | What is backed by data and what is speculation |
| Status | Retracted, corrected or flagged, from the verifier; preprint or published |

Represent the authors accurately. Do not add facts that are not in the paper. If the text is truncated or unreadable, write that on the card.

## 4. Compare works, not only summarise them

When works answer the same question, compare them on the same axes: question, population, method, key finding, strengths and weaknesses, and **which gives stronger evidence and why** (design, sample size, rigour, reproducibility). A table helps. Say where works are not comparable (different populations, endpoints or methods). For a methods question, compare the candidate methods on accuracy or performance, cost, assumptions, data requirements and interpretability, and **keep independent benchmarks apart from the claims of the authors who proposed the method**. Cite each performance claim and say which kind it is.

## 5. Build the taxonomy

Organise by idea, not by paper: a table of themes against the works that bear on them. A cell stays empty only if the search looked there. Report an empty cell as a **gap** and say which queries covered it; an empty cell nobody searched is a hole in the search, not a finding.

## 6. Write sentences that carry their evidence

- Make comparisons inside the sentence ("larger than X, in a cohort twice the size of Y"), not as a list of summaries.
- **Contradictions**: state both findings, then look for the condition that explains them (species, dose, population, assay, time). If a condition does explain it, say so. If none does, say the evidence conflicts and which design is stronger.
- **Wording ladder**: match the verb to the evidence.

| Evidence | Wording |
|---|---|
| One study, any design | "A study reported" |
| Two or more independent studies, same direction, observational | "Studies report an association" |
| Two or more independent studies from randomised or well-controlled designs | "Evidence supports" |
| Consistent evidence from several designs and a plausible mechanism | "is established" (reserve for this) |
| One preprint | "A preprint reports", never stronger |
| Conflicting studies | "Findings conflict" and why |

Count independent studies, not papers: a cohort reported in four papers is one cohort, and a review repeating a study adds nothing.
- Put the source after the sentence it supports. Distinguish "X showed" from "X argued" and "X reported in a preprint".
- Absence of evidence in a search is "not located within the documented search" with the queries, never "no work exists".

## 7. Quality gates before the report leaves

Run these as an adversarial pass, and re-search any that fail:

1. Every attributed finding came from a source read, not inferred from a title.
2. Every reference passed the verifier; flagged ones are shown beside the claim.
3. Each theme has works from more than one group, or says it rests on one.
4. The critics' perspective was searched, and contrary findings are in the text.
5. Preprints are marked, with a published-version check.
6. Overclaims removed: each strong verb is justified by the ladder.
7. Search log and ledger are in the folder, numbered identifiers match the text.

A failed gate triggers a targeted re-search for that gap, one round, logged. Stop when the stop condition in the brief is met.

## 8. The report file

One Markdown file in the project folder: the brief, the landscape, the evidence table, the gaps, the limits of the search (sources, window, language, what could not be read in full), and the identifiers of every work cited. Keep the working notes out of it; the log and ledger are the process record.

If the landscape is for a manuscript's related-work section, hand the verified list to `scientific-manuscript-writing`, and the references to `citation-library-management`.
