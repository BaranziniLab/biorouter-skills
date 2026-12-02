# Framework choice and somatic oncogenicity

> Written for Biorouter by the Baranzini Lab (Wanjun Gu, UCSF). Research and review support only: it does not report a variant to a patient or replace a laboratory's validated classification procedure. Read the exact criterion definitions in the cited papers before applying them.

A variant is not classified until the question is named. Three questions have three frameworks, and they do not convert into one another.

## Pick the framework first

| Question | Variant origin | Framework | Output | Main source |
|----------|----------------|-----------|--------|-------------|
| Does this inherited variant cause a Mendelian disorder? | Germline | ACMG/AMP with ClinGen SVI refinements and any gene-specific VCEP specification | Pathogenic, Likely pathogenic, VUS, Likely benign, Benign | Richards 2015; Tavtigian 2020; the sections of the main SKILL.md |
| Does this tumor variant change what is done for the patient's tumor type? | Somatic | AMP/ASCO/CAP tiers I to IV | A tier for one tumor type | Li 2017 |
| Is this tumor variant a driver at all? | Somatic | ClinGen, CGC and VICC oncogenicity points | Oncogenic, Likely oncogenic, VUS, Likely benign, Benign | Horak 2022 |

Rules that follow from the table:

- Never apply the germline criteria to a somatic variant, and never report a somatic tier for a constitutional variant. A variant seen in a tumor-only assay at about 50 percent or 100 percent allele fraction may be germline; state that the origin is unresolved, or use a matched normal.
- Check for a ClinGen Variant Curation Expert Panel specification for the gene before applying generic criteria. A specification reweights or constrains criteria and wins over the generic defaults.
- Actionability and oncogenicity are different axes. A recurrent driver with no approved drug can be Oncogenic and still sit in tier III. A variant with a drug label can only be assigned a tier after its tumor type is fixed: the same variant can be tier I in one cancer and lower in another.

## Oncogenicity points (Horak 2022, *Genet Med* 24:986)

The ClinGen, Cancer Genomics Consortium and VICC standard scores a somatic variant on a separate axis from actionability. Its design copies the point logic that Tavtigian 2020 gave the germline framework, with cancer-specific evidence codes.

| Strength of one met criterion | Points |
|-------------------------------|--------|
| Very strong, strong, moderate, supporting (oncogenic side) | +8, +4, +2, +1 |
| Very strong, strong, supporting (benign side) | -8, -4, -1 |

| Sum of points | Class |
|---------------|-------|
| 10 or more | Oncogenic |
| 6 to 9 | Likely oncogenic |
| 0 to 5 | Variant of uncertain significance |
| -1 to -6 | Likely benign |
| -7 or less | Benign |

Evidence families the standard uses (take each code's exact wording and strength from the paper and its supplement, not from this summary):

- Oncogenic side: a null variant in a gene where loss of function drives cancer; the same amino acid change as an established oncogenic variant; well-established functional studies showing an oncogenic effect; location in a mutational hotspot, with stronger credit for better-supported hotspots; a critical functional region; protein-length change in a tumor suppressor; computational evidence; absence from population controls.
- Benign side: population frequency above a cutoff, well-established functional studies showing no oncogenic effect, computational evidence of no impact, and a silent or in-frame change with no splicing effect.

Practical guards:

- Count independent evidence once. Two hotspot resources that draw on the same cohorts are one line of evidence.
- Population frequency for a somatic call is read against gnomAD with the same grpmax logic as the germline BA1 and BS1 criteria; clonal hematopoiesis variants such as those in DNMT3A or TET2 can appear at low allele fraction in blood and are not tumor evidence.
- Report the class together with the criteria that produced it and the date, because a classification is a snapshot (see `references/clinvar-leads-and-reanalysis.md`, section on expiry).

## Knowledgebase levels are not criteria

OncoKB levels, CIViC evidence ratings and COSMIC recurrence counts are evidence to read, not classes to copy. Read the underlying CIViC evidence item and not only its letter. A COSMIC count is a recurrence signal, not clinical actionability.
