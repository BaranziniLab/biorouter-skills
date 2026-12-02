# Desk-rejection triage

> Written for Biorouter by the Baranzini Lab. The grouping of causes and the idea of a stage-gated check were influenced by a failure-path table in Imbad0202's academic-research-skills-codex (CC BY-NC 4.0, Copyright (c) 2026 Cheng-I Wu, commit d300ddc). That repository is noncommercial, so only ideas were taken, and no text or code is reused here.

An editor can return a paper without sending it to reviewers. Triage runs on the near-final manuscript, before submission, and asks the questions an editor asks in the first few minutes. It produces a short list of risks with the evidence for each, and the person decides what to change.

## The four questions

### 1. Scope

- Does the journal's aims-and-scope page cover this topic and this article type? Quote the sentence that does, or the lack of one.
- Have the last two or three issues carried papers on this topic, of this kind (not only of this field)?
- Does the paper address the journal's readers, or a different community?
- Is the article type right (research article, short report, methods, resource, review)? A resource or software paper sent as a research article is a common mismatch.

Evidence to record: the page read, the date, and two comparable papers from recent issues.

### 2. Novelty and significance

- What is the one-sentence claim, and what did the closest earlier paper already show? The editor will search for that paper.
- Is the advance stated in the abstract and the first page, without hedging?
- Is the claim larger than the evidence? Overclaiming reads as a risk at once.
- Is there a result that would still stand if the headline claim failed (a method, a dataset, a negative finding)? That suggests a different venue.

### 3. Compliance and formatting

- Word, page, figure, table and reference limits against the venue's current instructions (`scripts/declared_limits_check.py`, with limits copied from those instructions).
- Required sections and statements are present: ethics approval, consent, registration, data and code availability, funding, competing interests, author contributions, reporting checklist, AI-use disclosure.
- Blind-review copy where the venue asks for one (`blind-review-residue.md`).
- Files in the formats and sizes the system accepts, figures at the stated resolution, a cover letter if one is required.
- Reference style and a clean reference list.

### 4. Opening and presentation

- The title says what was found or done, and a reader outside the sub-field can follow it.
- The abstract can be read alone, and it states the result, not only the topic.
- The first paragraph of the introduction reaches the gap within a page.
- The first figure carries the main result or the design, and its legend can be read without the text.
- Language is clear enough that the editor does not stop to decode it.

## Output

Return a table, one row per risk, ordered by how likely an editor is to act on it:

| Question | Risk | Evidence | Suggested change | Level |
|---|---|---|---|---|

Level is high when the evidence shows a clear mismatch or a missing required item, medium when it is arguable, and low for polish. Say "not assessed" for any question whose inputs were not available, such as a journal page that could not be opened. State that the triage predicts nothing: editors differ, and a clean triage does not mean the paper will be sent out for review.

## If the paper has already been desk-rejected

Read the editor's message literally. If it names scope, take the next venue from the shortlist. If it names format, fix the item and resubmit where the journal allows it. If it names novelty, test the claim against the closest earlier paper before choosing again, and do not resubmit the same text elsewhere unchanged. Submission logistics and the revise-and-resubmit path belong to `empirical-paper-submission-rr`.
