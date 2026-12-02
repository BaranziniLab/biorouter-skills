# Provenance and credits: Clinical Databases

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `clinical-databases` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: clinical-databases at d91ed3d, as this item's README.md, acmg-classification/SKILL.md, acmg-classification/examples/acmg_classify.py and 19 more files | `README.md`, `acmg-classification/SKILL.md`, `acmg-classification/examples/acmg_classify.py`, `acmg-classification/usage-guide.md`, `clinvar-lookup/SKILL.md`, `clinvar-lookup/examples/clinvar_query.py`, `clinvar-lookup/usage-guide.md`, `dbsnp-queries/SKILL.md`, `dbsnp-queries/examples/dbsnp_lookup.py`, `dbsnp-queries/usage-guide.md`, `gnomad-frequencies/SKILL.md`, `gnomad-frequencies/examples/gnomad_query.py`, `gnomad-frequencies/usage-guide.md`, `myvariant-queries/SKILL.md`, `myvariant-queries/examples/query_myvariant.py`, `myvariant-queries/usage-guide.md`, `pharmacogenomics/SKILL.md`, `pharmacogenomics/examples/pharmgkb_query.py`, `pharmacogenomics/usage-guide.md`, `variant-prioritization/SKILL.md`, `variant-prioritization/examples/prioritize_variants.py`, `variant-prioritization/usage-guide.md` |  |

Changes for Biorouter: Packaging only: front matter rewritten for Biorouter. Version 1.2.0: gnomad-frequencies/SKILL.md and examples/gnomad_query.py report an absent frequency as None and separate source 'absent' from 'no_faf95'; dbsnp-queries/SKILL.md and examples/dbsnp_lookup.py carry the complete RefSeq chromosome map; acmg-classification takes in the former variant-calling/clinical-interpretation: the ClinVar review-status, grpmax filtering allele frequency and reanalysis sections (references/clinvar-leads-and-reanalysis.md) and the triage example (examples/clinical_filter.py) are carried over as written, and references/framework-choice-and-oncogenicity.md, a section of SKILL.md and an end-to-end report script in usage-guide.md are written for Biorouter; research and review support only; moved out: somatic-signatures (now cancer-genomics/cancer-genomics-somatic-signatures), tumor-mutational-burden (now cancer-genomics/cancer-genomics-tumor-mutational-burden), msi-detection (now cancer-genomics/cancer-genomics-msi-detection), hla-typing (now immunoinformatics/immunoinformatics-hla-typing), polygenic-risk (now population-genetics/population-genetics-polygenic-risk).

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### acmg-classification (`clinical-databases-acmg-classification`)

Adapted from bioSkills by GPTomics (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/acmg-classification`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

Files written for Biorouter in this component:

- `acmg-classification/references/framework-choice-and-oncogenicity.md`: a framework-choice table (germline ACMG/AMP, somatic AMP/ASCO/CAP tiers, somatic ClinGen/CGC/VICC oncogenicity) and the Horak 2022 point scale and thresholds, written for Biorouter on 2026-12-01; the criterion definitions are left to the paper. In-house, Apache-2.0.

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

### gnomad-frequencies (`clinical-databases-gnomad-frequencies`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/gnomad-frequencies`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### hla-typing (`clinical-databases-hla-typing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `immunoinformatics/immunoinformatics-hla-typing`. Source path: `GPTomics/bioSkills:clinical-databases/hla-typing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### msi-detection (`clinical-databases-msi-detection`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `cancer-genomics/cancer-genomics-msi-detection`. Source path: `GPTomics/bioSkills:clinical-databases/msi-detection`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### myvariant-queries (`clinical-databases-myvariant-queries`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/myvariant-queries`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### pharmacogenomics (`clinical-databases-pharmacogenomics`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/pharmacogenomics`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### polygenic-risk (`clinical-databases-polygenic-risk`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `population-genetics/population-genetics-polygenic-risk`. Source path: `GPTomics/bioSkills:clinical-databases/polygenic-risk`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### somatic-signatures (`clinical-databases-somatic-signatures`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `cancer-genomics/cancer-genomics-somatic-signatures`. Source path: `GPTomics/bioSkills:clinical-databases/somatic-signatures`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### tumor-mutational-burden (`clinical-databases-tumor-mutational-burden`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0. Status: merged into `cancer-genomics/cancer-genomics-tumor-mutational-burden`. Source path: `GPTomics/bioSkills:clinical-databases/tumor-mutational-burden`.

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
