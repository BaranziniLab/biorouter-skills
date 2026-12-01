# Protocol completeness

> **What this is.** Checklists for judging whether a protocol draft gives a reviewer what they need,
> with SPIRIT 2025 for trials and a lighter list for other designs.
> **Status:** Current as of 2026-12-01. Parts adapted from AIpoch's protocol-design skills (MIT);
> see `LICENSE-UPSTREAM`.
> **Audience:** the agent checking a draft protocol.

The check reports gaps. It does not say a protocol is adequate or approvable. Mark each item
`present`, `thin`, `missing` or `not applicable (reason)`, and for each gap state what the missing
text has to let a reviewer judge.

## Ask before drafting

Adapted from AIpoch's protocol-design skills: when the request is too loose to support specific
criteria, ask a short set of questions first and do not write a long protocol on assumptions. Ask
for: the condition or topic, the setting and data source, the design, the exposure or intervention,
the time anchor (when someone enters the study), and the main narrowing features (stage, age group,
care line, specimen availability, follow-up). If the person wants a provisional scaffold anyway,
label it provisional and mark every guess.

## Trials: SPIRIT 2025

SPIRIT 2025 (Chan et al., BMJ 2025;389:e081477) is a 34-item minimum checklist for the protocol of
a randomised trial, with a schedule-of-enrolment, interventions and assessments diagram. Compared
with SPIRIT 2013 it adds an open science section, more on harms and on describing interventions
and comparators, and an item on patient and public involvement. Use the published checklist and
its explanation document as the reference; they are the authors' and are not copied here. The
topics to walk a draft against are below. This grouping is a working summary: confirm the exact
grouping, wording and numbering in the published checklist before quoting an item.

1. Administrative information: title, registration, protocol version and amendment history, funding,
   roles and responsibilities, and committees.
2. Open science: registration, protocol and statistical analysis plan access, data sharing and
   disclosure of interests.
3. Introduction: rationale, benefits and harms, objectives, trial design.
4. Methods: participants, setting and eligibility; interventions and comparators with adherence
   and permitted care; outcomes; participant timeline; sample size; recruitment; allocation,
   concealment and blinding; data collection, management and quality; statistical methods; data
   monitoring; harms.
5. Ethics and dissemination: research ethics approval, protocol amendments, consent or assent,
   confidentiality, declaration of interests, access to data, ancillary and post-trial care,
   dissemination, and the patient and public involvement statement.

Report the checklist items against these topics, quoting the item numbers from the published
checklist the person has open. Drafting a trial protocol, the sample size, and the statistical
analysis plan belong to `clinical-trial-protocol-drafting` and `clinical-biostatistics`. This skill
looks at the ethics, consent, data and safety parts that an IRB reads.

## Other designs: the lighter list

For surveys, interviews, observational, chart review, registry and secondary-data studies:

| Item | What a reviewer must be able to judge |
|---|---|
| Question and aims | The question is specific and the aims follow from it |
| Why this population | The group is the right one for the question, not merely the easiest to reach |
| Eligibility | Inclusion and exclusion criteria are screenable, justified, and do not duplicate each other |
| Recruitment | Who approaches whom, with what words, through which channel, and what pressure may exist |
| Procedures | What each participant does, how long it takes, and what is audio or video recorded |
| Data sources and variables | Where each variable comes from and why it is needed (data minimisation) |
| Endpoints or outcomes | What is measured, when, and how |
| Risks and protections | Foreseeable harms of procedures and of disclosure, and the steps that reduce them |
| Consent plan | Who consents, when, how, in what language, and any waiver or alteration requested with reasons |
| Data handling | Identifiers, coding, storage, access, transfer, retention and destruction |
| Analysis | The methods in outline and who sees identifiable data |
| Oversight | Who monitors, how problems are reported, and who stops the study |
| Sharing and publication | What may be shared, in what form, and what participants were told |

## Eligibility, outcomes and adjustment variables stay apart

Adapted from AIpoch's inclusion-exclusion and endpoint skills, rewritten in the skill's own words.
Three confusions cause most protocol rework:

- **Eligibility describes who may enter, at the time they enter.** Anything that happens after
  entry (a complication, a response, follow-up that is incomplete) is an outcome or a censoring
  event, not an eligibility rule.
- **An outcome is something measured after entry, with a definition, a time window and a way to
  capture it.** A hope ("improve quality of life") is not an endpoint until the instrument, the
  timing and the data source are named.
- **Adjustment variables describe confounding, not entry.** A variable used to adjust an analysis
  does not belong in the eligibility list unless it also decides who may enter.

Check each criterion for these problems: vague wording ("severe", "recent"), a time anchor
that is missing, criteria that cannot be verified from the planned source (for example a
chart-review study that requires a test the chart seldom holds), contradictions between
inclusion and exclusion, redundant exclusions, and over-restriction that has no stated reason.
For endpoints, check surrogate choices, time-horizon mismatch, composite endpoints whose
components differ in importance, and how events will be ascertained and who adjudicates them.

## Secondary data and records

Ask what the data were collected for, what consent covered, who owns the data, whether linkage to
other data creates identifiability, and whether a data use agreement limits reuse. Whether the
project involves human subjects at all is a determination for the institution (see
`determination-questions.md`). For observational comparisons of treatments using records, the
design questions belong to `target-trial-emulation` when it is installed.

## Related documentation

- `consent-and-assent.md`
- `data-security-plan.md`
- `sources.md`
