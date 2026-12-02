# Provenance and credits: Database Access

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `database-access` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: database-access at d91ed3d, as this item's README.md, batch-downloads/SKILL.md, batch-downloads/examples/batch_by_ids.py and 73 more files | `README.md`, `batch-downloads/SKILL.md`, `batch-downloads/examples/batch_by_ids.py`, `batch-downloads/examples/batch_fasta.py`, `batch-downloads/examples/robust_download.py`, `batch-downloads/usage-guide.md`, `biomart-queries/SKILL.md`, `biomart-queries/examples/bulk_id_mapping.py`, `biomart-queries/examples/coordinate_table.sh`, `biomart-queries/examples/ortholog_table.py`, `biomart-queries/usage-guide.md`, `blast-searches/SKILL.md`, `blast-searches/examples/basic_blast.py`, `blast-searches/examples/blastp_filtered.py`, `blast-searches/examples/save_and_parse.py`, `blast-searches/usage-guide.md`, `ensembl-rest/SKILL.md`, `ensembl-rest/examples/compara_homology.py`, `ensembl-rest/examples/lookup_and_overlap.py`, `ensembl-rest/examples/vep_annotation.py`, `ensembl-rest/usage-guide.md`, `entrez-fetch/SKILL.md`, `entrez-fetch/examples/fetch_pubmed.py`, `entrez-fetch/examples/fetch_sequences.py`, `entrez-fetch/examples/fetch_summaries.py`, `entrez-fetch/usage-guide.md`, `entrez-link/SKILL.md`, `entrez-link/examples/basic_linking.py`, `entrez-link/examples/chain_links.py`, `entrez-link/examples/discover_links.py`, `entrez-link/usage-guide.md`, `entrez-search/SKILL.md`, `entrez-search/examples/basic_search.py`, `entrez-search/examples/database_info.py`, `entrez-search/examples/global_query.py`, `entrez-search/usage-guide.md`, `geo-data/SKILL.md`, `geo-data/examples/geo_from_pubmed.py`, `geo-data/examples/geo_to_sra.py`, `geo-data/examples/search_geo.py`, `geo-data/usage-guide.md`, `interaction-databases/SKILL.md`, `interaction-databases/examples/interaction_query.py`, `interaction-databases/examples/string_network.py`, `interaction-databases/usage-guide.md`, `local-blast/SKILL.md`, `local-blast/examples/blast_wrapper.py`, `local-blast/examples/create_database.sh`, `local-blast/examples/reciprocal_best.sh`, `local-blast/examples/run_blast.sh`, `local-blast/usage-guide.md`, `ncbi-datasets-cli/SKILL.md`, `ncbi-datasets-cli/examples/bulk_dehydrated.sh`, `ncbi-datasets-cli/examples/download_genome.sh`, `ncbi-datasets-cli/examples/gene_metadata.sh`, `ncbi-datasets-cli/usage-guide.md`, `ortholog-inference/SKILL.md`, `ortholog-inference/examples/compara_orthologs.py`, `ortholog-inference/examples/cross_resource.py`, `ortholog-inference/examples/kegg_orthology.py`, `ortholog-inference/usage-guide.md`, `remote-homology/SKILL.md`, `remote-homology/examples/foldseek_search.sh`, `remote-homology/examples/iterative_profile.sh`, `remote-homology/examples/pfam_annotation.sh`, `remote-homology/usage-guide.md`, `sra-data/SKILL.md`, `sra-data/examples/download_batch.sh`, `sra-data/examples/download_single.sh`, `sra-data/examples/find_sra_runs.py`, `sra-data/examples/prefetch_large.sh`, `sra-data/usage-guide.md`, `uniprot-access/SKILL.md`, `uniprot-access/examples/isoforms_and_xrefs.py`, `uniprot-access/examples/uniprot_query.py`, `uniprot-access/usage-guide.md` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/ontology-term-resolution` | commit `ec59a29a03d5`, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text: skills/ontology-term-resolution at ec59a29, as this item's ontology-term-resolution/SKILL.md, ontology-term-resolution/references/companion-apis.md, ontology-term-resolution/references/curation-rules.md and 9 more files | `ontology-term-resolution/SKILL.md`, `ontology-term-resolution/references/companion-apis.md`, `ontology-term-resolution/references/curation-rules.md`, `ontology-term-resolution/references/ols4-api.md`, `ontology-term-resolution/references/ontology-registry.md`, `ontology-term-resolution/scripts/id_client.py`, `ontology-term-resolution/scripts/lookup_prefix.py`, `ontology-term-resolution/scripts/map_terms.py`, `ontology-term-resolution/scripts/ols_client.py`, `ontology-term-resolution/scripts/resolve_terms.py`, `ontology-term-resolution/scripts/validate_terms.py`, `ontology-term-resolution/scripts/zooma_client.py` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: Written for Biorouter: open-literature-discovery/SKILL.md and open-literature-discovery/usage-guide.md; edited: batch-downloads/SKILL.md, batch-downloads/examples/batch_by_ids.py, batch-downloads/examples/batch_fasta.py and 27 more files. Of 9107 lines taken from its sources, 9099 are kept unchanged and 8 changed; 171 lines are written for Biorouter. Version 1.1.1: the Entrez examples of entrez-search, entrez-fetch, entrez-link, batch-downloads, geo-data and sra-data (SKILL.md, usage-guide.md and examples) read the contact email and API key from the environment instead of placeholders; entrez-search/SKILL.md corrects the ESearch row cap; geo-data/SKILL.md and geo-data/examples/search_geo.py fix the series matrix parser and check the accession; interaction-databases/SKILL.md corrects the Reactome licence row; README.md adds an NCBI contact note; ontology-term-resolution/SKILL.md has a shorter description and new Version Compatibility and Related Skills sections; open-literature-discovery/SKILL.md sends citation checks to claim-evidence-integrity, and its front matter licence is corrected to Apache-2.0. Version 1.1.1 removes the vendor self-citation block that the source skill ended with. Version 1.1.1 also changes sra-data/examples/prefetch_large.sh to validate the run accession, the thread count and the 10x flag before any path is built from them, and its cleanup removes the prefetch cache folder only when this run created it and the output folder is not that folder or inside it, so it keeps a folder that was there before and never deletes the FASTQ files it just wrote; it adds sra-data/examples/test_prefetch_validation.sh (written for Biorouter by the Baranzini Lab, Apache-2.0), which holds those checks to exit 2 before any path is built and holds the cleanup to those rules with stub tools. It makes the three Ensembl REST VEP functions of ensembl-rest/examples/vep_annotation.py (vep_region, vep_hgvs and vep_id) refuse to run without public_variants_confirmed=True, because they send variant coordinates, HGVS strings or rsIDs to the public rest.ensembl.org service, gives ensembl-rest/SKILL.md a privacy section, moves the example's demonstration calls into main() so that importing the file sends nothing, and adds ensembl-rest/examples/test_egress_guards.py (written for Biorouter by the Baranzini Lab, Apache-2.0), which holds the three functions to that confirmation with the network replaced by a recorder. The line counts above are as of the earlier version and do not include the version 1.1.1 edits. Version 1.1.2: ensembl-rest/SKILL.md and ensembl-rest/usage-guide.md state the per-release host after live requests (eNNN.rest.ensembl.org redirects to a month-named host such as jul2023.rest.ensembl.org); geo-data/SKILL.md, geo-data/usage-guide.md and geo-data/examples/search_geo.py use the HTTPS mirror of the GEO file server.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### batch-downloads (`batch-downloads`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/batch-downloads`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### biomart-queries (`biomart-queries`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/biomart-queries`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### blast-searches (`blast-searches`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/blast-searches`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### ensembl-rest (`ensembl-rest`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/ensembl-rest`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `ensembl-rest/examples/test_egress_guards.py`: unit tests, written for Biorouter on 2026-12-01, that hold the three Ensembl REST VEP example functions to the public-variants confirmation and check that importing the example sends nothing, on invented variants and with the network replaced by a recorder. In-house, Apache-2.0.

### entrez-fetch (`entrez-fetch`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/entrez-fetch`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### entrez-link (`entrez-link`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/entrez-link`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### entrez-search (`entrez-search`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/entrez-search`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### geo-data (`geo-data`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/geo-data`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### interaction-databases (`interaction-databases`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/interaction-databases`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### local-blast (`local-blast`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/local-blast`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### ncbi-datasets-cli (`ncbi-datasets-cli`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/ncbi-datasets-cli`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### ontology-term-resolution (`database-access-ontology-term-resolution`)

From Scientific Agent Skills by K-Dense Inc. (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `K-Dense-AI/scientific-agent-skills:skills/ontology-term-resolution`.

Sources: [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills).

### open-literature-discovery (`database-access-open-literature-discovery`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

### ortholog-inference (`ortholog-inference`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/ortholog-inference`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### remote-homology (`remote-homology`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/remote-homology`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### sequence-similarity (`sequence-similarity`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: merged into `database-access/remote-homology`. Source path: `GPTomics/bioSkills:database-access/sequence-similarity`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### sra-data (`sra-data`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/sra-data`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `sra-data/examples/test_prefetch_validation.sh`: shell tests, written for Biorouter on 2026-12-01, that hold the accession, thread and 10x checks of prefetch_large.sh to exit 2 before any path is built and hold its cleanup to keeping the output folder and any folder that was there before, with stub tools and invented values. In-house, Apache-2.0.

### uniprot-access (`uniprot-access`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/uniprot-access`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

## Data and services

- [PubMed (NCBI E-utilities)](https://eutils.ncbi.nlm.nih.gov/entrez/eutils), a service by National Center for Biotechnology Information. Terms: NLM does not claim the copyright on the abstracts in PubMed, though journal publishers or authors may, and NCBI places no restrictions on the molecular data it holds, though submitters may claim rights in theirs; scripts are to send E-utilities requests to eutils.ncbi.nlm.nih.gov, make no more than 3 requests a second, pass the tool and email parameters, run any series of more than 100 requests at weekends or between 9 pm and 5 am Eastern Time on weekdays, and make NCBI's disclaimer and copyright notice evident to their users (NCBI policies page, https://www.ncbi.nlm.nih.gov/home/about/policies/, read 2026-11-27). How it is used: called at run time by the open-literature-discovery component.
- [Crossref REST API](https://api.crossref.org), a service by Crossref. Terms: No sign-up is needed, almost none of the metadata is subject to copyright and it may be used for any purpose, though some abstracts may be under their publishers' or authors' copyright; the polite pool asks for a mailto address (Crossref REST API page, https://www.crossref.org/documentation/retrieve-metadata/rest-api/, read 2026-11-27). How it is used: called at run time by the open-literature-discovery component.
- [OpenAlex API](https://api.openalex.org), a service by OurResearch. Terms: OpenAlex releases every record under CC0, in the public domain; a free account's API key gets $1 of API usage a day and calls without a key get $0.10 a day, and the API takes up to 10 requests a second without a key and 30 with a free key (OpenAlex's help pages https://help.openalex.org/access/pricing.md, https://help.openalex.org/access/example-costs.md and https://help.openalex.org/api/authentication.md, read 2026-11-28). How it is used: called at run time by the open-literature-discovery component.
- [Semantic Scholar Graph API](https://api.semanticscholar.org/graph/v1), a service by Allen Institute for AI. Terms: The Allen Institute for Artificial Intelligence (AI2) grants a limited, non-exclusive, terminable licence to use the API to reach and display the data Semantic Scholar serves, which stay under the licences that come with them (such as CC BY-NC or ODC-BY) and, for third-party content, its owners' terms; users may not redistribute or sublicense the API or exceed or get around its rate limits, are to credit Semantic Scholar in material that draws on it, and are to cite The Semantic Scholar Open Data Platform in scientific publications whose results used it (Semantic Scholar API License Agreement, last updated May 17, 2023, https://www.semanticscholar.org/product/api/license, read 2026-11-28). How it is used: called at run time by the open-literature-discovery component.
- [arXiv API](https://export.arxiv.org/api/query), a service by arXiv (Cornell University). Terms: Descriptive metadata is free to use under CC0 1.0; e-prints keep their authors' or publishers' copyright, and redistributing one needs the holder's permission unless its own licence allows it; the legacy API asks for at most one request every three seconds over one connection (arXiv API terms of use, https://info.arxiv.org/help/api/tou.html, read 2026-11-27). How it is used: called at run time by the open-literature-discovery component.
- [bioRxiv and medRxiv API](https://api.biorxiv.org), a service by Cold Spring Harbor Laboratory. Terms: The API page states no terms of use; the metadata it returns for each preprint includes its license (https://api.biorxiv.org/, read 2026-11-28). How it is used: called at run time by the open-literature-discovery component.
- [Unpaywall API](https://api.unpaywall.org/v2), a service by OurResearch. Terms: Unpaywall runs on the OpenAlex database and gives the same data in its own record format; its REST API looks up one DOI a call, with an email address in the request, and its data feed is for subscribers (OpenAlex's help page https://help.openalex.org/access/unpaywall.md, read 2026-11-28); OpenAlex releases every record of that data under CC0 (https://help.openalex.org/access/pricing.md). How it is used: called at run time by the open-literature-discovery component.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
