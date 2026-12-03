---
name: manuscript-peer-review
description: "Two entry modes. Referee-side: prepares evidence-bounded, constructive peer-review drafts and structured assessments of authorized manuscripts, protocols, preprints or proposals (reporting guidelines, claim-evidence checks, methods, statistics, reproducibility, ethics, figures and citations). Author-side: audits your own manuscript before submission, answers reviewer reports point by point, and plans a conference rebuttal, each behind its own confidentiality gate. An opt-in, always-labelled simulated panel, a kill-argument stress test and a re-review of revisions are available in either mode."
license: Apache-2.0 AND MIT AND CC0-1.0
compatibility: "Python 3.11+ standard library. Bundled CLIs are deterministic and local-only; they accept bounded JSON, CSV, or Markdown and make no network, model, image, or external-service calls."
user-invocable: true
metadata:
  version: "1.2.0"
  origin: "adapted"
  upstream: "K-Dense-AI/scientific-agent-skills/skills/peer-review@ec59a29a03d5c40f73ab40878df04860bc00e876"
  upstream_version: "2.4"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT) and 11 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from K-Dense-AI/scientific-agent-skills (skills/peer-review, commit ec59a29a03d5), MIT. Changes: renamed from peer-review; frontmatter rewritten for Biorouter; the vendor self-citation section removed; two medsci-skills references and a section on self-review and responses added; version 1.1.0 adds an author-side mode (pre-submission audit, responses to reviewers, conference rebuttal) adapted from three response workflows. Version 1.1.1 reads the one reporting-guideline catalog of scientific-manuscript-writing and the one evidence auditor claim-evidence-integrity instead of carrying copies. Version 1.2.0 adds an opt-in simulated panel with a finding contract, a kill-argument stress test, a re-review of revisions and a reporting guide for software and benchmark papers, adapted from several reviewing workflows and rewritten in Biorouter words. See LICENSE-UPSTREAM. -->

# Peer Review

This skill has two entry modes. Pick one first and say which. They share nothing at the gate: each has its own confidentiality rules, and a file never moves from one mode to the other.

| Mode | The person is | Start at |
|---|---|---|
| Referee-side | A reviewer, editor or panel member assessing someone else's submission | "Referee-side mode" below |
| Author-side | The author of the manuscript, preparing it for submission or answering reviewers of it | "Author-side mode" below |

If the person says "review this paper" and it is not clear whose paper it is, ask. Do not guess, and do not start reading until the mode and its gate are settled.

## Referee-side mode

Support an accountable human reviewer with a rigorous, fair, actionable assessment. Treat every unpublished submission and review as confidential.

A manuscript received for review is never sent to any model, service, search engine or tool that the person has not approved for that submission, and that the venue's policy has not allowed. This includes the hosted model running this session: say so and let the person decide before reading the text. Nothing in the author-side mode below applies here.

### Mandatory safety boundary

Before reading or analyzing unpublished content:

1. Confirm the user is authorized by the publisher, editor, author, or other material owner.
2. Check the target venue’s review, confidentiality, co-review, retention, and AI/tool policies.
3. Record conflicts, competence limits, requested scope, and specialist-review needs.
4. Default to local-only processing.

If authorization is unclear, do not inspect or quote the manuscript. Clarify only the unresolved authorization; existing documented authorization need not be requested again. Until resolved, use only the intake validator or synthetic/public fixtures. Local processing of the manuscript also requires authorization.

Running a bundled CLI locally does not make the surrounding assistant session local. Treat any manuscript content read into a hosted assistant as external processing when evaluating venue policy and authorization.

Never:

- Send unpublished manuscript, supplement, review, or editorial text to an external service without specific publisher/author authorization and venue permission
- Upload confidential content to a public model, search engine, citation service, grammar tool, plagiarism checker, or image service
- Reuse content for training, benchmarking, product improvement, or unrelated research
- Read broad environment state, `.env` files, API keys, or credentials
- Call a network, LLM, or image API from bundled tools
- Invoke another skill or a PDF/image pipeline automatically
- Impersonate an assigned reviewer, editor, journal, funder, or author
- Fabricate manuscript details, review findings, citations, analyses, experiments, reproduction, or an editorial outcome
- Announce a decision that belongs to an editor or panel

Delete local copies and derivatives when policy requires; otherwise retain only what the controlling policy authorizes. Record deletion or retention without copying confidential content into the record.

Read `references/ethical_review_practice.md` before handling confidential material. When the person asks how
to disclose assistance in a review, the venue's own review policy decides; `scientific-manuscript-writing`
holds the general map of AI-use disclosure in `references/ai-use-disclosure.md`, which covers authors'
statements and says where reviewer rules differ.

### Human accountability

Label generated text as a working draft. The accountable human must:

- Read the complete authorized submission and relevant supplements
- Verify every factual statement, calculation, citation, and manuscript location
- Resolve conflicts and disclose assistance as required
- Rewrite comments in their own expert judgment
- Submit through the authorized channel

Automated coverage, consistency, or lint results are not peer review and do not establish manuscript merit.

### Intake gate

Set `SKILL_DIR` to the installed folder of this skill, as Biorouter lists it when the skill loads, and run
the commands from your working folder through the Developer shell. Relative paths refer to that folder.

Copy and complete `assets/review_intake_template.json`, then run:

```bash
python3 -I "$SKILL_DIR/scripts/validate_review_intake.py" completed-intake.json
```

Proceed only when status is `READY_FOR_LOCAL_REVIEW`.

The validator blocks:

- Undocumented authorization
- Missing human accountability
- Unassessed or unresolved conflicts
- Unknown review model or unchecked venue policy
- Unauthorized AI assistance
- External service use
- Data reuse
- Missing deletion/retention planning

It validates declarations, not their truth.

A conflict marked `disclosed_to_editor` remains blocked. Use `editor_cleared` only after actual editor clearance, or `none_identified` when no conflict exists. Do not clear a conflict merely to pass the validator.

### Review workflow

#### 1. Establish scope and available evidence

Record:

- Submission type and stage
- Review question and requested focus
- Target venue and review model
- Materials actually available: manuscript, supplements, protocol, registration, analysis plan, data/code statement, prior decision, or response letter
- Competence areas and limits
- Missing material that prevents assessment

Do not infer absent content. Use “not reported” or “not available for review.”

#### 2. Orient without deciding

Create a short neutral map:

- Research question
- Population or system
- Design and unit
- Intervention, exposure, test, or model
- Comparator/reference
- Outcomes and timing
- Principal claims

Do not write an acceptance/rejection recommendation. Identify what evidence would be needed to evaluate each claim.

#### 3. Select reporting guidance

The one reporting-guideline catalog and selector belong to `scientific-manuscript-writing`. Set
`WRITING_DIR` to the installed folder of that skill, as Biorouter lists it when the skill loads. If it is
not installed, say so and ask the person to install it; do not rebuild the catalog from memory.

Copy `assets/study_profile_template.json` and run:

```bash
python3 -I "$WRITING_DIR/scripts/select_reporting_guidelines.py" profile local-profile.json
```

For checklist coverage:

```bash
python3 -I "$WRITING_DIR/scripts/select_reporting_guidelines.py" profile \
  local-profile.json \
  --coverage local-coverage.csv
```

Old upper-case guideline ids such as `CONSORT-2025` still work in a coverage file; the catalog lists them
as aliases of the lower-case ids.

Use the current base guideline, explanation/elaboration, applicable extensions, and target venue policy. See `references/reporting_standards.md`.

**Critical distinction:** reporting completeness is not design quality, risk of bias, validity, or merit. Never convert missing items into an automatic score or publication judgment.

#### 4. Map claims to evidence

Prioritize central, causal, mechanistic, safety, diagnostic, prediction, and generalization claims.

For each claim, record:

- Location and claim ID
- Supporting result, figure, table, analysis, or citation IDs
- Direction, magnitude, population, outcome, timepoint, and uncertainty alignment
- Limitation or alternative explanation
- Bounded requested action

Record each claim as one row of a claims ledger and check it with the one evidence auditor,
`claim-evidence-integrity` (set `CEI_DIR` to its installed folder):

```bash
python3 -I "$CEI_DIR/scripts/claims_ledger.py" local-claims-ledger.tsv \
  --audit qc/reference_audit.json --project-root .
```

The ledger columns are in `$CEI_DIR/references/claims-ledger.md`; start from the header of
`$WRITING_DIR/assets/claims_ledger_template.tsv`. Put the alignment problem you found (direction,
magnitude, population, outcome, timepoint, causal language, scope, uncertainty, selective reporting) in the
`note` column, and keep `claim_public` free of the author's unpublished wording where venue policy
requires it. Run the reference check first (`verify_refs.py`, local parse by default) so the ledger has an
audit to read. Never pass `--ids-only` or `--online` on an unpublished submission without the
authorization the intake gate records: they send identifiers or titles to public services.

#### 5. Review methods and statistics

Assess in this order:

1. Question and target quantity
2. Design and unit of inference
3. Sampling, allocation, controls, masking, and timing
4. Sample-size or precision rationale
5. Inclusion, exclusion, attrition, and missingness
6. Analysis–design alignment and assumptions
7. Multiplicity and prespecification
8. Effect estimates, uncertainty, denominators, and harms
9. Interpretation, causality, and generalizability

Use `references/common_issues.md` and `references/statistical_reproducibility.md`.

When authors claim "no effect", "equivalent", or "no difference", check whether
the interval rules out scientifically important effects. A nonsignificant test
alone does not establish equivalence; an equivalence or non-inferiority claim
needs its stated margin and corresponding analysis. Request a narrower claim
when precision is inadequate rather than retrospective observed-power
calculations. See the [ASA statement on p-values](https://doi.org/10.1080/00031305.2016.1154108).

For a structured local audit:

```bash
python3 -I "$SKILL_DIR/scripts/audit_statistics_reproducibility.py" \
  local-statistics-reproducibility.json
```

Start from `assets/statistical_reproducibility_template.json`. Request specialist review when a central method exceeds competence; do not hide uncertainty behind a generic critique.

#### 6. Review reproducibility and transparency

Check, as applicable:

- Protocol, registration, amendments, and analysis-plan consistency
- Data provenance, exclusions, transformations, and accession IDs
- Software, package, model, and parameter versions
- Code, environment, seeds, run instructions, and tests
- Data, code, materials, and model availability or justified restrictions
- Domain metadata standards

Do not claim reproduction unless authorized inputs were actually run with documented commands, environment, and outputs.

#### 7. Review ethics and integrity

Check applicable approvals, consent, welfare, privacy, community governance, funding, sponsor role, conflicts, authorship/contribution, registration, biosafety, and dual-use concerns.

Describe observable evidence and uncertainty. Do not accuse authors or investigate them. Route credible concerns through the confidential editor channel under venue policy.

#### 8. Review figures, tables, and citations

For figures and tables, assess:

- Consistency with text and supplements
- Denominators, units, axes, scales, uncertainty, and legends
- Accessible encoding and sufficient context
- Image acquisition/processing disclosure and source-data policy

This skill has no image-generation or PDF-conversion workflow. Use only user-authorized local artifacts and tools.

For the reference list, run the one verifier from `claim-evidence-integrity` on a `.bib`, `.md` or `.docx`
copy of the references:

```bash
python3 -I "$CEI_DIR/scripts/verify_refs.py" local-references.bib --project-root .
```

It parses locally by default and marks every row `UNVERIFIED` until a lookup runs, so a local run proves
syntax and duplicates only. Whether a source exists, says what the manuscript claims, or has been retracted
needs the approved lookup modes and a person's reading. See `references/tool_reference.md`.

#### 9. Draft actionable comments

Generate a private scaffold only after intake passes:

```bash
python3 -I "$SKILL_DIR/scripts/generate_review_scaffold.py" \
  completed-intake.json \
  -o private-review.md
```

Every major/minor comment should include:

- **Location**
- **Observation**
- **Evidence or criterion**
- **Why it matters**
- **Requested action**

Prioritize:

- Claim–evidence alignment
- Methods and statistical validity
- Reproducibility and transparency
- Ethics and participant/animal protection
- Reporting needed for appraisal
- Figures, tables, limitations, and citations

Requests for new work must be necessary to support a central claim and proportionate to scope. Offer narrowing, clarification, sensitivity analysis, correction, or limitation language when that is sufficient.

#### 10. Keep channels separate

**Comments to authors** contain the scientific review, strengths, major/minor comments, and limitations.

**Confidential comments to editor** contain only policy-appropriate conflicts, competence limits, assistance disclosure, specialist requests, or substantiated integrity/process concerns that require a separate route.

Do not place ordinary criticism only in confidential notes. Do not reveal reviewer identity under an anonymized process.

#### 11. Lint and finalize

```bash
python3 -I "$SKILL_DIR/scripts/lint_review.py" private-review.md
```

The linter checks channel separation, unresolved placeholders, a narrow abusive-language lexicon, role/decision phrases, and required actionability fields. It emits line numbers and rule IDs, not review text. Human tone and scientific review remain mandatory.

Before handoff:

- Verify all locations and evidence.
- Remove unsupported or speculative criticism.
- Confirm professional, non-abusive language.
- State review limits and specialist needs.
- Disclose permitted assistance.
- Remove all placeholders.
- Ensure no invented citation, experiment, reanalysis, or outcome.
- Follow the documented deletion/retention rule.

### Optional: simulated panel, kill argument and re-review

These are opt-in. Offer them when the person asks for several perspectives, a hostile read or a check of a
revision; never start one on your own. Each pass is another model call that reads the manuscript, so the
gate of the mode you are in comes first, every pass runs on this chat's model inside this chat's privacy
tier, and nothing goes to another provider, model or service. A manuscript received for review goes to a
panel only when the person has approved this model for this submission and the venue's policy and the
editor's terms allow it; if that is unclear, stop and let the person ask the editor.

- `references/panel-and-re-review.md`: the simulated panel (field analysis, frozen packet, role cards,
  separate passes, finding contract, synthesis) and the re-review of a revision. Every panel output is
  labelled SIMULATED and uncalibrated, and same-model lenses are never presented as independent reviewers.
- `references/kill-argument.md`: the committed rejection memo, an independent adjudication and a verdict.
  An unresolved critical point blocks a favourable self-review signal.
- `scripts/check_finding_anchors.py`: checks the finding contract and grades each verbatim quote anchor
  with the quote matcher of claim-evidence-integrity. The person runs it; it prints ids and grades, never
  manuscript text. See `references/tool_reference.md`.
- `references/software-empirical-standards.md`: reporting checks for software, benchmark and tool papers,
  to use beside `reporting_standards.md`.

A panel, a kill argument or a re-review is a working draft for the accountable human. It never announces an
editorial decision, and the human still reads the manuscript, verifies every location and writes the report.

### Local tool index

- `scripts/validate_review_intake.py` — scope, authorization, conflicts, policy, handling
- `scientific-manuscript-writing/scripts/select_reporting_guidelines.py`: the one dated selector and non-scoring coverage audit (its `profile` command)
- `claim-evidence-integrity/scripts/claims_ledger.py`: the one claim and evidence auditor
- `claim-evidence-integrity/scripts/verify_refs.py`: the one reference verifier
- `scripts/audit_statistics_reproducibility.py` — methods/statistics/reproducibility checklist
- `scripts/generate_review_scaffold.py` — separated private Markdown scaffold
- `scripts/lint_review.py` — tone, channel, and actionability lint
- `scripts/check_finding_anchors.py`: simulated-panel finding contract and verbatim-quote check

Full schemas and exit codes: `references/tool_reference.md`.

### References and assets

- `references/ethical_review_practice.md` — COPE/ICMJE duties, confidentiality, AI, channels
- `references/reporting_standards.md` — current major guidelines and verified domain standards
- `references/statistical_reproducibility.md` — methods, statistics, and reproducibility review
- `references/common_issues.md` — contextual issue patterns and constructive responses
- `references/panel-and-re-review.md`: opt-in simulated panel, finding contract, re-review of revisions
- `references/kill-argument.md`: committed rejection memo, adjudication, verdict
- `references/software-empirical-standards.md`: reporting checks for software and benchmark papers
- `references/security_validation.md` — baseline remediation and local scan results
- `assets/source_ledger.csv` — dated source checks and access limitations, reviewed 2026-10-01
- the reporting-guideline catalog is `scientific-manuscript-writing/assets/reporting_guidelines.json`; this skill no longer carries a copy
- `assets/review_scaffold_template.md` — private structured draft

The source ledger is dated. Recheck live primary sources and the target venue policy for a later review, without exposing confidential manuscript text in search queries.

## Author-side mode

The person is the author. The work is their own manuscript, and the reports they received about it.
Three guides, each with its own steps:

- `references/pre-submission-audit.md`: audit the manuscript before it goes out.
- `references/responding-to-reviews.md`: answer an editor letter and reviewer reports point by point.
- `references/conference-rebuttal.md`: answer reviews under a length limit at a conference or an open-review venue.
- `references/kill-argument.md`: stress-test the manuscript with the strongest rejection argument before submitting.
- `references/panel-and-re-review.md`: a simulated panel on your own manuscript, and a check of your revision against the reports that asked for it. Same gate as above; the panel is labelled simulated and uncalibrated.

### Author-side confidentiality gate

Before reading the manuscript, the reports or the editor letter:

1. Settle who else holds rights in the text (co-authors, a funder, a clinical or data partner) and keep their
   material confidential until they agree.
2. Work locally by default. Do not send the manuscript, the reports or the decision to a hosted model,
   search engine, citation service or other service the person has not approved for this paper. Say what
   model this session runs on and let the person decide.
3. Search the literature with keyword groups, never with sentences copied from the manuscript or the reports.
4. Reviewers may not see each other's reports. Never put one reviewer's comment, ID or identity into
   another reviewer's reply.
5. At the end, list the files and services that saw confidential text.

The referee-side intake validator is not used here. It declares authorization for someone else's
submission, which is not the situation.

### What the author-side mode keeps

- One board with stable IDs, one severity scale (BLOCKING, MAJOR, MINOR), a commitment ledger that
  records every promise and the evidence for it, a coverage gate and a rebuttal audit.
- Counts and totals come from the board or from a script the person runs. No number goes into a letter, a
  rebuttal or a readiness verdict unless a script or the manuscript produced it.
- Revise the manuscript first; write the letter against the revised text. A response that needs a new
  analysis waits for that analysis.
- `references/self-review-systematic-check.md` holds the longer systematic-check categories by study
  type; the audit guide points to them. Its deterministic checks belong to a project that is not shipped here: do them by reading.
- `references/response-letter-voice.md` describes the voice of the letter: argument, not a change log.
- Check every claim in a letter against the revised manuscript before it goes out.

### Boundaries

- empirical-paper-submission-rr owns social-science submission packages and registered reports.
- scientific-manuscript-writing owns drafting and restructuring.
- claim-evidence-integrity owns the claim-to-source and citation pass; replication-package-audit owns
  whether code and data reproduce the numbers.
- independent-review-loop revises the author's own work between independent reviews; this skill drafts
  the audit and the replies and does not edit the work.
