# Data availability statements

Use these patterns as starting points for a journal's data availability statement. Replace every bracketed field with a verified fact or leave the brackets in place. Delete sentences that do not apply. The patterns, the weak-wording table and the minimal dataset test are adapted from Nature Skills' nature-data references and rewritten here; the journal's own instructions decide content, headings and placement.

## Before you draft

- Ask which journal and article type, and read the journal's current data policy page. Give its access date.
- List every dataset behind a result: generated here, reused from elsewhere, restricted, third-party. One route per dataset or family.
- Put code in the journal's code availability section when it has one. Mention code in the data statement only if it is bundled with the data.
- Never write an identifier you did not see in a public record. Never write a private reviewer link or token: write `[private reviewer link, tested by the authors in a signed-out browser]`.
- Never call data anonymous or de-identified unless the person has named the method and confirmed it was applied.

## Minimal dataset test

Could an independent reader inspect or reproduce the central findings from what is available? Include source data for the main figures, raw or reusable data according to the field, processed data used in the statistics and models, and third-party datasets with source, version, access date and terms. Representative metadata for restricted data can be public even when the records cannot.

## Routes

| Route | Use when | The statement must give |
|---|---|---|
| Public repository | Open sharing is allowed | repository, identifier, scope, licence if known |
| Controlled repository | Sensitive but discoverable | repository, record, who reviews requests, conditions |
| Within the paper | Small, fully shown | exact tables, figures or source data files |
| Reused public data | Existing data analysed | original source, identifier, version or access date |
| Third-party restricted | Owned or licensed by others | owner, why it is not public, how to ask, conditions |
| Justified request | No repository route is possible | reason, responsible body, eligibility, conditions, public metadata |
| Not applicable | No data generated or analysed | one-line reason |

## Patterns

Public repository, one dataset:

> The [raw, processed or source] data supporting the findings of this study are available in [repository] under [accession or DOI]. The record contains [contents].

Several datasets:

> Data generated in this study are available as follows: [family 1] in [repository] under [identifier]; [family 2] in [repository] under [identifier]; source data for [figures] in [file or location].

Reused public data:

> This study used public [data] from [source] under [identifier], [version or access date]. No new primary [data type] data were generated for this part of the analysis.

Controlled access, human or sensitive data:

> The [data type] data are not publicly available because [specific privacy, consent, legal or security reason]. A metadata record is available at [repository and record, if one exists]. Qualified researchers may request access through [named data access committee, institutional office or repository process] at [URL or contact]. Access requires [approval or agreement] and is reviewed under [policy].

Third-party or licensed data:

> The [data] were obtained from [provider] under licence and cannot be redistributed by the authors. Requests should go to [provider and route]. Shareable derived data are in [repository and identifier], subject to [terms].

Embargoed data (only where the repository supports it and the journal allows it):

> The [data] have been deposited in [repository] under [identifier] and are under embargo until [date or event]. Reviewers can reach them through [private reviewer link]. They will be public at [identifier] when the embargo ends.

Request-based access with a justified restriction:

> The [data] are not public because [specific reason]. Requests go to [institutional group or route] and are considered for [eligible purposes] subject to [approval or agreement]. [Public metadata or aggregate data] are at [location].

No data generated or analysed:

> No datasets were generated or analysed during this study. (A theory paper: "This work is theoretical and does not generate or analyse empirical datasets.")

## Weak wording to revise

| Weak wording | Why it fails | Stronger move |
|---|---|---|
| Data are available upon request. | No reason, route or eligibility. | Give the restriction reason, the responsible body, the conditions and public metadata. |
| Available from the corresponding author on reasonable request. | Depends on one person's email address. | Name an institutional or repository route and the review conditions. |
| Data will be uploaded after acceptance. | No record and no identifier now. | Deposit before submission or provide the reviewer route. |
| All data are in the manuscript. | Often untrue for figures and statistics. | Name the exact source data and supplementary files, and what is left out. |
| Data are proprietary. | Does not say who controls access. | Name the owner and the access route. |
| N/A | Journals usually want a reason. | State why no data were generated or analysed. |
| Data are anonymous. | Claims a protection with no method. | Name the de-identification method the person confirmed, or write "identifiable". |

## Questions to ask the authors

- Which result would fail if this dataset were unavailable?
- Is the route still valid if the corresponding author leaves?
- Can a reader tell what each identifier contains?
- Are the restrictions specific enough for an editor to judge?
- Are reused datasets cited as references and not only mentioned?

## Dataset citation pattern

Creator(s) (year). Dataset title, version [if it matters]. Repository. Identifier. Cite the identifier, not only the repository URL, and cite reused data in the reference list when it supports conclusions. The DataCite core fields are identifier, creator, title, publisher, publication year and resource type; check the current schema version at schema.datacite.org before you quote one.
