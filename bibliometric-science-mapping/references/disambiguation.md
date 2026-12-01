# Author and institution disambiguation

Counting authors or institutions without disambiguation produces two opposite errors: one person
split across spellings (counted several times) and several people merged under one name (counted
once). Both change collaboration networks and productivity distributions.

## What to measure first

Before cleaning, report:

- the share of author entries that carry an ORCID;
- the share of affiliation entries that carry a ROR id or another institution id;
- the share of records with no affiliation at all;
- the number of distinct name strings and, after your cleaning, the number of distinct people.

## Authors

1. **Use identifiers where they exist.** An ORCID is a person's own identifier, but it is optional,
   often missing on older work, and sometimes attached to the wrong author name in a record. Treat
   it as strong evidence, not proof.
2. **Where there is none, do not merge on name alone.** Initials plus surname collide often,
   especially for common surnames and for names transliterated from other scripts. A surname plus
   first initial rule over-merges; a full-string match under-merges.
3. **Add context to a name match**: shared co-authors, same institution in a time window, same
   journal and topic. State the rule and its threshold, and test it on a sample you label by hand.
4. **Work at the right scale.** Use the algorithmic author ids of OpenAlex or Scopus only after
   reading a sample of profiles: split profiles and merged profiles both occur.
5. **Say what remains.** After cleaning, report the estimated error rate from the hand-labelled
   sample, and describe analyses at the level they can support (field-level counts tolerate more
   error than counts per person).
6. **Never use disambiguated author counts to rank individuals** (hard rule 1).

## Counting method

- **Full counting** gives each author or institution one count per paper. It inflates totals when
  a paper has many authors.
- **Fractional counting** gives each of n authors 1/n. It sums to the number of papers.
- Large collaborations (hundreds of authors) can dominate a network under full counting. Report
  both, or say which was used, and consider flagging papers over a size threshold.
- Corresponding-author country is a different quantity from whole-team country mix. Name which
  you used.

## Institutions

1. Prefer **ROR ids** (Research Organization Registry) where the record has them. Free-text
   affiliation strings contain departments, hospitals, abbreviations, other languages and
   typographical errors.
2. Check parent-child relations: a hospital, an institute and its university may each be a
   separate organisation, and the registry records some links between them. Decide whether to
   count at the level of the university system or the campus, and apply the same level
   to every institution.
3. Countries come from the institution record or the address; note when a country is missing for a
   large share and do not allocate the missing ones silently.
4. Mergers, renamings and splits change names over time. A time series by institution needs the
   state of the registry at each date, or a documented mapping.
5. Keep a table of every manual merge or split with the reason.

## Keywords as entities

Keywords need the same treatment: singular and plural, hyphens and spaces, spelling variants,
abbreviations and synonyms. A thesaurus is a two-column file, variant to canonical term, plus a
list of terms to drop (generic words, the search terms themselves). Rules:

- Normalise case and spacing first, then apply the thesaurus once. Do not chain mappings.
- Keep the thesaurus under version control and list it in the methods.
- Apply it before counting and before clustering. Compare the map with and without it; if the
  clusters change a lot, the thesaurus is carrying the result.
- Drop the terms used in the search query itself from a keyword map, since every record has them.
- Read the 50 most frequent terms and 50 random mid-frequency terms to find unmerged variants.

`scripts/bibmap.py cooccur --thesaurus thesaurus.csv --stop stoplist.txt` applies exactly this
(lowercase, collapse spaces, one mapping step, then drop stop terms).

## Related documentation

- `data-sources-and-coverage.md`, `normalisation-and-clustering.md`, `responsible-use-and-reporting.md`
