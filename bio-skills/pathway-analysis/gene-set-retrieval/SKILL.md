---
name: pathway-gene-set-retrieval
description: Find, fetch and record the gene sets used in an enrichment analysis, with a retrieval ledger that names each source, version, date, identifier type and size, and lists what was left out. Covers MSigDB collections, GO and Reactome and WikiPathways releases, species mapping and licences. Use before any enrichment so the gene-set library can be reproduced and defended.
license: Apache-2.0
tool_type: mixed
primary_tool: gseapy
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Gene-set retrieval and its ledger

An enrichment result is as reproducible as its gene sets. This component fixes how gene sets are chosen, fetched and written down, so a later reader can rebuild the same library or see why it differs.

## Version compatibility

This is a procedure, not a tool, and was written without running any retrieval. The sources named below are documented public resources; check each one's current download page and terms before use.

## The retrieval ledger

Keep one table, `gene_set_ledger.tsv`, next to the analysis, with one row per gene-set collection:

| Column | What it holds |
|---|---|
| `collection` | name as the source calls it (for example MSigDB Hallmark, GO Biological Process, Reactome) |
| `source_url` | the page or file the sets came from |
| `release` | the version or release number the source states, never "latest" |
| `retrieved_on` | the date the file was downloaded |
| `file_sha256` | the checksum of the downloaded file |
| `species_and_ids` | species and identifier type (symbols, Entrez, Ensembl) |
| `sets_before` and `sets_after` | the number of sets before and after size filtering |
| `size_limits` | the minimum and maximum set size applied |
| `mapping_loss` | genes that did not map to the analysis identifiers |
| `licence` | the terms of use of the collection |
| `excluded` | what was left out and why |

The ledger is part of the result; a Methods paragraph should be writable from it.

## Where gene sets come from

- **MSigDB** (Broad Institute): collections H (hallmark), C2 (curated, including Reactome and KEGG subsets), C5 (GO) and others, as `.gmt` files per release, with symbol and Entrez versions. The release number is in the file name. Check the licence: some collections, for example the KEGG subset, carry extra terms.
- **Gene Ontology**: gene annotation files and the ontology release; annotations are dated and evidence-coded. Decide whether to include electronic (IEA) annotations and say so. `database-access-go-annotations` retrieves them from QuickGO.
- **Reactome**: a gene-to-pathway mapping file per release (CC0 licence for the data at the time of writing; check). Pathways are hierarchical, so pick a level.
- **WikiPathways**: monthly GMT files per species, openly licensed (CC0); the date is the version.
- **KEGG**: a licence is needed for bulk use; do not mirror it. Use a licensed route or leave it out and say so.
- **Your own sets**: a list from a paper is a gene set only if the paper's selection rule is written down; keep the paper citation and the rule.

## Rules

1. Download once, store the file and the checksum, and analyse from the stored file. Do not call a live service from the analysis loop for gene sets.
2. Match species: a mouse analysis with human sets needs an ortholog mapping step; use one-to-one orthologs and count the genes lost.
3. Filter sets by size before testing (15 to 500 genes is a common range for GSEA; state yours), and list the number of sets tested. The multiple-testing correction runs over the sets you actually test.
4. Do not pick a collection after seeing results. List the collections before the analysis, or correct across all of them.
5. Keep gene-set files out of any public posting if the licence does not allow redistribution; share the ledger and the retrieval commands instead.

## Failure modes

- "Latest" as a version: the file changes under you.
- Symbol and Entrez versions of one collection mixed in one run.
- A set size filter applied after the correction instead of before.
- An annotation file with electronic annotations in a question that needs experimental evidence.
- A collection used beyond its licence.

## Related skills

- `pathway-python-enrichment`, `pathway-go-enrichment` and `pathway-gsea` consume the sets.
- `pathway-gene-set-interpretation` uses the same ledger when checking a claim about a gene set.
- `database-access-go-annotations` and `database-access-ontology-term-resolution` retrieve annotations and map terms.
- `comparative-genomics` components give ortholog mappings across species.

The ledger idea follows the practice of recording a retrieval trail for each evidence source; it is written for Biorouter in original wording.
