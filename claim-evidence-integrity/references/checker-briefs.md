# Checker briefs and the support scale

Two briefs for an independent checker, and the graded scale they use. A checker is a Biorouter
subagent started with no extensions and given only what the brief names. It never receives the
author's explanation of why the claim is right. The briefs are adapted from the citation-checker
and fact-checker subagents of K-Dense BYOK (MIT, Copyright (c) 2026 K-Dense), rewritten for
Biorouter and for the claims ledger; the licence text is in `LICENSE-UPSTREAM`.

## The support scale

Replace a yes or no "supports claim" column with one of these levels, and keep the passage.

| Level | Meaning | Ledger verdict it maps to |
| --- | --- | --- |
| `supported` | The accessible full text states it at the strength, population, endpoint and context claimed | `supports` |
| `partly_supported` | Some parts hold, others are narrower, different or absent | `partly_supports` |
| `unsupported` | The source is real and read, and does not say this | `does_not_support` |
| `contradicted` | The source says the opposite | `contradicts` |
| `unverifiable` | The source could not be read, identified or reached | `cannot_tell` |
| `fabricated` | There is affirmative evidence that the work does not exist as cited | the verifier's `FABRICATED` |

A failed search alone never produces `fabricated`; it produces `unverifiable`. Topic overlap, a
secondary citation or an abstract-only implication is not `supported`. Partly supported counts as
not supported for a claim that needs all its parts (`claim-strength.md`, atomic sub-claims).

## Citation checker brief

Give the checker the list of claim, reference pairs (public wording only, see
`claims-ledger.md`) and the source texts you hold. Ask it to:

1. Split the material into single cited claims and map each to its reference.
2. Check the reference's identity: authors, title, year, venue, identifier, and any retraction or
   correction notice.
3. Read the source, and say what was read (`full_text`, `sections`, `abstract_only`, `title_only`).
4. Give the support level, the exact passage with its section or page, the strength, population,
   endpoint and context the passage covers, and the correction needed.
5. Stay inside the supplied pairs unless a wider search is asked for.

Return a table with the columns claim and location, reference, support level, passage, coverage and
correction. It feeds the Citation ledger in `SKILL.md` and the claims ledger file.

## Fact checker brief: the uncited-checkable-claims pass

Give the checker the document and ask it to list the claims that are externally checkable and have
no citation, ranked by how much the conclusion depends on them: numbers, dates, definitions,
comparators, attributions and statements of current status. For each, it looks for an authoritative
source, then rates it `accurate`, `false`, `misleading`, `outdated` or `unverifiable`, with the
claim's location, the evidence and its source, a corrected wording where needed, and its
confidence. It separates factual accuracy from interpretation and never rates a claim accurate
because it sounds plausible or appears in several derivative sources. Claims the document makes
about its own results are not for this pass; they are traced to raw outputs
(`numbers-to-raw-outputs.md`).

## Using the output

The checker proposes and the person decides. Put any `unsupported`, `contradicted`, `fabricated`,
`false` or `misleading` result at the top of the report. Record each rating in the ledger with its
`checker` field set to `independent`.
