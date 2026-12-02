# AI-use disclosure

> **What this is.** A map of where venues and funders want AI use stated, and how to build the statement from what the agent did in this session.
> **Status:** Current, built from live policy pages read on 2026-12-02. Policies change; recheck the venue's page before submission.
> **Audience:** authors using scientific-manuscript-writing, and the skills that link here (manuscript-peer-review, grant-funding-strategy, systematic-review-prisma).

The statement is written by the accountable authors. This file never produces a statement that hides or softens AI drafting, and it never writes one from assumptions. The agent's job is to list what it did, so the people can check the list and decide what their venue requires.

## Step 1. Inventory what the agent did

Before any statement is drafted, write the inventory from this session's actual work and show it to the person. Do not infer from the manuscript's style.

| Field | What to record |
|---|---|
| Tool and version | the model and product the person used, as the session reports them; "not known" if it does not say |
| Task | drafting text, rewriting for clarity, translating, summarising sources, finding references, writing or running code, making or altering an image, screening records for a review, extracting data |
| Where | which sections, figures, tables or code files were touched |
| Oversight | who read the output, what was checked against the source, what was rejected |
| Data sent | what text or data left the machine, and to which service, under which approval |

The person confirms, corrects or deletes each row. A row the person cannot vouch for is a reason to redo that work, not to leave it out of the statement.

## Step 2. Apply the venue's rule

Read the target venue's current instructions and its publisher's AI page. The pages below were read on 2026-12-02. Where a page could not be read, it says so; check it by hand.

| Source | What it asks, in short | Read |
|---|---|---|
| ICMJE, AI use by authors (icmje.org/recommendations/browse/artificial-intelligence/ai-use-by-authors.html) | State at submission whether AI-assisted tools were used, including chatbots, large language models and image generators. Describe the use in the cover letter and in the manuscript, in the relevant section. AI cannot be an author. Authors stay fully accountable, must check and edit the output, must make sure nothing is plagiarised, and must not cite AI output as a primary source. Failure to disclose can lead to corrective action. The page shows no revision date. | 2026-12-02 |
| Elsevier, generative AI in writing (elsevier.com, policies and standards), page dated July 2026 and framed for book authors; check the journal's own guide for authors | Declare AI use for manuscript preparation at submission: the tool, the purpose and the level of oversight. Place the declaration at the end of the text, above the references, under the heading the policy gives. Spelling and grammar checkers, and reference managers without generative features, need no declaration. AI used in the research itself goes in the methods. Generative tools may not create or alter submitted images except as part of a described method. | 2026-12-02 |
| NIH, NOT-OD-25-132, 17 July 2025 | Applications largely produced by AI are not treated as the applicant's original work; AI may help with limited parts, and fabricated citations or plagiarism are misconduct risks. Applies to receipt dates from 25 September 2025. Also caps applications per PI at six a year. | 2026-12-02 |
| NIH, NOT-OD-23-149, 23 June 2023 | Peer reviewers must not use generative AI to analyse applications or draft critiques, or paste application or critique text into online AI tools. Accessibility tools are an exception if the officer is told first. | 2026-12-02 |
| Nature Portfolio, AI policy | The page redirected to a cookie handshake and was not read. The upstream file used for ideas (below) describes: no AI authors, documentation in the methods or an equivalent section, copyediting that adds no content may not need a declaration, strict limits on generated images with labelled exceptions. Read the live page before relying on any of it. | not read |
| COPE, authorship and AI tools | The page returned HTTP 403 and was not read. COPE's position, as widely cited, is that AI cannot be an author and that humans stay accountable; confirm on the page. | not read |
| Science journals, NSF notice on AI, PRISMA-trAIce | Each returned 403 or 404 and was not read on this date. Find the current page before relying on it. | not read |

For a systematic review, also report how AI was used in searching, screening, extraction and appraisal, because the review's own reporting guideline, not only the journal's AI page, asks for it. Name the tool and version, the step, the prompt or settings kept, and how a person checked the output against the records. Use the current PRISMA 2020 statement and any AI extension the venue names; see `systematic-review-prisma`.

Grants differ from papers. Funders look at originality and accountability and may refuse AI-written applications, so read the funding notice itself; `grant-funding-strategy` covers the application.

Reviewing is different again. Many venues and NIH forbid putting a manuscript or application under review into an AI tool. `manuscript-peer-review` holds that gate.

## Step 3. Choose where the statement goes

Ask the venue, then put the same facts in each place it requires.

| Place | Typical use |
|---|---|
| Cover letter | ICMJE-style venues want the use explained here |
| Declaration section near the end | the usual home of a writing-assistance statement |
| Methods | AI that is part of the research: a model that screened records, extracted data, labelled images or ran an analysis, with version, prompt or settings, and how it was validated |
| Figure legend | an image that was generated, altered or analysed with AI, or a non-generative machine-learning step |
| Acknowledgments | thanks to people; not a substitute for the statement |
| Submission form | the checkbox or free-text field; keep it consistent with the manuscript |

## Step 4. Write the statement

A statement names the tool, the task, the sections and the human check. Example with invented content:

> An AI language model (name and version as used) was used to suggest edits to the clarity of the Introduction and Discussion. The authors reviewed every suggestion, rewrote the text they kept, and checked all citations and numbers against the sources. No data, analysis or figures were produced by the tool. The authors take full responsibility for the content.

Do not say "no AI was used" unless the inventory shows it. Do not describe drafting as editing. If the agent wrote first drafts, say drafts were produced with the tool and revised by the authors. Never ask the agent to make the statement sound less like AI help.

## What to verify yourself

- The venue's current policy page, on the day of submission. This file's table is dated.
- Whether the venue wants the statement in the published article.
- Co-authors' agreement to the statement, and the funder's rule if funded.
- That any confidential, unpublished or participant text the agent saw went only where the approvals in `references/authorship_ai_confidentiality.md` allow.

## Sources

Policy pages are listed with their read dates above. The ideas about which items a disclosure should cover came from the file `skills/academic-research-suite/ars/shared/policy_data/nature_policy.md` and its AI-disclosure items in `Imbad0202/academic-research-skills-codex` at commit d300ddcc (CC BY-NC 4.0, ideas only, no text reused; this page is original wording).

## Related documentation

- `references/authorship_ai_confidentiality.md`
- `references/journal_policies.md`
- `references/research_integrity_open_science.md`
