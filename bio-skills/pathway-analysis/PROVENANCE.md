# Provenance and credits: Pathway Analysis

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `pathway-analysis` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: pathway-analysis at d91ed3d, as this item's README.md, enrichment-visualization/SKILL.md, enrichment-visualization/examples/visualization_gsea.R and 22 more files | `README.md`, `enrichment-visualization/SKILL.md`, `enrichment-visualization/examples/visualization_gsea.R`, `enrichment-visualization/examples/visualization_ora.R`, `enrichment-visualization/usage-guide.md`, `go-enrichment/SKILL.md`, `go-enrichment/examples/go_all_ontologies.R`, `go-enrichment/examples/go_enrichment_basic.R`, `go-enrichment/usage-guide.md`, `gsea/SKILL.md`, `gsea/examples/gsea_go.R`, `gsea/examples/gsea_msigdb.R`, `gsea/usage-guide.md`, `kegg-pathways/SKILL.md`, `kegg-pathways/examples/kegg_enrichment.R`, `kegg-pathways/examples/kegg_spia_topology.R`, `kegg-pathways/usage-guide.md`, `reactome-pathways/SKILL.md`, `reactome-pathways/examples/reactome_gsea.R`, `reactome-pathways/examples/reactome_ora.R`, `reactome-pathways/usage-guide.md`, `wikipathways/SKILL.md`, `wikipathways/examples/wikipathways_explore.R`, `wikipathways/examples/wikipathways_ora.R`, `wikipathways/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `workflows/expression-to-pathways` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: workflows/expression-to-pathways at d91ed3d, as this item's pathway-analysis-pipeline/SKILL.md, pathway-analysis-pipeline/examples/complete_enrichment.R and pathway-analysis-pipeline/usage-guide.md | `pathway-analysis-pipeline/SKILL.md`, `pathway-analysis-pipeline/examples/complete_enrichment.R`, `pathway-analysis-pipeline/usage-guide.md` |  |

Changes for Biorouter: Edited: enrichment-visualization/SKILL.md and enrichment-visualization/usage-guide.md (version 1.1.0: of 1794 lines taken from its sources, 1789 are kept unchanged and 5 changed; 0 lines are written for Biorouter). Version 1.2.0 edits the taken files further, counted against 1.1.0: README.md gains 6 lines (a method-table row, a decision-table row, two example prompts and a Requirements paragraph, all about the new component), and each of the six SKILL.md files has metadata.version raised to 1.2.0 and gains three metadata lines (origin, credit, curated_by), 24 lines added and 6 replaced in all. Version 1.2.0 also adds the gene-set-interpretation component (SKILL.md, references/verification-cascade.md and scripts/gprofiler_route.py), written for Biorouter. Also in 1.2.0: moved in: expression-to-pathways (from workflows, now pathway-analysis-pipeline), with its own README row; its lines are not in the counts above. Version 1.3.0 adds the components pathway-python-enrichment, pathway-activity-inference and pathway-gene-set-retrieval.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### activity-inference (`pathway-activity-inference`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

References: [decoupler](https://github.com/saezlab/decoupler-py), by Saez-Rodriguez group, Heidelberg University. Cite: Badia-i-Mompel P, Velez Santiago J, Braunger J and colleagues. decoupleR: ensemble of computational methods to infer biological activities from omics data. Bioinformatics Advances 2, vbac016 (2022); [PROGENy](https://saezlab.github.io/progeny/), by Saez-Rodriguez group. Cite: Schubert M, Klinger B, Klunemann M and colleagues. Perturbation-response genes reveal signaling footprints in cancer gene expression. Nature Communications 9, 20 (2018); [CollecTRI](https://github.com/saezlab/CollecTRI), by Saez-Rodriguez group. Cite: Muller-Dott S, Tsirvouli E, Vazquez M and colleagues. Expanding the coverage of regulons from high-confidence prior knowledge for accurate estimation of transcription factor activities. Nucleic Acids Research 51, 10934-10949 (2023).

### enrichment-visualization (`pathway-enrichment-visualization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:pathway-analysis/enrichment-visualization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### gene-set-interpretation (`pathway-gene-set-interpretation`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from GeneAgent (National Library of Medicine; Zhizheng Wang, Qiao Jin, Chih-Hsuan Wei, Shubo Tian, Po-Ting Lai, Qingqing Zhu, Chi-Ping Day, Christina Ross, Robert Leaman and Zhiyong Lu).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [GeneAgent](https://github.com/ncbi-nlp/GeneAgent), a repository by National Library of Medicine; Zhizheng Wang, Qiao Jin, Chih-Hsuan Wei, Shubo Tian, Po-Ting Lai, Qingqing Zhu, Chi-Ping Day, Christina Ross, Robert Leaman and Zhiyong Lu (NOASSERTION (a public domain notice for a United States Government Work; no copyright holder); LICENSE at 88fd1adb: the National Library of Medicine and the U.S. Government place no restriction on use or reproduction, disclaim all warranties and ask that the author be cited): the draft, verify the process name, verify the gene-level narrative, revise cascade of main_cascade.py, rewritten here as a procedure whose checks run in a read-only subagent against a saved evidence file. Ideas only, no text or code taken: main_cascade.py (270 lines) and README.md read as data at 88fd1adb on 2026-12-01; no text or code taken. 7 shared six-word runs between the component's files and those two files, all inside the paper title in the citation; 0 elsewhere (4699 words read of the component, 2512 of the source). The notice permits adaptation; the wording is original in any case. Version read: 88fd1adb40dce9545bde5b904ef3a628c09d747c. Cite: Zhizheng Wang, Qiao Jin, Chih-Hsuan Wei, Shubo Tian, Po-Ting Lai, Qingqing Zhu, Chi-Ping Day, Christina Ross, Robert Leaman, Zhiyong Lu. GeneAgent: Self-verification Language Agent for Gene Set Analysis using Domain Databases. National Library of Medicine. doi:10.5281/zenodo.15008591.

References: [g:Profiler (g:GOSt)](https://biit.cs.ut.ee/gprofiler), by Liis Kolberg, Uku Raudvere, Ivan Kuzmin, Priit Adler, Jaak Vilo and Hedi Peterson, University of Tartu. Cite: g:Profiler: interoperable web service for functional enrichment analysis and gene identifier mapping (2023 update). Nucleic Acids Research (2023). doi:10.1093/nar/gkad347.

Files written for Biorouter in this component:

- `gene-set-interpretation/SKILL.md`: written for Biorouter on 2026-12-01: the cascade, the verifier presets and the limits, with the GeneAgent paper cited. Ideas-derived, Apache-2.0.
- `gene-set-interpretation/references/verification-cascade.md`: written for Biorouter on 2026-12-01: the file formats, the verifier brief and the revision rules. Ideas-derived, Apache-2.0.
- `gene-set-interpretation/scripts/gprofiler_route.py`: a no-R route to the g:Profiler web service, written for Biorouter on 2026-12-01: builds the request, fetches it only after confirmation, records the database version and checks a claim's genes against a term. In-house, Apache-2.0.

### gene-set-retrieval (`pathway-gene-set-retrieval`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

References: [MSigDB](https://www.gsea-msigdb.org/gsea/msigdb), by Broad Institute. Cite: Liberzon A, Birger C, Thorvaldsdottir H, Ghandi M, Mesirov JP, Tamayo P. The Molecular Signatures Database hallmark gene set collection. Cell Systems 1, 417-425 (2015); [Reactome](https://reactome.org/), by Reactome; [WikiPathways](https://www.wikipathways.org/), by WikiPathways.

### go-enrichment (`pathway-go-enrichment`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:pathway-analysis/go-enrichment`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### gsea (`pathway-gsea`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:pathway-analysis/gsea`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### kegg-pathways (`pathway-kegg-pathways`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:pathway-analysis/kegg-pathways`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### pathway-analysis-pipeline (`pathway-analysis-pipeline`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:workflows/expression-to-pathways`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### python-enrichment (`pathway-python-enrichment`)

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Licence: Apache-2.0. Status: active.

Ideas from [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a repository by K-Dense Inc., with Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner (MIT): the choice of gseapy and g:Profiler for a Python route and the need to name a background, behind SKILL.md. Ideas only, no text or code taken: pathway-enrichment read as data at the pin on 2026-12-01 (the 5 files read for this component hold 7345 words); no text or code taken. 12 shared six-word runs with the component's files (855 words read), every one an API path, a field or parameter name, a standard-library import line or a title in a citation; 0 elsewhere. Version read: c21d13b3cc2894680229ba9959a53281acb9200e. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

References: [GSEApy](https://github.com/zqfang/GSEApy), by Zhuoqing Fang, Xinyuan Liu and Gary Peltz. Cite: Fang Z, Liu X, Peltz G. GSEApy: a comprehensive package for performing gene set enrichment analysis in Python. Bioinformatics 39, btac757 (2023); [Enrichr](https://maayanlab.cloud/Enrichr/), by Ma'ayan Laboratory, Icahn School of Medicine at Mount Sinai. Cite: Kuleshov MV, Jones MR, Rouillard AD and colleagues. Enrichr: a comprehensive gene set enrichment analysis web server 2016 update. Nucleic Acids Research 44, W90-W97 (2016).

### reactome-pathways (`pathway-reactome`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:pathway-analysis/reactome-pathways`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### wikipathways (`pathway-wikipathways`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:pathway-analysis/wikipathways`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

## Data and services

- [g:Profiler (g:GOSt REST API)](https://biit.cs.ut.ee/gprofiler/api/gost/profile/), a service by University of Tartu, ELIXIR Estonia g:Profiler team. Terms: free for academic and commercial use without registration; the user keeps the rights to submitted lists and may reuse and publish the results; the user must keep names, patient and sample codes out of submitted lists, send large jobs as a few batched requests, and cite g:Profiler with the version used; each data source (Gene Ontology, KEGG, Reactome, WikiPathways and others) keeps its own terms, which bind reuse of the results, some restricting commercial use; the service is provided as is, for research use (g:Profiler Terms of Service and Privacy Policy, read 2026-12-01; query and background lists are not retained as routine records, and a short link, which this component never creates, would save them). How it is used: called at run time by the gene-set-interpretation component, only after the person confirms what is sent (gene symbols, organism and options). Cite: Kolberg L, Raudvere U, Kuzmin I, Adler P, Vilo J, Peterson H. g:Profiler: interoperable web service for functional enrichment analysis and gene identifier mapping (2023 update). Nucleic Acids Research 2023. doi:10.1093/nar/gkad347.
- [Enrichr and g:Profiler](https://maayanlab.cloud/Enrichr/), a service by Ma'ayan Laboratory, Icahn School of Medicine at Mount Sinai; University of Tartu. Terms: Not read in full: both services receive the gene list sent; the python-enrichment component sends lists only from public experiments and otherwise runs locally. How it is used: called at run time by the python-enrichment component when the person chooses the web route.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
