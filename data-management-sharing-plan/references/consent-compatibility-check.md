# Consent compatibility check

Purpose: flag sharing plans that the consent form, the IRB approval or an agreement may not support. This is a check of the plan against what the investigator tells you. It never decides what consent allows; the IRB and the institution decide.

## What you need from the person

Summaries or short quotations of the sharing and future-use language in the consent form (no names, no identifiers), the IRB status, any data use agreement or third-party licence, and the date the data or samples were collected. If the person cannot say what the consent says, the answer for every row below is "unknown" and the next step is to read the form with the IRB office.

## The check

For each dataset, fill one row.

| Dataset | Sharing planned | What the consent says | What the IRB or an agreement says | Result |
|---|---|---|---|---|
| | open repository / controlled access / on request / none | allows / limits / silent / unknown | | match / conflict / unknown |

Treat these as conflicts to raise, not as findings of fact:

- Open release is planned and the consent speaks only of use by the study team, or of sharing with qualified researchers under agreement.
- Public deposit of individual-level data is planned and nothing says the data were de-identified by a named method. Write "de-identification method not yet confirmed".
- Controlled-access sharing is planned for data from samples whose consent excludes future unspecified research or excludes commercial use.
- Genomic data from human participants are planned for a repository the consent does not name or describe, or consent is silent on broad sharing.
- Data collected under an older consent, or from a biobank or a collaborator, with its own terms.
- A data use agreement, a licence or a co-funder limits redistribution.
- Samples collected after the effective date of NIH's Genomic Data Sharing Policy and derived from de-identified material: NIH's page says informed consent is required for research use and sharing regardless of the Common Rule's definition of de-identified (see `nih-policy-facts.md`).
- Participants from another jurisdiction or an Indigenous or community group whose agreement sets terms of its own.
- Re-contact or re-consent would be needed, and nobody has planned it.

## What to do with each result

- Match: still list the source of the statement so the plan can be defended.
- Conflict: offer options for the investigator to take to the IRB, such as narrower access, controlled access instead of open, sharing derived or aggregate data only, re-consent, or a stated limitation in element 4 of the NIH plan, using the specific reason. Do not choose one.
- Unknown: list the exact question for the IRB or the data owner.

## Limits

NIH's examples of justifiable limits (consent that does not permit sharing, privacy risks that protections would not cover, law, agreements, data that cannot be digitised) and of reasons that are not justifiable (small data, little expected use, no repository found) are in `nih-policy-facts.md`. Use them to phrase element 4, never to argue a person into sharing what consent forbids.

## Hand-off

Send consent drafting, IRB submissions and data security plans to `human-subjects-research-protocols` when installed, and any participant-level table to `phi-deidentification`.
