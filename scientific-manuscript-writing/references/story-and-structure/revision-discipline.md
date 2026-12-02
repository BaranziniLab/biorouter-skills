<!-- Added in 1.1.0 (story and structure track). Adapted in part from ai4s-research/ai4s-skills (MIT) and yuan1z0825/nature-skills (Apache-2.0); see LICENSE-UPSTREAM. -->
# Revision discipline

Rules for changing a draft that already exists, whether the change comes from the author, a
co-author, a reviewer or this assistant.

## Patch-scoped edits

- Change only what the request names. Do not "improve" nearby text.
- Keep a before and after for each patch so the person can accept or reject it.
- Work in small steps and save each step to a file, so a failure part way loses nothing.
- Renumber figures, tables, references and cross-references only after the content is settled,
  and then check each pointer.

## Claim strength is a revision invariant

An edit may make a sentence clearer; it may not make the claim stronger or weaker without the
person's decision. Run the edit-preservation check on every revision of author text:

```bash
python3 -I <scientific-prose-review folder>/scripts/check_edit_preserves.py ORIGINAL EDITED
```

Use the absolute path to the script in the scientific-prose-review skill's folder under the
skills folder Biorouter lists for it. The check compares numbers, citation keys, reference
labels, inline math, negations, hedges and claim strength, and reports what was added, dropped
or changed. If that script is not installed, do the same audit by hand over those seven kinds of
item and say that the scripted check was not run.

## Search-bounded novelty claims

"First", "novel" and "no prior study" are claims about a search. Write them with the search
named: the databases, the date, the terms, the filters, and the number of records screened. If
no search was run, write the claim as the authors' belief ("to our knowledge") or remove it.
Re-run or re-date the search before submission and after any major revision.

## Version-family citation consistency

When a work has several versions (a preprint and its journal article, a trial protocol and its
results paper, a dataset release series), cite the version whose content you rely on, say which
it is, and keep the citation form the same across the paper. Do not cite a preprint for a
number that changed in the published version.

## Honest review status

Record what review a text has had, in the author's own terms: self-checked, read by a
co-author, checked by the scripted audits, reviewed by a named external reader. Do not describe
AI-assisted checking as peer review or independent verification.

## Venue limits

Record a word, figure or reference limit only as the author or the venue's current
instructions state it, with the date they were read. If the limit is unknown, say so and
mark it unresolved.

## Reviewer-driven revisions

Reviewer material is confidential (see SKILL.md). For each requested change: classify it,
identify affected claims and evidence, update the registries before the prose when facts change,
re-run the affected audits, and draft a response that says what changed and where. The response
letter belongs to manuscript-peer-review. Do not comply with a request that would fabricate,
hide or overstate.

## After any revision

1. Re-run the claim, consistency and reference audits listed in SKILL.md.
2. Re-check every number in the abstract against the Results.
3. Check the title, abstract and conclusion still agree on the claim level.
4. Record the version and what changed.
