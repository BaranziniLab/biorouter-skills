# Identity gates

Use these before any list is called "the person's". They apply to every source. Adapted for Biorouter from the orcid-guide of cyanheads/orcid-mcp-server (Apache-2.0, Casey Hand), the openalex-guide of cyanheads/openalex-mcp-server (Apache-2.0, Casey Hand) and the RePORTER method of ToolUniverse (Apache-2.0, the ToolUniverse team); changed, rewritten and extended for own-profile work. See LICENSE-UPSTREAM.

## The gates

1. **The person confirms the record.** The skill never decides whose record it is. Ask for an iD or for a name plus one work or award they know is theirs. Say what you found for each candidate and wait for a yes.
2. **Check the iD before using it.** An ORCID iD is four groups of four, the last character a check digit that may be `X`. Run `python3 scripts/profile_tools.py orcid-check <iD>`. A bad iD is a typing error, not a person. Never build a path from text that fails this check.
3. **Use the iD the registry answers with.** A merged iD is served from its primary record and the answer names the primary. Carry the primary in every later call and treat both as one person. Some bulk routes do not redirect a merged iD and answer empty or not found, so an empty answer for an old iD is unconfirmed until the primary is read.
4. **A name match is not identity.** Common names have many matches. Confirm with at least one of: a DOI or PMID the record itself links to the person, an institution that overlaps, or works the person already named. When the registry says more people matched than it returned, the person may be missing from the list: add an anchor or an institution rather than paging.
5. **Show the evidence every time a candidate is named.** Anchor, institution, shared works, and who asserted each. Never name a person's authorship or post on a name alone.
6. **Weigh who asserted each item.** A self-asserted item is the person's word. An item an organisation deposited (a publisher, an employer, a funder) is outside evidence, but a record an organisation created through the API stays unclaimed until the person takes control of it, so its contents are that organisation's claims. If the trust signals are not read, say the record is unverified.
7. **Affiliations cover past and present.** An affiliation with no end date is open-ended as deposited, not proof of a current post.
8. **Confirm a grant-number hit.** A search matches the parts of a number as a phrase. Check that the exact award number is on the item, and remember that several people list one award.
9. **Take the DOI whose relationship is `self`.** Identifiers marked `part-of` name the container (a journal ISSN, a book ISBN), not the work.
10. **A work's detail is one source's version.** Empty contributors does not mean a sole author. Take a missing abstract or byline from Crossref or PubMed by DOI or PMID.
11. **Fetch only what the task needs.** Large-collaboration records are big. Ask for the works or the sections you will use, not a whole record by reflex.
12. **Amounts are deposited text.** Do not convert, round or sum across currencies.
13. **Do not copy public emails.** They appear in some registry answers. Leave them out of notes and outputs, and never use them to write to anyone.

## Identity grades

Say which grade each link holds and do not promote a link past what its evidence shows.

| Grade | Meaning | Example |
|---|---|---|
| X1 exact | A stable identifier joins two sources and the person has confirmed it | The exact NIH project number is on the person's ORCID funding item, or a PMID on their ORCID works that RePORTER's publication search links to the same core project number |
| X2 resolved | Name, organisation and years agree, with corroborating fields, but no shared identifier | A RePORTER profile whose organisations and years match the person's ORCID employments |
| X3 candidate | A similar name or topic only | A surname match |

An X1 link is created only from a shared identifier plus the person's confirmation in this chat. An X2 or X3 link is reported as a candidate and never attributes anything.

## Duplicates, splits and merges

- Records of one work from two sources share a DOI. When a DOI is missing, `dedup` treats two records as the same work when the first author's surname is equal and the title tokens overlap at a Jaccard of 0.90 or more. Show the person each group; do not delete anything on that rule alone. A record with no DOI never links two works that carry different DOIs: a preprint and its article stay two groups even when a DOI-less record matches both.
- A preprint and its article are two works in most registries, each with its own citations. List them as related versions. Do not add their counts.
- A person can hold several author records in one service (a split profile) or share one with a namesake (a merged profile). Say which, with the works that show it. Do not add an unconfirmed namesake's works to the person's list.
