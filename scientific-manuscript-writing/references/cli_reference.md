# Local CLI Reference

All bundled commands use only the Python standard library. They:

- accept explicit UTF-8 JSON, CSV, or Markdown files;
- reject symbolic-link inputs;
- cap file size, records, fields, JSON nodes, and nesting;
- make no network calls;
- read no environment variables or `.env` files;
- perform no dynamic evaluation or pickle loading;
- report issue codes, IDs, and line numbers without echoing manuscript or source text.

Use Python 3.11 or newer. Set `SKILL_DIR` to the absolute installed skill
directory Biorouter lists when this skill loads, then run from your manuscript
workspace. `python3 -I` runs in isolated mode: Python ignores `PYTHON*` environment
variables, the user site-packages directory and the working folder when it imports
modules. Each script loads its bundled helpers from its own installed folder.
Relative manuscript paths and outputs use your current directory.

## Scaffold

```bash
python3 -I "$SKILL_DIR/scripts/scaffold_manuscript.py" \
  --output-dir ./draft-workspace \
  --document-id local-draft \
  --study-design randomized_trial \
  --guideline consort-2025
```

The output directory must not exist. The command never overwrites files. Generated
documents are explicitly incomplete and not submission-ready.

## Manifest validation

```bash
python3 -I "$SKILL_DIR/scripts/validate_manifest.py" manuscript_manifest.json --kind manuscript
python3 -I "$SKILL_DIR/scripts/validate_manifest.py" source_manifest.json --kind source
python3 -I "$SKILL_DIR/scripts/validate_manifest.py" source_manifest.json --kind source --require-verified
```

The validator checks structure, IDs, verification gates, confidentiality status, and
required-statement status. It does not read files named inside the manifest.

## Reporting-guideline routing and coverage

```bash
python3 -I "$SKILL_DIR/scripts/select_reporting_guidelines.py" select --study-design systematic_review
python3 -I "$SKILL_DIR/scripts/select_reporting_guidelines.py" check reporting_coverage.json
python3 -I "$SKILL_DIR/scripts/select_reporting_guidelines.py" profile study_profile.json --coverage item_coverage.csv
```

`profile` takes the study-profile JSON and item-level CSV that `manuscript-peer-review` uses. Selection and coverage are non-scoring. Open the official guideline after selection.

## Claim and citation audit

Claim and reference checks are the `claim-evidence-integrity` skill's scripts (`CEI_DIR` is its
installed folder). This skill only ties the markers in the text to them:

```bash
python3 -I "$CEI_DIR/scripts/verify_refs.py" refs.bib --project-root .
python3 -I "$CEI_DIR/scripts/claims_ledger.py" claims_ledger.tsv --audit qc/reference_audit.json --project-root .
python3 -I "$SKILL_DIR/scripts/lint_manuscript.py" manuscript.md --ledger claims_ledger.tsv --sources source_manifest.json
```

Ledger columns are in `$CEI_DIR/references/claims-ledger.md`; `assets/claims_ledger_template.tsv`
holds the header. Use inline Markdown markers, one claim per physical line:

```text
[claim:C001] [evidence:E001,E002]
```

A claim with two sources has two ledger rows, `C001` and `C001b`; the line must carry both
evidence IDs. `lint_manuscript.py --ledger` flags unknown claim markers, missing evidence markers,
missing or mismatched claim text digests, and numeric lines with no claim marker.
`--sources` flags unknown or unverified evidence IDs. See `evidence_workflow.md` for the
local digest and reverification procedure.

## Numeric and methods-results consistency

```bash
python3 -I "$SKILL_DIR/scripts/check_consistency.py" consistency_manifest.json
```

The command checks duplicate concepts across sections, units, percentages against
numerators and denominators, sample sizes, evidence IDs, declared methods, outcome
mappings, and confirmatory or exploratory status.

## Reference identifiers and duplicates

Use `verify_refs.py` from `claim-evidence-integrity` on `refs.bib`. It parses locally by default and
sends nothing; a human must compare each identifier with the opened source.

## Authorship and disclosure

```bash
python3 -I "$SKILL_DIR/scripts/validate_authorship.py" authorship.json
```

The command checks human authorship criteria, exact CRediT role names, corresponding
author and guarantor IDs, final approval, declaration-hash syntax, AI disclosure, human
verification, journal-policy review, and authorization gates for restricted material.
Its authorship criteria are ICMJE-style local gates, not all journals' criteria.
Declaration hashes are not compared with manuscript text; manually reconcile the
actual statements. Recorded dates must be valid calendar dates in YYYY-MM-DD form.

## Language, placeholder, and confidentiality lint

```bash
python3 -I "$SKILL_DIR/scripts/lint_manuscript.py" manuscript.md \
  --manifest manuscript_manifest.json
```

Possible sensitive-content findings are review prompts, not a de-identification
certificate. The linter intentionally fails on unresolved placeholders.

## Exit behavior

- exit `0`: no error-level findings;
- exit `1`: invalid input or one or more error-level findings.

Warnings still require human review. JSON output is deterministic for the same inputs.
