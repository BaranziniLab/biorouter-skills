# Mixed methods integration and case studies

> **What this is.** How to combine qualitative findings with quantitative ones, show the join in a
> display, and design a case study.
> **Status:** Current.
> **Audience:** The agent and the researcher it works with.

The design families and integration strategies below are adapted from the mixed-methods-guide skill in
wentorai/research-plugins (MIT, Wentor AI; see `LICENSE-UPSTREAM`), reorganised and rewritten for Biorouter. Cite the
primary sources for any claim in a paper:

- Fetters MD, Curry LA, Creswell JW. Achieving integration in mixed methods designs: principles and practices.
  Health Services Research. 2013;48(6 Pt 2):2134-2156.
- O'Cathain A, Murphy E, Nicholl J. The quality of mixed methods studies in health services research.
  Journal of Health Services Research and Policy. 2008;13(2):92-98 (the GRAMMS items).
- NIH Office of Behavioral and Social Sciences Research. Best Practices for Mixed Methods Research in the Health Sciences.
- Creswell JW, Plano Clark VL. Designing and Conducting Mixed Methods Research (the standard textbook; use the current edition).

## When a second strand is worth having

| Situation | What the second strand does |
| --- | --- |
| A numerical result needs explaining | Interviews explain why and how |
| A measure does not yet exist | Interviews supply the items to test |
| An intervention is being tried | Outcomes plus how people experienced it |
| Prior findings conflict | Two kinds of evidence on the same question |
| The topic is new | Explore first, then test |

Mixed methods means the strands are joined on purpose. Two separate studies in one paper are not mixed methods.

## Designs

- **Convergent.** Collect both strands in the same period, analyse them separately, then bring the results together.
- **Explanatory sequential.** Quantitative first, then qualitative work aimed at results that need explaining.
- **Exploratory sequential.** Qualitative first, then build an instrument or hypotheses from it and test them.
- **Embedded.** One strand supports the other, such as interviews run inside a trial.

Name the design in the protocol and the paper, say which strand leads, and say where the strands meet.

## Integration: where and how

| Strategy | Meaning | When |
| --- | --- | --- |
| Merging | Bring results side by side to compare | Interpretation |
| Connecting | One strand's results shape the next strand's sample or questions | Between phases |
| Building | Findings from one strand become the other's instrument | Between phases |
| Embedding | One strand sits inside the other's design | Data collection |

## Joint displays

A joint display puts a quantitative result and a qualitative theme in one row and states what the pair means. Typical
columns: quantitative result, qualitative theme with a short extract and participant id, and the inference (agreement,
disagreement, or one extends the other). Build it from the project's own theme table and results table, never from invented
rows in a real analysis. The invented example below shows the shape only.

| Quantitative result | Qualitative theme | Inference |
| --- | --- | --- |
| Stress score high in most of the survey sample | "Always on": messages answered late at night (P02, P05) | Agreement: scores and accounts both point to blurred work boundaries |
| No difference in score by sex | Different sources of stress described by women and men | Extension: equal levels, different causes |
| Training lowered scores modestly | "Tools help, the culture stays" | Extension: a small effect with unresolved causes |

### Counting themes for a join

A table of which participant voiced which theme can be joined to scores, but treat it with care. Theme presence is a
judgement, not a measurement; with the small samples typical of interview strands, a correlation between presence and score
is a prompt for a conversation, not a result. Report the counts as descriptive, say how presence was decided, and do not
test them as if they were randomly drawn from a population. Do the join on coded ids, kept apart from names.

```python
# Invented example. Run with: uv run --with pandas python3 -I joint.py
import pandas as pd
themes = pd.DataFrame({"pid": ["P01", "P02", "P03", "P04", "P05"],
                       "boundary_erosion": [1, 1, 0, 1, 1]})
scores = pd.DataFrame({"pid": ["P01", "P02", "P03", "P04", "P05"],
                       "stress": [4.5, 3.8, 2.1, 4.2, 4.0]})
joined = themes.merge(scores, on="pid", validate="one_to_one")
print(joined.groupby("boundary_erosion")["stress"].agg(["count", "mean"]).round(2))
```

## Sampling and size

Each strand follows its own logic: a survey is sized for the precision it needs (see `survey-weights-complex-samples` when the
survey is weighted), while an interview strand is sized by the richness of the data against the question. A much larger
quantitative sample than qualitative one is normal. Say how participants in the two strands relate (the same people, nested,
or different).

## Reporting

State: the question for each strand and the mixed question; why mixed methods; the design; each strand's methods; how and where
integration happened; the joint display; and the conclusions that need both strands. Check the paper against the GRAMMS items
and against the reporting guideline the journal asks for.

## Case-study design

Use a case study when the question is about a bounded unit studied in its setting: a clinic, a program, a policy rollout.

1. **Question and case.** Write the question and say what the case is a case of. Set its boundaries in time, place and people.
2. **Single or multiple.** One case suits a critical, typical or unusual case. Several cases let you compare and replicate, and
   each is chosen for a stated reason.
3. **Propositions.** State what you expect to see, or why none is stated. They guide what to collect and what counts as evidence.
4. **Units.** Say whether analysis is of the whole case or of units inside it (sites, roles).
5. **Sources.** Use more than one: interviews, documents, observation, records. Keep a case database separate from the narrative,
   with a chain of evidence from each claim to its source.
6. **Analysis.** Describe each case first, then compare across cases. Look for rival explanations and say how they were tested.
7. **Quality.** Report how construct validity, internal logic, transferability and reliability were handled; a clear audit trail
   does most of this work.

Everything in a case study that identifies a person or site needs the same de-identification as other qualitative data.
