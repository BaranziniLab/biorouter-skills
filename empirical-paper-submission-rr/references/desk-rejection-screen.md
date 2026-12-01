# Desk-rejection screen

Run this within 48 hours of submitting, after every revision round, and before every resubmission
to a new venue. It checks what an editorial office or an editor can see without reading the paper
closely. Each failure can decide the outcome alone. The structure and many of the checks are
adapted from the pre-submission audit in AER-Skills `aer-submission` and the submission checks in
project20XXy `submission-prep` and Nature-Paper-Skills `submission-audit` (all MIT; see
`LICENSE-UPSTREAM`). Journal-specific numbers belong on the venue rules sheet, not here.

## Order of work

1. Framing (checks 1 to 3). A failure here means rework or a different venue, not formatting.
2. Length and format (checks 4 to 6). Fixable in hours.
3. Statements and portal (checks 7 to 9). Fixable in hours, but the usual cause of a bounce.
4. Source hygiene (check 10).

## The checks

1. **First-three-pages test.** All of these must be yes:
   - the contribution is one sentence with no "and we also";
   - a reader outside the subfield could say from the title and abstract what problem was
     addressed, what was found and why it matters;
   - the abstract leads with the finding, not with motivation;
   - the evidence, design or identifying variation is named on the first page of text, not
     deferred to a footnote or the third section.
2. **Scope and routing.** The paper fits the venue's stated scope and article type. A long paper
   is not sent to a short-format venue "in case"; brevity by design is not brevity by truncation.
   A paper that sits inside one subfield is not sent to a general venue because it is prestigious.
   A rejection elsewhere is a reason to reroute to where the paper fits, not to a fallback with the
   same audience.
3. **Claims against evidence.** Title, abstract and discussion claim no more than the results show;
   every substantive abstract claim maps to a figure, table or supplement item; causal or mechanism
   words appear only where direct evidence earns them. Use `claim-evidence-integrity`.
4. **Length accounting.** Count what the venue counts, in the form it counts it (see the rules
   sheet). Count the abstract on its own, by a mechanical word count of the abstract text alone,
   and recount after every revision. Do not shrink fonts or margins to pass. Heavy reliance on a
   supplement is itself a warning sign: the supplement holds additional material, not the main
   result. `scripts/preflight_counts.py` reports the counts.
5. **Format.** Required headings present and forbidden ones absent; tables and figures where the
   venue wants them; vector figures where required; every figure and table cited in the text and
   every caption cited; no tracked changes, comments or draft watermarks in a submitted PDF.
6. **Consistency.** Terms, abbreviations, metric names, cohort and model names are stable across
   sections; panel letters, metrics and numbers agree across figure, legend and text; the
   supplement is indexed precisely enough to use, by panel letter where the argument depends on
   one panel.
7. **Statements.** Ethics approval and consent; trial or study registration; funding; competing
   interests for every author; author contributions whose initials match the byline; data and code
   availability with access conditions; generative AI use scoped to what actually happened. Initials
   are checked against full names. A missing or ambiguous item is a finding for the authors.
8. **Portal fields.** The title, abstract, keywords, author list and availability statements typed
   into the portal match the manuscript word for word; the corresponding author's email and ORCID iD
   are current; any conflict with an editor is declared where the form asks; the fee schedule was
   read this year.
9. **Related and prior work.** Preprints, conference versions, overlapping submissions and a prior
   rejection are disclosed where the venue asks, and nothing in the cover letter pitches the paper
   at a venue that wants no pitch.
10. **Source hygiene.** Comments in LaTeX source become public if the source is posted or uploaded;
    strip internal paths, notes and tags and confirm the cleaned source compiles. PDF properties,
    image metadata, file names and revision history carry names; check them by hand. Run
    `scripts/anonymity_scan.py` on the review copy when the model is blind.

## Cover-letter rules of thumb

A cover letter is read in seconds. Use it for what the editor must know before sending the paper
out: a conflict of interest with an editor, data-access limits and how a verification copy can be
provided, and related or earlier submissions the venue asks about. Do not use it to pitch the
contribution when the abstract does that, to list where the paper was presented, or to argue
against possible referees. Where a venue asks for a pitch, write it in two or three sentences from
the first-three-pages test.

## Reviewer-side rejection pass

Read the paper once as a reviewer would, against the five usual reasons for rejection:
insufficient contribution, weak clarity, weak empirical effect, incomplete evaluation, and a
questionable design. A finding from this pass is fixed with evidence, a precise definition or a
narrower claim, never with an added caveat.

## Go and no-go

- A failure in checks 1 to 3: do not submit. Fix the content or reroute the paper.
- A failure in checks 4 to 10: clear every one, then submit.
- All clear: submit, and keep the counts and this list; they become the compliance section of the
  next resubmission.

## Expectations after submission

Record when the venue says a decision should arrive and do not chase before then. A desk rejection
usually comes fast; a long silence is not a rejection. A "reject and resubmit" signals interest
but needs restructuring: treat it as a new submission and rerun this screen in full.
