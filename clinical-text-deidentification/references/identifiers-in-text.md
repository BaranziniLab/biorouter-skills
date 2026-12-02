# The 18 Safe Harbor identifiers, in free text

> **What this is.** For each of the 18 identifiers of the HIPAA Safe Harbor rule (45 CFR 164.514(b)(2)), what this skill does with it in free text, and what it leaves to the person.
> **Status:** Current, for version 1.0.0. This skill does not make a determination under the rule; Safe Harbor also requires that the institution has no actual knowledge that what remains could identify someone.
> **Audience:** the person using the skill.

| # | Identifier | In free text |
|---|---|---|
| 1 | Names | Found after a title, label or relationship word, beside another name word, from the English name lists, and from the terms file. Bare names outside the lists are missed. |
| 2 | Geographic units smaller than a state | Street addresses, post office boxes, ZIP codes and about 225 cities are replaced. A place the lists lack, a neighbourhood and a landmark are not. |
| 3 | Dates (except year) and ages over 89 | Dates in many forms are replaced whole, so the year goes too. Ages over 89 are replaced. A date written in words with no month name is not. |
| 4 | Telephone numbers | Replaced. |
| 5 | Fax numbers | Replaced when written as a telephone number or labelled. |
| 6 | Email addresses | Replaced. |
| 7 | Social Security numbers | Replaced. |
| 8 | Medical record numbers | Replaced after a label (`MRN`), and seven or eight digit numbers written alone. |
| 9 | Health plan beneficiary numbers | Replaced after a label. |
| 10 | Account numbers | Replaced after a label. |
| 11 | Certificate and licence numbers | Replaced after a label. |
| 12 | Vehicle identifiers, plates | Replaced after a label. |
| 13 | Device identifiers and serial numbers | Replaced after a label. |
| 14 | Web addresses | Replaced. |
| 15 | IP addresses | Replaced. |
| 16 | Biometric identifiers | Labelled mentions are replaced; the skill cannot see a fingerprint or voiceprint. |
| 17 | Full-face photographs and comparable images | Out of scope: the skill reads text only. |
| 18 | Any other unique identifying number, characteristic or code | Labelled codes are replaced. A characteristic with no shape (a rare job, a single event) is not found: the person reads for it. |

Employers, schools and a person's relatives are not among the 18 but are named in the rule's reading of identifiers of the individual or of relatives, employers or household members, so the skill treats them as names.
