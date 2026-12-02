# Provenance and credits: Clinical Databases

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `clinical-databases` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: clinical-databases at d91ed3d, as this item's README.md, acmg-classification/SKILL.md, acmg-classification/examples/acmg_classify.py and 37 more files | `README.md`, `acmg-classification/SKILL.md`, `acmg-classification/examples/acmg_classify.py`, `acmg-classification/usage-guide.md`, `clinvar-lookup/SKILL.md`, `clinvar-lookup/examples/clinvar_query.py`, `clinvar-lookup/usage-guide.md`, `dbsnp-queries/SKILL.md`, `dbsnp-queries/examples/dbsnp_lookup.py`, `dbsnp-queries/usage-guide.md`, `gnomad-frequencies/SKILL.md`, `gnomad-frequencies/examples/gnomad_query.py`, `gnomad-frequencies/usage-guide.md`, `hla-typing/SKILL.md`, `hla-typing/examples/optitype_workflow.sh`, `hla-typing/examples/t1k_workflow.sh`, `hla-typing/usage-guide.md`, `msi-detection/SKILL.md`, `msi-detection/examples/msi_detection.sh`, `msi-detection/usage-guide.md`, `myvariant-queries/SKILL.md`, `myvariant-queries/examples/query_myvariant.py`, `myvariant-queries/usage-guide.md`, `pharmacogenomics/SKILL.md`, `pharmacogenomics/examples/pharmgkb_query.py`, `pharmacogenomics/usage-guide.md`, `polygenic-risk/SKILL.md`, `polygenic-risk/examples/ldpred2_analysis.R`, `polygenic-risk/examples/prsice2_workflow.sh`, `polygenic-risk/usage-guide.md`, `somatic-signatures/SKILL.md`, `somatic-signatures/examples/mutsig_fitting.R`, `somatic-signatures/examples/sigprofiler_analysis.py`, `somatic-signatures/usage-guide.md`, `tumor-mutational-burden/SKILL.md`, `tumor-mutational-burden/examples/tmb_calculation.py`, `tumor-mutational-burden/usage-guide.md`, `variant-prioritization/SKILL.md`, `variant-prioritization/examples/prioritize_variants.py`, `variant-prioritization/usage-guide.md` |  |

Changes for Biorouter: Packaging only: front matter rewritten for Biorouter. Version 1.1.1 is a safety fix. pharmacogenomics/SKILL.md, usage-guide.md and examples/pharmgkb_query.py are rewritten so that genotype grouping is marked research only, never an individual dose, and fails closed: an unknown allele, a malformed diplotype or an uncalled gene is Indeterminate, an empty list is neither Avoid nor normal, a heterozygous DPYD\*2A scores 1.0 and CYP2C19 \*2/\*17 is Intermediate; examples/test_pgx_fail_closed.py (93 lines, written for Biorouter by the Baranzini Lab, Apache-2.0) tests it on invented genotypes. The example scripts of myvariant-queries, variant-prioritization, acmg-classification, clinvar-lookup, gnomad-frequencies and dbsnp-queries that send variants to myvariant.info, GeneBe, the ClinGen Allele Registry or NCBI Variation Services now refuse to run without public_variants_confirmed=True (in dbsnp-queries every function that sends a variant, HGVS string or rsID to NCBI Variation Services, in gnomad-frequencies the gnomAD browser call too), and each of those SKILL.md files gains a privacy section. msi-detection/examples/msi_detection.sh writes only into its own new output folder, and somatic-signatures/examples/mutsig_fitting.R builds its 96 context names for 96 rows. Version 1.1.1 also adds examples/test_egress_guards.py and msi-detection/examples/test_msi_validation.sh (written for Biorouter by the Baranzini Lab, Apache-2.0), which hold the variant-sending example functions to the public-variants confirmation: every NCBI Variation Services and gnomAD call in dbsnp-queries and gnomad-frequencies, annotate_variants of myvariant-queries, stage5_annotate_with_myvariant of variant-prioritization, genebe_api of acmg-classification and the ClinGen Allele Registry functions of clinvar-lookup, and msi_detection.sh to its input checks. Counted with git diff --numstat of the shipped folder against the pinned source (bioSkills commit d91ed3d, clinical-databases), whole files with front matter and blank lines included, not counting the LICENSE-UPSTREAM files and PROVENANCE.md: the 40 source files hold 8591 lines; 214 of those lines were removed or rewritten and 8377 are unchanged; 798 lines were added to those files (new text and the replacements of rewritten lines); and the three new test files add 254 lines written wholly for Biorouter. Of the 214 removed or rewritten lines, 155 are in pharmacogenomics (71 of the 498 lines of SKILL.md, 78 of the 191 lines of examples/pharmgkb_query.py and 6 of the 117 lines of usage-guide.md), and 418 of the 798 added lines are there too (214, 195 and 9). Version 1.1.1 changes the other files by front matter, privacy sections and egress guards only. pharmacogenomics/SKILL.md and pharmacogenomics/examples/pharmgkb_query.py are substantially rewritten by the Baranzini Lab (SKILL.md ships 641 lines, 214 of them added; pharmgkb_query.py ships 308 lines, 195 of them added); they stay under the MIT licence of the source because they derive from it, and only the three test files are written wholly for Biorouter.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### acmg-classification (`clinical-databases-acmg-classification`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/acmg-classification`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### clinvar-lookup (`clinical-databases-clinvar-lookup`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/clinvar-lookup`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### dbsnp-queries (`clinical-databases-dbsnp-queries`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/dbsnp-queries`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `dbsnp-queries/examples/test_egress_guards.py`: unit tests, written for Biorouter on 2026-12-01, that hold the variant-sending example functions of the dbsnp-queries, gnomad-frequencies, myvariant-queries, variant-prioritization (stage5_annotate_with_myvariant), acmg-classification and clinvar-lookup folders to its public-variants confirmation, on invented variants and with the network replaced by a recorder. In-house, Apache-2.0.

### gnomad-frequencies (`clinical-databases-gnomad-frequencies`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/gnomad-frequencies`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### hla-typing (`clinical-databases-hla-typing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/hla-typing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### msi-detection (`clinical-databases-msi-detection`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/msi-detection`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `msi-detection/examples/test_msi_validation.sh`: shell tests, written for Biorouter on 2026-12-01, that hold the output folder, sample id and thread checks of msi_detection.sh to exit 2 before any tool runs, on invented values. In-house, Apache-2.0.

### myvariant-queries (`clinical-databases-myvariant-queries`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/myvariant-queries`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### pharmacogenomics (`clinical-databases-pharmacogenomics`)

Adapted from bioSkills by GPTomics (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/pharmacogenomics`. Note: Rewritten by the Baranzini Lab for fail-closed, research-only use: genotype grouping is never an individual dose, and an unknown allele, a malformed diplotype, an uncalled gene or an empty list is Indeterminate instead of normal or Avoid. The additions sit on the MIT base of GPTomics bioSkills: of the three files that derive from it, 71 of 498 source lines of SKILL.md, 78 of 191 of examples/pharmgkb_query.py and 6 of 117 of usage-guide.md were removed or rewritten and 418 lines were added, so the shipped SKILL.md and pharmgkb_query.py are in large part Baranzini Lab text. Those files keep the source's MIT licence and copyright line; the unit tests beside them are the lab's own, under Apache-2.0.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `pharmacogenomics/examples/test_pgx_fail_closed.py`: unit tests, written for Biorouter on 2026-12-01, that hold the fail-closed pharmacogenomics grouping (unknown alleles, empty lists, heterozygous DPYD, CYP2C19 \*2/\*17) to its rules on invented genotypes, with no network. In-house, Apache-2.0.

### polygenic-risk (`clinical-databases-polygenic-risk`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/polygenic-risk`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### somatic-signatures (`clinical-databases-somatic-signatures`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/somatic-signatures`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### tumor-mutational-burden (`clinical-databases-tumor-mutational-burden`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/tumor-mutational-burden`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### variant-prioritization (`clinical-databases-variant-prioritization`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/variant-prioritization`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
