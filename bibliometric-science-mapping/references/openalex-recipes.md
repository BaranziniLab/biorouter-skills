# OpenAlex recipes

OpenAlex is a free, open catalogue of works, authors, sources, institutions, topics, publishers and
funders, reached through a REST API at `https://api.openalex.org`. These recipes use the API
directly, which needs no installation. The patterns were adapted from shiquda's OpenAlex skill
(MIT) and rewritten as plain API calls; that skill drives a separate command-line program, which
this skill does not install or run.

Limits, keys, paging sizes and field names change. Before a large pull, read the current OpenAlex
documentation (help.openalex.org) for the allowed page size, the daily budget, whether an API key
is advised, and how to identify yourself politely. Never write a key into a URL you show the
person or into a saved file; read it from an environment variable.

## Identifiers

- Entity ids start with a letter: `W` works, `A` authors, `S` sources, `I` institutions,
  `T` topics, `P` publishers, `F` funders. Filter by id, not by display name.
- A single entity can be fetched by DOI, ORCID, ROR or ISSN as well as by its OpenAlex id.
- In a **filter** write ORCID and ROR as the bare value or the full URL form the documentation
  shows for that filter, and test with one known record first. A filter that matches nothing
  returns an empty result, not an error, so an empty result proves nothing until a known case works.

## Core patterns

Search and filter works (the filter list is comma-separated, `:` separates field and value):

```
GET /works?search=gut%20microbiome&filter=publication_year:2015-2024,type:article
```

Count by group (returns buckets in `group_by`, each with `key`, `key_display_name`, `count`):

```
GET /works?filter=publication_year:2015-2024,topics.id:T12345&group_by=publication_year
GET /works?filter=topics.id:T12345&group_by=authorships.institutions.country_code
GET /works?filter=topics.id:T12345&group_by=type
```

Group counts are the cheapest way to get a field's yearly output, its country mix or its
open-access share without downloading records. A grouped result lists at most one page of buckets;
check `meta` for how many exist and page through them if the documentation says to.

Whole-database yearly totals (the denominator for growth figures):

```
GET /works?filter=publication_year:2000-2024&group_by=publication_year
```

Use the same filters on both numerator and denominator (document type, language, open access) or
the share is meaningless.

Citation links:

```
GET /works?filter=cites:W2741809807          # works that cite this one
GET /works/W2741809807                       # the work; its referenced_works lists the works it cites
```

Authors and institutions:

```
GET /works?filter=authorships.author.orcid:0000-0002-3141-5845
GET /works?filter=authorships.institutions.ror:https://ror.org/XXXXXXXXX
GET /authors?search=name       # then confirm by ORCID and by reading the works; do not trust a name
```

Fewer fields, smaller replies:

```
GET /works?filter=...&select=id,doi,title,publication_year,cited_by_count,referenced_works
```

`select` takes top-level fields only. Abstracts come as an inverted index, which is a map of word to
positions; rebuild the text only if the analysis needs it.

Paging: use cursor paging for anything past the first few thousand records (`cursor=*`, then the
`next_cursor` from `meta`), and stop on an empty page. Do not loop without a cap; set a maximum
number of requests and a pause between them, and stop on any error or rate-limit reply.

## Citation-network pulls

1. Pick seed works by id after confirming each by title and year.
2. Fetch each seed with `select=id,referenced_works,cited_by_count`.
3. Fetch citing works for each seed with the `cites:` filter, capped by `per-page` and a maximum
   count. Record that the cap was applied.
4. Build edges as pairs (citing, cited). Restrict to works inside your set when you want local
   citations, and say whether references outside the set were dropped.
5. Do not go more than two steps out from the seeds without a size limit: a citation network
   grows by a large factor each step.

## Quality notes for OpenAlex data

- Topic and field labels are assigned by a model and can be wrong for a single paper; use them for
  aggregates and read a sample.
- Author and institution links come from matching affiliations and can merge or split people.
  See `disambiguation.md`.
- Check `is_retracted` on the works you name, and note that other fields may be missing for old or
  newly added records.
- The same paper can appear as a preprint and as an article, each its own work or linked as versions.
  Look at how the data you pulled treats them.
- Citation counts differ from Web of Science and Scopus and are never interchangeable with them.

## Related documentation

- `data-sources-and-coverage.md`, `disambiguation.md`
