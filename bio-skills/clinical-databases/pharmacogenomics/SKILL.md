---
name: clinical-databases-pharmacogenomics
description: Research and evidence review only, never an individual dose or treatment change. Queries ClinPGx (formerly PharmGKB) / CPIC / DPWG for drug-gene evidence; calls CYP2D6/CYP2C9/CYP2C19/DPYD/TPMT/NUDT15/UGT1A1/SLCO1B1 star alleles and phenotype groups with PharmCAT, Cyrius (CYP2D6 structural variants), Aldy, Stargazer; applies CPIC activity-score translation that fails closed (unknown or untyped alleles are indeterminate). Use when reviewing pharmacogenomic evidence, comparing CPIC vs DPWG guidance, studying star-allele calling in research cohorts, or reviewing HLA risk-allele and compound TPMT+NUDT15 thiopurine literature. A real person's genotype (a diplotype, carried rsIDs, a VCF, BAM or direct-to-consumer file, or caller output for a sample) belongs only in a chat on a private model.
license: MIT
tool_type: mixed
primary_tool: PharmCAT
user-invocable: false
metadata:
  version: "1.3.0"
  upstream: "GPTomics/bioSkills@d91ed3d"
  origin: "adapted"
  credit: "Adapted from bioSkills by GPTomics (MIT) and 1 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

## Version Compatibility

Reference examples tested with: PharmCAT 2.13+, Cyrius 1.1+ (Chen 2021), Aldy 4.0+, Stargazer 2.0+, StarPhase 1.0+ (PacBio HiFi), HIBAG 1.40+, requests 2.31+, pandas 2.2+. CPIC guideline versions are gene-specific; PharmVar releases are quarterly. DPYD dosing uses the CPIC gene activity-score system (Amstutz 2018 *Clin Pharmacol Ther* 103:210, the 2017-update guideline); the CPIC 2025 TPMT/NUDT15 update (Maillard et al. 2026, see References) is the source for compound TPMT+NUDT15 IM; this skill states no dose from it.

Before using code patterns, verify installed versions match. If versions differ:
- Python: `pip show <package>` then `help(module.function)` to check signatures
- CLI: `<tool> --version` then `<tool> --help` to confirm flags

If code throws ImportError, AttributeError, or TypeError, introspect the installed package and adapt the example to match the actual API rather than retrying. PharmVar is the authoritative star-allele source (`https://www.pharmvar.org`); the older Human CYP Allele Nomenclature Database was deprecated in 2017.

# Pharmacogenomics; Star Alleles, Activity Scores, and CPIC/DPWG Guidance

**'Which CYP2D6 phenotype group does this diplotype fall in, and what do CPIC and DPWG say about it?'** -> Call star alleles (haplotype-level), translate diplotype -> activity score -> phenotype group, and cite the guideline text. This skill is for research and evidence review.

## Research use only: never an individual dose or treatment change

- Nothing in this skill, its code or its examples is dosing advice. Do not use its output to start, stop, switch or change the dose of any drug for a real person. Prescribing decisions belong to a clinician working from the current CPIC or DPWG guideline text and a validated clinical test report.
- The code **fails closed**. An allele that is not in a table, a malformed diplotype, an uncounted copy number, an unphased pair that changes the score, or a gene whose variants were not all called gives `Indeterminate`, never a "normal" guess. An empty result is not a finding: "no variant listed" is not "normal", and "no match" is not "safe".
- A real person's genotype (a diplotype, carried rsIDs, a VCF, BAM or direct-to-consumer file, or caller output for a sample) belongs only in a chat on a private model. The ClinPGx and CPIC lookups here send only public gene symbols. For routine live lookups (gene, drug-gene annotations, guideline records) install the Public Bio Databases extension (`unifiedpublicdatabaselookupagent`) from the Biorouter marketplace, which reaches ClinPGx for you; the code below is for scripts and teaching.
- The tables are a selection of the guideline, copied for illustration. Check every value against the current CPIC and PharmVar release before relying on it in a paper.

- CLI (recommended): `pharmcat -vcf input.vcf.gz -o pharmcat_out`; CPIC-recommended, single-tool reporting
- CLI (CYP2D6 SV-aware): `cyrius -m sample.bam -o cyrius_out`; mandatory addition for CYP2D6
- CLI (multi-gene CN-aware): `aldy genotype -p illumina sample.bam`; alternative
- CLI (long-read 8-field): PacBio HiFi `starphase`; transplant-grade including HLA
- R (SNP-array): HIBAG for HLA-B*57:01/B*15:02/B*58:01/A*31:01 imputation
- API: `requests.get('https://api.clinpgx.org/v1/data/clinicalAnnotation', ...)` (PharmGKB was renamed ClinPGx; `api.pharmgkb.org` is the former host and no longer connects)

## Research-review mode

Use this mode for every question that touches a named person, a patient, a prescription, "what should I take" or a genotype file. It is a fixed way to answer as an evidence review: restate the question as a research question, classify the input (public, cohort summary or an individual's genotype, which stays on a private model), check array input first, group with the fail-closed helpers, cite each guideline with its version and section, show CPIC and DPWG side by side where they differ, list limits, and end with the fixed paragraph that the review gives no dose, drug choice or treatment change. A request for a dose or a drug to take or avoid gets the refusal pattern, not a "for reference" number. Full procedure, output template, refusal pattern and a reviewer checklist: `references/research-review-mode.md`. A person reads the clinical text before release.

## Array input (23andMe, AncestryDNA, MyHeritage, array VCF)

A chip reads a fixed list of positions and reports a missing read as a quiet gap, so it must be checked before any star allele is derived. Call by rsID; check the build and withhold every gene when it matches neither GRCh37 nor GRCh38; treat `--`, `00`, partial calls and `D`/`I` codes as missing; never read the strand of a homozygous A/T or C/G call from its letters; treat conflicting repeated rsIDs as Indeterminate; treat CYP2D6 copy number, UGT1A1\*28 and CYP3A5\*7 as not assessable; call a gene only when every panel SNP was read, and print the data-quality block before any gene. A missing or withheld gene is never "normal". The fourteen rules and the build table are in `references/array-input-rules.md`; `examples/array_input_checks.py` implements them on in-memory lines and `examples/test_array_input_checks.py` holds them to invented genotypes.

## Governance: CPIC vs DPWG vs ClinPGx vs FDA

These four authorities are routinely conflated. They differ in scope, scale, and recommendations:

| Authority | Scope | Output | Anchors |
|-----------|-------|--------|---------|
| **CPIC** (US Clinical Pharmacogenetics Implementation Consortium) | Once a result is available, what to prescribe | Level A/B/C/D gene-drug pair + strength of recommendation per phenotype + evidence quality | ~26 guidelines, ~25 genes, 100+ drugs as of 2026 |
| **DPWG** (Dutch Pharmacogenetics Working Group) | Whether to test AND what to prescribe | 5-pt (0-4) evidence + 7-pt (AA-F) clinical-relevance scale | G-Standaard (Dutch EHR-integrated); RCT-validated via PREPARE |
| **ClinPGx (formerly PharmGKB) clinical annotation levels** | Evidence cataloguing | 1A/1B/2A/2B/3/4 | 1A = guideline OR medical-society OR PGRN/eMERGE implementation; NOT pure evidence |
| **FDA Table of Pharmacogenomic Biomarkers** | Drug label info | ~300 drugs (informational) | NOT an actionability list; many entries are dosing-suggestion-only |
| **FDA Table of Pharmacogenetic Associations** | Actionable subset | Closer to CPIC | Compare head-to-head with CPIC |

**Bank et al 2018** *Clin Pharmacol Ther* 103:599 (DOI 10.1002/cpt.762) is the canonical CPIC-vs-DPWG comparison. Notable disagreements:
- CYP2D6 IM + multiple antidepressants: DPWG actionable; CPIC says insufficient evidence.
- HLA-B*15:11 carbamazepine: DPWG actionable; CPIC silent.
- CYP2C19 IM + voriconazole: CPIC and DPWG differ in the size of the dosing recommendation; compare the two guideline texts.

**Common PGx-evidence critiques:** (1) EUR over-representation in discovery cohorts; (2) most PGx RCTs are open-label / prescriber-unblinded; (3) publication bias in antiseizure PGx may overstate effects ~2x; (4) subjective composite endpoints.

## ClinPGx Clinical Annotation Levels: What 1A Actually Means

| Level | Requirement |
|-------|-------------|
| **1A** | Variant-drug pair appears in CPIC guideline OR medical-society guideline OR is implemented at a PGRN/eMERGE site |
| **1B** | Replication in multiple cohorts; preponderance of evidence; no formal guideline yet |
| **2A** | Replicated association in a VIP (Very Important Pharmacogene) |
| **2B** | Replicated association in non-VIP gene |
| **3** | Single significant association OR mixed-evidence variant-drug pair |
| **4** | In vitro / case report / molecular evidence only |

1A does NOT require RCT evidence; mechanism + guideline status suffices.

## Star Allele Nomenclature (PharmVar)

PharmVar (`https://www.pharmvar.org`) is authoritative for: CYP1A1, CYP1A2, CYP1B1, CYP2A6, CYP2A13, CYP2B6, CYP2C8, CYP2C9, CYP2C19, CYP2D6, CYP2E1, CYP2F1, CYP2J2, CYP2R1, CYP2S1, CYP2W1, CYP3A4, CYP3A5, CYP3A7, CYP3A43, CYP4A11, CYP4F2, CYP19A1, CYP26A1, DPYD, NUDT15, SLCO1B1, TPMT.

**A star allele is a haplotype, not a single variant.** *Suballeles* (*1.001, *1.002, etc.) encode the exact SNV+indel pattern within a defined functional haplotype.

**The *1 reference is the PharmVar consensus reference, NOT biological wild type.** Defined as the absence of all known functional variants at the locus.

### CYP2D6 Activity Scores (Caudle 2020 *Clin Transl Sci*; DOI 10.1111/cts.12692)

| Phenotype | Activity score (AS) range |
|-----------|--------------------------|
| **PM (Poor Metabolizer)** | 0 |
| **IM (Intermediate Metabolizer)** | 0 < AS < 1.25 |
| **NM (Normal Metabolizer)** | 1.25 <= AS <= 2.25 |
| **UM (Ultra-rapid)** | AS > 2.25 |

Key per-allele activity values (selected):

| Allele | Activity | Notes |
|--------|----------|-------|
| \*1, \*2, \*35 | 1.0 | Normal |
| \*3, \*4, \*5 (gene deletion), \*6, \*7, \*8, \*11, \*12, \*15, \*19, \*20, \*36, \*40, \*42 | 0 | No function |
| \*9, \*41, \*17, \*29 | 0.5 | Decreased function (substrate-specific caveats for \*17) |
| **\*10** | **0.25** | **Caudle 2020 RESET from 0.5 to 0.25**; reclassified large fractions of East-Asian populations to IM |
| \*68 | 0 | Hybrid; non-functional |

**\*4xN is clinically silent:** a no-function allele multiplied by N is still no-function. Reporting *4xN as UM is the most-common reportable error in clinical PGx.

### CYP2D6 Structural Complexity

CYP2D6 on 22q13.2 sits adjacent to the highly-similar CYP2D7 pseudogene. Four classes of structural variant that no SNV-only caller can resolve:

1. **Gene deletion (\*5):** ~13 kb deletion; activity 0; diagnostic *REP6/REP7* breakpoint.
2. **Gene duplication/multiplication (\*1xN, \*2xN, \*4xN, \*10xN, \*17xN, \*35xN, \*36xN):** Tandem copies; clinical impact depends on which allele is amplified; **\*4xN is clinically silent**.
3. **CYP2D7 -> CYP2D6 hybrids (\*13):** Pseudogene fused 5'; non-functional.
4. **CYP2D6 -> CYP2D7 hybrids (\*36, \*61, \*63, \*68, \*83):** 5' CYP2D6 with 3' pseudogene exon 9 conversion; typically embedded in duplications upstream of *10 (East Asian) or upstream of *4 (European).

**GATK / DeepVariant alone cannot call any of these.** They operate on multi-mapper-filtered BAMs; 97%+ identity between CYP2D6 and CYP2D7 produces silent miscalls of every \*5, \*13, \*36, \*68, \*4xN sample.

## Algorithmic Taxonomy: Star Allele Callers

| Tool | CYP2D6 SV | CYP2D6 CN | Other PGx genes | Phased | Validation | Fails when |
|------|-----------|-----------|-----------------|--------|------------|-----------|
| **PharmCAT** (Sangkuhl 2020 *Clin Pharmacol Ther*) | No (consumes outside SV calls) | No | 21 CPIC genes; full clinical reporting | Phased or unphased VCF | High; CPIC reference | CYP2D6 SV-rich samples need Cyrius/StellarPGx upstream |
| **Cyrius** (Chen 2021 *Pharmacogenomics J*) | **Yes (99.3% concordance)** | **Yes** | CYP2D6 only | Phased haplotypes | GeT-RM 99.3% | Other genes (single-purpose tool) |
| **BCyrius** (PubMed 39901590, 2025) | Yes (extended) | Yes | CYP2D6 only | Phased | Extended SV diversity | Other genes |
| **Aldy v4** (Numanagic 2018 *Nat Commun*) | Yes | Yes | CYP2D6, CYP2A6, CYP2B6, etc. | Phased | GeT-RM 82-87% (CYP2D6) | Less accurate than Cyrius for CYP2D6 |
| **Stargazer** (Lee 2019 *Genet Med*) | Limited | Yes | ~50 PGx genes | Statistical phasing | ~84% (CYP2D6) | Fails on rare alleles; statistical phasing is unstable |
| **StellarPGx** | Yes (~99%) | Yes | CYP2D6 + others | Phased | GeT-RM ~99% | Less widely deployed than Cyrius |
| **Astrolabe** (proprietary, formerly Constellation) | Yes | Yes | Multi-gene | Proprietary | Industry-validated | License required |
| **StarPhase** (PacBio HiFi 2024+) | Yes | Yes | All CPIC Level A genes + HLA | Native phasing | Long-read gold standard | Requires PacBio HiFi |

**Canonical clinical workflow 2024-2026:** PharmCAT for the panel + Cyrius (or StellarPGx) for CYP2D6 SVs + dedicated HLA typer (T1K, OptiType, HLA-LA) for HLA.

Twesigomwe 2020 *npj Genom Med*: inter-tool discordance 10-18% on CYP2D6; nearly all in samples carrying SVs.

## HLA-Drug Associations: Mechanistically Distinct from CYP

HLA associations are **idiosyncratic immune reactions**, not dose-response phenomena. Effect sizes (OR 50-1000+) far exceed any CYP polymorphism. The published rationale for testing is carrier status, not a dose-response relationship.

| Allele | Drug | Reaction | Population | Landmark |
|--------|------|----------|------------|----------|
| **HLA-B\*57:01** | Abacavir | HSS | All ancestries (5-8% NFE) | Mallal 2008 *NEJM* (PREDICT-1) |
| **HLA-B\*15:02** | Carbamazepine, oxcarbazepine, phenytoin, lamotrigine (weaker) | SJS/TEN | Han Chinese, Thai, Malay, Indian (>=5%) | Chung 2004 *Nature*; FDA black-box 2007 |
| **HLA-A\*31:01** | Carbamazepine | DRESS, MPE, SJS/TEN | Europeans (2-5%), Japanese | McCormack 2011 *NEJM* |
| **HLA-B\*58:01** | Allopurinol | SJS/TEN, DRESS | Han Chinese (10-15%), Thai, Korean | Hung 2005 *PNAS* (OR ~580) |
| **HLA-B\*13:01** | Dapsone | DDS | Han Chinese, SE Asian | Zhang 2013 *NEJM* |
| **HLA-B\*35:02** (NOT \*35:01) | Minocycline | DILI | All | Urban 2017 *J Hepatol* |
| **HLA-B\*35:01** | TMP-SMX | DILI, DRESS-like | African American | Li 2021 *Hepatology* |
| **HLA-B\*14:01** | TMP-SMX | DILI | European American (OR 9.20) | Li 2021 |
| **HLA-A\*33:01/03** | Terbinafine | DILI | Multi-ancestry | Nicoletti 2017 |
| **HLA-DRB1\*15:01-DQB1\*06:02 haplotype** | Amoxicillin-clavulanate | DILI | Europeans | Stephens 2013 |
| **HLA-B\*15:13** | Phenytoin | SJS | Malaysian | Chang 2017 |

**Critical:** HLA screening requires 4-field resolution. \*57:01 (abacavir risk) vs \*57:03 (no risk); \*35:02 (minocycline DILI) vs \*35:01 (TMP-SMX DILI). See `immunoinformatics/hla-typing` for typing.

## Non-CYP Pharmacogenes: Variant-Level Detail

### DPYD (5-FU / Capecitabine / Tegafur); Activity Score Framework

The CPIC DPYD guideline (Amstutz 2018 *Clin Pharmacol Ther* 103:210) uses a **gene activity score** system. Activity values: normal-function = 1.0, decreased = 0.5, no function = 0.

| Variant | rsID | Allele | Activity |
|---------|------|--------|----------|
| c.1905+1G>A | rs3918290 | DPYD*2A | 0 (splice disruption) |
| c.1679T>G | rs55886062 | DPYD*13 (p.I560S) | 0 |
| c.2846A>T | rs67376798 | (p.D949V) | 0.5 |
| c.1129-5923C>G / c.1236G>A (HapB3) | rs56038477 / rs75017182 | HapB3 | 0.5 |

Gene AS = the sum of the two alleles' activities, where each allele takes the lowest activity of the variants it carries (phase matters: two variants on one allele score differently from the same two on separate alleles). One heterozygous no-function allele (for example DPYD\*2A) with one reference allele is AS 1.0, not 0. CPIC groups scores as AS 2 normal, AS 1 to 1.5 intermediate and AS 0 to 0.5 poor metabolizer; the action for each group depends on the drug and is in the current CPIC DPYD guideline, which a clinician applies. This skill gives the group, never a dose.

c.85T>C (DPYD\*9A) is NOT in the CPIC actionable set despite frequent commercial reporting; evidence does not support clinical decrement.

EU universal pre-treatment testing standard since Henricks 2018 *Lancet Oncol* (a published trial result, not a recommendation: in that study genotype-guided dosing lowered severe fluoropyrimidine toxicity in DPYD variant carriers, e.g. DPYD*2A grade >=3 toxicity RR 2.87 -> 1.31) and EMA 2020 endorsement. US lags; ASCO/NCCN moved 2022-2024.

### TPMT + NUDT15 (Thiopurines); 2025 Update

Maillard 2026 *Clin Pharmacol Ther* update covers **compound TPMT/NUDT15 IM**, a different CPIC category from single-gene IM; see that paper for what it says for this group.

| Gene | Variant | Activity | Population |
|------|---------|----------|-----------|
| TPMT *2 | c.238G>C | 0 | -- |
| TPMT *3A | c.460G>A + c.719A>G | 0 | EUR-common |
| TPMT *3B | c.460G>A | 0 | -- |
| TPMT *3C | c.719A>G | 0 | AFR / EAS dominant |
| NUDT15 *3 | c.415C>T (rs116855232) | 0 | ~9.8% East Asian; <1% EUR |

NUDT15 *3 is the **dominant thiopurine determinant in East Asians**; TPMT-alone testing misses these patients (Yang 2015 *J Clin Oncol*).

### UGT1A1 (Irinotecan, Atazanavir)

- \*28 (TA7 promoter repeat vs \*1 = TA6, \*37 = TA8); EUR-common
- \*6 (c.211G>A, p.G71R); East Asian dominant
- Higher severe-neutropenia risk in \*28/\*28 carriers receiving irinotecan, reported in the trials and meta-analyses (an evidence finding, not a dose or a recommendation)

### CYP2C19 + Clopidogrel; The Most-Litigated Pair

- **Pare 2010** *NEJM*: no benefit of clopidogrel in \*2 carriers in CURE/ACTIVE-A.
- **TAILOR-PCI** (Pereira 2020 *JAMA*): 5,302 patients post-PCI; primary endpoint MACE @12mo HR 0.66, **p=0.06 (negative by pre-specified alpha)** but positive in sensitivity analyses.
- **Pereira NL et al 2021 meta-analysis** (7 RCTs, 15,949 patients): ~30% MACE reduction in CYP2C19 LOF carriers (*JACC Cardiovasc Interv* 14:739).
- **Consensus 2024 (ACC/AHA/ESC):** genotype-guided therapy reasonable; strongest in post-PCI ACS.

### Warfarin (CYP2C9 + VKORC1 + CYP4F2)

- **EU-PACT 2013** *NEJM*: PGx dosing positive (European).
- **COAG 2013** *NEJM*: PGx dosing negative; worse in African Americans because algorithm omitted CYP2C9 \*5, \*6, \*8, \*11 alleles common in African ancestry. **Paradigmatic ancestry-algorithm failure** (Daneshjou 2014 *Blood*).
- IWPC algorithm explains 47-55% of dose variance (a published model fit, not a recommendation).

### SLCO1B1 + Simvastatin

- rs4149056 (c.521T>C, p.V174A); OR 4.5 per C allele for myopathy at the 80 mg simvastatin dose of SEARCH 2008 *NEJM* (a study condition, not a recommendation).
- 2022 CPIC update broadened to all statins with SLCO1B1 substrate behavior.

### Other Actionable

- **CYP2B6 *6** (c.516G>T + c.785A>G): slow-metabolizer genotypes (including *6/*6) were linked to higher efavirenz exposure in the ENCORE1 trial, which compared a reduced-dose arm with the standard arm in treatment-naive HIV patients (a trial design, not a recommendation). Report it as a trial finding and cite the current CPIC guideline; do not state a dose.
- **CYP3A5 *3** (rs776746): non-expressers (\*3, \*6, \*7) are the *common* state in non-AFR; expressers have lower tacrolimus exposure at the same dose in published cohorts; the current CPIC guideline, not this skill, gives any dosing advice.
- **G6PD** (CPIC 2022 Gammal 2023): X-linked; female heterozygotes have mosaic activity that single-timepoint assay misclassifies.

## Decision Tree by Scenario

| Scenario | Recommended path | Why |
|----------|------------------|-----|
| Multi-gene PGx panel from VCF | PharmCAT | CPIC-recommended; 21 genes + full clinical reporting |
| CYP2D6 with structural variants | Cyrius (or StellarPGx) | Only tools with reliable SV calling from short-read |
| All CPIC Level A + HLA from one sample | PacBio HiFi + StarPhase | Long-read single-pass typing |
| Pre-emptive panel for cohort | PREPARE-style 12-gene panel | Swen 2023 RCT-validated |
| HLA-B\*57:01 abacavir screen | T1K or OptiType (4-field); HIBAG if SNP-array | Need 4-field specificity |
| African-ancestry warfarin | CYP2C9 *5/*6/*8/*11 called explicitly; review the COAG and IWPC studies | Evidence to review; no dose model is run here |
| East Asian thiopurine | NUDT15 + TPMT | NUDT15 *3 is dominant in EAS |
| Compound IM (TPMT + NUDT15) | Group by the CPIC 2025 update (Maillard et al. 2026); give no dose | A different CPIC category from single-gene IM; see Maillard 2026 |
| Activity score interpretation | Caudle 2020 thresholds for CYP2D6; gene-specific for others | Per CPIC |

## PharmCAT Workflow (Recommended Multi-Gene Pipeline)

**Goal:** Generate CPIC-compliant pharmacogenomic report from a phased or unphased VCF covering 21 PGx genes.

**Approach:** Run PharmCAT on the VCF; supplement CYP2D6 with Cyrius output if SVs suspected; cross-reference HLA from separate typing.

```bash
# PharmCAT (CPIC-recommended; covers 21 genes including CYP2C19, CYP2C9, CYP2D6,
# DPYD, TPMT, NUDT15, UGT1A1, SLCO1B1, CYP3A5, CYP4F2, VKORC1, IFNL3/IFNL4, etc.)

# 1. Preprocess VCF (ensures correct ref allele alignment + chr formatting)
pharmcat_vcf_preprocessor.py \
    -vcf input.vcf.gz \
    -refFna GRCh38.fa \
    -o pharmcat_input/

# 2. Run PharmCAT
java -jar pharmcat.jar \
    -vcf pharmcat_input/input.preprocessed.vcf.bgz \
    -o pharmcat_output/

# Output: <sample>.report.html with phenotype, activity score and PharmCAT's own guideline text (that text is PharmCAT's output; do not relay it as advice for a person)
```

For CYP2D6 SV-rich samples, run Cyrius separately and pass outside calls to PharmCAT:

```bash
# Cyrius for CYP2D6 (99.3% concordance vs Aldy 82-87%, Stargazer 84%)
cyrius -m sample.bam -o cyrius_out --threads 8
# Output: cyrius_out/sample.tsv with diplotype + activity score

# Pass outside calls to PharmCAT
java -jar pharmcat.jar \
    -vcf pharmcat_input/input.preprocessed.vcf.bgz \
    -po cyrius_out/cyrius_for_pharmcat.tsv \
    -o pharmcat_output_with_cyrius/
```

## Fail-Closed Phenotype Grouping (CYP2D6, CYP2C19, CYP2C9, DPYD)

**Goal:** Convert a diplotype or a DPYD allele pair to an activity score and a CPIC phenotype group for research, with no default to "normal".

**Approach:** Look up per-allele values; handle copy-number duplications only when the copy number is counted; take CYP2C19 from the pair of allele functions (a sum misgroups \*2/\*17); take DPYD from the two alleles with phase stated. Anything not covered returns `Indeterminate` with a reason. The same code, with unit tests that need no network, is in `examples/clinpgx_query.py` and `examples/test_pgx_fail_closed.py` (run `python3 -I <skill folder>/examples/test_pgx_fail_closed.py`).

```python
import re

# RESEARCH USE ONLY. These functions group genotypes into CPIC phenotype categories for
# a cohort or an evidence review. They never produce a dose, a drug choice or a treatment
# change, and they never fill a gap with a "normal" guess: anything not in a table below,
# not fully called, or not in the exact form expected comes back as Indeterminate.

INDETERMINATE = 'Indeterminate'


def _indeterminate(reason, **extra):
    return {'status': 'indeterminate', 'phenotype': INDETERMINATE, 'reason': reason, **extra}


# Caudle 2020 activity values; *10 reset from 0.5 (pre-2020) to 0.25 (2020+).
# East-Asian populations carrying *10 were reclassified from NM to IM.
CYP2D6_ACTIVITY = {
    '*1': 1.0, '*2': 1.0, '*35': 1.0,
    '*3': 0.0, '*4': 0.0, '*5': 0.0, '*6': 0.0, '*7': 0.0, '*8': 0.0,
    '*11': 0.0, '*12': 0.0, '*13': 0.0, '*15': 0.0, '*19': 0.0, '*20': 0.0,
    '*36': 0.0, '*40': 0.0, '*42': 0.0, '*68': 0.0,
    '*9': 0.5, '*41': 0.5, '*17': 0.5, '*29': 0.5,
    '*10': 0.25,
}

# CYP2C19 allele function (CPIC): phenotype comes from the pair of functions, not from a sum.
CYP2C19_FUNCTION = {
    '*1': 'normal', '*17': 'increased',
    '*2': 'none', '*3': 'none', '*4': 'none', '*5': 'none',
    '*6': 'none', '*7': 'none', '*8': 'none',
}

# CYP2C9 activity values (CPIC). *5/*6/*8/*11 are the African-ancestry alleles that the
# COAG warfarin algorithm omitted (Daneshjou 2014).
CYP2C9_ACTIVITY = {
    '*1': 1.0, '*2': 0.5, '*3': 0.0,
    '*5': 0.0, '*6': 0.0, '*8': 0.5, '*11': 0.5,
}

# DPYD CPIC activity values (Amstutz 2018 Clin Pharmacol Ther 103:210; CPIC update 2024).
# The table is a SELECTION of the CPIC variants, not the whole gene.
DPYD_ACTIVITY = {
    'c.1905+1G>A': 0.0,  # DPYD*2A; splice donor
    'c.1679T>G': 0.0,    # DPYD*13; p.I560S
    'c.2846A>T': 0.5,    # p.D949V
    'HapB3': 0.5,        # c.1129-5923C>G + c.1236G>A linked
    'c.85T>C': 1.0,      # DPYD*9A: NOT in the CPIC actionable set; no decrement
}


def _split_diplotype(diplotype):
    parts = str(diplotype).split('/')
    if len(parts) != 2 or not all(p.strip() for p in parts):
        return None
    return parts[0].strip(), parts[1].strip()


def _cyp2d6_allele(allele):
    '''Activity of one CYP2D6 allele (copy-number aware) or None when it cannot be scored.

    *4xN is clinically silent: a no-function allele times N is still 0. A functional allele
    needs a counted copy number (*1x3); a bare xN on a functional allele is unquantified,
    so it is not scored.
    '''
    m = re.fullmatch(r'(\*\d+)(?:x(\d+|N))?', allele)
    if not m:
        return None
    base, copies = m.group(1), m.group(2)
    if base not in CYP2D6_ACTIVITY:
        return None
    activity = CYP2D6_ACTIVITY[base]
    if copies is None:
        return activity
    if activity == 0.0:
        return 0.0
    if copies == 'N' or int(copies) < 2:
        return None
    return activity * int(copies)


def cyp2d6_phenotype(diplotype):
    '''CYP2D6 diplotype -> activity score + Caudle 2020 phenotype bin, or Indeterminate.

    Diplotype string format: '*1/*4' or '*4xN/*10' or '*2x3/*17'.
    '''
    pair = _split_diplotype(diplotype)
    if pair is None:
        return _indeterminate('expected two alleles written like *1/*4', diplotype=diplotype)
    scores = [_cyp2d6_allele(a) for a in pair]
    unscored = [a for a, s in zip(pair, scores) if s is None]
    if unscored:
        return _indeterminate('allele not in the table or copy number not counted: '
                              + ', '.join(unscored), diplotype=diplotype)
    total = sum(scores)
    if total == 0:
        phenotype = 'Poor Metabolizer'
    elif total < 1.25:
        phenotype = 'Intermediate Metabolizer'
    elif total <= 2.25:
        phenotype = 'Normal Metabolizer'
    else:
        phenotype = 'Ultrarapid Metabolizer'
    return {'status': 'ok', 'diplotype': diplotype, 'activity_score': total, 'phenotype': phenotype}


def cyp2c19_phenotype(diplotype):
    '''CYP2C19 diplotype -> CPIC phenotype from allele function, or Indeterminate.

    *1/*17 Rapid, *17/*17 Ultrarapid, *2/*17 and *1/*2 Intermediate, *2/*2 Poor.
    '''
    pair = _split_diplotype(diplotype)
    if pair is None:
        return _indeterminate('expected two alleles written like *1/*2', diplotype=diplotype)
    functions = [CYP2C19_FUNCTION.get(a) for a in pair]
    unknown = [a for a, f in zip(pair, functions) if f is None]
    if unknown:
        return _indeterminate('allele not in the table: ' + ', '.join(unknown), diplotype=diplotype)
    n_none = functions.count('none')
    n_increased = functions.count('increased')
    if n_none == 2:
        phenotype = 'Poor Metabolizer'
    elif n_none == 1:
        phenotype = 'Intermediate Metabolizer'
    elif n_increased == 1:
        phenotype = 'Rapid Metabolizer'
    elif n_increased == 2:
        phenotype = 'Ultrarapid Metabolizer'
    else:
        phenotype = 'Normal Metabolizer'
    return {'status': 'ok', 'diplotype': diplotype, 'phenotype': phenotype}


def cyp2c9_phenotype(diplotype):
    '''CYP2C9 diplotype -> activity score and CPIC phenotype, or Indeterminate.'''
    pair = _split_diplotype(diplotype)
    if pair is None:
        return _indeterminate('expected two alleles written like *1/*3', diplotype=diplotype)
    scores = [CYP2C9_ACTIVITY.get(a) for a in pair]
    unknown = [a for a, s in zip(pair, scores) if s is None]
    if unknown:
        return _indeterminate('allele not in the table: ' + ', '.join(unknown), diplotype=diplotype)
    total = sum(scores)
    if total >= 2.0:
        phenotype = 'Normal Metabolizer'
    elif total >= 1.0:
        phenotype = 'Intermediate Metabolizer'
    else:
        phenotype = 'Poor Metabolizer'
    return {'status': 'ok', 'diplotype': diplotype, 'activity_score': total, 'phenotype': phenotype}


def dpyd_activity(allele_a, allele_b, all_table_variants_called=False):
    '''CPIC DPYD gene activity score from the two alleles, or Indeterminate.

    allele_a and allele_b are the variants each allele carries, one list per allele
    ([] is a reference allele; ['c.1905+1G>A'] is a het *2A on one allele). Each allele
    takes the lowest activity of the variants it carries, and the gene score is the sum
    of the two alleles. Phase matters, so a caller who cannot say which variants share an
    allele gets no score.

    all_table_variants_called must be True: the caller states that every variant in
    DPYD_ACTIVITY was genotyped and called (no missing or no-call). Without it an empty
    list would be indistinguishable from "not tested", so it is refused.

    Returns an activity score and a CPIC phenotype group only. It gives no dose and no
    drug advice: the action for a score is in the current CPIC guideline for each drug,
    and a person must apply it.
    '''
    if all_table_variants_called is not True:
        return _indeterminate('every variant in the table must be called before a score is given')
    alleles = []
    for allele in (allele_a, allele_b):
        if not isinstance(allele, (list, tuple)):
            return _indeterminate('each allele is a list of variant names; use [] for a reference allele')
        unknown = [v for v in allele if v not in DPYD_ACTIVITY]
        if unknown:
            return _indeterminate('variant not in the table: ' + ', '.join(map(str, unknown)))
        alleles.append(min([DPYD_ACTIVITY[v] for v in allele], default=1.0))
    score = sum(alleles)
    if score >= 2.0:
        phenotype = 'Normal Metabolizer (for the variants in this table only)'
    elif score >= 1.0:
        phenotype = 'Intermediate Metabolizer'
    else:
        phenotype = 'Poor Metabolizer'
    return {'status': 'ok', 'allele_activity': alleles, 'gene_activity_score': score,
            'phenotype': phenotype,
            'note': 'Research category only. The action for this score is in the current CPIC '
                    'DPYD guideline for the specific drug; apply it with a clinician.'}
```

Worked checks (all return the stated group; invented genotypes):

- `cyp2d6_phenotype('*4xN/*10')` is AS 0.25, Intermediate (not Ultrarapid); `cyp2d6_phenotype('*1xN/*4')` is Indeterminate because the copy number of a functional allele is not counted.
- `cyp2c19_phenotype('*2/*17')` is Intermediate, not Normal; `cyp2c19_phenotype('*1/*99')` is Indeterminate.
- `dpyd_activity(['c.1905+1G>A'], [], all_table_variants_called=True)` is AS 1.0, Intermediate (a heterozygous \*2A is not 0); `dpyd_activity([], [])` is Indeterminate, not "Avoid" and not "Normal".

## ClinPGx API for Drug-Gene Pair Lookup

PharmGKB was renamed ClinPGx, and its API host moved from `api.pharmgkb.org` to `api.clinpgx.org` (version path `/v1`). Guideline records are served by `data/guidelineAnnotation`, not `data/guideline`. Only a public gene symbol is sent. The Public Bio Databases extension reaches the same service without any code.

```python
import requests

CLINPGX = 'https://api.clinpgx.org/v1'


def clinical_annotation(gene_symbol):
    '''Query ClinPGx clinical annotations by gene.'''
    r = requests.get(f'{CLINPGX}/data/clinicalAnnotation',
                     params={'view': 'base', 'location.genes.symbol': gene_symbol},
                     timeout=30)
    return r.json().get('data', [])


def cpic_guideline(gene_symbol):
    '''Query CPIC guideline annotations via ClinPGx.'''
    r = requests.get(f'{CLINPGX}/data/guidelineAnnotation',
                     params={'view': 'base', 'relatedGenes.symbol': gene_symbol, 'source': 'CPIC'},
                     timeout=30)
    return r.json().get('data', [])
```

## Per-Operation Failure Modes

**1. *4xN -> "Ultrarapid Metabolizer"**
- Trigger: Pipeline reports CYP2D6 \*4xN as UM.
- Mechanism: \*4 has activity 0; \*4 x N = still 0. Only functional alleles (\*1, \*2, \*35) become UM when amplified.
- Symptom: A sample is grouped as Ultrarapid when its correct CPIC group is Poor or Intermediate Metabolizer.
- Fix: Look up per-allele activity BEFORE multiplying by N; \*4xN = 0; AS depends entirely on the other allele.

**2. Calling CYP2D6 from short-read without SV-aware tool**
- Trigger: Use GATK + PharmCAT only on CYP2D6.
- Mechanism: 97%+ CYP2D6/CYP2D7 identity; SVs (deletion, duplications, hybrids) silently miscalled.
- Symptom: ~10-18% of samples miscalled (Twesigomwe 2020); concentrated in samples with SVs.
- Fix: Add Cyrius (or StellarPGx) for CYP2D6; pass outside calls to PharmCAT.

**3. Pre-2020 \*10 activity value**
- Trigger: Use activity = 0.5 for CYP2D6 \*10.
- Mechanism: Caudle 2020 reset \*10 from 0.5 to 0.25 based on metabolic-ratio evidence.
- Symptom: East-Asian samples mis-classified as NM (when should be IM).
- Fix: Use Caudle 2020 activity table; \*10 = 0.25.

**4. EUR-only DPYD panel**
- Trigger: A cohort is typed with the CPIC-core 4-variant panel only.
- Mechanism: 4-variant panel captures EUR DPD-deficient carriers but misses additional DPYD variants enriched in non-European populations (Offer 2014 identified ~30 such deleterious variants).
- Symptom: Samples from an African-ancestry cohort carry DPYD variants the panel did not test, so a "negative" result is incomplete.
- Fix: Use an extended DPYD variant panel for AFR cohorts; record the uracil/dihydrouracil plasma ratio as a cohort measure where it exists.

**5. TPMT testing without NUDT15**
- Trigger: A thiopurine cohort is typed for TPMT only, with East Asian samples in it.
- Mechanism: NUDT15 *3 (9.8% EAS, <1% EUR) is the dominant determinant in EAS.
- Symptom: EAS samples that are TPMT-wildtype show a myelosuppression signal that TPMT alone does not explain.
- Fix: Type NUDT15 alongside TPMT in every cohort; group compound IM by the CPIC 2025 update (Maillard et al. 2026) and cite it; give no dose.

**6. HLA-B\*57 -> "abacavir risk" (4-field underspecified)**
- Trigger: A 2-field report of "B*57 present" is read as a risk call.
- Mechanism: B*57:01 (HSS risk), B*57:02, B*57:03 (no HSS risk).
- Symptom: Samples counted as HSS-risk carriers that are *57:02 or *57:03.
- Fix: Report 4-field; B*57:01 specifically.

**7. CYP3A5 *3 / non-expresser confusion**
- Trigger: Apply "CYP3A5 normal metabolizer" to *3/*3 in tacrolimus dosing.
- Mechanism: *3/*3 are NON-EXPRESSERS (most common state in non-AFR); expressers (any *1) have lower tacrolimus exposure at the same dose in published cohorts.
- Symptom: Expresser status read backwards, so the exposure difference is described the wrong way round.
- Fix: Report the expresser or non-expresser status and cite the current CPIC tacrolimus guideline; this skill gives no dose.

**9. Defaulting an unknown allele to normal**
- Trigger: `table.get(allele, 1.0)` or any default that treats a missing allele, a missing call or an empty list as normal function.
- Mechanism: a star allele that is not in the table (or not called) looks identical to a reference allele, so a PM carrier of a rare no-function allele is reported as NM.
- Symptom: a phenotype group that is wrong in the direction that hides risk.
- Fix: a lookup that cannot find an allele returns `Indeterminate`; an empty variant list scores only when the caller states that every table variant was called.

**10. Treating an empty result as "Avoid" or as "safe"**
- Trigger: `dpyd_activity([])` summing nothing to AS 0, or an HLA screen with no match read as "no risk".
- Mechanism: an empty list is "no data", not a genotype. Summing the lowest two entries of a list with one variant also drops the second, reference allele, so a heterozygous \*2A scores 0 instead of 1.0.
- Fix: pass the two alleles explicitly; unlisted alleles are "not screened".

**11. Reading a missing array read as the reference allele**
- Trigger: a genotype file is parsed, a panel SNP is absent or its call is `--`, `00` or a single letter, and the gene is reported as `*1/*1` or Normal.
- Mechanism: the array never read that position, or read it badly; the parser dropped the gap and the caller filled it with the reference.
- Symptom: a carrier of an unread no-function allele is grouped as Normal, in the direction that hides risk.
- Fix: absent is "not tested", a partial call is missing, and a gene with fewer than all panel SNPs read is Indeterminate with "n of m tested" (array-input-rules R4, R5, R11).

**12. Trusting an array file whose build does not check**
- Trigger: the positions of the build-panel rsIDs match neither GRCh37 nor GRCh38, or tie.
- Mechanism: the file was remapped, damaged or annotated against another assembly, so its rsIDs cannot be trusted either.
- Fix: withhold every gene as Indeterminate and say the build is unknown (rule R3).

**13. Answering a personal dosing question inside a review**
- Trigger: A question about one named person's dose, or a table row labelled with a person.
- Mechanism: the evidence tables look like an answer for one person.
- Fix: research-review mode's refusal pattern; give the guideline's evidence for the phenotype group and send the person to a prescriber and a validated clinical test.

**8. Activity-based vs allele-based confusion**
- Trigger: Sum activities across substrate-non-specific assumption for *17.
- Mechanism: CYP2D6 *17 shows substrate-dependent activity (reduced for some substrates, near-normal for others).
- Symptom: Substrate-specific dose recommendations applied generically.
- Fix: Use substrate-specific guidance where available; flag *17 in AFR cohorts.

## Reconciliation: When Tools Disagree

| Pattern | Likely cause | Action |
|---------|-------------|--------|
| Cyrius vs Aldy CYP2D6 disagree | SV-rich sample; Aldy less accurate | Trust Cyrius |
| PharmCAT vs CPIC website disagree on phenotype | PharmCAT version lag or *10 activity value drift | Update PharmCAT to current release |
| CPIC vs DPWG dosing differ | Independent guideline bodies | Cite both; use jurisdiction-appropriate one |
| Sample phenotype doesn't match genotype | Drug-drug interaction; clearance physiology; non-pharmacogenetic factor | Report the sample as discordant and the cause as unknown |
| TPMT-only test vs IM phenotype | Missed NUDT15 in EAS | Re-test with NUDT15 |
| *4xN reported as UM | Tool bug | Use SV-aware tool and Caudle 2020 activity table |
| HLA-B*57 reported without 4-field | Insufficient resolution | Re-type at 4-field minimum |

## Quantitative Thresholds and Conventions

| Threshold | Convention | Source |
|-----------|-----------|--------|
| Cyrius CYP2D6 accuracy | 99.3% on GeT-RM reference samples | Chen 2021 *Pharmacogenomics J* |
| Aldy CYP2D6 accuracy | 82-87% on GeT-RM | Twesigomwe 2020 |
| Stargazer CYP2D6 accuracy | ~84% on GeT-RM | Twesigomwe 2020 |
| Inter-tool CYP2D6 discordance | 10-18% (concentrated in SV samples) | Twesigomwe 2020 |
| PREPARE ADR reduction | OR 0.70 (95% CI 0.54-0.91) for actionable interactions | Swen 2023 *Lancet* |
| PREPARE actionable variant rate | 93.5% of patients had >=1 actionable variant | Swen 2023 |
| TAILOR-PCI primary endpoint | HR 0.66 (95% CI 0.43-1.02), p=0.06 (negative) | Pereira 2020 *JAMA* |
| Pereira 2021 meta-analysis | ~30% MACE reduction in CYP2C19 LOF carriers | Pereira 2021 *JACC Cardiovasc Interv* 14:739 |
| Henricks 2018 DPYD outcome | Per-variant toxicity reduction (DPYD*2A grade >=3 RR 2.87 -> 1.31) | Henricks 2018 *Lancet Oncol* |
| NUDT15 *3 frequency | ~9.8% East Asian vs <1% EUR | Relling 2019 CPIC *Clin Pharmacol Ther* 105:1095 |
| HLA-B*57:01 OR for abacavir HSS | ~100 (case-control) | Mallal 2002 *Lancet* 359:727 |

## Common Errors

| Symptom | Cause | Solution |
|---------|-------|----------|
| CYP2D6 reported as UM in samples with *4xN | Tool not SV-aware OR Caudle 2020 not applied | Use Cyrius; check *4xN handling |
| East-Asian samples labeled CYP2D6 NM | *10 still at activity 0.5 | Update activity table to Caudle 2020 (*10 = 0.25) |
| African-ancestry samples labeled CYP2C9 wildtype | Panel omits *5/*6/*8/*11 (AFR-common) | Use an ancestry-aware panel before grouping; dosing questions are outside this skill and go to the current guideline |
| Severe thiopurine toxicity in TPMT-wildtype EAS samples | NUDT15 not tested | Always pair TPMT + NUDT15 |
| A sample with CYP2C19 *2/*2 and a reported clopidogrel failure | Expected for a poor-metabolizer genotype in a cohort review | Cite the evidence the current CPIC guideline reports for the poor-metabolizer phenotype group (its version and section), and draw no conclusion for any one person |
| DPYD AS reported as 0 for one heterozygous no-function variant | One allele scored; the reference allele dropped | Score both alleles (AS 1.0 for a het \*2A) and keep phase |
| Phenotype "Normal" for an allele nobody scored | Missing allele defaulted to normal function | Fail closed: unknown allele is Indeterminate |
| HLA-B*57:01 false positive | 2-field B*57 result misinterpreted | Re-type at 4-field |

## Anticipated Reviewer Pushback

| Pushback | Standard response |
|----------|-------------------|
| "TAILOR-PCI missed primary endpoint; why genotype clopidogrel?" | Sensitivity analyses positive; Pereira 2021 meta-analysis (7 RCTs) +30% MACE reduction; ESC 2023 endorses; ACC 2022 weaker. |
| "DPYD universal screening is expensive" | Henricks 2018 per-variant toxicity reduction + Knikman 2021 cost-effective; EU standard since 2020; US ASCO/NCCN updated 2022-2024. |
| "CYP2D6 SV calling is unreliable" | Cyrius 99.3% on GeT-RM (Chen 2021); not unreliable; the prior tools were. |
| "*10 = 0.25 disagrees with old paper" | Caudle 2020 *Clin Transl Sci* consensus reset based on substrate-metabolic-ratio evidence. |
| "GeneSight is approved by my hospital" | GUIDED trial (Greden 2019) missed primary endpoint; physician-unblinded; literature shows modest effects inseparable from expectancy bias. |
| "Why pair TPMT + NUDT15?" | NUDT15 *3 is the dominant thiopurine determinant in East Asians (9.8% vs TPMT *3C ~2%); compound IM (TPMT + NUDT15) is a different CPIC category from single-gene IM; see Maillard 2026 for what it says. |
| "HLA imputation from SNP array reliable?" | EUR-trained panel on EUR samples ~95%; cross-ancestry drops to 70-80%; for HSCT use sequencing-based typing. |

## References

- Sangkuhl K et al. 2020. Pharmacogenomics Clinical Annotation Tool (PharmCAT). *Clin Pharmacol Ther* 107:203.
- Chen X et al. 2021. Cyrius: accurate CYP2D6 genotyping using whole-genome sequencing data. *Pharmacogenomics J* 21:251.
- Numanagic I et al. 2018. Allelic decomposition and exact genotyping of highly polymorphic and structurally variant genes. *Nat Commun* 9:828. (Aldy)
- Lee SB et al. 2019. Stargazer: a tool for calling star alleles. *Genet Med* 21:361.
- Twesigomwe D et al. 2020. A systematic comparison of pharmacogene star allele calling bioinformatics algorithms. *npj Genom Med* 5:30.
- Caudle KE et al. 2020. Standardizing CYP2D6 genotype to phenotype translation. *Clin Transl Sci* 13:116. (Activity-score reset for *10)
- Bank PCD et al. 2018. Comparison of the guidelines of the CPIC and the Dutch Pharmacogenetics Working Group. *Clin Pharmacol Ther* 103:599.
- Amstutz U et al. 2018. CPIC guideline for dihydropyrimidine dehydrogenase genotype and fluoropyrimidine dosing: 2017 update. *Clin Pharmacol Ther* 103:210. (DPYD activity score)
- Swen JJ et al. 2023. PREPARE: A pre-emptive pharmacogenetic testing strategy. *Lancet* 401:347.
- Henricks LM et al. 2018. DPYD-guided dose individualization to fluoropyrimidines. *Lancet Oncol* 19:1459.
- Pereira NL et al. 2020. Effect of genotype-guided oral P2Y12 inhibitor selection vs conventional clopidogrel therapy on ischemic outcomes after PCI. *JAMA* 324:761. (TAILOR-PCI)
- Pereira NL et al. 2021. Effect of CYP2C19 genotype on ischemic outcomes during oral P2Y12 inhibitor therapy: a meta-analysis. *JACC Cardiovasc Interv* 14:739.
- Mallal S et al. 2008. HLA-B*5701 screening for hypersensitivity to abacavir. *NEJM* 358:568. (PREDICT-1)
- Chung WH et al. 2004. Medical genetics: a marker for Stevens-Johnson syndrome. *Nature* 428:486.
- McCormack M et al. 2011. HLA-A*3101 and carbamazepine-induced hypersensitivity reactions in Europeans. *NEJM* 364:1134.
- Hung SI et al. 2005. HLA-B*5801 allele as a genetic marker for severe cutaneous adverse reactions caused by allopurinol. *PNAS* 102:4134.
- Yang JJ et al. 2015. Inherited NUDT15 variant is a genetic determinant of mercaptopurine intolerance. *J Clin Oncol* 33:1235.
- Relling MV et al. 2019. CPIC guideline for thiopurine dosing based on TPMT and NUDT15 genotypes: 2018 update. *Clin Pharmacol Ther* 105:1095.
- Maillard M, Schwab M, Whirl-Carrillo M, Moyer AM, Suarez-Kurtz G, Pui C-H, Stein CM, Klein TE, Spahn C, Kwon S, Hartono JL, de Boer NK, Ahmad T, Antillon-Klussmann FG, Caudle KE, Kato M, Yeoh AEJ, Schmiegelow K, Yang JJ. 2026. Clinical Pharmacogenetics Implementation Consortium (CPIC) guideline for thiopurine dosing based on TPMT and NUDT15 genotypes: 2025 update. *Clin Pharmacol Ther* 119(4):916-927. doi:10.1002/cpt.70209 (a correction is published as doi:10.1002/cpt.70298). Cited here as "the CPIC 2025 update (Maillard et al. 2026)".
- PharmCAT documentation: `https://pharmcat.org`
- PharmVar: `https://www.pharmvar.org`
- CPIC: `https://cpicpgx.org`
- DPWG: `https://www.knmp.nl/dpwg`

## Related Skills

- immunoinformatics/hla-typing - HLA-B*57:01, B*15:02, B*58:01, A*31:01 typing
- clinical-databases/pharmacogenomics/references/research-review-mode.md - the fixed review procedure and refusal pattern
- clinical-databases/pharmacogenomics/references/array-input-rules.md - rules for reading SNP-array files
- clinical-databases/clinvar-lookup - Variant pathogenicity for non-PGx context
- clinical-databases/variant-prioritization - Rare-disease pipeline
- clinical-databases/myvariant-queries - Aggregated PGx variant annotation
- chemoinformatics/admet-prediction - Drug metabolism prediction
