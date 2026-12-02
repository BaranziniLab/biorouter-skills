# Local Tool Contracts

All bundled tools are deterministic Python 3.11+ standard-library CLIs. They make no network, model, image, subprocess, environment-variable, dynamic-code, or pickle calls.

## Shared safety behavior

- Inputs: local JSON, CSV, or Markdown only
- Maximum input size: 4 MiB
- Maximum CSV rows: 5,000
- UTF-8 only; NUL bytes rejected
- Symlink inputs and outputs rejected
- Duplicate JSON keys and CSV headers rejected
- Unknown schema fields rejected by JSON validators
- Existing outputs are not replaced unless `--force` is explicit
- JSON and Markdown outputs are written atomically with owner-only permissions where supported
- Reports contain IDs, counts, rule codes, and line numbers—not raw manuscript, review, claim, title, author, or reference prose

Exit codes:

- `0`: structurally valid or completed
- `1`: a validly parsed audit is blocked or has rule errors
- `2`: malformed input, unsafe path, unsupported field, or CLI validation error

Run tools from the skill directory or use absolute script paths.

## Intake validator

```bash
python3 -I "$SKILL_DIR/scripts/validate_review_intake.py" \
  assets/review_intake_template.json
```

Purpose:

- Confirm documented authorization and human accountability
- Record role, competence areas and limits, conflicts, target-venue policy, and review model
- Enforce local-only processing, no external service use, no data reuse, and a deletion/retention record
- Gate approved AI assistance on venue policy, permission, and disclosure

The bundled template is intentionally blocked until the human completes the controls.

Top-level JSON fields:

- `schema_version`: `2.0`
- `review_id`: safe local identifier, not a manuscript title
- `material`: status and sensitive-data flag
- `authorization`: basis and documented permissions
- `reviewer`: capacity, accountability, competence, and conflicts
- `venue_policy`: checked status, review model, confidential-note channel
- `ai_use`: policy, plan, permission, disclosure
- `handling`: local-only, external-service, reuse, retention controls
- `scope`: manuscript type, requested focus, limits, specialist needs

The report validates declarations, not their truth.

`reviewer.conflict_status` accepts `not_assessed`, `none_identified`, `disclosed_to_editor`, `editor_cleared`, or `unresolved`. Disclosure alone does not clear a conflict: `disclosed_to_editor` blocks until an editor actually clears participation. The validator cannot verify that clearance.

## Reporting-guideline selector and coverage audit

The selector is not part of this skill. One catalog and one script serve every manuscript skill, and
`scientific-manuscript-writing` owns them. Set `WRITING_DIR` to that skill's installed folder, then:

```bash
python3 -I "$WRITING_DIR/scripts/select_reporting_guidelines.py" profile \
  assets/study_profile_template.json
python3 -I "$WRITING_DIR/scripts/select_reporting_guidelines.py" profile \
  assets/study_profile_template.json \
  --coverage assets/reporting_checklist_template.csv
```

Profile fields (`assets/study_profile_template.json`):

- `schema_version`: `2.0`
- `profile_id`
- `study_types`: identifiers such as `randomized_trial`
- `report_kind`: `results`, `protocol`, `abstract`, or `data_release`
- `features`: for example `ai_based`, `ai_intervention`, `large_language_model`
- `domains`: for example `health`, `genomics`, `proteomics`

Coverage columns:

- `guideline_id`: the catalog id (lower case) or one of its aliases, such as `CONSORT-2025`
- `item_id`: aggregate main item number for guidelines with a known main count
- `status`: `reported`, `partly_reported`, `not_reported`, `not_applicable`, `not_assessed`
- `location`: required for reported or partly reported items
- `rationale`: required for not-applicable items

The catalog is `$WRITING_DIR/assets/reporting_guidelines.json`, reviewed on the date embedded in that file; this skill's source-specific verification limits are in `assets/source_ledger.csv`. It does not fetch live updates. The output deliberately has no percentage or quality score.

For an AI trial protocol use `study_types: ["randomized_trial"]`, `report_kind: "protocol"`, `features: ["ai_intervention"]`, and `domains: ["health"]`; this selects SPIRIT 2025 and SPIRIT-AI 2020. For an LLM development, tuning, prompt-engineering, or evaluation study use `study_types: ["llm_study"]`, `report_kind: "results"`, `features: ["large_language_model"]`, and `domains: ["health"]`. Add `prediction_model` only if that design also applies. Abstracts have different checklists; the bundled catalog has no abstract checklist and a no-match result does not mean no guideline exists.

Main-item rows are an aggregate navigation record. `coverage_record_complete` means those row IDs are present, even if all are `not_assessed`; it does not certify coverage of subitems or a completed review.

## Claims ledger and reference verifier

Claim and citation checks use `claim-evidence-integrity`, the one evidence auditor. Set `CEI_DIR` to its
installed folder.

```bash
python3 -I "$CEI_DIR/scripts/verify_refs.py" local-references.bib --project-root .
python3 -I "$CEI_DIR/scripts/claims_ledger.py" local-claims-ledger.tsv \
  --audit qc/reference_audit.json --project-root .
```

Ledger columns and the rules the checker enforces are in `$CEI_DIR/references/claims-ledger.md`. The
ledger carries a `verdict` (`supports`, `partly_supports`, `does_not_support`, `contradicts`,
`cannot_tell`), a coverage word for what was read, a locator and a `note`. Use the `note` column for the
alignment problem a referee finds: direction, magnitude, population, outcome, timepoint, causal language,
scope, uncertainty or selective reporting. The reports contain IDs and counts, never claim text.

`verify_refs.py` parses locally by default and sends nothing. Its `--ids-only` and `--online` modes send
public DOIs, PMIDs and titles to public services; on an unpublished submission use them only when the intake
gate records that authorization. The tools never decide whether evidence is true or sufficient.

## Statistics and reproducibility checklist

```bash
python3 -I "$SKILL_DIR/scripts/audit_statistics_reproducibility.py" \
  assets/statistical_reproducibility_template.json
```

The JSON contains:

- Checklist and study-design IDs
- Specialist-review declaration
- Core item records with category, applicability, status, evidence locations, note, and requested action

Core areas:

- Question/estimand alignment
- Unit, independence, sample size, allocation, and blinding
- Inclusion/exclusion, missing data, and data handling
- Prespecification, method alignment, assumptions, multiplicity, and dependence
- Effect estimates, uncertainty, denominators, outcomes, and harms
- Data/material access, code/environment, and provenance
- Ethics/governance, claim interpretation, and selective reporting

The tool requires the core item IDs but permits additional safe IDs. It reports gaps and specialist-review triggers without a score.

## Review scaffold generator

The intake must pass first:

```bash
python3 -I "$SKILL_DIR/scripts/generate_review_scaffold.py" \
  completed-intake.json \
  -o private-review.md
```

The generator:

- Reads `assets/review_scaffold_template.md`
- Interpolates only safe intake identifiers
- Never reads or embeds manuscript text
- Separates comments to authors from confidential editor notes
- Provides structured major/minor comment fields
- Includes human-accountability and no-editorial-decision warnings

It refuses unresolved intake controls and implicit overwrite.

## Tone and actionability lint

```bash
python3 -I "$SKILL_DIR/scripts/lint_review.py" private-review.md
```

Required headings:

- `# Comments to authors`
- `# Confidential comments to editor`

Structured comment headings:

- `### Major comment M1`
- `### Minor comment m1`

Each comment must contain non-placeholder values for:

- `Location`
- `Observation`
- `Evidence or criterion`
- `Why it matters`
- `Requested action`

The linter flags:

- Missing or reversed author/editor channels
- Editor-only markers in the author channel
- Unresolved scaffold placeholders
- A narrow lexicon of abusive or personal language
- Role impersonation and editorial-decision phrases
- Missing actionability fields
- Claims of executed analysis that need provenance

Lexical lint has false positives and false negatives. Human review remains required.

## Finding anchor check (simulated panel)

```bash
python3 -I "$SKILL_DIR/scripts/check_finding_anchors.py" panel-findings.json manuscript.txt \
  --quote-match-dir "<installed claim-evidence-integrity folder>/scripts"
```

`$SKILL_DIR` is the installed manuscript-peer-review folder. The command is run with `-I`; the script
needs nothing from its own folder, and it sets `dont_write_bytecode`, so it writes nothing into either skill.
`--quote-match-dir` must be an absolute path to a real folder (not a link) that holds the claim-evidence-integrity
skill's `_quote_match.py`. Confirm that folder is the installed skill before you run the command: the script loads that file's
code in order to grade quotes. If the file is missing or does not load, the script stops with exit 2 and
grades nothing.

Inputs: a findings JSON file (at most 4 MiB, duplicate keys refused) and the manuscript as UTF-8 text or
Markdown (extract it locally first; this tool has no PDF reader). Neither input may be a link.

Findings file, schema `panel-findings/1`:

- Top level: `schema`, `simulated` (must be `true`), `manuscript_version` (a label), `findings` (a list, which may be
  empty; there is no quota).
- Each finding: `id` (unique), `kind` (`evidence`, `missing_reference`, `question`, `other`), `severity`
  (`critical`, `major`, `minor`), `severity_basis` (`decision_impact` or `field_norm`), `decision_impact`
  (`invalidates_central_claim` for critical, `limits_central_claim` for major, `limits_secondary_claim` or `local_fix`
  for minor), and 1 to 10 `anchors`.
- Anchor: `type` (`quote`, `table`, `figure`, `equation`, `supplement`, `not_reported`) and `location`. A `quote`
  anchor also carries `quote`, the manuscript's own words, at least four words and at most 1,000 characters.
- `field_norm_source` is required when `severity_basis` is `field_norm`; without it the finding is flagged for downgrade.
  A field-norm finding cannot be critical.
- A `missing_reference` finding cannot be critical and needs `reference_check` with a `manuscript_version` equal to
  the top-level one and an ISO `checked_on` date.

Quote grades come from the quote matcher: `EXACT` and `INTERLEAVED` (the text is there and the extraction is
dirty) pass; `PARTIAL` is unresolved and a human looks; `ABSENT` means the quote is not in the manuscript text.

Output is JSON on standard output with finding ids, anchor positions, grades and contract rule ids. It never
prints a quote, a title or manuscript text. There is no `-o` option; redirect the output only to a place the
review policy allows.

Exit codes: `0` all checks passed; `1` at least one contract issue, a `PARTIAL` or an `ABSENT` quote; `2` a usage
or input error (including a matcher folder that cannot be used).

A passing check says the quotes are in the text and the contract is met. It does not say the finding is right.

## Private output examples

All JSON-reporting CLIs accept:

```bash
-o local-report.json
```

To replace an existing output deliberately:

```bash
--force
```

Do not place outputs in a synced or shared directory unless the authorization and venue policy permit it. Delete or retain inputs, drafts, and reports according to the documented review policy.
