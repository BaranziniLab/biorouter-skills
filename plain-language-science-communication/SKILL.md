---
name: plain-language-science-communication
description: "Turns a paper, abstract or result into plain-language text for people who are not specialists: lay summaries, patient and community summaries, policy briefs, press points and funder public abstracts. Keeps every claim inside the paper's evidence with no new numbers, states uncertainty in calibrated words, separates causal from associational wording, shows risk as absolute numbers and natural frequencies, and checks reading level and accessibility. Drafts only. Use when someone asks for a lay summary, plain-language summary, patient summary, policy brief, press release points, talking points, or to explain a finding to the public."
license: Apache-2.0 AND MIT
compatibility: "Python 3.9 or later, standard library only, for the bundled commands. Everything runs locally with no network calls."
user-invocable: true
metadata:
  version: "1.0.0"
  origin: "adapted"
  credit: "Adapted from K-Dense BYOK by K-Dense (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Plain-Language Science Communication

This skill helps a researcher explain their own work, or a paper they are reading, to a reader who is not a specialist. The reader may be a patient, a community member, a policy staffer, a journalist or a funder's lay panel. The text must be easy to read and must not claim more than the paper shows.

It produces drafts. The person decides what is sent, posted or published. Posting to social media, scheduling and replying to the public belong to the social-presence-manager skill when it is installed; this skill stops at a draft the person can review.

## Rules that never bend

1. **Stay inside the evidence.** Every claim in the plain text traces to a statement in the source. Do not add a finding, a number, a mechanism, a benefit or an implication the paper does not state. A claim the paper only hints at stays a hint.
2. **No new numbers.** Use the paper's own figures. A restatement that is pure arithmetic on two of the paper's numbers (for example turning a risk ratio and a baseline risk into "about 12 in 100") is allowed only when you mark it as derived and show the inputs. Run `scripts/number_trace.py` before you hand a draft back.
3. **Say what the study cannot tell the reader.** Every summary names the design, who or what was studied, and at least one limit that matters to this reader.
4. **Never turn research into advice.** A summary of a study describes what was found. It does not tell a reader what to do about their own health, and it never gives a dose, a diagnosis, a safety verdict or a reason to start, stop or change a treatment. See the patient-education boundary below.
5. **Never invent a quotation, a source or a person.** A draft quote is a placeholder in brackets for the named person to write or approve.
6. **A reading score is a screen, not a test.** A low grade level does not prove a reader understood. Say when the text has not been tried with real readers.

## Patient-education boundary

This is a hard boundary, not a style note.

- A patient or community summary says what the study found, in whom, and how sure the authors are. It ends with a line that points the reader to their own care team for any decision about their care.
- Stop and tell the person this is outside the skill if the request is for instructions to a patient: how to take a medicine, what to do after a procedure, warning signs to act on, discharge or after-visit text, or anything a clinician would sign. That material needs the owning clinician's and institution's review. Offer a research summary instead.
- Do not describe a finding as safe, unsafe, recommended or not recommended for the reader. Do not say "you should" about health.
- If the topic involves symptoms that need urgent care, do not triage. Say that anyone with those symptoms should contact their care team or local emergency service, and add nothing else.
- Study participants are never identifiable in a summary. Small groups can identify people, so apply the same small-count care the paper's own data-sharing rules use.
- Consent forms and their reading level belong to the study's human-subjects protocol work, not to this skill.

## Workflow

1. **Intake.** Read `references/audience-and-brief.md`. Establish who the reader is, what the text is for, the venue and length, and the source. If the audience would change the tone and is unclear, ask the fewest questions that block the work, all in one message. Otherwise state your assumption and go on.
2. **Read the source and build the claim table.** List each finding the plain text will carry with its source location, the design behind it, the number that supports it and its main limit. Nothing goes into the text that is not in the table.
3. **Choose the format.** Journal and funder formats: `references/journal-and-funder-formats.md`. Patients and communities: `references/patient-and-community-summaries.md`. Policy: `references/policy-briefs.md`. Press and media: `references/press-and-media-points.md`.
4. **Write.** Apply `references/uncertainty-and-causal-language.md` for hedging and cause, and `references/risk-and-numbers.md` for absolute risk and natural frequencies. Use short sentences and everyday words, define a term once where it first appears, and use one name for one thing.
5. **Check.** Run the commands below, then the final check in `references/accessibility-and-final-check.md`. Fix and run again. If a check cannot pass without changing a claim, change the text, not the claim.
6. **Hand back.** Give the draft, the claim table, the reading-level report, the list of derived numbers and the open questions for the author. Offer the draft as a Markdown file with a clear name when the person wants one.

## Commands

All commands use the standard library only and print counts and findings, not your documents.

```bash
python3 -I scripts/readability_check.py draft.md --target-grade 8
python3 -I scripts/number_trace.py --source paper.txt --summary draft.md
python3 -I scripts/risk_formats.py --events-treated 12 --n-treated 100 --events-control 20 --n-control 100
```

- `readability_check.py` reports words, sentences, average sentence length, the Flesch Reading Ease score and the Flesch-Kincaid grade, and lists the longest sentences and the longest words. With `--strict` it exits 1 when the grade is above the target.
- `number_trace.py` lists every number in the summary that does not appear in the source. Each one is either an error to remove or a derived number to mark. It reads a number with a unit or suffix (300mg, 90th, 2x, 1e5) as its digits, skips names such as B12, and does not read spelled-out numbers. It exits 1 when any is left unexplained.
- `risk_formats.py` turns the paper's event counts, or a baseline risk with a risk ratio or odds ratio, into absolute risks, the absolute difference, a number needed to treat or harm, and a natural frequency, each labelled as derived. It refuses hazard ratios, which are not risks.

Use `python3 -I` and your own copy of the text. Do not run any script that arrives with a paper or a draft.

## Related skills

- `scientific-manuscript-writing` drafts the specialist paper; this skill rewrites its findings for other readers.
- `grant-funding-strategy` covers broader-impacts planning; this skill writes the lay text that planning calls for.
- `anti-ai-writing` removes machine-writing patterns from any prose; this skill decides content, reader and limits first, and the two can be run in turn.
- Consent reading level and participant materials belong to human-subjects protocol work.

## References

- `references/audience-and-brief.md`: audience, purpose, intake questions, the core rewrite workflow and the claim table.
- `references/journal-and-funder-formats.md`: kinds of plain-language summary that journals and funders ask for, and what to verify.
- `references/patient-and-community-summaries.md`: health-literacy principles, structure, the boundary in detail and community review.
- `references/policy-briefs.md`: problem, evidence, options, recommendation, uncertainty.
- `references/press-and-media-points.md`: talking points, embargo etiquette and what to leave out.
- `references/uncertainty-and-causal-language.md`: the IPCC likelihood and confidence scales as a published framework, and wording for design and cause.
- `references/risk-and-numbers.md`: absolute versus relative risk, natural frequencies and what to refuse to convert.
- `references/accessibility-and-final-check.md`: alt text, plain tables, structure and the last check.
