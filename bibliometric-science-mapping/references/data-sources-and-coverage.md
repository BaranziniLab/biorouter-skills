# Data sources, coverage bias and merging exports

No bibliographic database is the literature. Each is a selection, made by someone for a purpose,
and the selection shapes every map built from it. Say which one you used and what it leaves out.

## Common sources

| Source | What it is | Strong for | Known limits |
|---|---|---|---|
| OpenAlex | Open catalogue of works, authors, sources, institutions, topics, funders | Breadth across fields, open access, free bulk access, citation links, identifiers | Records are assembled by algorithms; author and institution assignment contain errors; coverage and metadata quality vary by field and year; check its documentation for changes |
| Web of Science Core Collection | Curated index of selected journals, books and proceedings | Consistent indexing, cited references, long back runs (depending on subscription) | Selective; favours English-language, natural science and journals with long indexing histories; subscription limits what you can export |
| Scopus | Curated index of a wider journal set | Broader journal list than Web of Science in many fields, affiliation profiles | Selective; Scopus author profiles are algorithmic; subscription terms |
| PubMed and MEDLINE | Biomedical citation index with MeSH | Biomedical topics, controlled vocabulary, reproducible queries | Little citation data of its own; weak outside biomedicine; MeSH indexing lags for recent records |
| Dimensions, Crossref, Semantic Scholar | Other aggregators | Cross-checks, DOI metadata, some citation links | Each has its own selection and gaps; Crossref holds only what publishers deposit |

Terms and access rules change. Check the current documentation of a source before relying on a
number about it, and record the date you looked.

## Where coverage bias comes from

- **Language.** Indexes favour English. Maps of fields with strong national literatures (clinical
  guidelines, regional epidemiology, local-language social science) are distorted.
- **Document type.** Books, chapters, conference papers, preprints, datasets and software are
  covered unevenly. A field that publishes in conferences or books looks smaller in a
  journal index.
- **Discipline.** Biomedicine and natural sciences are better covered than the humanities and
  many social sciences. Comparing a field's share across disciplines compares coverage as much
  as activity.
- **Time.** Older records may lack abstracts, keywords, affiliations or references. A growth curve
  that starts when a database added fields is an indexing artefact.
- **Geography and institutions.** Journals from some regions are indexed later or not at all.
- **Keywords and references.** Author keywords are missing in some records; indexer keywords
  differ by database; reference lists are absent or unlinked in some. Measure the share of
  records with each field before building a map from it (`bibmap.py merge` reports it).
- **Reindexing.** A database changes. A query that gave 10,000 records last year can give a
  different number today. Save the export and the date.

## Checks before interpreting counts

1. Count how many records have a year, a DOI, abstracts, author keywords and references.
2. Compare the same query in a second source. Report the overlap, and read a sample of records
   found in only one.
3. Plot the yearly count of the whole database next to the topic count (see growth figures in the
   normalisation guide). A rise in both is not a rise in the topic.
4. Check the last year: it is usually incomplete, and citation counts for recent years have had
   no time to accrue.
5. Look at the document types in the set. Remove or separate editorials, corrections and retraction
   notices if the question is about research articles.

## Merging Web of Science and Scopus exports

The same paper appears in both with different field names, name formats and keyword styles. Merge
before counting, or counts are inflated and networks split.

1. **Export what the analysis needs**: title, authors, year, source, DOI, abstract, author
   keywords, cited references, citation count, record identifier. Export in the format the
   database offers for full records (Web of Science tab-delimited or plain text, Scopus CSV).
   Keep the original files unchanged.
2. **Match on DOI first.** Lowercase it and strip a leading `https://doi.org/` or `doi:`.
3. **For records with no DOI, match on normalised title plus year.** Lowercase, remove everything
   that is not a letter or digit. Records with the same title and year but different DOIs are
   often a preprint and its article, an erratum, or two parts of a series: keep them apart and
   count them.
4. **Review a sample of both kinds of match** by hand. Report how many records had neither a DOI
   nor a usable title.
5. **Choose, per field, which source wins** and write it down. A reasonable default: the larger
   citation counts stay in one column per database (`cited_by_wos`, `cited_by_scopus`), keywords come from the record that has them, and the
   source of every merged record is kept.
6. **Report the overlap**: duplicates removed within each database, records matched across databases, records in both, only in one, and the share of each missing key fields. Input minus within-database duplicates minus cross-database matches equals the merged count.
   The overlap is itself a coverage result.
7. **Do not merge citation counts as if they were additive.** Each database counts citations from
   its own universe. Use one source's counts in one analysis, or keep them in separate columns.
   `bibmap.py merge` writes separate columns and no combined count; `normcite --cites-column`
   takes one of them.

`scripts/bibmap.py merge` does steps 2 to 4 and the report in step 6 for Web of Science
tab-delimited and Scopus CSV exports. Cited-reference strings differ so much between the two
that merging them needs a purpose-built tool, and reference-based networks (co-citation,
coupling) are best built within one database or with OpenAlex.

## Related documentation

- `openalex-recipes.md`, `disambiguation.md`, `normalisation-and-clustering.md`
