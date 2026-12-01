---
name: empirical-paper-submission-rr
description: Take a research paper through submission, revise-and-resubmit and resubmission to a new venue after rejection, in any field, with biomedical and economics sections. Covers the venue rules sheet, the submission package (anonymised manuscript, cover letter, disclosures, ethics, data and code availability, reporting checklists), a desk-rejection screen, an anonymisation scan, word and placeholder counts, triage of referee reports and the editor's letter into a revision plan, a numbered robustness appendix, marked-up changes, registered-report stages, and text-only resubmission to a different journal. Use when preparing a submission, planning an R&R round, or moving a rejected paper to another venue.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from ARIS (resubmit-pipeline) by wanshuiyin (MIT) and 3 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Submission and Resubmission Logistics

Most submissions and revision rounds are lost on logistics rather than substance: a desk rejection
for a missing statement, an author name left in a PDF property, a request missed in the third
report, a robustness check run but never shown, a resubmission that quietly changed the paper's
claims. This skill runs the work as a tracked project and checks the parts that can be checked
mechanically. It is field neutral at its core, with a biomedical section and an economics section
for the rules that differ.

Refereeing other people's papers, and drafting the point-by-point replies themselves, belong to
`manuscript-peer-review`. Choosing the venue belongs to `research-evaluation-venues`. Writing the
paper belongs to `scientific-manuscript-writing`. Checking that the code and data rerun belongs to
`replication-package-audit`. Checking that every claim and citation is grounded belongs to
`claim-evidence-integrity`. This skill takes a finished draft and a chosen venue through the
process around them.

## First: which job is this?

| Situation | Go to |
| --- | --- |
| First submission to a journal or conference | Rules sheet, package, desk-rejection screen, scans |
| Decision letter asks for a revision | Revision plan, then the resubmission package |
| Rejected, moving to a different venue | Resubmission to a new venue (`references/new-venue-resubmission.md`) |
| Journal offers a registered report | Registered reports (below) |

## The venue rules sheet

Before any other work, write a one-page sheet from the venue's current author instructions, with the
date it was read and the address of every page used. Rules change between years and between
article types, so nothing in this skill substitutes for the sheet. Record:

- article type, word or page limit and what the limit counts (references, figures, supplement);
- abstract limit and structure;
- review model (single blind, double blind, open) and what must be removed for it;
- required files and their formats, and whether tables and figures sit in the text or apart;
- required statements: ethics, consent, trial registration, data, code, funding, competing
  interests, author contributions, generative AI use;
- preprint, prior-presentation and related-submission policy;
- fees and waivers, and the submission portal's own steps.

## The submission package

| Item | Notes |
| --- | --- |
| Manuscript | Within the limit; a review copy without author names where the model is blind |
| Title page | Authors, affiliations, corresponding author, ORCID iDs, acknowledgements, funding, keywords and any classification codes the venue asks for |
| Supplement or online appendix | Numbered sections and tables, each referenced from the main text; it holds additional material, never the main result |
| Cover letter | One page at most: the question, the finding, why this venue, and any prior submission, related paper or conflict the venue asks about. Some venues want no pitch at all; follow the rules sheet |
| Disclosures | Competing interests and funding in the venue's format, one per author where required |
| Ethics and consent | Approval or exemption, with the board and reference number, and consent statements where people or animals are involved |
| Data and code availability | Where they will be deposited or how to request them, and access conditions for restricted data |
| Reporting checklists | The guideline that fits the design, completed and consistent with the text |
| Suggested and excluded reviewers | Only where the venue asks, with a reason for each exclusion |
| Generative AI statement | Scoped to actual use, in the venue's wording |

## The desk-rejection screen

Editorial offices return papers before review for reasons an author can check in an hour. Run
`references/desk-rejection-screen.md` within 48 hours of submitting and again before every
resubmission. It covers the first-three-pages test (one-sentence contribution, a reader outside the
subfield would cite it, the abstract leads with the finding, the evidence or identifying variation is
named on the first page), scope and routing, length accounting, format, portal fields that must
match the PDF, and the statements that are most often missing. Any failure in the first three
checks is a framing problem that no formatting can rescue; fix it, or reroute the paper, before
polishing.

## Mechanical checks

Two scripts do the counting. They read plain text, Markdown, LaTeX and Quarto sources, and `.docx`
files, make no network calls, and print a report; they never edit the manuscript. Run them with
`python3 -I` from the skill folder:

```
python3 -I scripts/anonymity_scan.py MANUSCRIPT --terms terms.txt
python3 -I scripts/preflight_counts.py MANUSCRIPT --abstract-limit 250 --word-limit 6000
```

- `anonymity_scan.py` runs five layers: identifying terms you list (author names, affiliations,
  lab and project names, grant ids), self-citation phrasing, acknowledgement and funding blocks,
  references to a prior submission or its reviews, and internal links, addresses and file paths.
  For `.docx` it also reads the author and last-modified-by properties. A hit is a finding for the
  authors to judge; the scan never rewrites anything. PDF properties and image metadata are not
  read: check them by hand (`references/desk-rejection-screen.md`). In `.tex` sources the title-page
  macros (`\author`, `\affiliation`, `\date`) are found only through your `--terms` file, so list
  every author name and affiliation there.
- `preflight_counts.py` counts the body, abstract and references separately against the limits you
  give, lists leftover placeholders and revision markers (`TODO`, `FILL`, `XXX`, `\todo{}`,
  `\textcolor{red}`), and reports figure and table callouts that have no caption and captions that
  nothing cites. In Word and plain text the abstract ends at the next short line that has no
  sentence punctuation (a heading by shape, such as `Introduction` or `Keywords: ...`), or at the
  references heading; check the abstract count by eye when your headings are unusual. Counting
  rules differ by venue, so it states how it counted; confirm against the rules sheet.

Exit code 0 means nothing to report, 1 means findings, 2 means the file could not be read. A clean
run is not clearance: it covers only what the patterns can see.

## Biomedical papers

The venue rules sheet carries more in biomedicine. Check, in this order: clinical trial
registration made before the first participant was enrolled, and the registry identifier in the
abstract; the reporting guideline for the design (CONSORT, STROBE, PRISMA, STARD, TRIPOD, ARRIVE
and the others on the EQUATOR Network) with its checklist completed against the text; ethics
approval and consent, including consent to publish any identifiable detail; data sharing for
human-subject data, with controlled access named where open deposit is not allowed; accession
numbers for sequence, expression and structure data; author contributions in the venue's taxonomy
and the journal's competing-interest form for every author; preprint rules and whether a medRxiv or
bioRxiv posting counts as prior publication. `references/biomedical-submission.md` has the full
list and the traps. For a paper from a clinical dataset, do not paste patient-level text into any
tool that is not approved for it; `phi-deidentification` handles identifiers.

## Economics papers

Economics adds a submission and disclosure culture of its own: JEL codes, per-author disclosure
statements, a replication package prepared before acceptance because data editors check it as part
of publication, working-paper series that do not count as prior publication, and a journal family
whose routing among its members is a real decision. `references/economics-submission.md` has the
checklist, the length arithmetic, the routing tree and the R&R practice of numbering every
robustness check. The example journal rules in it are a dated snapshot, not current policy.

## When the decision letter arrives

1. **Read the editor's letter first.** It says which referee points are required, which are
   optional and which the editor does not share. That ranking overrides the referees' own.
2. **Split every report into numbered comments** in one tracking table: id (R1.3, R2.7), quoted
   comment, type (analysis, framing, writing, data, citation, ethics), the editor's priority,
   decision (do, partly do, explain why not), owner, status, and where the change lives (section,
   table, supplement number).
3. **Group overlapping requests** across referees so one new analysis answers several comments,
   and keep the cross-references.
4. **Plan new analyses with the design in view.** Say in advance what result would change the
   paper's claims, and report checks that contradict the main result instead of dropping them.
   `causal-identification-gates` and `econometrics-toolkit` help when a referee challenges
   identification or estimation; `statistical-modeling-bayes` helps with power.
5. **Set a calendar** back from the deadline with a buffer for co-author review; ask the editor
   early if an extension is needed.
6. **Number the robustness appendix.** Every requested or volunteered check gets a numbered table
   or figure in the supplement, a sentence in the main text that says what it shows, and a pointer
   from the tracking table. Keep each check's script with the replication materials.

## The resubmission package

- **Response document:** a short summary of the main changes for the editor, then a section per
  referee with each comment quoted, the reply and the exact location of the change. Draft the
  replies with `manuscript-peer-review`, using the tracking table as input. Keep the tone factual
  and thank referees once.
- **Marked-up manuscript:** a tracked-changes or `latexdiff` version beside the clean one when the
  venue asks.
- **Consistency check:** every number that changed in the text matches the new tables
  (`claim-evidence-integrity`), the supplement numbering matches the references, and the abstract
  still states the current result. Re-run both scripts and the screen: revisions grow past limits.

## After a rejection

Read the reports for problems that will recur at the next venue and fix those first. Some
publishers allow forwarding the reports to a sister journal; ask before assuming. Never resubmit
the same file unchanged, and never carry text that refers to the earlier review into the new
version. Moving a polished paper to a new venue under tight time, with no new experiments, no
bibliography changes and no change to its claims, has its own discipline in
`references/new-venue-resubmission.md`: a sibling copy that never overwrites the earlier
submission, a frozen list of allowed edits, a table of the prior reviewers' concerns marked as
fixable in text or not, a per-round diff check, and a written list of what cannot be fixed under
those limits for the authors to decide.

## Registered reports

For venues that offer them, Stage 1 submits the introduction, hypotheses, design, analysis plan and
power analysis before data are collected or analysed, and in-principle acceptance follows review.
Stage 2 adds results and discussion, with every deviation from the plan reported and justified.
Pre-registration documents should match the Stage 1 plan word for word where they overlap.

## How to report findings

Report in three groups. **High:** will cause a desk rejection or distorts a claim. **Medium:**
credibility or reader friction. **Low:** consistency and polish. For each finding give the file and
location, what is wrong, why it matters and the smallest safe fix. If nothing high or medium
remains, say so, and list only the residual risks. End with a one-sentence readiness statement and
the single highest-leverage fix left. A finding about a missing author contribution or an
ambiguous initial is a question for the authors; never remove a byline entry, change the
corresponding author or assign a contribution role on the authors' behalf.

## Related skills

- `research-evaluation-venues` for venue choice and format; `scientific-manuscript-writing` for the
  draft; `manuscript-peer-review` for referee reports and reply letters.
- `replication-package-audit` for the package; `claim-evidence-integrity` for the final check of
  numbers and citations; `citation-library-management` for the updated reference list.
- `econometrics-toolkit`, `causal-identification-gates` and `empirical-research-router` for the
  analysis work a revision requires.
- `phi-deidentification` before any clinical text leaves its approved environment.

The job this skill held under the name `publishing.social-science-submission-and-revision-logistics`
is now `publishing.submission-and-revision-logistics`. The skill id is unchanged.
