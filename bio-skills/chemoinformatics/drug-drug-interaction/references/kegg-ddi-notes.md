# KEGG DDI notes

Research use only. Checked 2026-12-01 against the KEGG API manual (page last updated June 17, 2026) and live responses for invented-looking ids.

## What KEGG's DDI set is

`/ddi/` searches the KEGG drug interaction database, where interactions designated contraindication (CI) and precaution (P) in Japanese drug labels are extracted, standardised to KEGG identifiers and annotated with a possible molecular mechanism where one is known. Only CI and P exist as codes in the manual. The set is a narrow slice of what is known about interactions, so a missing line proves nothing.

## Terms and etiquette

- The KEGG REST page states the API is made available only for academic use by academic users, and asks for no more than 3 calls per second, otherwise access is blocked. Non-academic users are pointed to KEGG's own non-academic-use guideline.
- Put KEGG as the source and the access date in every report.

## URL forms used

| Purpose | Form |
|---|---|
| Find candidate entries | `https://rest.kegg.jp/find/drug/<percent-encoded name>` |
| Read one entry | `https://rest.kegg.jp/get/<id>` (the NAME block lets the person confirm the match) |
| Interactions among a set | `https://rest.kegg.jp/ddi/<id>+<id>[+<id>...]` |

The `find` search is fuzzy: a query for one drug also returns salts and combination products. The `ddi` single-entry form lists all known interactions of one drug, which is why this skill uses the multi-entry form only.

## Response layout seen

Tab-separated lines: first id (with `dr:` prefix), second id, a code or comma-joined codes such as `CI,P`, then a mechanism column such as `unclassified` or `Target: ...`. Each interacting pair appeared once in each order. A set with nothing listed returned HTTP 404 with an empty body, and so did a made-up id, so a 404 cannot tell "nothing listed" from "unknown id". That is why every id must be confirmed against a KEGG entry before the query, and why a 404 with text in the body is treated as NOT_CHECKED. The layout is not described in the manual; if a future response differs, the script's parser fails closed and reports NOT_CHECKED.

## Why each rule exists

| Rule | Reason |
|---|---|
| Unresolved drug listed first, its pairs NOT_CHECKED | a drug that was never queried must not read as a drug without interactions |
| At least two confirmed drugs | with one id the query returns the drug's interactions with drugs nobody named |
| Exact `requested_ids` match | a response for another set says nothing about this one |
| Non-200, a 200 with an empty body, and unparseable bodies are NOT_CHECKED | a blocked, throttled or error response can look empty |
| Only CI and P are mapped | other codes are shown raw; a "caution" level is not a KEGG code |
| No score or probability | no published scheme is used here; structure similarity is not an interaction probability |
| Person confirms each match | the first fuzzy hit can be a salt, a mixture or a different drug |

## Sources for the next step

- FDA, Drug development and drug interactions: table of substrates, inhibitors and inducers (CYP enzymes and transporters), https://www.fda.gov/drugs/drug-interactions-labeling/drug-development-and-drug-interactions-table-substrates-inhibitors-and-inducers . Cite the access date when quoting it.
- The current US label of each drug, for the interaction section.
- A pharmacist or the prescriber, for any patient.
- KEGG API manual: https://www.kegg.jp/kegg/rest/keggapi.html ; KEGG REST terms: https://www.kegg.jp/kegg/rest/ .
