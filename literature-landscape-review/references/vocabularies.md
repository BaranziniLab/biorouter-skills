# Controlled vocabularies and aliases

Free text finds what authors wrote; a controlled vocabulary finds what an indexer decided a paper is about. Use both, for each concept, and state which you used.

## MeSH (PubMed and MEDLINE)

- Look up the descriptor in the MeSH Browser or through the extension's vocabulary route, and read its **entry terms** (the synonyms that map to it), **scope note** and **tree positions**. A lay term often maps to a different heading ("heart attack" is filed under Myocardial Infarction).
- **Explosion.** A MeSH search includes the narrower terms under the heading by default. Turn explosion off (`[MeSH Terms:noexp]`) when the narrower terms are a different question, such as a specific subtype.
- **Major topic.** Restricting to major topic (`[majr]`) raises precision and lowers recall. Use it for a focused hunt, not for a landscape.
- **Subheadings** (qualifiers) refine an aspect: for example therapy, drug therapy, diagnosis, etiology, genetics, epidemiology, adverse effects. Pick them by purpose and leave them off when unsure.
- **Always pair with free text.** New records are not yet indexed. A MeSH-only search misses them. The usual shape per concept is `("Descriptor"[MeSH Terms] OR term1[tiab] OR "term two"[tiab])`.
- Field tags change by source; check the interface the extension offers before relying on a tag, and log the query exactly as run.

## Other vocabularies

| Database | Vocabulary | Notes |
|---|---|---|
| Embase | Emtree | Wider drug and device coverage than MeSH. Reached only if the person has a route |
| PsycINFO | APA Thesaurus of Psychological Index Terms | Same pattern: thesaurus terms plus free text |
| ERIC | ERIC descriptors | Education |
| CINAHL | CINAHL headings | Nursing and allied health |
| Gene Ontology, Disease Ontology, MONDO, HPO | Identifiers, not search headings | Use them to expand names and to normalise, then search the names |

## Aliases for genes, proteins, diseases and drugs

- **Genes**: the current official symbol, former symbols, the full name, and protein names. Check species: a human symbol and a mouse symbol differ in case and sometimes in name. Short symbols are often ordinary words or other genes' aliases; add a context term (the disease, the pathway) or exclude the collision.
- **Variants**: the gene, the protein change, the cDNA change and the rsID are all written in papers. Search each form.
- **Diseases**: the preferred name, older names, eponyms, abbreviations, and the ICD or OMIM labels. Check that a rare-disease name is not also a broader term.
- **Drugs and compounds**: the generic name, brand names, development codes, and the salt or formulation. A development code is often the only name in an older paper.
- **Organisms and cell lines**: the species name, common name and strain; for cell lines, the standard name and known synonyms.
- Write the alias list into the search log, with the source of each alias, so a reader can see what was and was not searched.

## When a term collides

Check the first twenty hits for a term. If a fifth or more are off topic, record the collision in the log, then add a context term or an exclusion for that term only. State the exclusion when you report: it is a decision that hides papers.
