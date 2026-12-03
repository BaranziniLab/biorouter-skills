# Search, citation chaining, and source verification

Use [database_strategies.md](database_strategies.md) for current request syntax,
authentication, response shapes, and paging limits. Commands below are
illustrative discovery recipes, not executed searches or complete corpora.

## Supplementary web search

Parallel CLI 0.9.3 supports the flags below. Authenticate with `parallel-cli auth`
or `PARALLEL_API_KEY`; installation and authentication are described in the
[official CLI guide](https://docs.parallel.ai/integrations/cli). It is optional
for the review workflow and may incur provider charges.

```bash
mkdir -p sources
parallel-cli search "CRISPR sickle cell clinical studies" \
  -q 'CRISPR sickle cell clinical trial' --json --max-results 10 \
  --excerpt-max-chars-total 27000 \
  --include-domains 'pubmed.ncbi.nlm.nih.gov,biorxiv.org,medrxiv.org' \
  -o sources/scoping-web.json

parallel-cli extract 'https://arxiv.org/abs/1706.03762' \
  --full-content --json -o sources/paper-extract.json
```

`--max-results` is a cap on ranked returned hits, not the database total.
`--full-content` requests a fuller extraction; unavailable or truncated content
still requires retrieval from the original source. Save the URL, extraction
status, date, and exact text supporting each inference. Never report a title,
web excerpt, or machine summary as if the full paper was assessed.

## Citation chaining

- **Forward:** use Google Scholar Cited by or documented Semantic Scholar /
  OpenAlex citation queries. Search-engine queries such as "papers citing ..."
  are supplementary leads, not complete forward-citation exports.
- **Backward:** inspect reference lists of eligible reports and relevant reviews;
  retrieve candidate records and apply the same eligibility criteria.
- Track seed papers, tools, dates, retrieved counts, and screening decisions.
  Link preprint, journal, protocol, and follow-up reports to a study ID before
  synthesis. Citation-count thresholds and journal prestige are not eligibility
  rules; recent and negative studies must have an equal chance of inclusion.

## DOI checks and bibliographic identity

`scripts/verify_citations.py` was retired and is now a stub that prints the replacement. Check a
reference list with `claim-evidence-integrity`'s `verify_refs.py`, after approval to send the
public DOIs (CEI_DIR is that skill's directory):

```bash
python3 "$CEI_DIR/scripts/verify_refs.py" review.md --project-root . --ids-only
```

It resolves each DOI or PMID in Crossref, the doi.org handle registry, OpenAlex and PubMed,
compares the record's title and authors with the entry, and reads retraction and correction
notices. Registration alone does not establish identity: a registered DOI can belong to a
different paper. Transient errors and throttling are not proof of fabrication, and a failed
notice check means the status is unknown, not clear.

DOI extraction is heuristic: inspect ambiguous trailing punctuation and older suffixes with
parentheses. Citations without DOIs require manual verification. Check titles, authors, year,
version, correction and retraction notices, and that the source actually supports the cited
statement. Registered identifiers and accessible URLs do not establish those properties.

Sources: [Handle proxy API](https://www.handle.net/proxy_servlet.html),
[Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/).

## Rendering references

Use complete metadata in BibTeX/CSL JSON and a current, venue-appropriate CSL
file. See [citation_styles.md](citation_styles.md). With Pandoc, cite using
`[@citation_key]`; manually typed reference strings are not reformatted by
selecting a style.

```bash
# Requires your populated review.bib and local styles/apa.csl.
python scripts/generate_pdf.py review.md --bibliography review.bib \
  --csl styles/apa.csl --output review.pdf
```

No CSL files are bundled or downloaded automatically. A sibling `.bib` is
recognized; otherwise provide `--bibliography` or Pandoc bibliography metadata.
Omitting `--csl` uses Pandoc's default citation style. `--citation-style` remains
an alias for a local file/name (e.g. `apa` requires `apa.csl`).

Inspect the rendered PDF and all warnings, including unresolved keys. Match
in-text citations to the bibliography and manually verify formatting against
the destination journal's instructions. [Pandoc citation documentation](https://pandoc.org/MANUAL.html#citations).
