# openFDA access: tools, endpoint map and query discipline

> **What this is.** How to reach openFDA records through the BioMCP extension, which endpoint answers which question, and the search-syntax traps that give a silently wrong answer.
> **Status:** Current.
> **Audience:** an agent using the drug-safety-pharmacovigilance skill.

## The route

The BioMCP extension builds the openFDA requests itself. Use its typed tools first.

| Question | BioMCP call (a read-only tool call, not a shell command) |
|---|---|
| FAERS reports for a drug | `search` with entity `adverse-event` and the drug; `serious` narrows to serious reports; `reaction` narrows to a reaction term |
| Which reactions are reported most for a drug, over all matching reports | the count mode of the same search (`count` set to reaction), or the drug helper `drug adverse-events <name>` |
| One report | `get` with entity `adverse-event` and the report id |
| Recalls | `search` adverse-event with type `recall`, optionally a classification |
| Device events | the same with type `device` |
| Label text, boxed warning | `get` with entity `drug`, the name and section `label` |
| Shortage | `get` drug, section `shortage` |
| Approvals and the application record | `get` drug, section `approvals`, or `regulatory` |

Option and section names are the extension's own and can change between versions. When a call is refused as unknown, read the tool's own description before guessing a spelling, and do not fall back to a shell. When the typed tools cannot express a question, the extension's `biomcp` tool takes one read-only command; it refuses mutations, downloads and self-update.

What the tools cannot do, say so and stop: take a raw openFDA search string, return every record for a large drug, or return the whole table of drug and reaction pairs. A count of reports with a drug and a reaction needs a search that carries both filters; if the tool will not return a total for it, the table cannot be completed (see `disproportionality.md`).

Check the tool's count mode and summary wording for what the percentage is a share of. A search page lists a sample of the matching reports, so a share computed from it is a share of that page and not of all matching reports. The drug helper's share is of all matching reports. Write down which one you used.

## Keys and limits

`OPENFDA_API_KEY` is set in the extension's settings and stays in the secret store. openFDA documents about 240 requests a minute either way, and about 1,000 requests a day without a key against about 120,000 with one; check the current figures on its authentication page, because they are the source's to change. A multi-reaction review can use a keyless day quickly.

## Endpoint map (for reading a query a person pastes)

| Area | Endpoint | What it holds |
|---|---|---|
| Drug | `drug/event` | FAERS adverse event reports |
| Drug | `drug/label` | structured product labels |
| Drug | `drug/ndc` | the NDC directory, marketed products only |
| Drug | `drug/enforcement` | recall enforcement reports |
| Drug | `drug/drugsfda` | approvals and application history |
| Drug | `drug/shortages` | shortage records |
| Device | `device/event`, `device/recall`, `device/510k`, `device/pma`, `device/classification`, `device/udi`, `device/enforcement` | device events, recalls, clearances and approvals |
| Food | `food/event`, `food/enforcement` | food and supplement events, recalls |
| Other | `other/substance`, `other/unii`, `other/nsde` | substance identity |
| Veterinary | `animalandveterinary/event` | animal drug events |
| Transparency | `transparency/crl` | complete response letters |

This map is a reading aid. The extension reaches only part of it; a question about an endpoint it does not reach is answered "not available through the tools".

## Query discipline

These are properties of openFDA's search syntax. They matter when you judge a query someone else wrote, explain a surprising count, or check what a tool did.

1. **A hyphen means NOT.** Unquoted, an invented code such as `11111-222` is read as `11111` without `222`. Put every hyphenated NDC and any other identifier with a hyphen in quotes: `product_ndc:"11111-222"`.
2. **`.exact` matches whole phrases.** Without it a multi-word value is split into words and a search returns noisy partial matches. A count needs `.exact` too, or it counts words (`patient.reaction.reactionmeddrapt.exact`). A brand written with a suffix ("TYLENOL Extra Strength") fails an exact search for "TYLENOL"; search without `.exact` to list the variants, then use the full name.
3. **Dates are `YYYYMMDD`**, and a range is `[20240101+TO+20241231]`. ISO dates with hyphens, slashes or month names cause an error. Say which date field: the received date of a report is not the event date or the date the report was last updated.
4. **Spaces and operators.** `+` stands for a space; `+AND+` requires both terms; a bare space between two terms means either.
5. **Marketed products only in `drug/ndc`.** A valid NDC for a discontinued product returns nothing there. Look in `drug/label` with the NDC in quotes, and take the brand, the ingredients and the labeler from the label text itself, because the harmonised `openfda` block can be empty for such a label.
6. **A harmonised name is not guaranteed.** The `openfda` block is added by a matching step and is missing from many older records. A search on a harmonised field silently skips records without it, so "no result" does not mean "no record". For events, search the reported product name as well and compare, and say which fields were used.
7. **Reaction terms are MedDRA preferred terms only.** The API gives the preferred term and no hierarchy (no system organ class or higher-level terms). MedDRA is licensed and is not in the open ontology services, so grouping reactions into a class is a separate, stated step, and the grouping is yours to declare, not the API's. Reaction terms are stored in capitals.
8. **Seriousness is two things.** `serious` is 1 for a serious report and 2 for not serious; the outcome flags (death, life threatening, hospitalisation and others) are per report, and a report with several reactions counts once. Count reports, not reactions, and say which one a figure is.
9. **Limits.** One request returns at most 1,000 records; skipping reaches only the first 25,000 or so, and a count returns at most 1,000 groups. A larger set has to be split by date window. A total reported by the source is the figure to use for "how many match", not the number of rows you were shown.
10. **Pharmacologic class** fields come in four kinds: established class, mechanism, chemical structure and physiologic effect. Say which one a class search used.

## Counting unit and duplicates

A FAERS record is a report, not a patient and not an exposure. A case can have several reports (manufacturer and direct reports, follow-up versions), and a report can list several drugs and several reactions without linking a reaction to one drug. Before counting, check the record's fields for a report id and version and for any duplicate flag, using the field list the source documents rather than a remembered name. If versions cannot be separated with the tools, say the counts may include them. A missing harmonised drug name is not evidence that a drug was absent.

## Related documentation

- `disproportionality.md`, `faers-caveats-and-design.md`, `labels-recalls-shortages.md`
- `untrusted-content.md`
