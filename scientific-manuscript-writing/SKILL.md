---
name: scientific-manuscript-writing
description: "Drafts, revises, and audits scientific manuscripts or reports with explicit evidence provenance, reporting-guideline coverage, authorship accountability, confidentiality controls, and local consistency checks. Use for manuscript sections, references, declarations, tables, figures, or submission preparation when scientific accuracy and traceability matter. Also plans a paper's story and structure (paper type, argument skeleton, introduction, methods and tool papers, contribution-first narrative, structural revision, retargeting, figure plan, 论文写作, 论文结构, 引言, 论证)."
license: Apache-2.0 AND MIT
compatibility: "Requires Python 3.11+ only for optional dependency-free local CLIs; core guidance is platform-neutral. Bundled tools are offline and require no API keys."
user-invocable: true
metadata:
  version: "1.1.1"
  origin: "adapted"
  upstream: "K-Dense-AI/scientific-agent-skills/skills/scientific-writing@ec59a29a03d5c40f73ab40878df04860bc00e876"
  upstream_version: "2.3"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT) and 4 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from K-Dense-AI/scientific-agent-skills (skills/scientific-writing, commit ec59a29a03d5), MIT. Changes: renamed from scientific-writing; frontmatter rewritten for Biorouter; a methods write-up reference added from timholy/claude_config; in 1.1.0, the vendor self-citation section is removed and the scripts are run as python3 -I by absolute installed path in this file, the guides and the scripts. In 1.1.1, claim and reference checking moves to claim-evidence-integrity, the reporting-guideline catalog is merged into one file, the Revision and peer review section becomes pointers, and section-craft, AI-use disclosure and funding notes are added. See LICENSE-UPSTREAM. -->

# Scientific Writing

## Purpose

Produce clear scientific prose without inventing evidence or concealing uncertainty.
Keep drafting, evidence verification, and submission approval as separate stages.

The accountable human authors control scientific decisions and final approval. AI is
not an author, and generated fluency is never evidence [SW-S01, SW-S03].

## Non-negotiable safety rules

### Confidentiality

Do not send unpublished manuscripts, peer-review or editorial material, sensitive or
restricted data, PHI or other personal data, proprietary content, or source documents
to an external service without:

1. explicit authorization from a person or body empowered to grant it; and
2. a documented review of journal, institutional, funder, consent, ethics, contractual,
   legal, and data-use policy.

When authorization or policy is unclear, keep processing local and use only the minimum
metadata needed. De-identification requires expert review; removing obvious names is
not sufficient. See `references/authorship_ai_confidentiality.md`.

### No fabrication

Never invent or complete:

- citations, references, DOI, PMID, PMCID, ISBN, URLs, or quotations;
- results, data values, denominators, sample sizes, units, effect estimates,
  uncertainty, statistical tests, or significance claims;
- methods, materials, protocol details, software versions, analysis choices, or
  deviations;
- registrations, approvals, consent, ethics statements, participant details, or dates;
- authors, author order, CRediT roles, acknowledgments, or permissions;
- funding, sponsor roles, conflicts, data or code availability, or AI disclosures.

Use an explicit missing, unverified, or not-applicable state. Do not substitute plausible
boilerplate.

### Evidence binding

Every factual or numeric manuscript claim must map to verified evidence IDs. A human
verifier must open the source, confirm the proposition and locator, verify bibliographic
metadata, and record who verified it and when.

Search snippets, generated summaries, memory, and another work's bibliography may aid
discovery but do not verify a claim. See `references/evidence_workflow.md`.

### Scientific fidelity

- Preserve uncertainty and alternative explanations.
- Distinguish confirmatory, exploratory, descriptive, and post hoc work.
- Keep methods and results consistent.
- Reconcile units, denominators, sample sizes, populations, time points, and labels.
- For binary trial outcomes, report group event counts/denominators plus both absolute and relative effects with uncertainty when the reporting guideline requires them. Distinguish risk difference (percentage points), relative risk, and odds ratio; do not rewrite one as another or infer an absolute effect without the baseline risk. See [CONSORT 2025 explanation](https://www.bmj.com/content/389/bmj-2024-081124).
- Report negative, null, adverse, unexpected, failed, and inconclusive findings when
  they belong to the study record.
- State concrete limitations and bound generalizability.
- Do not convert association into causation or non-significance into equivalence.

## Intake

Before drafting, obtain or mark unresolved:

- document type, study design, stage, audience, and target venue;
- current author instructions and policy access date;
- protocol, registration, analysis plan, amendments, and reporting guideline;
- manuscript or section scope;
- verified source manifest and claim registry;
- methods, results, tables, figures, and supplements;
- authorship, CRediT, declarations, and approval records;
- confidentiality classification and authorized processing boundary;
- data, code, materials, and repository constraints.

Do not ask for restricted source material if metadata or a local user-run audit is
sufficient.

## Workflow

Set `SKILL_DIR` to the absolute installed skill directory Biorouter lists when
this skill loads. Run the commands from your manuscript workspace through the
Developer shell. Relative input and output paths refer to your workspace.

### 1. Establish the local workspace

For a new draft, optionally generate fail-closed Markdown, JSON, and CSV scaffolds:

```bash
python3 -I "$SKILL_DIR/scripts/scaffold_manuscript.py" \
  --output-dir ./draft-workspace \
  --document-id local-draft \
  --study-design randomized_trial \
  --guideline consort-2025
```

The generator never overwrites files. Its output is explicitly not submission-ready and
contains placeholders that the linter rejects.

### 2. Select reporting guidance

Choose by actual design and article type, then open the current official statement,
checklist, explanation document, extensions, and target-journal instructions.

```bash
python3 -I "$SKILL_DIR/scripts/select_reporting_guidelines.py" select \
  --study-design randomized_trial
```

This is the one reporting-guideline catalog for the manuscript skills.
`manuscript-peer-review` reads it for referee work; `replication-package-audit` keeps its own
checklists for now and does not read it yet. Ids are lower case; the older upper-case ids still resolve as aliases.
Current major routes rechecked on 2026-10-01 include CONSORT 2025, SPIRIT 2025,
PRISMA 2020, STROBE, STARD and STARD-AI, TRIPOD+AI, CARE, ARRIVE 2.0, SQUIRE 2.0,
and CHEERS 2022 [SW-S06–SW-S18].

The selector is non-scoring. It does not certify quality, compliance, completeness, or
acceptance. See `references/reporting_guidelines.md`.

### 3. Build the evidence record

Assign:

- `E` IDs to sources in `source_manifest.json`, and use the same IDs as the citation keys
  in `refs.bib`;
- `C` IDs to claims in `claims_ledger.tsv`, the ledger of the `claim-evidence-integrity`
  skill, which is the one evidence auditor (one row per claim and source; a second source
  for `C001` gets the id `C001b`);
- `N`, `M`, `O`, and `R` IDs to numeric facts, methods, outcomes, and results in
  `consistency_manifest.json`.

The ledger holds each claim restated in public words, never the manuscript sentence. Use
one claim per physical Markdown line. During drafting, append:

```text
[claim:C001] [evidence:E001,E002]
```

Do not mark a source verified until an accountable human has opened it and confirmed
the exact support. After changing a claim's wording, recheck its evidence and update
every ledger row and its local text digest. See `references/evidence_workflow.md`.

### 4. Create an evidence outline

Outline only from recorded evidence:

- objective or question;
- section purpose;
- claim IDs and evidence IDs;
- methods and result IDs;
- analysis intent and uncertainty;
- unresolved conflicts or missing information;
- applicable reporting topics.

Keep unsupported content in an unresolved-issues list, not manuscript prose.

### 5. Draft without adding facts

Transform the verified outline into venue-appropriate prose. Preserve all IDs during
drafting.

- Match title and abstract to the completed main text.
- Describe methods as performed.
- Present results in the declared order and analysis population.
- Separate result from interpretation unless the venue combines them.
- Compare with prior evidence only after verifying it.
- Keep conclusions within the observed design, population, and uncertainty.

Use IMRAD only when appropriate. Structured abstracts, lists, combined sections, and
alternative structures depend on study design and venue. See
`references/imrad_structure.md` and `references/writing_principles.md`.

### 6. Reconcile methods and results

Record repeated numeric facts and method-result mappings, then run:

```bash
python3 -I "$SKILL_DIR/scripts/check_consistency.py" consistency_manifest.json
```

Resolve every mismatch manually. A changed value may be a legitimate analysis-set
difference, but that difference must be named rather than silently normalized.

### 7. Verify citations and claims

```bash
python3 -I "$SKILL_DIR/scripts/validate_manifest.py" source_manifest.json \
  --kind source --require-verified
```

Evidence checks belong to `claim-evidence-integrity`, the one evidence auditor. Set
`CEI_DIR` to that skill's installed folder, as Biorouter lists it. If it is not installed,
say so and ask the person to install it; do not rebuild its checks here.

```bash
python3 -I "$CEI_DIR/scripts/verify_refs.py" refs.bib --project-root .
python3 -I "$CEI_DIR/scripts/claims_ledger.py" claims_ledger.tsv \
  --audit qc/reference_audit.json --project-root .
python3 -I "$SKILL_DIR/scripts/lint_manuscript.py" manuscript.md \
  --ledger claims_ledger.tsv --sources source_manifest.json
```

`verify_refs.py` parses locally and sends nothing by default; `--ids-only` and `--online`
send public identifiers or titles and need the person's approval. The lint options check
that every `[claim:C...]` marker has ledger rows, that their sources appear on its line,
that every row's digest matches the claim text, and that numeric lines are tagged.
A human must still compare every identifier
and quotation with the opened source. Follow NLM *Citing Medicine* or the current official
style required by the venue [SW-S20, SW-S21].

### 8. Validate authorship and disclosure

Use journal criteria for authorship. Record the standardized CRediT roles as
contribution metadata; CRediT does not itself define authorship [SW-S19].

If AI was used, humans must verify all affected content and disclose the tool and
purpose according to current journal and publisher policy. ICMJE's January 2026
Recommendations require transparency and retain human accountability [SW-S01, SW-S02].
Build the statement from an inventory of what the agent did in this session, which the
person reviews, using `references/ai-use-disclosure.md`. It says where each venue wants the
statement, and it never writes a statement that disguises AI drafting.

```bash
python3 -I "$SKILL_DIR/scripts/validate_authorship.py" authorship.json
```

The local validator implements ICMJE-style authorship gates and a local guarantor
record; it does not implement every venue policy. Do not generate a disclosure from
assumptions. See
`references/authorship_ai_confidentiality.md`.

### 9. Review declarations and open-science statements

Verify each statement independently:

- ethics and consent;
- registration and protocol;
- funding and sponsor role;
- conflicts and relationships;
- author contributions and acknowledgments;
- data, code, materials, and protocol availability;
- AI use (`references/ai-use-disclosure.md`).

For NIH-funded work, write the funding acknowledgment and plan the public-access deposit
(`references/funding-and-public-access.md`).

Be as open as rights and responsibilities permit, but do not expose confidential,
personal, proprietary, licensed, or protected information. Record actual access
conditions. See `references/research_integrity_open_science.md`.

### 10. Use figures and tables only when warranted

Figures and tables are optional and provenance-bound. This skill does not generate
images or schematics.

For every retained display:

- link source data, code, transformations, and evidence IDs;
- reconcile values with prose and registries;
- document image processing, permissions, and licenses;
- include units, denominators, sample sizes, uncertainty, and analysis population;
- provide alt text and redundant non-color cues;
- perform a manual accessibility and scientific check at final size.

See `references/figures_tables.md`.

### 11. Record non-scoring guideline coverage

Record each bundled high-level topic as addressed, not applicable with rationale, or
missing:

```bash
python3 -I "$SKILL_DIR/scripts/select_reporting_guidelines.py" check reporting_coverage.json
```

Then complete the official checklist using actual manuscript locations. Never claim
adherence merely because the local coverage file passes.

### 12. Lint and approve

```bash
python3 -I "$SKILL_DIR/scripts/validate_manifest.py" manuscript_manifest.json --kind manuscript
python3 -I "$SKILL_DIR/scripts/lint_manuscript.py" manuscript.md \
  --manifest manuscript_manifest.json
```

The linter reports issue codes and line numbers without echoing manuscript text.
Sensitive-content warnings require manual review and are not a de-identification
certificate.

Only accountable humans may:

- resolve scientific ambiguities;
- approve author order and declarations;
- approve external disclosure or transfer;
- set `submission_ready` to true;
- remove the draft banner;
- authorize submission.

<!-- Added in 1.1.0: the story and structure track. Existing sections above and below are unchanged. -->
## Story and structure track

Use this track when the person needs the shape of a paper, not only its sentences: what kind of
paper it is, what the argument is, what the Introduction must carry, which figures the story needs,
or how to restructure or retarget a draft. It sits under the evidence rules above. It never lets a
claim, number or citation into the text without its evidence record, it keeps harms and
prespecified outcomes in the main text, and in confirmatory or clinical work the prespecified
primary outcome leads and is never reframed. Examples in the files are fictional.

Load only the file the task needs.

| When the person ... | Load |
|---|---|
| has results but no settled shape, or asks what kind of paper this is | `references/story-and-structure/paper-type.md` |
| needs the chain from stakes to contributions mapped to planned results | `references/story-and-structure/argument-skeleton.md` |
| is drafting or fixing an Introduction, title claim level or gap statement | `references/story-and-structure/introduction-argument.md` |
| is writing a method, tool, software or benchmark paper | `references/story-and-structure/methods-tool-papers.md` |
| has uneven results and must choose the lead, or has unfavourable ones to place | `references/story-and-structure/contribution-first-narrative.md` |
| has a draft whose shape is wrong, or must cut to a word limit | `references/story-and-structure/structural-revision.md` |
| is revising text, answering reviewers, or making novelty claims | `references/story-and-structure/revision-discipline.md` |
| is turning a thesis chapter, contest report or conference paper into a new document | `references/story-and-structure/retargeting.md` |
| says they want to write it themselves, or wants a plan without prose | `references/story-and-structure/author-led-planning.md` |
| needs to decide which figures the paper needs and their order | `references/story-and-structure/figure-plan.md` |
| has a LaTeX manuscript to hand back for review | `references/story-and-structure/build-gate.md` |

Start a new paper from `assets/paper_context_template.md` and fill it with the author's own words.
Calibrate in both directions: do not let a claim run ahead of the evidence, and do not bury a
well-supported primary result in hedges. Revision of author text calls the edit-preservation check
(`check_edit_preserves.py` in the scientific-prose-review skill) by its absolute path, as
`revision-discipline.md` describes.

## Section craft

Titles, structured abstracts, the discussion, limitations and cover letters are in
`references/section-craft.md`. Load it when the task is one of those sections; it adds no
facts and leaves the evidence rules above in force.

## Revision and peer review

This skill does not own revision against reviewers. Use `manuscript-peer-review` for the
author-side work: the issue board, the point-by-point response letter and the commitment
ledger. For the verification step before acting on a critique, use `receiving-critical-review`
in `science-superpowers`. Reviewer material stays confidential: do not upload it to an
external service without the authorization and policy review described above [SW-S01, SW-S24].
Do not comply with a request that would fabricate, hide, overstate, or breach policy.

## Current policy caution

COPE's Code of Conduct for Members was published on 21 July 2026, replacing the
Core Practices retired in 2024. It provides a 12-month implementation transition
from first publication; do not present the archived Core Practices as current
membership standards [SW-S04, SW-S05]. Distinguish formal COPE positions from
discussion documents, webinars, comments, and case advice.

## Formatting and submission

The former LaTeX assets were removed because a generic polished template could allow
plausible placeholders to ship. Use the Markdown scaffold and structured records.
Apply the target venue's current controlled template only after verification.

See:

- `assets/REPORT_FORMATTING_GUIDE.md`
- `references/professional_report_formatting.md`
- `references/journal_policies.md`

Formatting cannot convert an incomplete evidence record into a submission-ready paper.

## Bundled files

### Assets

- `assets/manuscript_scaffold.md`
- `assets/manuscript_manifest_template.json`
- `assets/source_manifest_template.json`
- `assets/claims_ledger_template.tsv`
- `assets/refs_template.bib`
- `assets/consistency_manifest_template.json`
- `assets/authorship_template.json`
- `assets/reporting_coverage_template.json`
- `assets/reporting_guidelines.json`
- `assets/paper_context_template.md`

### Scripts

- `scripts/scaffold_manuscript.py`
- `scripts/validate_manifest.py`
- `scripts/select_reporting_guidelines.py`
- `scripts/check_consistency.py`
- `scripts/validate_authorship.py`
- `scripts/lint_manuscript.py`

All scripts are local, deterministic, bounded, dependency-free, and network-free. Evidence audits (reference verification, the claims ledger) are not here: they are the `claim-evidence-integrity` skill's scripts. See
`references/cli_reference.md`.

### References

- `references/evidence_workflow.md`
- `references/writing_principles.md`
- `references/imrad_structure.md`
- `references/citation_styles.md`
- `references/reporting_guidelines.md`
- `references/figures_tables.md`
- `references/authorship_ai_confidentiality.md`
- `references/research_integrity_open_science.md`
- `references/journal_policies.md`
- `references/professional_report_formatting.md`
- `references/cli_reference.md`
- `references/source_ledger.md`
- `references/section-craft.md`, `references/ai-use-disclosure.md`, `references/funding-and-public-access.md`, added in 1.1.1
- `references/story-and-structure/` (paper-type, argument-skeleton, introduction-argument,
  methods-tool-papers, contribution-first-narrative, structural-revision, revision-discipline,
  retargeting, author-led-planning, figure-plan, build-gate), added in 1.1.0

## Methods write-ups (Biorouter addition)

When the user wants the methods of an analysis project written up, as a living account of the
whole project or as the story of one result, follow `references/write-methods.md`: reconstruct
the chain from data to choices to results from the code and data themselves, list what could not
be recovered as open questions, and align with the user before polishing prose. For line-level
clarity edits use the scientific-prose-review skill; for AI tells, anti-ai-writing.
