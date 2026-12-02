<!-- Added in 1.1.0 (story and structure track). Adapted in part from yuan1z0825/nature-skills (Apache-2.0); see LICENSE-UPSTREAM. -->
# Paper type decides what the introduction carries

Load this first when the person has results or notes but no settled shape for the paper.
It sits under the evidence rules in SKILL.md: nothing here lets a claim, number or
citation into the text without the evidence record behind it.

**Guard for every file in this track.** In confirmatory or clinical work the prespecified
primary outcome leads and is never reframed, reordered behind a secondary result, or
replaced by a post hoc frame. Examples below are fictional.

## Pick the type before outlining

Ask the person to name the type. If they cannot, infer it from the record and say so in one
line so they can correct it.

| Type | What the paper offers | The reader's central question | What the introduction must carry |
|---|---|---|---|
| Hypothesis-driven study | A test of a stated explanation | Is the proposed mechanism or association the right one? | The competing explanations, why the data can separate them, the prespecified hypothesis |
| Method or tool | A procedure, model or software and its demonstrated advantage | Does it work, against what, and where does it fail? | The task, the current best practice and its concrete limit, the design idea |
| Resource or dataset | Data, a benchmark or a catalogue others will reuse | Can I trust it and use it? | Who needs it, what was missing, how it was assembled and validated, access terms |
| Clinical or epidemiological study | An estimate for a defined population under a reporting guideline | How big, how certain, for whom? | The clinical decision at stake, the population, the prespecified primary outcome |
| Negative or null result | A well-powered answer that did not confirm the expectation | Is the null informative and was the test fair? | The prior expectation, power or precision, why the test was capable of failing |
| Review | A synthesis organised by argument | What is settled, disputed and open? | The question, search method, and how studies were weighed |

A paper can sit between types (a tool paper with a clinical validation). Choose the type
whose central question the venue and the primary result serve, and borrow only the
sections of the second type that its reporting guideline requires.

## What the type changes downstream

- **Hypothesis-driven:** Results follow the hypothesis order. Report every prespecified test,
  including the ones that failed. Exploratory findings are labelled as such.
- **Method or tool:** the paper needs a fair comparison, an ablation or component analysis,
  and a stated failure region. See `methods-tool-papers.md`.
- **Resource:** provenance, versioning, licence, validation and a worked reuse example carry
  the argument. Claims about what the resource enables stay within what was demonstrated.
- **Clinical or epidemiological:** the reporting guideline (see `references/reporting_guidelines.md`)
  fixes the section content. The prespecified primary outcome and harms stay in the main text.
- **Negative result:** the introduction states the expectation honestly; the Discussion says
  what the null rules out, with the confidence interval, and what it leaves open.

## Output of this step

Write the type, the venue's article type, the reporting guideline if any, and the one-sentence
central question into the paper context (`assets/paper_context_template.md`). Everything else in
this track reads from that file.
