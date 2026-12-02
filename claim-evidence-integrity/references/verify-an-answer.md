# Verifying an answer

Use this mode for model output that is not a manuscript: a literature summary, a briefing, an
answer with citations. The aim is not to say what is true. It is to find every checkable claim,
give the person sources they can open, and mark anything that looks invented.

## Three passes

1. **Extract.** List each checkable statement with a short id (C1, C2, ...) and its kind:
   factual, number, citation, named entity, causal or date. Check the list against itself:
   two different dates for one event, or two incompatible numbers, are findings with no lookup.
   Restate each claim in public words (`claims-ledger.md`) before any lookup.
2. **Look up.** For each claim, search for the primary source. For a citation, search the exact
   title or the identifier and then confirm the source says what the answer says it says. Run
   `verify_refs.py` on the references so existence, authors and notices come from registries,
   not memory. Open the source; a search hit is not support.
3. **Attack.** Assume the answer is wrong and look for the usual failures:
   - a citation that cannot be found (fabrication risk);
   - a precise number with no source;
   - confident detail on a question experts dispute;
   - the right topic attributed to the wrong paper, court, person or cohort;
   - something presented as current that is old, or a later paper cited for an earlier first;
   - a result from one population, dose or setting stated as general;
   - a plan or estimate stated as an observed fact.

## Confidence labels

Use one per claim: `VERIFIED` (a source was opened and says it), `PLAUSIBLE` (no source found,
nothing against it, low stakes), `DISPUTED` (a source says otherwise), `FABRICATION RISK` (a cited
work could not be found). Any `DISPUTED` or `FABRICATION RISK` goes first in the report, above
the table, in one plain sentence naming the claim.

## Report

A table with claim id, claim, label, source link or identifier, read coverage and note. Then the
proposed corrections as wording the person can accept or reject. If a lookup failed, say "check
failed" for that claim; do not mark it `PLAUSIBLE`.
