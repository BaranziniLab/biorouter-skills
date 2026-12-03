# OpenAlex and Semantic Scholar

Both build author records by software from publisher metadata. Neither is edited by this skill. Each makes mistakes the person can see and ask to have corrected: papers by a namesake, one person split over several records, a missing ORCID link, a stale institution.

OpenAlex text here is adapted for Biorouter from the openalex-guide of cyanheads/openalex-mcp-server (Apache-2.0, Casey Hand): changed, shortened and rewritten. The Semantic Scholar notes are original. See LICENSE-UPSTREAM.

## OpenAlex

Identifiers: authors `A` followed by digits, works `W`, institutions `I`. Counts such as `cited_by_count` are OpenAlex's own tallies; cite them as such.

Pin the person before listing works:

1. With an ORCID iD, skip the name. Look the author up by ORCID (the by-id route that takes `orcid:<iD>`), and list works with the `authorships.author.orcid` filter. A bare ORCID does not resolve through the name autocomplete.
2. With only a name, a search returns a short list and a common name has thousands of records, so the right person may be absent. Narrow by institution (last known, or any past affiliation) before choosing.
3. Matches include other forms of the name. Check the display name, then the last institution, the works count and the topics, and confirm on one paper the person says is theirs: their author id must be in that paper's author list. Read that paper by its own id (a single record lists all its authors; a list record keeps only the first 100, so a consortium paper can hide a person past the hundredth author).
4. A person can hold several author ids. When the person confirms them, combine them with OR in the works filter. Never add an unconfirmed namesake.

Useful for the change list: the ORCID shown on the author record (is it theirs, is it missing), the name variants it holds, the affiliations and years it lists, and the works attributed to an id that the person does not recognise.

Cautions:

- A group-by count of a multi-valued field (institutions, topics, funders) counts a work in every group it belongs to, so the groups can add up to more than the total. Use the total as the denominator.
- The current year is partial. Stop trends at the last full year or label the last point "to date".
- Single-record lookups are cheap and lists and searches use more budget; keep to what the task needs and select only the fields you will read.
- The extension holds any OpenAlex key. Never ask for one in the chat.
- To correct a record, the person uses OpenAlex's own author-curation channel as its help pages describe it. Give the specific items (the work ids to remove or add, the id to merge) and let them submit.

## Semantic Scholar

Identifiers: author id, paper id, and external ids including DOI, PMID and ORCID where known. An author record lists a name, aliases, affiliations, paper count, citation count and an h-index computed by Semantic Scholar from the papers it attached.

Pin the person the same way: start from a paper known to be theirs and read its author list, then take the author id attached to that paper. A name search returns many people and an h-index is not identity. Confirm on two papers when the name is common.

Cautions:

- The paper list can contain another person's papers and miss the person's own. Compare it with the ORCID works and the person's own list; a difference is a finding, not a verdict about which is right.
- Citation counts are Semantic Scholar's own. Its "influential" flag and its extracted citing sentences are model output; label them as that and do not quote a sentence as the citer's words without the open text.
- The public service is shared and rate limited. One call at a time, and stop at the first limit answer.
- The extension holds any key. Never ask for one in the chat.
- To correct or claim an author page, the person uses the page's own claim and correction options, signed in as themselves. Give them the list of papers to add or remove.

## Comparing the sources

For each confirmed work, record: DOI, title, year, and which of ORCID, OpenAlex, Semantic Scholar and the person's own list hold it. Run `dedup` on the combined list so one work appears once. Then:

| Finding | Meaning | Person's step |
|---|---|---|
| In their list, absent from ORCID | The record is incomplete | Add by DOI in their ORCID account |
| In OpenAlex or Semantic Scholar, not in their list | Possibly a namesake's paper, or one they forgot | They say yes or no for each |
| In ORCID but not in their list | Possibly a wrong deposit by an organisation | They keep or remove it |
| Same work twice in one source | A duplicate group | They merge or remove in that service |
| Preprint and article both present | Two versions of one work | Keep both, mark them as related |
