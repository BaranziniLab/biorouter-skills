# Data security plan and data-flow description

> **What this is.** A structure for describing how identifiable and coded participant data are
> protected, from collection to destruction.
> **Status:** Current as of 2026-12-01; citations in `sources.md`.
> **Audience:** the agent drafting or checking the data section of an IRB submission.

The institution's information security office and IRB set the required controls. This reference
organises what a submission needs to say. Do not claim that a control meets a requirement; name the
control and the office that confirms it.

## The data-flow table

Build one row per data set or movement, from the facts the person gives. Do not read the data to fill it.

| Column | What to record |
|---|---|
| Data set | A label, with what it holds in words (survey answers, interview audio, EHR extract, genotype files) |
| Identifiability | Direct identifiers, coded with a key, limited data set, de-identified (by Safe Harbor or expert determination, 45 CFR 164.514), or anonymous. Say how it was reached, not just the word |
| Source | Where it comes from and under what permission |
| Location | System, institution, country, and whether it is an approved environment for this data |
| Access | Roles who can see it, how access is granted and removed, logging |
| Transfer | To whom, by what channel, under what agreement (data use agreement, business associate agreement, sharing agreement) |
| Retention | How long and why, matched to consent, regulation and sponsor |
| Destruction | Method and who confirms it |

## Plan sections

1. **Data minimisation:** each item collected and why it is needed.
2. **Identifiers and linkage:** who holds the key, where, and who may link.
3. **Storage and access controls:** encryption at rest and in transit, authentication, role-based
   access, audit logs, approved storage only (the institution's list).
4. **Devices and fieldwork:** laptops, phones, recorders, paper records, backups and loss reporting.
5. **Transfer and sharing:** collaborators, vendors, cloud and transcription services, repositories,
   sponsors, with the agreement that covers each and the consent that allows it.
6. **De-identification and small cells:** the method, the expert if any, and the cell-size rule for
   tables. For tables, `phi-deidentification` produces a de-identified file under HIPAA Safe Harbor
   without the agent reading the raw data.
7. **Re-identification risk:** small samples, quasi-identifiers, linked data sets, free text,
   recordings, genomic data, and rare conditions. "Anonymous" needs the method behind it.
8. **Incident response:** whom to tell, how fast, per the institution's rules and any breach
   notification duties it has named.
9. **Retention and destruction.**
10. **Certificate of Confidentiality and legal protections:** NIH-funded research that meets
    the criteria receives a Certificate automatically (NIH policy of 2017-09-07); NIH also
    considers requests for research it does not fund that falls within its mission. The consent
    document should tell participants about the protection and its limits. Confirm with the
    institution whether the Certificate applies and what language it requires.
11. **Sharing plans:** genomic data and other data NIH expects to be shared carry their own consent
    and submission requirements; the data management and sharing plan is
    `data-management-sharing-plan`'s job. Check that what participants are told matches what the
    plan will do.
12. **Use of AI services:** if any step sends participant data or study documents to an AI service
    (transcription, coding, summarising, a chat assistant), record the service, where it runs, what
    data it receives, and the institution's approval. Absent that approval, do not use it for
    participant data, and say in the plan that it is not used. Local models and tools the
    institution runs for the purpose are a separate case the institution still approves.

## Special categories

Recordings, biometric and location data, genetic data (which implicates relatives who have not
consented), children's data, data from stigmatised or criminalised behaviour, and data from
other countries each carry added duties. List which apply and send them to the privacy and
security offices. Questions of GDPR, data residency and similar regimes are for the institution's
privacy or legal office.

## What the agent never does here

Never opens the data to check the plan against it. Never writes a statement that data are
"anonymous", "de-identified" or "secure" without the method and the confirming office. Never puts
participant-level data, keys or credentials into a document, a state file or the chat.

## Related documentation

- `consent-and-assent.md`
- `study-operations.md`
- `sources.md`
