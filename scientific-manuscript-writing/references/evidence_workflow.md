# Evidence and Provenance Workflow

## Core separation

Drafting and evidence verification are different activities.

- **Drafting** organizes language from already recorded evidence IDs. A draft may remain
  incomplete and uncertain.
- **Verification** requires an accountable human to open the source, confirm the exact
  support and locator, check bibliographic metadata, and record who verified it and
  when.
- A fluent sentence is not evidence. Search snippets, generated summaries, memory, and
  another paper's reference list are discovery aids, not verified support.

## Registries

The scaffold creates five linked records:

1. `source_manifest.json` assigns each source an `E` ID and records identifiers,
   location, confidentiality class, and verification state.
2. `claims_ledger.tsv`, the claims ledger of `claim-evidence-integrity` (the one evidence
   auditor), assigns each claim a `C` ID, restates it in public words rather than copying the
   manuscript sentence, and ties it to one `E` source per row (`C001`, `C001b` for a second
   source). `refs.bib` holds the same sources with the `E` IDs as citation keys.
3. `consistency_manifest.json` binds numeric facts, methods, outcomes, analysis intent,
   units, denominators, sample sizes, and result locations.
4. `authorship.json` records human authorship criteria, CRediT roles, accountability,
   declarations, and AI use.
5. `reporting_coverage.json` records high-level coverage without scoring or certifying
   the manuscript.

These registries contain metadata, not full source documents. Do not paste unpublished
manuscripts, peer-review files, PHI, sensitive datasets, proprietary content, or source
documents into them.

## Claim markers

Append machine-readable markers to every factual or numeric assertion while drafting:

```text
[claim:C001] [evidence:E001,E002]
```

An alternative citation marker is `[@E001]`. Keep the claim and evidence markers on the
same physical line until the audit passes. Use exactly one claim marker per line.
Each line can express a composite claim only when its evidence supports every part.
A final publisher conversion may replace evidence IDs with rendered citations only
after preserving an auditable mapping.

## Verification procedure

For each source:

1. Open the authoritative source or record.
2. Confirm title, author or organization, publication state, year, and identifiers.
3. Record the exact supporting location, such as section, page, table, figure, or
   registry field.
4. Confirm that the source supports the claim's direction, population, intervention or
   exposure, outcome, time point, and uncertainty.
5. Record caveats, retractions, corrections, expressions of concern, or version status.
6. Mark the source verified only after a named human completes the check.

For each claim:

1. Classify it as factual, numeric, method, result, interpretive, or declaration.
2. Restate it in public words in the ledger's `claim_public` column, with no unpublished
   data, participant detail or internal names.
3. Record what was read of the source (`full_text`, `sections`, `abstract_only`,
   `title_only`, `unknown`), the locator, and the verdict. The ledger checker lowers a
   `supports` that rests on an abstract, a retracted source or a missing locator.
4. Record uncertainty and whether the analysis was confirmatory, exploratory,
   descriptive, or not applicable, in the ledger's `note` column or in
   `consistency_manifest.json`.
5. Keep unsupported or conflicting claims out of submission-ready prose. If useful,
   retain them in a clearly marked unresolved-issues log.

After a human checks the exact wording against each source, compute the text digest
locally. For a claim on line 27, run:

```bash
python3 -I "$SKILL_DIR/scripts/lint_manuscript.py" manuscript.md --claim-text-sha256 27
```

Copy the digest to the `claim_text_sha256` column on every row for that claim, including
rows such as `C001b`. Add that column to older ledgers after rechecking the claims.
The digest excludes the claim and evidence markers and normalizes whitespace. If lint
reports `CLAIM_TEXT_REVERIFICATION_REQUIRED`, recheck the exact line against each source
before updating the digest. Keep digests in the local project ledger and omit the column
from any shared copy. The digest command prints only the digest and does not write files.

## Drafting gates

Do not infer or complete missing:

- citations, identifiers, quotations, or source locators;
- data values, denominators, units, sample sizes, or statistical results;
- methods, protocol details, analysis decisions, or deviations;
- approvals, consent, registrations, author contributions, conflicts, funding, or
  availability statements.

Use explicit missing states. Preserve negative, null, adverse, unexpected, and
inconclusive findings. Never convert absence of evidence into evidence of no effect.

## Final audit

Run:

```bash
python3 -I "$SKILL_DIR/scripts/validate_manifest.py" source_manifest.json --kind source --require-verified
python3 -I "$CEI_DIR/scripts/verify_refs.py" refs.bib --project-root .
python3 -I "$CEI_DIR/scripts/claims_ledger.py" claims_ledger.tsv --audit qc/reference_audit.json --project-root .
python3 -I "$SKILL_DIR/scripts/lint_manuscript.py" manuscript.md --ledger claims_ledger.tsv --sources source_manifest.json
python3 -I "$SKILL_DIR/scripts/check_consistency.py" consistency_manifest.json
```

`CEI_DIR` is the installed folder of `claim-evidence-integrity`.

Tool output contains IDs and line numbers, not manuscript or source text. A passing
machine audit supports review; it does not replace human scientific judgment.

The marker check in `lint_manuscript.py` compares `[claim:C...]` markers with the ledger and
`[evidence:E...]` markers with the source manifest, rejects several claim markers on one line,
checks the claim text digest against every ledger row for that claim, and flags numeric text
that carries no claim marker.

The lightweight check skips headings, comment-start lines, and fenced code; numeric
text outside these regions must be tagged. It cannot identify every untagged
non-numeric assertion or inspect the contents of linked files. Review those manually.
