# Interview mode (optional)

Offer this when the person has an idea but not yet a project: "I have a half-formed idea", "help me think this through", "walk me through framing a study". Skip it when they arrive with a clear question, a dataset and a deliverable. It is a conversation, not a form, and it should stop as soon as the passport's Scope and Design rows can be filled.

## How to run it

- Put one or two questions in each turn, in plain text, and wait for the reply. Do not open with a list.
- Build on what was said. Probe a weak point by asking what a sceptical reader would say, not by announcing that it will not work.
- Stop when you can fill the specification below, usually after five to eight exchanges. If the person already has a clear plan after four, stop there.
- If the person asks to skip a question, skip it and record it as open.
- Do not ask for patient-level data, identifiers or credentials. Describe data by source, unit and variables, not by content.

## Six steps

1. The puzzle: what are they trying to understand, and who should care about the answer? Optionally, what kind of study is it: descriptive, predictive, reduced-form causal, structural, a trial or experiment, a survey experiment, or unsure (record "unsure" if so).
2. Mechanism: what do they think drives it, and what would standard thinking predict? Do they expect something different?
3. Evidence: which data exist or could be obtained, and for which place, period or institution?
4. Identification: is there a policy change, a cutoff, a natural experiment, a randomisation or another source of variation? What is the biggest threat to a causal reading?
5. Expectations: what do they expect to find, and what would surprise them? What would each result imply?
6. Contribution: what would be new compared with existing work?

## What to save

Write the answers into a short specification in the project notes, in a place the person names or a notes folder you offer to create:

```
Research specification: <title>
Date:
Study type:                 (descriptive | predictive | causal | structural | experiment | unsure)
Research question:          one sentence
Why it matters:             two or three sentences
Hypothesis:                 testable, with the expected direction
Design and identifying assumption:
Treatment or exposure / comparison group / outcome:
Data: source, unit, period, size, access limits
Main threat and the check that would address it:
Expected results and what they would imply:
Contribution:
Open questions:
```

Then fill the passport's Scope and Design rows from it, pick the design family with `question-to-design.md`, and route to the first stage.

## Citations in the specification

The motivation and contribution sections tend to cite earlier work, and remembered citations are often wrong. Do not state a paper's finding from memory. Either leave the citation as "to be verified" or send the cited claims to `claim-evidence-integrity` and the `database-access` bundle's `open-literature-discovery` before the specification is treated as final.

## Decision records

If the person weighs live alternatives (for example difference in differences against an instrument, administrative against survey data), add one short record for each choice: the problem, the options, the decision and why, and what was set aside. Skip it when there was only one direction.
