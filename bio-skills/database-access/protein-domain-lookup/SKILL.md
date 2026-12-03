---
name: database-access-protein-domain-lookup
description: Look up protein domains, families, repeats and sites in InterPro (which merges Pfam, CDD, SMART, PANTHER, PROSITE and other member databases) for a UniProt protein, or list the proteins that carry an entry. Fixed host, bounded pages, dry run by default. Use to annotate a protein or a gene list with domains and to see how an entry is distributed across proteins.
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

# Protein domain lookup (InterPro)

InterPro integrates the signatures of its member databases into entries of one type: family, domain, homologous superfamily, repeat, active site, binding site or conserved site. One protein usually has several overlapping entries; a domain is a region, a family is a whole protein, and an entry that is "integrated" has a member signature behind it.

## Where the query goes

| Item | Value |
|---|---|
| Destination | `https://www.ebi.ac.uk/interpro/api` (EMBL-EBI) |
| Fixed host | `www.ebi.ac.uk` only; redirects to another host are refused |
| Timeout and size | 30 seconds a request, replies over 8 MB refused |
| Caps | page size up to 200, at most 50 requests a run (10 by default) |
| What is sent | a UniProt accession or an entry accession, nothing else |
| Data terms | InterPro data are freely available under EMBL-EBI's terms of use; cite Blum et al., Nucleic Acids Research 2025 (InterPro: the protein sequence classification resource in 2025) when you report domains |

Do not send a protein sequence, a person's variant or an unpublished protein identifier to this service. Accessions of public proteins are fine.

## The script

```bash
python3 -I "$SKILL_DIR/scripts/interpro_query.py" protein-entries P04637 --page-size 50                      # prints the URL, sends nothing
python3 -I "$SKILL_DIR/scripts/interpro_query.py" protein-entries P04637 --send --confirm-public-query --summary
python3 -I "$SKILL_DIR/scripts/interpro_query.py" entry-proteins IPR011615 --protein-db reviewed --tax-id 9606 --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/interpro_query.py" entry IPR011615 --send --confirm-public-query
```

Subcommands: `protein-entries` (entries on one protein, with how many fragments each places), `entry-proteins` (proteins of an entry; `--protein-db` is `reviewed` for Swiss-Prot, `unreviewed` or `uniprot`; `--tax-id` limits to one taxon and does not search the lineage), `entry`. `--entry-db` picks a member database (`pfam`, `cdd`, `smart`, `panther`, `prosite`, `ncbifam` and others) instead of the integrated `interpro` entries. The script follows the reply's `next` link up to the request cap, refuses a link to another host, and says `truncated: true` when it stopped early. Output goes to standard output or to a new file with `--output`; it never overwrites a file.

## Reading the result

- Start from the integrated InterPro entries; use the member database entry when you need the member's own classification (a Pfam clan, a CDD model).
- Coordinates (`entry_protein_locations`) are one-based and inclusive on the UniProt sequence of that accession; an isoform accession (`P04637-2`) has its own sequence.
- A truncated list is a lower bound. A count of proteins in an entry is not a count of genes or species; one gene can have several reviewed proteins.
- An entry's type matters: a family match does not say which domain is damaged by a variant. For a variant, use the residue position against the domain boundaries and the structure.
- Overlapping entries (a family, a domain and a superfamily over the same region) are one finding, not three.
- An empty reply (HTTP 204) means no match in that member database, not that the protein has no domain.

## Failure modes

- Free-text accession lists passed as one argument; send one accession per request.
- A UniProt accession that was merged or demerged: check the current accession first (see `uniprot-access`).
- HTTP 408 means the server was still building the answer; the script retries twice, then stops with a message.
- Using the entry's name as an identifier; names change, accessions do not.

## Related skills

- `uniprot-access` for the protein record, `database-access-go-annotations` for functions, `interaction-databases` for partners, `remote-homology` for domain search by sequence, `structural-biology-alphafold-predictions` for structure.
- `variant-calling-regulatory-variant-effect` is for non-coding variants; for a missense variant inside a domain use `structural-biology-structure-validation` and the clinical-databases skills.

Method ideas follow Google DeepMind's science-skills `interpro_database` skill and the InterPro API documentation; the code is original.
