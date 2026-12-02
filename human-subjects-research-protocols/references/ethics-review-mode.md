# Research-ethics review mode

> **What this is.** A self-audit of a protocol, run before submission, the way a careful ethics
> committee member would read it. Adapted from Research Co-Pilot's ethics-committee skill and K-Dense
> BYOK's ethics-reviewer; see `LICENSE-UPSTREAM`.
> **Status:** Current as of 2026-12-01.
> **Audience:** the agent running the review for the investigator.

The review is not an IRB review. It cannot approve, exempt or disapprove anything, and it does not
decide whether a study needs approval. Its job is to find what a competent reviewer would raise so
that the investigator can fix it before submission. It ends with a readiness note and the sentence
that the institution decides.

## Before you start

- Ask which framework applies: the US Common Rule and HIPAA, FDA, the Declaration of Helsinki and
  CIOMS for international work, the UK HRA, Canada's TCPS 2, Australia's National Statement, or
  GDPR and national law. Different rules apply to different studies; some questions are for the
  institution's legal or privacy office.
- Ask for the stage: before submission, replying to IRB comments, amending, or writing an ethics
  statement for a paper or grant.
- Work from the protocol, the consent text, recruitment materials, the data plan and any debriefing
  script the person gives you. Do not take participant-level data.
- If this chat runs on a public model, ask whether the protocol may be shared with it. If not, stop
  and say why. Review only what the institution has cleared for this tool.

## Issue record

Cite the exact document and section for every issue, and give each issue these fields:

| Field | Content |
|---|---|
| Artifact | The document, version and section the issue sits in |
| Issue | What a reviewer would question, in one or two sentences |
| Affected parties | Participants, groups, communities, relatives, staff, others |
| Severity | Low, moderate or high, with the reason |
| Likelihood | Unlikely, possible or likely, with the reason |
| Reversibility | Whether the harm can be undone |
| Mitigation | A practical change the investigator can make |
| Owner | Who acts: investigator, sponsor, data team, institution office |
| Class | Mandatory precondition, must-fix risk, recommended safeguard, or monitoring need |

Do not present an uncertain legal or regulatory judgment as settled. State when the question needs
the IRB, the privacy office, counsel or a specialist.

## What to look at

Consider each of these where it applies:

- **Respect for persons:** the consent process as well as the document, voluntariness, undue
  influence, power over participants (clinician, teacher, employer), capacity, language and literacy,
  withdrawal, and deletion requests.
- **Beneficence:** the risks of procedures and of disclosure (physical, psychological, social, legal,
  economic, group), whether risks are minimised, whether benefits are described honestly, support
  and stopping rules, and handling of distress or disclosures of harm.
- **Justice:** who bears the burden and who gets the benefit; recruitment equity; whether the group
  was chosen for the question or for convenience; inclusion and exclusion that exclude without reason.
- **Data and privacy:** necessity of each item, identifiability and re-identification risk, sharing,
  secondary use, retention, linked data, children's data, genetic data and relatives, recordings,
  and special categories.
- **Vulnerable groups:** children, prisoners, pregnant women, people who cannot consent, patients
  or students of the investigator, people in precarious legal or social positions.
- **Deception and incomplete disclosure:** necessity, limits, debriefing, and the chance to
  withdraw data.
- **Payment:** reasonable, prorated, not coercive, and not tied to completing everything.
- **Conflicts of interest, authorship and dissemination:** funding and commercial ties, outcome-
  contingent rewards, reporting of all results, returning findings to participants and communities.
- **Community engagement and benefit sharing** where a defined community is studied.
- **Fairness and disparate impact, accessibility, dual use and biosafety** where relevant.
- **Digital and AI issues:** public posts are not consent; verbatim quotes can be traced; platform
  terms; AI used to code, transcribe or summarise (disclose it, validate it, and say where data go);
  synthetic participants are not human data; passive sensor and location data.
- **Jurisdiction:** a single approval does not cover every site or country.

## Panel option

If asked for a panel, write three short reviews, each from one point of view, and a chair's
summary that joins them.

- A participant advocate: what is unclear, burdensome or coercive, and whether withdrawal is real.
- A methods reviewer: whether the study is worth doing; poor science wastes participants' time.
- A regulatory reviewer: which rules appear to apply and what the IRB is likely to ask for. The
  answer is a list of questions for the institution, not a finding.

## Output

```
Ethics self-audit: <study label>   Date: <date>   Framework asked about: <as the person stated>
Prepared by the agent from the documents the person supplied. This is not an institutional review.

Mandatory preconditions: ...        (issue records)
Must-fix risks: ...
Recommended safeguards: ...
Monitoring needs: ...
Questions for the institution: ...  (the determinations the IRB or office makes)

Readiness note: ready to submit / revise first (list) / needs institutional input first (list)
The institution's IRB or human research protection office decides whether this study needs review,
what kind, and whether it is approved.
```

Never write "Approve", "Exempt", "Not human subjects research" or "Decline" as a decision. A
readiness note is advice about the draft.

## Pre-submission self-audit

Before the person submits, run this short list over the package and report each as yes, no or
unknown:

1. Does the protocol state the aims, population, procedures, risks and protections in enough detail
   for a reviewer to judge them?
2. Does the consent open with the key information and cover every required element?
3. Do the consent, recruitment text, data plan and protocol agree with one another?
4. Are waivers or alterations that are requested named, with the reasons given?
5. Are special populations identified with their added safeguards?
6. Does the data plan say who sees identifiable data, where it lives, and how it is destroyed?
7. Are sharing and future-use statements the same in the consent and the data plan?
8. Is every determination left to the institution, not asserted in the text?
9. Are funding, sponsor and conflict disclosures complete?
10. Are registration and reporting duties identified for the person to confirm?

## Clinical trial protocols

For an interventional trial, the protocol itself is `clinical-trial-protocol-drafting`'s work. This
mode reviews the ethics, consent and data sections an IRB reads, and nothing else about the trial.

## Related documentation

- `consent-and-assent.md`
- `protocol-completeness.md`
- `determination-questions.md`
