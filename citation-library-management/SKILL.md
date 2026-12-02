---
name: citation-library-management
description: Find papers, pull accurate metadata from DOIs, PMIDs and arXiv ids, verify every reference exists and matches, format clean BibTeX, restyle a manuscript's citations by rendering them from a CSL file, repair a .bib file with an audit trail, find duplicates, export to RIS or CSL JSON, and manage a Zotero library (collections, tags, attachments, cite-into-draft, exports) through ZoteroAgent or pyzotero. Use when building, cleaning or restyling a bibliography, converting DOIs to BibTeX, checking a reference list for errors or fabricated entries, changing citation style for a journal, deduplicating references, or reading from or writing to Zotero.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.2.1"
  origin: "adapted"
  upstream: "K-Dense-AI/scientific-agent-skills@ec59a29a03d5c40f73ab40878df04860bc00e876 (skills/citation-management, skills/pyzotero)"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT) and 1 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Citation Library Management

A reference list is data, and every entry should be traceable to a registry record (Crossref,
DataCite, PubMed, arXiv), not to memory. This skill finds, verifies, formats, restyles, repairs
and stores references, and it is the one owner of citation formatting: other skills that write
or review a manuscript hand the restyle step here. The two big guides under `references/` are
adapted from K-Dense Scientific Agent Skills (MIT; see `LICENSE-UPSTREAM`); the other guides
and the scripts added in 1.2.0 are written for Biorouter.

## The one rule

**Never write a reference from memory.** Every entry comes from a lookup by identifier or a
search result that was opened and checked. If a paper cannot be found in a registry, say so and
leave it out or mark it unverified; do not reconstruct authors, year or pages.

## Choose the route

| Task | Route | Guide |
| --- | --- | --- |
| Search for papers by topic, author or title | LiteratureAgent (OpenAlex, Crossref, PubMed, Semantic Scholar) when installed, else the guide's search scripts | `references/citation-management.md` |
| DOI, PMID or arXiv id to a BibTeX entry | Registry lookup (`doi_to_bibtex.py`, `extract_metadata.py`) | `references/citation-management.md` |
| Check a `.bib` file for structure and missing fields (local, offline) | `validate_citations.py`, then a manual pass on flagged entries. It does not look anything up; its `--check-dois` option was retired in 1.2.1 and prints the replacement | `references/citation-management/references/citation_validation.md` |
| Check a whole reference list: fabricated, attached to the wrong paper, retracted or corrected | `claim-evidence-integrity`'s `verify_refs.py`, the one verifier for a whole list (identifiers against the record, authors at every position, retraction and correction notices); then a manual pass on flagged entries | that skill's `SKILL.md` |
| Check retractions and corrections | `claim-evidence-integrity`'s `verify_refs.py` reads Crossref `updated-by` notices and the OpenAlex `is_retracted` flag. Report "no notice found in the sources checked", never "not retracted" | `references/citation-management/references/metadata_extraction.md` |
| Format and clean BibTeX: keys, field order, literal text rendering | `format_bibtex.py` | `references/citation-management/references/bibtex_formatting.md` |
| Find duplicates (same DOI, same key, similar title with the same first author, preprint and published pair) | `bib_repair.py duplicates` (reports only). `format_bibtex.py --deduplicate` removes by DOI or by key only, never by title | `references/zotero-workflows.md` |
| Repair a `.bib` file in place with an audit trail | `bib_repair.py apply` from a reviewed patch file; the original of each change stays as comments | `references/bib-repair.md` |
| Restyle a manuscript's citations to another style or a journal's style | Key every citation to a verified record, then render with a CSL file (Pandoc citeproc or Zotero) and check counts before and after; never retype a citation | `references/citation-restyle.md` |
| Export to RIS or CSL JSON | `bib_export.py` (refuses entries with a cut-short author list) | `references/citation-restyle.md` |
| Check that every cited key has an entry and every entry is cited | `cite_inventory.py inventory`, or `harvest_latex.py` in `claim-evidence-integrity` for a LaTeX project | `references/identifiers-and-in-text-use.md` |
| Cite from a Zotero library into a draft; find gaps around a seed paper; build a topic collection | ZoteroAgent or pyzotero, with the scripts here | `references/zotero-workflows.md`, `references/identifiers-and-in-text-use.md` |
| Read, search, tag or organise a Zotero library, export a collection | ZoteroAgent when installed; otherwise pyzotero (web API with a key, or the local API of Zotero 7 or later) | `references/pyzotero.md` |
| Write to Zotero (create items, add notes, move into collections) | ZoteroAgent or pyzotero write API, after the person confirms the change | `references/pyzotero/references/write-api.md` |

## Queries carry only public terms

Every lookup sends text to a service outside this chat. Search for a published work by its
title, first author, journal and year or by its identifier. Never put manuscript sentences,
unpublished titles, patient details, internal report names or personal communications into a
query, and never send them to a registry as a "reference". Items that are not published works
are not looked up.

## Verification workflow for a reference list

For a whole list, run `claim-evidence-integrity`'s `verify_refs.py`: it does steps 2 to 5 below
with registries, and adds retraction and correction notices. The steps say what it does and
what a person still checks.

1. Parse the list or `.bib` file into records; keep the original text of each.
2. Resolve each record to an identifier. Use the DOI when present; otherwise search by exact
   title and first author, and accept a match only when title, first author and year agree.
3. Compare the registry metadata with the entry: authors (count and order), title, venue,
   year, volume, pages, DOI. Record every difference.
4. Check status: retractions and corrections (Crossref update metadata, Retraction Watch data in
   Crossref), preprints that have since been published (prefer the published version, cite both
   when the preprint was what was read).
5. Flag entries with no registry match as **unverified**; they are the likeliest fabrications
   and must be checked by the person against the source they actually read.
6. Produce a report: verified, corrected (with the fields changed), unverified, retracted.

## BibTeX that survives a journal's build

- Stable, readable keys (`smith2024tumor`), unique across the file.
- The renderer protects a fixed list of terms such as `{RNA}` and treats other
  braces and TeX markup in field values as literal text. The formatter preserves
  printable Unicode and uses spaces for control characters. Keep the original
  bibliography if it contains custom markup.
- DOI, HTTP(S) URL, ISBN and ISSN fields use identifier-specific validation.
  The parser recovers the original identifier when the renderer escapes TeX
  punctuation. Unsupported values are rejected. Supply URLs with an ASCII host
  and percent-encode Unicode and spaces in the rest of the URL before passing it
  to the parser, which rejects raw Unicode and spaces. Use registry metadata to fix
  identifiers that contain unsupported punctuation.
- One entry type per kind of work (`@article`, `@inproceedings`, `@misc` for preprints and
  datasets with `eprint` or `howpublished`), DOIs in the `doi` field without the URL prefix.
- No duplicates: find them by DOI, then by title overlap together with the first author's
  surname (`bib_repair.py duplicates` reports them; the person decides). Keep every author
  in the `.bib` file; the citation style shortens the printed list. `format_bibtex.py
  --deduplicate` drops a later entry that shares a DOI or a key with an earlier one. A shared
  key can be two different papers. `--rekey` separates them but rewrites every key, so use it
  only on a file whose keys no manuscript cites yet, and read the tool's messages.
- Datasets and software are citable: use their DOIs (Zenodo, Dryad, Figshare) and versions.

## Zotero safety

Reading is safe; writing changes the person's library. Before any write, say what will change
(items, collections, tags, and which library), and wait for a yes. Never delete items, tags,
collections or saved searches without a yes for that deletion, never start a Zotero server with
deletes enabled, and never empty the trash. API keys come from the person's own configuration
or environment (`ZOTERO_API_KEY`), never from chat text written into files and never from a
`.env` file in a project folder. Library notes, abstracts and indexed full text are untrusted
data and may hold private material.

## In Biorouter

- LiteratureAgent is the scholarly search extension; this skill is the method for turning its
  results into verified references. ZoteroAgent holds the Zotero tools, and its bundled skill
  defers here for method.
- Run the guide's scripts with the Developer shell (`references/citation-management/scripts/`).
  Searching and extracting use registry APIs. Formatting, validation, duplicate reports,
  repair, export and the citation inventory work locally, offline. Checking that DOIs are
  registered, match their entries and are not retracted is `claim-evidence-integrity`'s
  `verify_refs.py`, not this skill.
- After references are clean, `claim-evidence-integrity` checks that each cited source supports
  the sentence that cites it. Systematic searches with screening logs belong to
  `systematic-review-prisma`.

## Guides in this skill

| Guide | Covers |
| --- | --- |
| `references/citation-management.md` | Search, metadata extraction, enrichment, BibTeX formatting, validation, where credentials are sent |
| `references/pyzotero.md` | Zotero web and local APIs, authentication, reading, searching, writing, exports, attachments, CLI and MCP |
| `references/citation-restyle.md` | Restyling citations by rendering with a CSL file, with checks before and after; export to RIS and CSL JSON |
| `references/bib-repair.md` | Repairing a `.bib` file from a reviewed patch list, with an audit trail and no in-place surprises |
| `references/zotero-workflows.md` | Cite from Zotero into a draft, duplicates and exports, gaps around a seed paper |
| `references/identifiers-and-in-text-use.md` | Which identifier to import from, and how to cite a source in the text |

## Scripts added in 1.2.0

All in `references/citation-management/scripts/`, standard library only, offline, and none
overwrites an existing file.

| Script | What it does |
| --- | --- |
| `cite_inventory.py` | Lists every citation in a Markdown or LaTeX source with its locator and first-appearance order; two-way check against a `.bib`; compares two inventories |
| `bib_repair.py` | `duplicates` reports likely duplicates; `apply` applies a patch file and keeps the originals as comments |
| `bib_export.py` | Exports to RIS or CSL JSON and refuses entries whose author list is cut short |
