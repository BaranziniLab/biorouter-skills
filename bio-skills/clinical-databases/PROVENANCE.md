# Provenance and credits: Clinical Databases

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `clinical-databases` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: clinical-databases at d91ed3d, as this item's README.md, acmg-classification/SKILL.md, acmg-classification/examples/acmg_classify.py and 19 more files | `README.md`, `acmg-classification/SKILL.md`, `acmg-classification/examples/acmg_classify.py`, `acmg-classification/usage-guide.md`, `clinvar-lookup/SKILL.md`, `clinvar-lookup/examples/clinvar_query.py`, `clinvar-lookup/usage-guide.md`, `dbsnp-queries/SKILL.md`, `dbsnp-queries/examples/dbsnp_lookup.py`, `dbsnp-queries/usage-guide.md`, `gnomad-frequencies/SKILL.md`, `gnomad-frequencies/examples/gnomad_query.py`, `gnomad-frequencies/usage-guide.md`, `myvariant-queries/SKILL.md`, `myvariant-queries/examples/query_myvariant.py`, `myvariant-queries/usage-guide.md`, `pharmacogenomics/SKILL.md`, `pharmacogenomics/examples/clinpgx_query.py`, `pharmacogenomics/usage-guide.md`, `variant-prioritization/SKILL.md`, `variant-prioritization/examples/prioritize_variants.py`, `variant-prioritization/usage-guide.md` |  |
| [ClawBio](https://github.com/ClawBio/ClawBio): `ClawBio/ClawBio`, `skills/pharmgx-reporter/SKILL.md, skills/pharmgx-reporter/pharmgx_reporter.py, clawbio/common/parsers.py` | commit `aff1e26a51ef`, taken 2026-12-01 | MIT; Copyright (c) 2026 Manuel Corpas | ClawBio contributors; people: Manuel Corpas, Jay Moore, Cameron Lloyd, abotescu20-maker, zhihaovme50 | text: the array-file handling and report limits of the pharmgx-reporter skill and its shared genotype parser at aff1e26 (format detection, no-call handling, genome-build check from five panel positions with the withhold-everything rule for an unknown build, rsID-based calling, MTHFR strand detection, structural and repeat alleles a chip cannot see, phase ambiguity, n-of-m SNP coverage and the data-quality block), restated in new wording and tightened (partial calls, strand of palindromic SNPs, duplicate rows) as this item's pharmacogenomics/references/array-input-rules.md; no code is copied. Its dose-aware drug lines, AVOID, CAUTION and STANDARD buckets and single-drug mode were left out, and its code was read as data and not run. | `pharmacogenomics/references/array-input-rules.md` |  |

Changes for Biorouter: Packaging only: front matter rewritten for Biorouter. Version 1.1.1 is a safety fix. pharmacogenomics/SKILL.md, usage-guide.md and examples/clinpgx_query.py are rewritten so that genotype grouping is marked research only, never an individual dose, and fails closed: an unknown allele, a malformed diplotype or an uncalled gene is Indeterminate, an empty list is neither Avoid nor normal, a heterozygous DPYD\*2A scores 1.0 and CYP2C19 \*2/\*17 is Intermediate; examples/test_pgx_fail_closed.py (93 lines, written for Biorouter by the Baranzini Lab, Apache-2.0) tests it on invented genotypes. The example scripts of myvariant-queries, variant-prioritization, acmg-classification, clinvar-lookup, gnomad-frequencies and dbsnp-queries that send variants to myvariant.info, GeneBe, the ClinGen Allele Registry or NCBI Variation Services now refuse to run without public_variants_confirmed=True (in dbsnp-queries every function that sends a variant, HGVS string or rsID to NCBI Variation Services, in gnomad-frequencies the gnomAD browser call too), and each of those SKILL.md files gains a privacy section. msi-detection/examples/msi_detection.sh (now in cancer-genomics) writes only into its own new output folder, and somatic-signatures/examples/mutsig_fitting.R (now in cancer-genomics) builds its 96 context names for 96 rows. Version 1.1.1 also adds examples/test_egress_guards.py and msi-detection/examples/test_msi_validation.sh (now in cancer-genomics; written for Biorouter by the Baranzini Lab, Apache-2.0), which hold the variant-sending example functions to the public-variants confirmation: every NCBI Variation Services and gnomAD call in dbsnp-queries and gnomad-frequencies, annotate_variants of myvariant-queries, stage5_annotate_with_myvariant of variant-prioritization, genebe_api of acmg-classification and the ClinGen Allele Registry functions of clinvar-lookup, and msi_detection.sh to its input checks. pharmacogenomics/SKILL.md and pharmacogenomics/examples/clinpgx_query.py are substantially rewritten by the Baranzini Lab; they stay under the MIT licence of the source because they derive from it, and only the three test files are written wholly for Biorouter. Version 1.2.0: gnomad-frequencies/SKILL.md and examples/gnomad_query.py report an absent frequency as None and separate source 'absent' from 'no_faf95'; dbsnp-queries/SKILL.md and examples/dbsnp_lookup.py carry the complete RefSeq chromosome map; acmg-classification takes in the former variant-calling/clinical-interpretation: the ClinVar review-status, grpmax filtering allele frequency and reanalysis sections (references/clinvar-leads-and-reanalysis.md) and the triage example (examples/clinical_filter.py) are carried over as written, and references/framework-choice-and-oncogenicity.md, a section of SKILL.md and an end-to-end report script in usage-guide.md are written for Biorouter; research and review support only; moved out: somatic-signatures (now cancer-genomics/cancer-genomics-somatic-signatures), tumor-mutational-burden (now cancer-genomics/cancer-genomics-tumor-mutational-burden), msi-detection (now cancer-genomics/cancer-genomics-msi-detection), hla-typing (now immunoinformatics/immunoinformatics-hla-typing), polygenic-risk (now population-genetics/population-genetics-polygenic-risk). The line counts above are as of the earlier version and do not include the version 1.1.1 edits. Version 1.2.1: pharmacogenomics/SKILL.md, usage-guide.md and the example (renamed from pharmgkb_query.py to clinpgx_query.py, and its test file reads the new name) use the ClinPGx name for PharmGKB, the api.clinpgx.org host and the data/guidelineAnnotation guideline endpoint, fix the live-lookup printout to read relatedChemicals and levelOfEvidence.term, and point routine lookups at the Public Bio Databases extension (unifiedpublicdatabaselookupagent); no dosing text or fail-closed rule changed. Version 1.3.0 adds a research-review mode and array-input rules to pharmacogenomics, counted with git diff --numstat against the 1.2.1 tree: pharmacogenomics/SKILL.md (49 lines added and 22 removed, the version and credit lines of its front matter among them) gains two sections (research-review mode and array input), three failure modes and two related-skill lines; the CYP2B6 and CYP3A5 bullets, failure modes 1 and 7, the warfarin, P2Y12 and HLA text and the study figures (an 80 mg simvastatin study condition, the 47-55% IWPC model fit) are rewritten or marked as study conditions, not recommendations, so that no line states a dose, a dose direction, a drug choice or a per-person action; pharmacogenomics/usage-guide.md (21 lines added and 11 removed) has its example prompts, the warfarin prompt, the HLA prompts and the CYP3A5 line rewritten as cohort-level counts and research only; the bundle README.md (3 lines added and 2 removed) changes its pharmacogenomics row and its warfarin example prompt; and the metadata.version line of each of the other 11 SKILL.md files of the bundle is raised to 1.3.0 (1 line replaced in each). pharmacogenomics/references/array-input-rules.md (52 lines) is adapted from the input handling and report limits of the ClawBio pharmgx-reporter skill and its shared genotype parser (MIT) and stays under that licence; its dose-aware drug lines, drug buckets and single-drug mode are not taken. pharmacogenomics/references/research-review-mode.md (59 lines), examples/array_input_checks.py (187 lines, an empty SNP list is Indeterminate) and examples/test_array_input_checks.py (179 lines) are written for Biorouter by the Baranzini Lab, the first with the report layout of the ClawBio skill as an idea only. A guard test (scripts/test_j_h02e_fixes.py) scans every text file of the component for dose figures, dose directions and per-person actions, and passes only the exact lines it lists as study conditions or prohibitions. The research-review text is research and evidence review only: it gives no individual dose, drug choice or treatment change.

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

Adapted from bioSkills by GPTomics (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:clinical-databases/pharmacogenomics`. Note: Rewritten by the Baranzini Lab for fail-closed, research-only use: genotype grouping is never an individual dose, and an unknown allele, a malformed diplotype, an uncalled gene or an empty list is Indeterminate instead of normal or Avoid. The additions sit on the MIT base of GPTomics bioSkills: of the three files that derive from it, 71 of 498 source lines of SKILL.md, 78 of 191 of examples/pharmgkb_query.py and 6 of 117 of usage-guide.md were removed or rewritten and 418 lines were added, so the shipped SKILL.md and pharmgkb_query.py are in large part Baranzini Lab text. Those files keep the source's MIT licence and copyright line; the unit tests beside them are the lab's own, under Apache-2.0. Version 1.3.0 adds references/array-input-rules.md, adapted from the input handling and report limits of the ClawBio pharmgx-reporter skill (MIT, Manuel Corpas) and kept under that licence, and the lab's own research-review mode, array checks and tests.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills), [ClawBio](https://github.com/ClawBio/ClawBio).

Files written for Biorouter in this component:

- `pharmacogenomics/examples/test_pgx_fail_closed.py`: unit tests, written for Biorouter on 2026-12-01, that hold the fail-closed pharmacogenomics grouping (unknown alleles, empty lists, heterozygous DPYD, CYP2C19 \*2/\*17) to its rules on invented genotypes, with no network. In-house, Apache-2.0.
- `pharmacogenomics/references/research-review-mode.md`: written for Biorouter on 2026-12-01: the research-review procedure, output template, refusal pattern and reviewer checklist for pharmacogenomic questions (no individual dose, drug choice or treatment change; fails closed; a real person's genotype only on a private model); the data-quality-block-first layout is an idea from the ClawBio pharmgx-reporter report, with no text taken. In-house, Apache-2.0.
- `pharmacogenomics/examples/array_input_checks.py`: stdlib Python, written for Biorouter on 2026-12-01, that applies the array-input rules (format layouts, no-calls, partial calls, build check against five Ensembl-checked positions, strand and palindromic-SNP handling, duplicate rows, n-of-m coverage) to in-memory lines and returns a data-quality block holding counts and reasons, never genotypes; reads no file, sends nothing, copies no ClawBio code. In-house, Apache-2.0.
- `pharmacogenomics/examples/test_array_input_checks.py`: unit tests, written for Biorouter on 2026-12-01, that hold the array-input checks to their rules on invented genotypes and invented rsIDs, with no network and no files. In-house, Apache-2.0.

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
