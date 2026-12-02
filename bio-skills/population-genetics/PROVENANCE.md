# Provenance and credits: Population Genetics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from bioSkills by GPTomics (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `population-genetics` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: population-genetics at d91ed3d, as this item's README.md, association-testing/SKILL.md, association-testing/examples/gwas_pipeline.sh and 19 more files | `README.md`, `association-testing/SKILL.md`, `association-testing/examples/gwas_pipeline.sh`, `association-testing/usage-guide.md`, `linkage-disequilibrium/SKILL.md`, `linkage-disequilibrium/examples/ld_analysis.sh`, `linkage-disequilibrium/usage-guide.md`, `plink-basics/SKILL.md`, `plink-basics/examples/qc_pipeline.sh`, `plink-basics/usage-guide.md`, `population-structure/SKILL.md`, `population-structure/examples/structure_analysis.sh`, `population-structure/usage-guide.md`, `rare-variant-association/SKILL.md`, `rare-variant-association/examples/rare_variant_test.sh`, `rare-variant-association/usage-guide.md`, `scikit-allel-analysis/SKILL.md`, `scikit-allel-analysis/examples/basic_analysis.py`, `scikit-allel-analysis/usage-guide.md`, `selection-statistics/SKILL.md`, `selection-statistics/examples/selection_scan.py`, `selection-statistics/usage-guide.md` |  |
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `clinical-databases/polygenic-risk` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: clinical-databases/polygenic-risk at d91ed3d, as this item's polygenic-risk/SKILL.md, polygenic-risk/examples/ldpred2_analysis.R, polygenic-risk/examples/prsice2_workflow.sh and 1 more file | `polygenic-risk/SKILL.md`, `polygenic-risk/examples/ldpred2_analysis.R`, `polygenic-risk/examples/prsice2_workflow.sh`, `polygenic-risk/usage-guide.md` |  |
| [ClawBio](https://github.com/ClawBio/ClawBio): `ClawBio/ClawBio`, `skills/prs-applicability-gate, skills/prs-abstain` | commit `aff1e26a51ef`, taken 2026-12-01 | MIT; Copyright (c) 2026 Manuel Corpas | Manuel Corpas; Rinat Rizvanov; ClawBio Hackathon Berlin 2026; people: Manuel Corpas, Rinat Rizvanov, ClawBio Hackathon Berlin 2026 | text: the rule order, reason codes and numeric limits of skills/prs-applicability-gate (PRS applicability gate 2.2.0) and the score and genotype audits of skills/prs-abstain (0.4.0) at aff1e26, rewritten in new wording as this item's prs-reporting-gate/SKILL.md, prs-reporting-gate/usage-guide.md and prs-reporting-gate/references/score-audit.md; no code is copied | `prs-reporting-gate/SKILL.md`, `prs-reporting-gate/usage-guide.md`, `prs-reporting-gate/references/score-audit.md` |  |
| [ClawBio](https://github.com/ClawBio/ClawBio): `ClawBio/ClawBio`, `skills/snp-phewas` | commit `aff1e26a51ef`, taken 2026-12-01 | MIT; Copyright (c) 2026 Manuel Corpas | Manuel Corpas; Aviv Madar; people: Manuel Corpas, Aviv Madar | text: the method, status vocabulary, effect-allele rules and replication rules of skills/snp-phewas (SNP PheWAS 0.3.0, author Aviv Madar) at aff1e26, rewritten in new wording as this item's variant-phewas/SKILL.md, variant-phewas/usage-guide.md and variant-phewas/references/biobank-sources.md, with the access and privacy changes an independent security review asked for; no code is copied | `variant-phewas/SKILL.md`, `variant-phewas/usage-guide.md`, `variant-phewas/references/biobank-sources.md` |  |
| [ClawBio](https://github.com/ClawBio/ClawBio): `ClawBio/ClawBio`, `skills/dnasp` | commit `aff1e26a51ef`, taken 2026-12-01 | MIT; Copyright (c) 2026 Manuel Corpas | Manuel Corpas; David De Lorenzo; Julio Rozas and the DnaSP 6 authors; people: Manuel Corpas, David De Lorenzo, Julio Rozas, Albert Ferrer-Mata, Juan Carlos Sánchez-DelBarrio, Sara Guirao-Rico, Pablo Librado, Sebastián Ramos-Onsins, Alejandro Sánchez-Gracia | text: the choice of statistics, assumptions and failure modes of skills/dnasp (DnaSP 0.6.1, a Python reimplementation by David De Lorenzo of the algorithms of DnaSP 6 by Julio Rozas and co-authors, whose CONTRIBUTORS.md credits them) at aff1e26, rewritten in new wording as this item's sequence-polymorphism/SKILL.md and sequence-polymorphism/usage-guide.md; no code is copied | `sequence-polymorphism/SKILL.md`, `sequence-polymorphism/usage-guide.md` |  |

Changes for Biorouter: Packaging only for the eight bioSkills components: front matter rewritten for Biorouter. Version 1.2.0 adds prs-reporting-gate, a reporting gate for one polygenic score and one person, written for Biorouter: its SKILL.md, usage-guide.md and references/score-audit.md restate the rule order, reason codes and numeric limits of the ClawBio PRS applicability gate and the score audits of prs-abstain in new wording, and its script, self-test and three invented examples are written for Biorouter. The sample-overlap rules and the research-use limits are added here. Version 1.3.0 adds variant-phewas and sequence-polymorphism, written for Biorouter: their SKILL.md, usage-guide.md and references restate in new wording the method of the ClawBio snp-phewas skill and the statistics guidance of the ClawBio dnasp skill, with the egress, privacy and input limits an independent security review asked for, and each has a helper script and a self-test on invented data written for Biorouter (no ClawBio code is copied). Also in 1.2.0: moved in: polygenic-risk (from clinical-databases, now population-genetics-polygenic-risk). Version 1.3.0 adds the components population-genetics-local-ancestry-and-ibd and population-genetics-demographic-inference.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### association-testing (`population-genetics-association-testing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:population-genetics/association-testing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### linkage-disequilibrium (`population-genetics-linkage-disequilibrium`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:population-genetics/linkage-disequilibrium`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### plink-basics (`population-genetics-plink-basics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:population-genetics/plink-basics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### population-structure (`population-genetics-population-structure`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:population-genetics/population-structure`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### rare-variant-association (`population-genetics-rare-variant-association`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:population-genetics/rare-variant-association`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### scikit-allel-analysis (`population-genetics-scikit-allel-analysis`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:population-genetics/scikit-allel-analysis`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### selection-statistics (`population-genetics-selection-statistics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:population-genetics/selection-statistics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### polygenic-risk (`population-genetics-polygenic-risk`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/polygenic-risk`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### prs-reporting-gate (`population-genetics-prs-reporting-gate`)

Adapted from ClawBio by Manuel Corpas; Rinat Rizvanov; ClawBio Hackathon Berlin 2026 (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [ClawBio](https://github.com/ClawBio/ClawBio).

References: Clinical use of current polygenic risk scores may exacerbate health disparities, by Alicia R. Martin and colleagues. Cite: Martin AR et al. Clinical use of current polygenic risk scores may exacerbate health disparities. Nature Genetics 51, 584-591 (2019); Improving reporting standards for polygenic scores in risk prediction studies, by Hannah Wand and colleagues. Cite: Wand H et al. Improving reporting standards for polygenic scores in risk prediction studies. Nature 591, 211-219 (2021); Tutorial: a guide to performing polygenic risk score analyses, by Shing Wan Choi, Timothy Shin-Heng Mak and Paul F. O'Reilly. Cite: Choi SW, Mak TS-H, O'Reilly PF. Tutorial: a guide to performing polygenic risk score analyses. Nature Protocols 15, 2759-2772 (2020).

Files written for Biorouter in this component:

- `prs-reporting-gate/scripts/prs_reporting_gate.py`: a deterministic gate, written for Biorouter on 2026-12-01, that reads the evidence about one polygenic score and one person and returns SUPPORTED, RAW_ONLY or ABSTAIN with reason codes and a rule trace; its limits are fixed and it never allows an absolute risk or a clinical use. In-house, Apache-2.0.
- `prs-reporting-gate/scripts/self_test.py`: a self-test of the gate on invented evidence, written for Biorouter on 2026-12-01. In-house, Apache-2.0.
- `prs-reporting-gate/examples/supported.json`: invented evidence that passes every rule. In-house, Apache-2.0.
- `prs-reporting-gate/examples/raw_only_intermediate_ancestry.json`: invented evidence for an intermediate ancestry placement and a partly overlapping evaluation cohort. In-house, Apache-2.0.
- `prs-reporting-gate/examples/abstain_sparse_genotype.json`: invented evidence for an unestablished build and a computable score that does not track the published one. In-house, Apache-2.0.

### variant-phewas (`population-genetics-variant-phewas`)

Adapted from ClawBio by Manuel Corpas; Aviv Madar (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [ClawBio](https://github.com/ClawBio/ClawBio).

References: Pan-UK Biobank genome-wide association analyses enhance discovery and resolution of ancestry-enriched effects, by Konrad J. Karczewski and colleagues. Cite: Karczewski KJ et al. Pan-UK Biobank genome-wide association analyses enhance discovery and resolution of ancestry-enriched effects. Nature Genetics 57, 2408-2417 (2025). doi:10.1038/s41588-025-02335-7; FinnGen provides genetic insights from a well-phenotyped isolated population, by Mitja I. Kurki and colleagues. Cite: Kurki MI et al. FinnGen provides genetic insights from a well-phenotyped isolated population. Nature 613, 508-518 (2023). doi:10.1038/s41586-022-05473-8; Diversity and scale: genetic architecture of 2068 traits in the VA Million Veteran Program, by Anurag Verma and colleagues. Cite: Verma A et al. Diversity and scale: genetic architecture of 2068 traits in the VA Million Veteran Program. Science 385, eadj1182 (2024). doi:10.1126/science.adj1182; Bias due to participant overlap in two-sample Mendelian randomization, by Stephen Burgess, Neil M. Davies and Simon G. Thompson. Cite: Burgess S, Davies NM, Thompson SG. Bias due to participant overlap in two-sample Mendelian randomization. Genetic Epidemiology 40, 597-608 (2016). doi:10.1002/gepi.21998.

Files written for Biorouter in this component:

- `variant-phewas/scripts/orient_and_compare.py`: a standard-library script, written for Biorouter on 2026-12-01, that re-expresses variant records on one effect allele, keeps every outcome as a row with a status, withholds the direction of a swapped strand-ambiguous record, refuses pairs that share participants, calls replication at 0.05 over the outcomes both catalogs carry with a readable file, and adds an all-biobanks class for three or more independent datasets; it reads one JSON file and makes no network call. In-house, Apache-2.0.
- `variant-phewas/scripts/self_test.py`: a self-test of the script on invented records, written for Biorouter on 2026-12-01. In-house, Apache-2.0.
- `variant-phewas/examples/invented_records.json`: invented records for three fictional datasets and one fictional variant. In-house, Apache-2.0.

### sequence-polymorphism (`population-genetics-sequence-polymorphism`)

Adapted from ClawBio by Manuel Corpas; David De Lorenzo; Julio Rozas and the DnaSP 6 authors (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [ClawBio](https://github.com/ClawBio/ClawBio).

References: DnaSP 6: DNA sequence polymorphism analysis of large data sets, by Julio Rozas, Albert Ferrer-Mata, Juan Carlos Sanchez-DelBarrio, Sara Guirao-Rico, Pablo Librado, Sebastian E. Ramos-Onsins and Alejandro Sanchez-Gracia. Cite: Rozas J et al. DnaSP 6: DNA sequence polymorphism analysis of large data sets. Molecular Biology and Evolution 34, 3299-3302 (2017). doi:10.1093/molbev/msx248; Statistical method for testing the neutral mutation hypothesis by DNA polymorphism, by Fumio Tajima. Cite: Tajima F. Statistical method for testing the neutral mutation hypothesis by DNA polymorphism. Genetics 123, 585-595 (1989); Adaptive protein evolution at the Adh locus in Drosophila, by John H. McDonald and Martin Kreitman. Cite: McDonald JH, Kreitman M. Adaptive protein evolution at the Adh locus in Drosophila. Nature 351, 652-654 (1991).

Files written for Biorouter in this component:

- `sequence-polymorphism/scripts/polymorphism_basics.py`: a standard-library script, written for Biorouter on 2026-12-01 from the published formulas, that computes segregating sites, haplotype diversity, pi, Watterson's theta and Tajima's D for one aligned FASTA with a stated missing-data rule, reports an undefined statistic as undefined and refuses input above its limits. In-house, Apache-2.0.
- `sequence-polymorphism/scripts/self_test.py`: a self-test of the script against a hand-worked example and a brute-force version, on invented alignments, written for Biorouter on 2026-12-01. In-house, Apache-2.0.
- `sequence-polymorphism/examples/invented_alignment.fas`: an invented alignment of eight sequences of 20 sites. In-house, Apache-2.0.

### demographic-inference (`population-genetics-demographic-inference`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

References: [PSMC](https://doi.org/10.1038/nature10231), by Heng Li and Richard Durbin. Cite: Li H, Durbin R. Inference of human population history from individual whole-genome sequences. Nature 475, 493-496 (2011); [MSMC2](https://github.com/stschiff/msmc2), by Stephan Schiffels and Ke Wang. Cite: Schiffels S, Wang K. MSMC and MSMC2: the multiple sequentially Markovian coalescent. Methods in Molecular Biology 2090, 147-166 (2020); [SMC++](https://github.com/popgenmethods/smcpp), by Jonathan Terhorst, John Kamm and Yun Song. Cite: Terhorst J, Kamm JA, Song YS. Robust and scalable inference of population history from hundreds of unphased whole genomes. Nature Genetics 49, 303-309 (2017); [moments](https://github.com/MomentsLD/moments), by Julien Jouganous, Simon Gravel and colleagues. Cite: Jouganous J, Long W, Ragsdale AP, Gravel S. Inferring the joint demographic history of multiple populations: beyond the diffusion approximation. Genetics 206, 1549-1567 (2017); [dadi](https://bitbucket.org/gutenkunstlab/dadi), by Ryan Gutenkunst and colleagues. Cite: Gutenkunst RN, Hernandez RD, Williamson SH, Bustamante CD. Inferring the joint demographic history of multiple populations from multidimensional SNP frequency data. PLoS Genetics 5, e1000695 (2009).

### local-ancestry-and-ibd (`population-genetics-local-ancestry-and-ibd`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

References: [FLARE](https://github.com/browning-lab/flare), by Sharon Browning, Brian Browning and Ryan Waples. Cite: Browning SR, Waples RK, Browning BL. Fast, accurate local ancestry inference with FLARE. American Journal of Human Genetics 110, 478-488 (2023); [RFMix](https://github.com/slowkoni/rfmix), by Brielin Maples, Simon Gravel, Eimear Kenny and Carlos Bustamante. Cite: Maples BK, Gravel S, Kenny EE, Bustamante CD. RFMix: a discriminative modeling approach for rapid and robust local-ancestry inference. American Journal of Human Genetics 93, 278-288 (2013); [hap-ibd](https://github.com/browning-lab/hap-ibd), by Ying Zhou, Sharon Browning and Brian Browning. Cite: Zhou Y, Browning SR, Browning BL. A fast and simple method for detecting identity-by-descent segments in large-scale data. American Journal of Human Genetics 106, 426-437 (2020).

## Ideas

- [PRSGuard](https://github.com/rinatrizvanov/prsguard-demo), a repository by Rinat Rizvanov, Timur Rizvanov, Takato Honda and Bradley Sheppard (MIT): the project the ClawBio PRS applicability gate says it originated in; credited as the origin of the gate's rule design only, no file of it is used. Ideas only, no text or code taken: skills/prs-applicability-gate/SKILL.md at aff1e26 (Maintenance, Provenance) names PRSGuard and its team as the origin; the repository's licence is MIT per the GitHub repository metadata; none of its text or code was read or taken for this item. Cite: PRSGuard, a ClawBio Boston Hackathon project (Rinat Rizvanov, Timur Rizvanov, Takato Honda, Bradley Sheppard).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
