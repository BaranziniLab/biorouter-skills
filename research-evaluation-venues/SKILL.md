---
name: research-evaluation-venues
description: Choose where to publish or present work and get it ready for that venue's current rules. Builds a tiered venue shortlist with a fallback order, checks policies that can block a submission (preprints, data, ethics, public access), explains journal metrics and checks that a journal is legitimate, scans a blind-review copy for author identity left in file properties and text, compares a manuscript with limits the author copied from the venue, and triages desk-rejection risk. Also holds journal, conference and grant formatting guides and scaffolds, and a bounded guide for low-stakes, evidence-traceable evaluation of scholarly work. Use for venue shortlists and fit, formatting and anonymity rules, page limits, checking a submission file, journal metrics and predatory-journal questions, or public-access compliance.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT) and 2 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Venues, Policies and Formatting

This skill decides **where** a piece of work should go, checks the **policies** that can block it there, and gets it into that venue's **format**. A smaller, bounded part helps with developmental evaluation of scholarly work against an explicit rubric.

What it is not for:

- Refereeing someone else's submitted paper, or answering reviewers: `manuscript-peer-review`.
- Taking the person's own paper through submission, revision and resubmission: `empirical-paper-submission-rr`.
- Choosing a funder, building a funding plan or writing a proposal: `grant-funding-strategy`. The grant guides that remain here are formatting aids, kept until that topic has its own skill.
- Writing the manuscript: `scientific-manuscript-writing`. Prose polish: `scientific-prose-review`. Figures: `figure-qa`. Claims against evidence: `claim-evidence-integrity`.
- LaTeX source checks and builds: `latex-manuscript-workbench`, where it is installed. This skill never builds a LaTeX document.
- Figures and layout of a poster for presentation, and the LaTeX poster scaffold and guidelines that moved there: `scientific-artifacts` (`latex-posters/GUIDE.md`).

## 1. Choose the venue

Follow `references/venue-shortlist.md`: describe the work honestly, collect candidates from where the closest related papers appeared, open each venue's official page in the current session, and return five to eight options in one table with tiers (one or two ambitious, three or four realistic, one or two safe) and a stated fallback order. Journal metrics are context at most, never the reason. Hold no static list of journals: every fact is read live and dated.

## 2. Check the policies that can block submission

Preprint and embargo rules, data and code availability, reporting guidelines (CONSORT, STROBE, ARRIVE, PRISMA), ethics and registration statements, AI-use disclosure, overlap with conference proceedings, and funder and institutional public-access rules (`references/public-access-compliance.md`). A venue that cannot meet a funder's rule leaves the shortlist.

For journal metrics (JIF, CiteScore, SJR, SNIP, h5-index, Eigenfactor) and for checking that a journal is real, use `references/journal-metrics-and-legitimacy.md`: Think. Check. Submit., DOAJ, COPE, indexing looked up by ISSN, and hijacked-journal signs. Beall's list stopped in 2017 and is not a source. Report evidence and its date, never a verdict from one signal.

## 3. Get the format right

| Task | Guide or tool |
| --- | --- |
| Find the exact current instructions and template for a venue, then check page limits, anonymity, figures and references | `references/venue-templates.md` |
| Triage desk-rejection risk (scope, novelty, compliance, opening) before submitting | `references/desk-reject-triage.md` |
| Scan a blind-review copy for author identity left in PDF and DOCX properties, tracked changes, comments, acknowledgements, self-citation phrasing, names and file names | `references/blind-review-residue.md` and `scripts/blind_residue_scan.py` |
| Compare a manuscript with limits the author copied from the venue (abstract and main words, title length, keywords, PDF pages) | `scripts/declared_limits_check.py` |
| Inspect a compiled PDF for page count and fonts | `references/venue-templates/scripts/validate_format.py` |
| Venue-specific writing patterns and examples (abstracts, introductions) | `references/venue-templates/assets/examples/` and the guide's references |
| Start from a drafting scaffold: Nature-style article, PLOS ONE, NeurIPS wrapper, NIH Specific Aims, NSF proposal | `references/venue-templates.md` (under `references/venue-templates/assets/`) |

Instructions change every cycle. Verify against the venue's live author guidelines and record the date checked. The bundled scaffolds are plain `article` or `beamer` drafting aids, not official templates. This skill bundles no publisher class or `.bst` file: for Elsevier, Springer Nature, ACM, IEEE, NeurIPS and others, link to the official template and note its licence, then build in your own working folder. Elsevier `elsarticle` is on CTAN (LPPL) and is not bundled.

### Reading the two scripts

Both scripts run offline with the standard library, for example `python3 -I scripts/blind_residue_scan.py draft.docx --names "Jane Roe;Alex Kim" --double-blind --anonymized-variant blind.docx`. Each check ends as found or fail, clean or pass, or `not_checked`, and a `not_checked` is never a pass. A clean scan means those checks ran and saw nothing, not that the manuscript is anonymous. The limits check runs only on limits the author supplies in a JSON file and never fills one in from a journal's name. Run `python3 -I scripts/selftest_venue_tools.py` to see both tools exercised on invented files.

## 4. Developmental evaluation (bounded)

Use `references/scholar-evaluation.md` for low-stakes, evidence-traceable feedback on a manuscript, thesis chapter, grant draft or a lab's body of work, never to rank or make decisions about people. It sits here only as a secondary mode, and it stops at three boundaries: a referee report on someone else's submitted paper goes to `manuscript-peer-review`; a funding proposal's strategy and review goes to `grant-funding-strategy`; and any use that decides about a person's career, pay or standing is out of scope.

1. Confirm the use and authorisation: who asked, what the feedback is for, and that the author knows.
2. Define the construct before the criteria.
3. Adapt and validate the rubric (`references/scholar-evaluation/scripts/validate_rubric.py`).
4. Rate from evidence, each rating citing a passage, figure or table (`check_traceability.py`).
5. Use more than one rater when it matters, rate independently, and report agreement (`summarize_agreement.py`, `weight_sensitivity.py`).
6. Synthesise qualitatively: strengths, the few changes that would most improve the work, open questions.
7. Release the evaluation to its owner after human review.

## In Biorouter

- Run the scripts with the Developer shell. The evaluation and venue scripts make no network call and use no model.
- Reading a venue's live instructions needs the network. Open the official page, record the URL and the date, and quote the rule rather than recalling it.
- The person decides the venue and what to change. Say what was not checked.

## Guides in this skill

| Guide | Covers |
| --- | --- |
| `references/venue-shortlist.md` | Tiered shortlist, sources by context, fallback order |
| `references/journal-metrics-and-legitimacy.md` | Metric glossary, responsible use, legitimacy and hijacked-journal checks |
| `references/public-access-compliance.md` | Funder, institution and venue public-access questions |
| `references/desk-reject-triage.md` | Four-question triage with evidence |
| `references/blind-review-residue.md` | The residue scanner, its limits and fixes, and the limits check |
| `references/venue-templates.md` | Currency rule, verification-first workflow, journal, conference and grant scaffolds, where the poster scaffold went, final compliance checklist |
| `references/scholar-evaluation.md` | Responsible developmental evaluation, rubric design and validation, evidence records, independent rating, agreement, reporting |
