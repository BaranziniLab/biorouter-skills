# Verifying a clone

A clone is judged against the plan, not against the hope. Write the check before the bench work,
run it after, and report one of three verdicts with reasons.

## Plan the evidence first

1. **Diagnostic digest.** Pick enzymes that give clearly different band patterns for the planned
   product, the empty vector and the likely wrong products. Write the expected sizes. Use the
   `restriction-analysis` bundle to compute them.
2. **Colony PCR.** Write the expected band for each case, as in `primer-and-tail-rules.md`.
3. **Sequencing.** Choose primers so that every junction and the whole insert are read, ideally on
   both strands, with the interesting region well inside the readable part of each read. For a
   construct that must be exact (a coding sequence, a regulatory element, an edit), plan to read the
   whole insert and each junction on both strands.
4. **Required regions.** Name the regions that must be covered, for example every junction, the
   whole open reading frame, the tag and the edit site. Coverage of the whole plasmid is not needed
   unless the plan says so.
5. **Expected variants.** If the design deliberately differs from a reference (a point mutation, a
   deletion), take the expected change from the design record, written before the reads were seen.
   Never take it from the observed result.

## Read quality and trimming

Starting values for reads from capillary sequencing, to adjust only with a stated reason: trim the
ends where quality falls below about Q20 in a window of about 12 bases, and set aside a read with
fewer than about 40 bases left. Quality values are needed. A read without them is "no quality" and
needs review, not trust.

## Mapping reads

Map each read to the reference on both strands. For a circular reference, allow reads that run
across the written start by treating the sequence as unrolled. A read counts as usable only if it
maps to one place with good identity (about 0.82 or better as a starting threshold), a clear margin
over the next-best place, and a small share of insertions and deletions (below about 0.12 of the
read). An unmapped read, an ambiguous one or one with many gaps is listed with its reason and is not
counted as support.

## Calling the result

Use three verdicts, each with the reasons behind it:

- **Consistent.** Every required region is covered at the depth and on the strands the plan
  asked for, the consensus matches the reference, and every difference matches an expected
  variant. A single forward read with no required region is not enough for this verdict.
- **Needs review.** Anything is uncertain: a region not covered, covered by one strand only, below
  the planned depth, a low-confidence difference, a read that did not map, a search that did not
  finish, or an expected variant that was not seen or not covered.
- **Inconsistent.** A confident difference from the reference that was not expected, or reads that
  conflict about a position.

State the reason codes in words: unmapped read, ambiguous mapping, low identity, excessive gaps,
required region uncovered, low depth, missing strand, unexpected variant, low-confidence variant,
expected variant not observed, conflicting consensus.

## Things that make a false "consistent"

- **Mixed bases.** Ambiguity codes in the base calls are not noise. Inside a required region they
  mean a mixed or heterozygous signal, which is a reason to review, and reading the trace is
  better than the base call.
- **One-sided evidence.** One strand, depth of one, or a required region left out of the list.
  Make the required regions explicit.
- **Moving the target.** Adding an unexpected variant to the expected list so that the verdict
  turns green, loosening a threshold, or leaving out the read that covers a mutation. List every
  threshold that differs from the starting values and every read that was set aside, with the
  person's reason.
- **Clonal assumption.** This check is for a clonal construct from a colony. It is not a
  confirmation of a variant in a patient sample, and it must not be used as one.

## Handling trace files and reads

A sequencing trace file can hold a sample name, a container owner, a tracking id, an instrument
name and run dates in addition to the bases. Read only the base calls, the quality values and the
peak positions. Label reads by position, never by the sample name, and do not print or save any of
the other fields into the chat or a report. Keep the full result in a local file next to the
inputs, and put only a short summary in the chat: the verdict, the reason codes and counts, the
differences with their 1-based coordinates, and the coverage of each required region. Do not echo
the reference, base calls or quality values. Patient-derived sequence belongs in a private chat.

If the person's files name a clinical sample, say so, and do not use this check as a clinical
result.

## Hand-over

End with the verdict, the reasons, which regions were covered and on which strands, the thresholds
used, and anything the person must do next, such as a repeat read, another colony or a gel.
