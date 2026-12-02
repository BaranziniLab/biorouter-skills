# Search mode

Find the papers, in a way someone else could rerun. Read the rules in `SKILL.md` first.

## 1. Choose the purpose

| Purpose | What a good result looks like |
|---|---|
| Orientation to a new area | Two or three recent reviews, the five or so papers they all cite, and the vocabulary the field uses |
| Targeted data or method hunt | The papers that report the specific measurement, dataset or protocol, with the details in hand |
| Related work for a manuscript | The closest work, the foundational work, and the work that disagrees |
| Current awareness | What is new since a stated date; hand the queries to Monitor mode |
| Hand-off to a protocol-driven review | A tested query set, a seed set and a log; the protocol itself belongs to `systematic-review-prisma` |

## 2. Write the question and the seed set

Put the question in the person's words. List any **seed papers** they already know are relevant (three to ten is plenty): these are the sensitivity test in step 5. Note terms the person uses that differ from the field's vocabulary.

## 3. Build concept blocks

Split the question into two to four concepts (for biomedical questions PICO is a good frame: population, intervention or exposure, comparator, outcome; use only the blocks the question has). For each concept:

1. List the **controlled terms** for each database that has them (see [vocabularies](vocabularies.md)): MeSH for PubMed, Emtree for Embase, the APA Thesaurus for PsycINFO, ERIC descriptors for education. Choose explosion deliberately.
2. List **free-text terms**: synonyms, spelling variants, abbreviations, older names, and for genes and drugs the aliases and identifiers (symbol, former symbols, protein name, brand and generic names).
3. Join the terms inside a block with OR, then join the blocks with AND. Use parentheses everywhere; databases differ in operator precedence.
4. Search title and abstract for the free-text terms, so records not yet indexed are found.
5. Add a filter (years, language, study type) only when the person asked for it, and log it.

Test each block alone and look at the first twenty hits. If more than a fifth of them are off topic because a term collides with another meaning (an acronym, a gene symbol that is also a word), add a context term or an exclusion for that term.

Show the plan to the person first when the chat is private (rule 3), and in any case state it in one line before searching: the blocks, the sources and why.

## 4. Choose sources by discipline

Start from the person's own library, then the sources for the field. [source-routes.md](source-routes.md) says what each source is good for and how it fails.

| Field | Start with | Add |
|---|---|---|
| Biomedicine, clinical | PubMed through BioMCPAgent or LiteratureAgent | Europe PMC (also covers preprints and some full text), ClinicalTrials.gov for trials, Semantic Scholar for citation links |
| Biology outside medicine | Europe PMC and OpenAlex | PubMed returns little for ecology or plant science |
| Computing, statistics, physics | arXiv, OpenAlex | Semantic Scholar |
| Social science, economics | OpenAlex, Crossref | NBER, SSRN and RePEc are named to the person if no extension reaches them |
| Funding and projects | NIH RePORTER if a route exists | Otherwise name it to the person |
| Patents | See `patent-drafting` | Lens, a person-run search |

Run the **core pair** on every biomedical search (PubMed and one broad index such as OpenAlex or Europe PMC): each misses papers the other holds. When PubMed returns zero for a query that should have hits, retry the same concepts in Europe PMC before concluding anything. A domain source that returns nothing (arXiv on a purely clinical topic) is normal.

Preprints: search them on purpose for current work, and flag each one (see step 8).

## 5. Check the search against the seed papers

Run the final strategy and see how many of the seed papers it returns. A missed seed is a bug in the strategy, not bad luck: read the missed paper's title, abstract and indexing, find the term the strategy lacks, and add it. Repeat until all seeds return or the remaining misses are explained (not indexed, wrong database). Then take a random sample of twenty hits and mark relevant or not; report the rough precision. If it is under about one in ten, tighten the blocks; if recall of the seeds is below all of them, loosen.

## 6. Follow the citations

For each paper the person or the screen marks as clearly relevant:

- **Backward**: its reference list. **Forward**: the papers that cite it (OpenAlex, Semantic Scholar, Europe PMC or OpenCitations through the extensions).
- Screen the neighbours by title and abstract before queueing them. Do not chain from a paper that scored as marginal.
- **Depth limit**: two steps from a seed by default. **Saturation stop**: stop a chain when a full pass adds no new relevant paper, or when more than nine in ten of the relevant hits are already in the ledger. A hundred-paper queue is a prompt to ask the person, not to continue.
- Mark every record with how it was found (query, backward from X, forward from X), so a reader can see which route gave which paper.

## 7. Get the full text the legal way

For each paper that carries a claim or a number, in this order (details in [source-routes.md](source-routes.md)):

1. The person's own library or local PDF.
2. PubMed Central or Europe PMC open access full text.
3. An open copy found through Unpaywall or the OpenAlex locations: the publisher's open version, a repository or author copy, or a preprint.
4. A preprint server version, marked as a preprint, with a note if a published version exists.
5. Otherwise the abstract only, stated, or ask the person for the PDF.

Record the **version** (preprint, accepted, published) and the **licence** of each copy you read. Never use a shadow library or any route that skirts a paywall. Confirm a full-text response actually has a body: some services return a well-formed record with no article text and a success status.

## 8. Keep the ledger and the log

Use `scripts/lit_ledger.py`:

```bash
python3 -I "$SKILL_DIR/scripts/lit_ledger.py" log search-log.jsonl --query "<query as run>" --source pubmed --date 2026-12-02 --hits 214
echo '{"title": "...", "year": 2021, "doi": "10.xxxx/...", "status": "kept", "source": "pubmed"}' | python3 -I "$SKILL_DIR/scripts/lit_ledger.py" add ledger.jsonl
```

- **Log every query** with its source, date and hit count, including the ones that found nothing.
- **Deduplicate** in this order: DOI, PMID, then exact normalized title. Punctuation and case are ignored for title comparison, but fuzzy title similarity is not enough to discard a record because distinct studies can have near-identical titles. The ledger reports which rule matched; inspect title matches before trusting them.
- **Keep the rejects** with a one-line reason, so a rejected paper is not read again and the screen can be explained.
- Screen with a short rubric written before reading: topical match (0 to 3: explicit, adjacent, tangential, irrelevant), whether it reports the data or method the purpose needs, and the source type (peer-reviewed, preprint, review, guideline, dataset). Write the rubric into the log. Judge from the abstract at least; judge a paper you cannot read by its title alone and say so.

## 9. Recency

When the request is recency-led, say what share of references fall in the person's window and check it:

```bash
python3 -I "$SKILL_DIR/scripts/check_bibliography_recency.py" refs.bib --profile recency-led --start-year 2025 --end-year 2026 --current-year 2026 --current-month 12
```

The check exists because the habit is to reach for the famous papers the model already knows, all a few years old. Under a recency-led profile an all-old list is the failure. Under a timeline-spanning request (history, foundations) the older canon is the point; use the `timeline-spanning` profile and say why. These shares are coverage checks, not date rules: a foundational method or the original dataset stays in whatever its age.

## 10. Write the result

Return a table the person can use and the files behind it:

| Source | Identifier | Type | Why relevant | Supports which claim |
|---|---|---|---|---|

Plus: the question and window, the concept blocks, the sources searched with dates, the seed check result, counts at each step (found, duplicates, screened out, kept), what could not be read in full, and the gaps. Verify the kept list (rule 5) before it leaves the run, and write a `.bib` only through `scripts/write_bibtex.py` from the verified records:

```bash
python3 -I "$SKILL_DIR/scripts/write_bibtex.py" kept.json refs.bib
```

The writer refuses a `@preamble`, `@string` or `@comment` entry, refuses TeX commands that read or write files or define macros, and writes nothing if any record is refused. Report the refusal to the person; do not edit the record to get it through.

## When search is not enough

- A reproducible review for publication needs a protocol and dual screening: hand the log, ledger and query set to `systematic-review-prisma`.
- A question that needs the whole picture (what is established, contested, missing) continues in Landscape mode.
- A question about one idea's novelty continues in Novelty mode.
