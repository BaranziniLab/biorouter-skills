# Determination questions to bring to the IRB

> **What this is.** A way to turn "do I need IRB review?" into facts, a criteria trace and a
> question list. It never reaches a determination.
> **Status:** Current as of 2026-12-01; citations in `sources.md`.
> **Audience:** the agent preparing a request for the institution's determination.

The three questions the Common Rule asks, in order, are whether the activity is **research**,
whether it involves **human subjects**, and, if so, whether it is **exempt** or needs IRB review at
some level. FDA-regulated work has its own scope (21 CFR 56.101) and HIPAA has its own routes
(45 CFR 164.512(i)). Each is a separate trace.

The output of every trace is one of three words per criterion (`appears met`, `appears not met`,
`unknown`), a list of unknown facts, and the pathway **institutional determination required**.
Do not turn the trace into a conclusion.

## 1. Facts to collect

Ask for these once, in a short batch, and mark each answer as stated by the person or unknown.

| Group | Facts |
|---|---|
| Activity | What is being done, why, and what will be done with the results (publication, presentation, quality improvement for the unit only, teaching, a grant deliverable) |
| Aim | Is it designed to produce knowledge meant to generalise beyond the setting |
| Source of data or specimens | Who or what they come from, whether living individuals, whether already collected, for what original purpose, and whether the researcher collects them |
| Contact | Whether the researcher interacts or intervenes with anyone, or only analyses existing records |
| Identifiability | Whether the researcher obtains, records or can link identifiers (names, record numbers, dates, codes with a key), and who holds any key |
| Population | Adults, children, prisoners, pregnant women, people who cannot consent, students or employees of the researcher, patients of the researcher, people in another country |
| Procedures | Surveys, interviews, observation, interventions, biospecimens, genomic data, recordings, devices, drugs, deception |
| Risk | Foreseeable physical, psychological, social, legal and economic harm, and harms of disclosure |
| Sponsor and regulation | Federal funder, FDA-regulated product or data intended for an FDA submission, industry sponsor, other regulator |
| Sites | One site or several, who the lead institution is, whether another IRB already reviews |
| Data protection | Who sees what, where it is stored, whether data leave the institution, whether data will be shared |

## 2. The criteria traces

Write each trace as a table with the criterion, its citation, the facts that bear on it, and the
three-word status.

### Research (45 CFR 46.102(l))

A systematic investigation, including research development, testing and evaluation, designed to
develop or contribute to generalizable knowledge. The same paragraph lists activities that
the definition says are not research, among them certain scholarly and journalistic activities,
public health surveillance, some criminal justice activities and some national security activities.
Trace the aim and the intended use of the results against both the definition and each listed
exclusion. A project that is "quality improvement" in name can still meet the definition; whether
it does is for the institution.

### Human subject (45 CFR 46.102(e))

A living individual about whom an investigator conducting research obtains information or
biospecimens through intervention or interaction and uses, studies or analyses them, or obtains,
uses, studies, analyses or generates identifiable private information or identifiable biospecimens.
Trace: living individuals or not; interaction or intervention or not; identifiable private
information or biospecimens or not. "Identifiable" turns on whether the identity is or may readily
be ascertained by the investigator or associated with the information. Say which identifiers or
keys the investigator holds and whether they can link them. Coded data with a key held elsewhere,
data sets reused under an agreement, and public data sets each raise a separate question for the
institution.

### Exemption (45 CFR 46.104)

Exemption categories sit in 46.104(d): (1) normal educational practices, (2) educational tests,
surveys, interviews and observation of public behaviour under stated conditions, (3) benign
behavioural interventions with adults under stated conditions, (4) secondary research uses
of identifiable information or biospecimens under stated conditions, (5) certain federal
demonstration projects, (6) taste and food quality evaluation, (7) storage or maintenance for
secondary research under broad consent, and (8) secondary research under broad consent. Some
categories need limited IRB review, and 46.104(b) limits what applies to research with
prisoners (not exempt except where prisoners are only incidentally included) and children (several
categories apply, some do not). For each category the person asks about, trace every condition
in the paragraph. Many institutions do not let investigators decide exemption themselves and many
have their own categories or checklists; ask which applies.

### FDA scope (21 CFR 56.101, 21 CFR 50)

If a drug, device, biologic or diagnostic is involved, or data are meant to support an FDA
submission, the FDA regulations may apply alongside or instead of part 46. List the product, the
intended use and the sponsor, and mark scope `unknown` unless the institution has said.

### HIPAA routes (45 CFR 164.508, 164.512(i))

If protected health information from a covered entity is used, list the route the person intends:
patient authorisation, an IRB or privacy board waiver or alteration of authorisation (the board
must find, among other things, no more than minimal privacy risk based on a plan to protect and
destroy identifiers and assurances against reuse, and that the research could not practicably be
done without the waiver or without the information), a review preparatory to research, research on
decedents' information, a limited data set under a data use agreement, or de-identified data. Trace
facts against each route and send the route to the privacy office or board.

### Special populations (45 CFR 46 subparts B, C and D; 21 CFR 50 subpart D)

If any group applies, list the subpart and what it adds (for children, the risk and benefit
categories and parental permission and assent; for prisoners, the permitted categories and extra
IRB duties; for pregnant women, fetuses and neonates, the conditions in 46.204 and 46.205). Do not
conclude that a category fits.

## 3. Output template

```
Determination request: <study label>
Institution and office: <as the person stated>
Prepared on: <date>. Prepared by the agent from facts stated by <person>.

Facts stated: ... (numbered)
Trace 1: research ... | criterion | facts | appears met / appears not met / unknown
Trace 2: human subject ...
Trace 3: exemption categories asked about ...
Other routes: FDA scope; HIPAA route; special populations
Unknown facts: 1. ... 2. ...
Questions for the institution: ...
Pathway: institutional determination required. The IRB or human research protection office
decides each of the questions above; nothing in this document is a determination.
```

If the person asks directly, "so is it exempt?", answer with the pathway: the traces show which
conditions appear met and which facts are missing, and the institution decides.

## 4. Where this institution publishes its own guidance

Ask the person which office and tool their institution uses (at UCSF, the Human Research
Protection Program and the Research Gateway IRB system, read on 2026-12-01; elsewhere another
name). Their own "do I need IRB review" page and exemption checklist take priority over the
summaries here.

## Related documentation

- `sources.md`
- `protocol-completeness.md`
