# Retraction and correction status

`verify_refs.py` checks every reference that has a DOI or PMID for notices, in the two lookup
modes (`--ids-only`, `--online`). It sends only the public identifier. Offline runs do not
check, and say `not_run`.

## Sources and what each one can say

| Source | Field | Says |
| --- | --- | --- |
| Crossref work record | `updated-by` | Notices that update the work: retraction, withdrawal, removal, expression of concern, partial retraction, correction, corrigendum, erratum, addendum, clarification. Retraction Watch records are merged into it. |
| Crossref work record | `update-to` | The cited DOI is itself a notice about another work. The verifier says so; cite the original work instead. |
| OpenAlex work | `is_retracted` | A retraction flag from Retraction Watch data. It has no field for corrections. |

## Status mapping

| Notice type | Status | Blocks submission |
| --- | --- | --- |
| retraction, withdrawal, removal | `RETRACTED` | yes |
| expression of concern, partial retraction | `EXPRESSION_OF_CONCERN` | yes, until a person has read the notice |
| correction, corrigendum, erratum, addendum, clarification | `CORRECTED` | no, but it must be read |
| new version, new edition | no status; recorded as a version note | no |

With several notices the highest status wins. A notice replaces `OK` on the row. On a row that
is already `MISMATCH` the notice is kept in `integrity_flags` and still blocks. If the two
sources disagree (OpenAlex says retracted, Crossref lists nothing) the row is `RETRACTED`:
confirm on the publisher page and PubMed's retraction links, then decide.

## Four answers that are not the same

`integrity_check` is one of:

- `flagged`: a notice was found. See `integrity_flags`.
- `nothing_found`: at least one source answered and none reported a notice. The sources that
  answered are listed in `integrity_sources`. Say "no notice found in Crossref and OpenAlex as
  of DATE". Never say "not retracted", and never treat it as a clearance: a notice can be newer
  than the databases, and a retraction can be missing from both.
- `check_failed`: a source could not be read (no answer, a server error). Status is unknown. The
  run exits non-zero and prints a "check failed" notice. Rerun, or look the reference up by hand.
- `not_run` or `no_coverage`: nothing was asked, or no source holds a record of the work (a
  title-only match, another DOI agency). Status is unknown.

The audit's `fully_verified` is true only when every reference answered `nothing_found`.

## What to do for each

1. `RETRACTED` or `EXPRESSION_OF_CONCERN`: do not cite the work for a claim unless the text says
   it was retracted or is under concern and why it is cited anyway. Find the notice (the notice
   DOI is in `integrity_flags`), read it, and tell the person. A retraction for misconduct or
   unreliable data removes the claim it supported; one for an authorship dispute may not.
2. `CORRECTED`: open the notice, check whether the corrected item is the number, table or
   sentence the manuscript uses, and cite the corrected value.
3. Cited version: when the cited record is a preprint with a published version, the verifier
   says so (`version_status`). Cite the published version, or state that the preprint was read
   and check that the two agree on the cited point. A published work with a preprint is noted
   the same way.
4. Record that the check was made, with the date, in the claims ledger (`claims-ledger.md`).

Retraction status changes over time. Run the check again before submission and before a
resubmission, even if the list did not change (`--frozen-baseline` carries older answers
forward and says how old they are).
