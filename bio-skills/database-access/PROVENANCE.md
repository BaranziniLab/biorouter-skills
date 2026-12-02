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

Changes for Biorouter: Written for Biorouter: open-literature-discovery/SKILL.md and open-literature-discovery/usage-guide.md; edited: batch-downloads/SKILL.md, batch-downloads/examples/batch_by_ids.py, batch-downloads/examples/batch_fasta.py and 27 more files. Of 9107 lines taken from its sources, 9099 are kept unchanged and 8 changed; 171 lines are written for Biorouter. Version 1.1.1: the Entrez examples of entrez-search, entrez-fetch, entrez-link, batch-downloads, geo-data and sra-data (SKILL.md, usage-guide.md and examples) read the contact email and API key from the environment instead of placeholders; entrez-search/SKILL.md corrects the ESearch row cap; geo-data/SKILL.md and geo-data/examples/search_geo.py fix the series matrix parser and check the accession; interaction-databases/SKILL.md corrects the Reactome licence row; README.md adds an NCBI contact note; ontology-term-resolution/SKILL.md has a shorter description and new Version Compatibility and Related Skills sections; open-literature-discovery/SKILL.md sends citation checks to claim-evidence-integrity, and its front matter licence is corrected to Apache-2.0. Version 1.1.1 removes the vendor self-citation block that the source skill ended with. Version 1.1.1 also changes sra-data/examples/prefetch_large.sh to validate the run accession, the thread count and the 10x flag before any path is built from them, and its cleanup removes the prefetch cache folder only when this run created it and the output folder is not that folder or inside it, so it keeps a folder that was there before and never deletes the FASTQ files it just wrote; it adds sra-data/examples/test_prefetch_validation.sh (written for Biorouter by the Baranzini Lab, Apache-2.0), which holds those checks to exit 2 before any path is built and holds the cleanup to those rules with stub tools. It makes the three Ensembl REST VEP functions of ensembl-rest/examples/vep_annotation.py (vep_region, vep_hgvs and vep_id) refuse to run without public_variants_confirmed=True, because they send variant coordinates, HGVS strings or rsIDs to the public rest.ensembl.org service, gives ensembl-rest/SKILL.md a privacy section, moves the example's demonstration calls into main() so that importing the file sends nothing, and adds ensembl-rest/examples/test_egress_guards.py (written for Biorouter by the Baranzini Lab, Apache-2.0), which holds the three functions to that confirmation with the network replaced by a recorder. The line counts above are as of the earlier version and do not include the version 1.1.1 edits. Version 1.1.2: ensembl-rest/SKILL.md and ensembl-rest/usage-guide.md state the per-release host after live requests (eNNN.rest.ensembl.org redirects to a month-named host such as jul2023.rest.ensembl.org); geo-data/SKILL.md, geo-data/usage-guide.md and geo-data/examples/search_geo.py use the HTTPS mirror of the GEO file server. Version 1.2.0 adds seven components (protein-domain-lookup, tissue-expression-atlases, go-annotations, regulatory-element-databases, ucsc-genome-browser-api, tcga-gdc-xena, archive-samplesheets), each with a query or sample-sheet script that has a fixed host list, timeouts and caps, a dry run by default and offline tests. Version 1.3.0: open-literature-discovery is merged into literature-landscape-review (its folder now holds only the redirect stub, its row is kept as superseded and its name is never reused); README.md and INDEX.md name the replacement.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### archive-samplesheets (`database-access-archive-samplesheets`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from ClawBio (Manuel Corpas; Nikolai Hecker, UK Dementia Research Institute).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [ClawBio](https://github.com/ClawBio/ClawBio), a repository by Manuel Corpas; Nikolai Hecker, UK Dementia Research Institute, with Manuel Corpas, Nikolai Hecker (MIT; LICENSE at the pin; the earlier plan pin 19420648 was a Zenodo DOI suffix, not a commit): which archive file-report fields to read and how paired runs and checksums are handled, behind SKILL.md and scripts/archive_samplesheet.py. Ideas only, no text or code taken: ena-fetch, arrayexpress-fetch, biostudies-fetch, geo-fetch read as data at the pin on 2026-12-01 (the 14 files read for this component hold 36195 words); no text or code taken. 35 shared six-word runs with the component's files (3680 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: aff1e26a51effc10286394f7e514ab392eb44ccc.
Ideas from [GenoMAS](https://github.com/Liu-Hy/GenoMAS), a repository by Haoyang Liu, Yijiang Li and Haohan Wang, with Haoyang Liu, Yijiang Li, Haohan Wang (MIT): the idea of a per-series usability ledger before reusing public data, behind the cohort ledger in SKILL.md and scripts/archive_samplesheet.py. Ideas only, no text or code taken: the GEO and TCGA action units read as data at the pin on 2026-12-01 (the 14 files read for this component hold 36195 words); no text or code taken. 35 shared six-word runs with the component's files (3680 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 2d934e122f66c1160207300da155655b4fcaeeee. Cite: Haoyang Liu, Yijiang Li and Haohan Wang. GenoMAS: Guided Multi-Agent Programming for Scientific Discovery from Genomic Data. Findings of the Association for Computational Linguistics: EMNLP 2026. arXiv:2507.21035.

References: [European Nucleotide Archive](https://www.ebi.ac.uk/ena/), by EMBL-EBI.

Files written for Biorouter in this component:

- `archive-samplesheets/scripts/archive_samplesheet.py`: plans an ENA file report request, builds a checked sample sheet from a saved report and writes a usability ledger, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `archive-samplesheets/scripts/test_archive_samplesheet.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `archive-samplesheets/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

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

### go-annotations (`database-access-go-annotations`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): which QuickGO services and filters to expose, behind SKILL.md and scripts/quickgo_query.py. Ideas only, no text or code taken: quickgo_database read as data at the pin on 2026-12-01 (the 7 files read for this component hold 3400 words); no text or code taken. 7 shared six-word runs with the component's files (2635 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.

References: [The Gene Ontology knowledgebase in 2023](https://geneontology.org/), by The Gene Ontology Consortium. Cite: Gene Ontology Consortium. Genetics 224, iyad031 (2023).

Files written for Biorouter in this component:

- `go-annotations/scripts/quickgo_query.py`: plans and sends bounded QuickGO queries, marks negated annotations and counts dropped electronic ones, dry run by default, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `go-annotations/scripts/test_quickgo_query.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `go-annotations/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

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

Licence: Apache-2.0. Status: merged into `literature-landscape-review`. Its content now lives in `literature-landscape-review`.

### ortholog-inference (`ortholog-inference`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:database-access/ortholog-inference`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### protein-domain-lookup (`database-access-protein-domain-lookup`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): the choice of entry types, source databases and endpoints to expose, behind SKILL.md and scripts/interpro_query.py. Ideas only, no text or code taken: interpro_database read as data at the pin on 2026-12-01 (the 4 files read for this component hold 5648 words); no text or code taken. 5 shared six-word runs with the component's files (3005 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.

References: [InterPro 2025](https://www.ebi.ac.uk/interpro/), by EMBL-EBI and the InterPro consortium. Cite: Blum M, Andreeva A, Florentino LC and colleagues. InterPro: the protein sequence classification resource in 2025. Nucleic Acids Research 53, D444-D456 (2025).

Files written for Biorouter in this component:

- `protein-domain-lookup/scripts/interpro_query.py`: plans and sends bounded InterPro queries with fixed host, timeout and caps, dry run by default, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `protein-domain-lookup/scripts/test_interpro_query.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `protein-domain-lookup/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

### regulatory-element-databases (`database-access-regulatory-element-databases`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): the JASPAR matrix search and fetch calls, behind SKILL.md and scripts/regulatory_query.py. Ideas only, no text or code taken: jaspar_database read as data at the pin on 2026-12-01 (the 12 files read for this component hold 11063 words); no text or code taken. 9 shared six-word runs with the component's files (2692 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.
Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): the UniBind dataset listing by transcription factor, behind scripts/regulatory_query.py. Ideas only, no text or code taken: unibind_database read as data at the pin on 2026-12-01 (the 12 files read for this component hold 11063 words); no text or code taken. 9 shared six-word runs with the component's files (2692 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.
Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): the ENCODE portal search keys worth exposing and the point that candidate regulatory elements are candidates, behind SKILL.md; the undocumented SCREEN GraphQL calls are not used. Ideas only, no text or code taken: encode_ccres_database read as data at the pin on 2026-12-01 (the 12 files read for this component hold 11063 words); no text or code taken. 9 shared six-word runs with the component's files (2692 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.

References: [JASPAR](https://jaspar.elixir.no/), by The JASPAR team; [UniBind](https://unibind.uio.no/), by The UniBind team; [ENCODE](https://www.encodeproject.org/), by The ENCODE Consortium.

Files written for Biorouter in this component:

- `regulatory-element-databases/scripts/regulatory_query.py`: plans and sends bounded JASPAR, UniBind and ENCODE portal queries with a key allowlist, dry run by default, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `regulatory-element-databases/scripts/test_regulatory_query.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `regulatory-element-databases/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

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

### tcga-gdc-xena (`database-access-tcga-gdc-xena`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.) and 1 more.

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a repository by K-Dense Inc., with Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner (MIT): the GDC project and file query shape and the open versus controlled access distinction, behind SKILL.md and scripts/gdc_query.py. Ideas only, no text or code taken: database-lookup read as data at the pin on 2026-12-01 (the 3 files read for this component hold 2476 words); no text or code taken. 5 shared six-word runs with the component's files (2786 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: c21d13b3cc2894680229ba9959a53281acb9200e. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.
Ideas from [GenoMAS](https://github.com/Liu-Hy/GenoMAS), a repository by Haoyang Liu, Yijiang Li and Haohan Wang, with Haoyang Liu, Yijiang Li, Haohan Wang (MIT): the idea of judging a TCGA cohort for usability (sample types, clinical fields, batches) before analysis, behind the cohort usability ledger in SKILL.md. Ideas only, no text or code taken: the GEO and TCGA action units read as data at the pin on 2026-12-01 (the 3 files read for this component hold 2476 words); no text or code taken. 5 shared six-word runs with the component's files (2786 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 2d934e122f66c1160207300da155655b4fcaeeee. Cite: Haoyang Liu, Yijiang Li and Haohan Wang. GenoMAS: Guided Multi-Agent Programming for Scientific Discovery from Genomic Data. Findings of the Association for Computational Linguistics: EMNLP 2026. arXiv:2507.21035.

References: [Genomic Data Commons](https://gdc.cancer.gov/), by National Cancer Institute; [UCSC Xena](https://xenabrowser.net/), by UCSC Xena team. Cite: Goldman MJ, Craft B, Hastie M and colleagues. Visualizing and interpreting cancer genomics data via the Xena platform. Nature Biotechnology 38, 675-678 (2020).

Files written for Biorouter in this component:

- `tcga-gdc-xena/scripts/gdc_query.py`: plans and sends bounded GDC project and open-access file metadata queries, never downloads, dry run by default, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `tcga-gdc-xena/scripts/test_gdc_query.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `tcga-gdc-xena/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

### tissue-expression-atlases (`database-access-tissue-expression-atlases`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): the GTEx endpoints worth exposing and the substring gene search pitfall, behind SKILL.md and scripts/atlas_query.py. Ideas only, no text or code taken: gtex_database read as data at the pin on 2026-12-01 (the 7 files read for this component hold 6485 words); no text or code taken. 4 shared six-word runs with the component's files (2887 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.
Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): which Human Protein Atlas gene fields matter, behind the field list in scripts/atlas_query.py. Ideas only, no text or code taken: human_protein_atlas_database read as data at the pin on 2026-12-01 (the 7 files read for this component hold 6485 words); no text or code taken. 4 shared six-word runs with the component's files (2887 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.

References: [GTEx](https://gtexportal.org/), by The GTEx Consortium. Cite: GTEx Consortium. The GTEx Consortium atlas of genetic regulatory effects across human tissues. Science 369, 1318-1330 (2020); [Human Protein Atlas](https://www.proteinatlas.org/), by Mathias Uhlen and the Human Protein Atlas consortium. Cite: Uhlen M, Fagerberg L, Hallstrom BM and colleagues. Tissue-based map of the human proteome. Science 347, 1260419 (2015).

Files written for Biorouter in this component:

- `tissue-expression-atlases/scripts/atlas_query.py`: plans and sends bounded GTEx and Human Protein Atlas queries with fixed hosts, timeout and caps, dry run by default, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `tissue-expression-atlases/scripts/test_atlas_query.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `tissue-expression-atlases/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

### ucsc-genome-browser-api (`database-access-ucsc-genome-browser-api`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Science Skills (google-deepmind)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Artem Sobolev, Michael O'Neill, Victoria Johnston (Apache-2.0 (scripts) and CC-BY-4.0 (SKILL.md prose and references); the README's licensing section at 370f8f33 puts the software under Apache-2.0 and all other materials under CC BY 4.0; the LICENSE file leaves its copyright line blank): which conservation and binding-site tracks to name and the container-track pitfall, behind SKILL.md and scripts/ucsc_query.py. Ideas only, no text or code taken: ucsc_conservation_and_tfbs read as data at the pin on 2026-12-01 (the 5 files read for this component hold 3306 words); no text or code taken. 9 shared six-word runs with the component's files (2570 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.

References: [UCSC Genome Browser API](https://genome.ucsc.edu/goldenPath/help/api.html), by UCSC Genome Browser group.

Files written for Biorouter in this component:

- `ucsc-genome-browser-api/scripts/ucsc_query.py`: plans and sends bounded UCSC track queries with a region cap and a one-second pace, dry run by default, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.
- `ucsc-genome-browser-api/scripts/test_ucsc_query.py`: offline unit tests, written for Biorouter on 2026-12-01, on invented data with the network replaced by a recorder. Ideas-derived, Apache-2.0.
- `ucsc-genome-browser-api/scripts/test_support.py`: a small helper the tests share: a fake response, an argument holder and a loader, written for Biorouter on 2026-12-01. Ideas-derived, Apache-2.0.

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
- [InterPro API](https://www.ebi.ac.uk/interpro/api), a service by EMBL-EBI. Terms: Not read in full: EMBL-EBI's terms of use (https://www.ebi.ac.uk/about/terms-of-use/) apply to InterPro data; the project asks that its paper be cited (Blum et al., Nucleic Acids Research 2025). How it is used: called at run time by the protein-domain-lookup component. Cite: Blum M, Andreeva A, Florentino LC and colleagues. InterPro: the protein sequence classification resource in 2025. Nucleic Acids Research 53, D444-D456 (2025).
- [GTEx portal API](https://gtexportal.org/api/v2), a service by The GTEx Consortium. Terms: Not read in full: the GTEx portal licence page (https://gtexportal.org/home/license) and API documentation govern use; cite the GTEx Consortium (Science 2020). How it is used: called at run time by the tissue-expression-atlases component. Cite: GTEx Consortium. Science 369, 1318-1330 (2020).
- [Human Protein Atlas](https://www.proteinatlas.org), a service by The Human Protein Atlas consortium. Terms: Data are released under CC BY-SA 4.0, so a work derived from them must carry the same licence and credit the Atlas (the Atlas licence page https://www.proteinatlas.org/about/licence). How it is used: called at run time by the tissue-expression-atlases component. Cite: Uhlen M and colleagues. Science 347, 1260419 (2015).
- [QuickGO](https://www.ebi.ac.uk/QuickGO/services), a service by EMBL-EBI and the Gene Ontology Consortium. Terms: Not read in full: Gene Ontology data are released under CC BY 4.0 and QuickGO is served under EMBL-EBI terms of use. How it is used: called at run time by the go-annotations component. Cite: Gene Ontology Consortium. Genetics 224, iyad031 (2023).
- [JASPAR API](https://jaspar.elixir.no/api/v1), a service by The JASPAR team. Terms: Not read in full: JASPAR matrices are openly licensed (CC BY 4.0 at the time of writing); cite the JASPAR release used. How it is used: called at run time by the regulatory-element-databases component.
- [UniBind API](https://unibind.uio.no/api/v1), a service by The UniBind team. Terms: Not read in full: UniBind states its terms on its site; read them before reuse. How it is used: called at run time by the regulatory-element-databases component.
- [ENCODE portal](https://www.encodeproject.org), a service by The ENCODE Consortium. Terms: Not read in full: ENCODE data are released for use without restriction under its data use policy, which asks that ENCODE and the data producers be cited. How it is used: called at run time by the regulatory-element-databases component.
- [UCSC Genome Browser API](https://api.genome.ucsc.edu), a service by UCSC Genome Browser group. Terms: Not read in full: UCSC's conditions of use (https://genome.ucsc.edu/conditions.html) apply and individual tracks carry their own licences, some free for academic use only. How it is used: called at run time by the ucsc-genome-browser-api component.
- [NCI Genomic Data Commons API](https://api.gdc.cancer.gov), a service by National Cancer Institute. Terms: Not read in full: open-access GDC data are released for unrestricted use under the GDC data use and publication guidelines; controlled-access data need an approved request. How it is used: called at run time by the tcga-gdc-xena component.
- [ENA portal API](https://www.ebi.ac.uk/ena/portal/api), a service by EMBL-EBI. Terms: Not read in full: the archives release submitted data openly, but a submitter can state its own conditions; EMBL-EBI terms of use apply. How it is used: called at run time by the archive-samplesheets component.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
