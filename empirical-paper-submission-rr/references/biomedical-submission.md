# Biomedical submission checklist

Written for the Biorouter skills by the Baranzini Lab. It lists what biomedical venues check
beyond the field-neutral screen. It is a checklist of things to confirm against the venue's own
current instructions, not a statement of any policy, and it contains no clinical guidance.

## Before the manuscript

- **Registration.** A clinical trial is registered before the first participant is enrolled, and
  the registry and identifier appear in the abstract and the methods. A systematic review's
  protocol is registered where the venue expects it. A late registration is stated as late; never
  back-date.
- **Reporting guideline.** Choose the guideline for the design from the EQUATOR Network list
  (CONSORT, STROBE, PRISMA, STARD, TRIPOD, ARRIVE, CARE and others), complete its checklist
  against the text, and submit it if the venue asks. `replication-package-audit` runs the
  item-by-item check.
- **Ethics.** Name the approving board and the approval or exemption reference. State consent, and
  where consent was waived, say why. Animal work names the committee and its reference. Never
  include an identifiable detail without consent to publish it.
- **Data about people.** Say what was collected, who can see it, and how a qualified person can
  request access when open deposit is not allowed. Name the controlled-access repository and the
  access route rather than writing "available on request".

## The package

- **Author contributions** in the venue's taxonomy (many use CRediT), initials matched to full
  names, and the competing-interest form completed by every author, including "none".
- **Funding** with grant ids, and the funder's role if the venue asks.
- **Data and code availability.** Accession numbers for sequence, expression, structure and
  proteomics data (for example GEO, SRA, EGA, dbGaP, PDB, PRIDE), a code repository with a
  release or DOI, and the licence. Restricted data is declared as restricted.
- **Reporting summary or life-science form**, where the publisher uses one, consistent with the
  methods: sample sizes, replicates, randomisation, blinding, exclusions, antibody and cell-line
  identification.
- **Statistics.** The statistical analysis section declares only tests the paper reports, says what
  `n` is (independent experimental units, not cells, fields of view or repeated readings), names
  the multiple-testing approach and the software, and gives effect sizes with intervals.
- **Images.** Uncropped blots and gels, raw microscopy on request, and a statement of any
  adjustments, consistent with the publisher's image-integrity policy.
- **Generative AI statement,** scoped to actual use. No AI-generated images unless the venue
  allows them.

## Preprints and prior publication

Read the venue's preprint rule first. Most allow a posting to bioRxiv or medRxiv and ask that it be
disclosed in the cover letter; some count a conference abstract with results, a thesis or a
registry results posting differently. Record what is already public, where, and under which
licence. A preprint posted before submission is a decision to make on purpose, not a default.

## Cover letter and reviewers

State the finding in two or three sentences when the venue wants a pitch, declare related
submissions, and list suggested reviewers only where asked, with no collaborators or recent
co-authors and a reason for any exclusion.

## Revision round in biomedicine

- Requests for additional analyses on the same data are common; new data usually needs the ethics
  approval to cover it. Check before promising.
- A reviewer asking for a reporting-guideline item the study did not collect is answered by saying
  what was and was not recorded, not by implying it was.
- If a revision changes the cohort, the exclusions or the primary outcome, say so in the response
  and update the registration record's change history where the registry allows it.
- Keep patient-level text out of any tool or chat that is not approved for it, in the response
  letter drafts too. `phi-deidentification` covers identifiers.

## Common causes of a late block

Missing accession numbers, undeclared sharing restrictions, an ethics statement with no reference
number, a registry identifier that does not match the paper's primary outcome, an undisclosed use of
generative tools, missing raw image support, and a portal abstract that drifted from the manuscript.
