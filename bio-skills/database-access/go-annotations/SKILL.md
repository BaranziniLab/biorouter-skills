---
name: database-access-go-annotations
description: Retrieve Gene Ontology terms and the annotations behind them from QuickGO (EMBL-EBI) for a protein or a GO term and its descendants, with the evidence code, qualifier and reference of each annotation. Fixed host, bounded pages, dry run by default. Use to check why a gene carries a function, to separate experimental from electronic evidence, and to resolve GO identifiers to names.
license: Apache-2.0
tool_type: python
primary_tool: urllib
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# GO annotations (QuickGO)

A GO annotation links a gene product to a term, with who said so, how, and when. The term alone is not the evidence. Most annotations are electronic (IEA) inferences; the experimentally supported ones are fewer and often more specific.

## Where the query goes

| Item | Value |
|---|---|
| Destination | `https://www.ebi.ac.uk/QuickGO/services` |
| Fixed host | `www.ebi.ac.uk` only |
| Timeout and size | 30 seconds a request, replies over 8 MB refused |
| Caps | up to 25 GO ids per `terms` call, 200 annotations per page, 10 pages, at most 50 requests a run (10 by default); an unbounded annotation search is refused |
| What is sent | UniProt accessions, GO ids, an aspect and a taxon id |
| Data terms | Gene Ontology data are CC BY 4.0: credit the Gene Ontology Consortium and cite the current paper (Gene Ontology Consortium, Genetics 2023); QuickGO is an EMBL-EBI service under EMBL-EBI's terms of use |

## The script

```bash
python3 -I "$SKILL_DIR/scripts/quickgo_query.py" terms GO:0006915,GO:0008150 --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/quickgo_query.py" annotations --gene-product P04637 --aspect molecular_function --limit 100 --exclude-iea --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/quickgo_query.py" annotations --go-id GO:0006915 --taxon-id 9606 --limit 200 --pages 3 --send --confirm-public-query
```

Without `--send` it prints the URLs. `--go-id` expands to descendants through `is_a`, `part_of` and `occurs_in`, which can be a very large set, so give a taxon and a limit.

## Reading the result

- **Evidence.** The `goEvidence` field holds the GO evidence code (EXP, IDA, IPI, IMP, IGI, IEP for experimental; IBA, ISS and others for inferred; IEA for electronic). `--exclude-iea` drops IEA after the fetch and reports how many it dropped; say it in the result.
- **Negated rows.** A qualifier that contains `NOT` says the product does not have the function or location. The script marks these `negated: true`; do not count them as support.
- **Names.** `goName` is empty in the annotation reply. Resolve names with the `terms` command and keep the ontology version.
- **Hits and pages.** `numberOfHits` is the total; the script returns the pages you asked for, and a count below the total is a lower bound.
- **Species.** Annotations of a human protein include some transferred from other species through orthology; the reference column says so (a GO_REF identifier, not a PubMed id).
- **Annotation date.** The `date` is when the annotation was made; GO changes monthly. Record the retrieval date.

## Failure modes

- Treating a GO term's presence as evidence of function in your tissue or cell.
- Counting ancestors and descendants as separate findings (the ontology is a graph).
- Over-representation tests on annotations that include IEA when the question needs experimental support.
- Mixing release dates between the annotations and the gene-set file used for enrichment.

## Related skills

- `pathway-gene-set-retrieval` and `pathway-go-enrichment` for gene-set files and enrichment, `database-access-ontology-term-resolution` for mapping free text to terms, `uniprot-access` for the protein record, `database-access-protein-domain-lookup` for domains.

Method ideas follow Google DeepMind's science-skills `quickgo_database` skill and the QuickGO documentation; the code is original.
