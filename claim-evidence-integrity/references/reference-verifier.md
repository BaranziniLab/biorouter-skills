<!-- Adapted for Biorouter from Aperivue/medsci-skills skills/verify-refs/SKILL.md (MIT, commit 7e9d133; licence in LICENSE-UPSTREAM). Changes: cross-references to other medsci-skills commands replaced with Biorouter equivalents; `${CLAUDE_SKILL_DIR}` replaced with `$SKILL_DIR`. -->

# Reference verifier (audit-only)

Set `SKILL_DIR` to the skill directory Biorouter lists when `claim-evidence-integrity` loads (for example `SKILL_DIR=~/.config/biorouter/skills/claim-evidence-integrity`), then run the commands below from the project root through the Developer shell.

Audit an existing manuscript or bibliography for fabricated, mismatched, retracted or corrected references. This
verifier **never writes** to `references/` or `refs.bib`: corrections flow through the
person's reference manager (Zotero, through the ZoteroAgent extension when installed, and its
Better BibTeX export). It does not discover literature (search with the LiteratureAgent
extension), and it never replaces a missing or bad citation with a plausible alternative —
replacements go through a real search or the user.

## Inputs

1. Manuscript or bibliography: `.md`, `.qmd`, `.docx`, `.bib`, `.txt`, or `.tsv`.
2. Optional project root. Default: current working directory.
3. Optional flags include `--timeout N` for HTTP timeouts and `--no-openalex` to disable OpenAlex (which also removes the OpenAlex half of the retraction check).
4. `--semantic-scholar` adds an optional Semantic Scholar tier (see below). `--coverage FILE` records what was read of each source. `--frozen-baseline FILE` is the revision mode. Each is described in its own section.

For markdown manuscripts with pandoc `[@bibkey]` citations, run a citation-key check first
(your reference manager's, or `pandoc --citeproc` warnings). It catches mis-keyed
cites; `verify_refs.py` catches fabricated metadata.

## Deterministic Script

Run the bundled script rather than verifying citations by memory:

```bash
python "$SKILL_DIR/scripts/verify_refs.py" manuscript/manuscript.md --project-root .
```

For hooks or quick manual runs, use the wrapper:

```bash
"$SKILL_DIR/scripts/verify_cli.sh" manuscript/manuscript.md --offline
```

The default and explicit `--offline` mode parse locally and mark rows `UNVERIFIED`. For prose with no recognized heading, the local parser considers the whole input, so body text may be treated as references and included in local audit output. Review audit files before sharing them.

Use an online mode only after the user approves sending the public metadata in the input. Keep private or unpublished citation metadata offline.

- `--ids-only` sends DOIs to CrossRef, the doi.org handle registry or OpenAlex, and PMIDs to PubMed. It compares returned titles and names locally. Records without identifiers remain `UNVERIFIED`.
- `--online` enables the same identifier checks and may send titles to OpenAlex and PubMed. For prose, a guessed title may contain text from the parsed reference entry. Review the reference section or use a reviewed public-only bibliography.
- Both modes require a `References`, `Bibliography`, or `Reference List` heading in prose input. They only parse the extracted section. Structured `.bib` and `.tsv` inputs use their respective fields and need no heading.
- Requests include a generic contact address by default. If configured, `MEDSCI_CONTACT_EMAIL` or `NCBI_EMAIL` supplies the contact address and `NCBI_API_KEY` is included in PubMed requests.

For a strict pre-submission run with approval to send public identifiers:

```bash
"$SKILL_DIR/scripts/verify_cli.sh" refs.bib --ids-only --strict
```

`--strict` requires `--ids-only` or `--online` and exits nonzero on any `UNVERIFIED` row. See [manual checkpoints](manual-checkpoints.md).

Lookups run PubMed (PMID) → CrossRef (DOI; doi.org's handle registry when CrossRef answers
404) → OpenAlex, with a PubMed title search last. Every
`OK` row rests on DOI, PMID, CrossRef, or PubMed title evidence; a failed lookup is recorded as
`UNVERIFIED`, never silently passed. A title search, in either index, counts only when a returned
title matches the cited one (the same token-similarity guard), so a made-up title cannot earn `OK`
from a search that merely returned something.

**OpenAlex tier.** It recovers conference and non-DOI citations (NeurIPS / ICLR / ACL, common
in medical-AI manuscripts) that PubMed and CrossRef miss, and is called only when no author list
was obtained yet. It resolves by DOI, otherwise by a title search behind a token-similarity
guard so a fabricated title cannot earn `OK`. OpenAlex names have no family/given split, so they
support only an existence check and a tolerant first-author membership check — never the strict
positional or author-count MISMATCH, which stays with PubMed efetch / CrossRef. An OpenAlex miss
is `UNVERIFIED`, never `FABRICATED`. `--no-openalex` restricts verification to PubMed + CrossRef.

## Retraction and correction status

In `--ids-only` and `--online` runs every reference with a DOI or PMID is also checked for
notices, from two sources: the `updated-by` notices on its Crossref record (which include
Retraction Watch data) and OpenAlex's `is_retracted` flag. Only the public DOI or PMID is sent.
The rules and the wording to use are in [retraction and correction](retraction-and-correction.md).
The result is a status on the row (`RETRACTED`, `EXPRESSION_OF_CONCERN` or `CORRECTED` replace
`OK` when a notice is found) and an `integrity_check` field that keeps four cases apart:
`flagged`, `nothing_found` (at least one source answered, and the sources are listed),
`check_failed` (a source could not be read; this is not "nothing found") and `not_run` or
`no_coverage`.

## Optional Semantic Scholar tier

`--semantic-scholar` (with `--ids-only` or `--online`) asks Semantic Scholar when no earlier
source returned an author list. By DOI the lookup is exact; by title (`--online` only) a hit
counts only when it passes the same token-similarity guard as OpenAlex, so a fabricated title
cannot earn `OK` from a nearest neighbour. A miss is `UNVERIFIED`, never `FABRICATED`. If
`SEMANTIC_SCHOLAR_API_KEY` is set it is sent only to api.semanticscholar.org.

## Read coverage

The verifier cannot see what the checker read. Record it with `--coverage coverage.tsv`
(columns `ref_id`, `coverage`, `locator`; coverage is `full_text`, `sections`, `abstract_only`,
`title_only` or `unknown`). Each record then carries `read_coverage`, `read_locator` and
`supports_allowed`, which is true only for a verified reference read in full or by section with a
locator, whose retraction check found nothing or found only a correction notice (a check that
failed, did not run or had no coverage never allows it). An abstract-only, title-only or unknown reading never yields a `supports` verdict; the
claims ledger enforces it (see [claims ledger](claims-ledger.md)).

## Revision mode

`--frozen-baseline qc/reference_audit.json` is for a resubmission whose bibliography should not
have moved. Entries whose `ref_id` and fingerprint match the baseline and were already judged
are carried forward without lookups (`carried_from_baseline`); added, changed and removed entries
are listed under `frozen_baseline_drift` and the added or changed ones are verified normally. A
carried entry's retraction check is as old as its `integrity_checked_at` date, so rerun without
the flag before submission.

## Output contract

`qc/reference_audit.json` (`schema_version` 5) is the only output; this skill is its sole writer
and writes no TSV and no `library.bib`.

- `records[]`: per reference, `status`, `note`, `evidence`, `cited_authors[]` /
  `actual_authors[]`, `cited_author_count` / `actual_author_count`. `status` is one of:
  - `OK`: a lookup confirmed the work (DOI, PMID, or a title search passing the similarity
    guard) and the authors agree.
  - `MISMATCH`: the work exists but the citation is wrong: its authors differ (Gate 4), or its
    DOI/PMID does not exist while a lookup still found the work (`note = "wrong identifier…"`).
  - `FABRICATED`: the cited identifier does not exist and nothing else found the work (details
    below).
  - `UNVERIFIED`: nothing confirmed or refuted it (a failed lookup, a DOI held only by another
    registration agency that no index confirmed, no identifier and no title match, a PubMed
    title-only match whose authors could not be compared or differ (`note = "title_only: …"`), or
    `--offline`).
  - `RETRACTED`, `EXPRESSION_OF_CONCERN` and `CORRECTED`: the work exists and is cited correctly
    but carries a notice (`integrity_flags[]` has the source, type, date and notice DOI).
    A partial retraction is reported as `EXPRESSION_OF_CONCERN` so that it blocks until read.
- `counts` and `duplicate_findings[]` (Gate 5).
- `submission_safe`: no `FABRICATED`, no `MISMATCH`, no `RETRACTED` or `EXPRESSION_OF_CONCERN`,
  no `check_failed` retraction check, and `duplicate_findings` empty.
  `fully_verified` additionally requires no `UNVERIFIED`, no `CORRECTED` and every reference's
  retraction check to have answered (`nothing_found`).
- `integrity`: the ids that are retracted or under concern, corrected, `check_failed` and
  `not_checked`.
- `submission_safe` tolerates `UNVERIFIED` rows because offline runs produce them; before a
  submission, resolve each one (confirm it by hand and say how, or remove the citation) — do not
  ship an `UNVERIFIED` reference as if it were checked.
- `source_sha256` and `audited_ref_ids`: what was audited. A later reader compares them with the
  current bib; a changed bib makes the audit stale.

## Workflow

1. Identify the input file and project root.
2. Run `scripts/verify_refs.py` locally or use the approved public-metadata mode.
3. Read `qc/reference_audit.json`. Every verdict comes from it; never mark a row `OK` yourself.
4. Report all `FABRICATED` and `MISMATCH` rows first (from `records[]`).
5. Report all `duplicate_findings[]` entries (verbatim PMID/DOI duplicates — cite renumbering
   required).
6. If `UNVERIFIED` rows remain, list them as manual checks and do not call the manuscript fully
   submission-safe. Check `note` on every row, whatever its status: `pagination_placeholder`
   (`e000–e000` / `in press` / `TBD` / `forthcoming`) needs the citation resolved before
   submission; the claim ledger in `SKILL.md` decides whether any is blocking (it is when the citation supports a headline or a method).
7. If the user needs a human-readable table, summarize from `records[]` in chat — do not write a
   TSV.

## Quality Gates

- Gate 1: stop submission if any row is `FABRICATED`.
- Gate 2: require user confirmation before accepting `UNVERIFIED` references.
- Gate 3: rerun after any reference edits.
- Gate 4 (full-author cross-check): the authoritative author list comes from PubMed
  `efetch.fcgi` (XML) when a PMID is present — preferred because CrossRef is unreliable for
  given names — with CrossRef and PubMed esummary as fallbacks. For BibTeX inputs every cited family name is
  compared index-by-index, and the cited and source author counts are compared, after
  normalizing case, diacritics, hyphen vs space, and name particles ("von", "van", "de"); one
  name may be a whole word of the other ("Garcia" / "Garcia-Lopez"), never a mere substring
  ("Li" / "Williams"). A row
  whose DOI/PMID resolves but whose authors differ at any index or in count becomes `MISMATCH`:
  `note = "first-author hallucination suspected"` for the first author,
  `note = "non-first-author hallucination or count mismatch"` for #2..#N or the count. A correct
  first author does not establish the rest of the list. Plain-text / TSV inputs, and lists that
  cannot be parsed confidently, degrade to the first-author check (skipped if even that is
  empty). A PubMed title-only match is `OK` only when the matched record's esummary authors were
  compared with the cited ones and agree; otherwise it stays `UNVERIFIED`. A declared
  truncation — BibTeX `and others`, or a `_audit_truncated = <N>` field — turns a
  shorter-than-source count into a note; citing more authors than the source is always flagged.
- Gate 5: verbatim PMID or normalized-DOI duplicates in the reference list are MAJOR findings in
  `duplicate_findings[]`; `submission_safe == true` requires the list to be empty.
- Gate 6: a reference whose raw entry still carries `e000–e000`, `in press`, `TBD`, or
  `forthcoming` is marked `UNVERIFIED` with `note = "pagination_placeholder"`. verify-refs is
  manuscript-agnostic and only flags; the claim ledger in `SKILL.md`, with the manuscript in
  hand, decides whether the citation is method- or headline-load-bearing and hence blocking.

**Citation-metadata confusion is not fabrication.** DOI-suffix digits that look like, but differ
from, the article number (a DOI tail "77196" against article 26068) are cosmetic. When the
identifier resolves and the authors match, do not report the row as fabricated: the script
returns `FABRICATED` only for an identifier that does not exist — a PMID PubMed has no record of,
or a DOI that CrossRef answers 404 for and that doi.org's handle registry (which spans every
registration agency: CrossRef, DataCite, mEDRA, JaLC) reports as not found — and only when no
lookup found the work some other way. After a CrossRef 404 the DOI verdict is:

| doi.org handle registry | another lookup finds the work | status |
|---|---|---|
| not found | no | `FABRICATED` |
| not found | yes (a title search passing the similarity guard) | `MISMATCH` — a real paper cited with a wrong DOI |
| found (registered with another agency) | no / yes | `UNVERIFIED` / `OK` |
| lookup failed (network, 5xx, unexpected reply) | no / yes | `UNVERIFIED` / `OK` |

A DOI field that is not a well-formed DOI (a placeholder such as `n/a`) is not sent to doi.org and
stays `UNVERIFIED`, and so does a legacy SICI DOI (`10.1002/(SICI)…`) that doi.org does not find,
since its punctuation is easily cut in extraction. A real identifier with wrong authors is
`MISMATCH` (Gate 4).

## Claim Fidelity — does the source say what you say it says?

`verify_refs.py` answers whether a reference is real and whose it is, not whether the sentence
citing it is true of it. `scripts/check_claim_fidelity.py` checks the claims that have a
checkable answer against full texts already downloaded and converted to text, one file per
reference named after its DOI (this script never fetches anything):

```bash
python3 "$SKILL_DIR/scripts/check_claim_fidelity.py" \
  --manuscript manuscript/manuscript.md \
  --fulltext-dir fulltext/ --bib manuscript/_src/refs.bib \
  --out qc/claim_fidelity.json --strict
```

| Verdict | Severity | Fires when |
|---|---|---|
| `CITED_QUOTE_ABSENT` | major | Quoted text attributed to a source is not in it in any reading order. |
| `CITED_QUOTE_UNRESOLVED` | prompt | The quote matched with a word or two missing — the signature of a dirty extraction, not of a fabrication. Look; do not assume. |
| `ATTRIBUTION_UNSUPPORTED` | prompt | Not one content word of the attributed claim appears in the source, in any form. Paraphrase normally keeps at least one of the source's own terms. |
| `ORDINAL_CLAIM_UNSUPPORTED` | prompt | "reports three strategies [12]" where the source discusses that noun but never that count near it. |

Only the quote verdict can fail `--strict`; the others are prompts to go read the source,
because paraphrase is legitimate. Read the "not checked" lines: a citation with no full text on
disk is reported unresolved, and a source whose extracted text is an abstract is reported as too
short to judge. Silence means "nothing checkable was wrong", not "everything is right".

Known limits: a quote whose words all appear in order with source tokens between them
(`INTERLEAVED`) is treated as verified, so a quotation that drops a source word such as "not"
produces no finding; reread every quotation that changes a negation or qualifier.

### Sentence-level source evidence table

`qc/claim_fidelity.json` also carries `evidence_rows`: one per recognized prose
sentence/citation pair, with manuscript coordinates, source-text and PDF hashes, advisory
retrieval identity, and an assessor-entered comparison that starts `not_assessed` even when the
bibliographic status is OK and no probe fires.

```bash
python3 "$SKILL_DIR/scripts/check_claim_fidelity.py" \
  --manuscript manuscript/manuscript.md --bib manuscript/_src/refs.bib \
  --fulltext-dir fulltext/ --retrieval-report pdfs/retrieval_report.json \
  --reference-audit qc/reference_audit.json \
  --out qc/claim_fidelity.json --evidence-table qc/claim_fidelity.md
```

Enter pages, excerpts, metric/unit/denominator, population, direction, and a named assessment
only after inspecting the actual source; equal numbers or matching words do not establish
support. Record whether the assessor used AI assistance, and never describe an AI-generated
assessment as human approval. Rerun with `--reviewed-report qc/claim_fidelity.json` to retain
annotations; changed inputs leave old assessments unresolved. The Markdown table is a derived
view, not a second editable evidence store. Read [claim fidelity workflow](claim-fidelity-workflow.md) before
entering or carrying forward an assessment.
