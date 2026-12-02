# ClinVar assertions, grpmax filtering AF and reanalysis

> Folded in from the former `variant-calling/clinical-interpretation` component (GPTomics/bioSkills, MIT). The sections below are kept as that component wrote them. For the criteria, points and calibrations themselves, use the main SKILL.md of this component. This material supports research classification and review triage; it is not a clinical report.

## ClinVar: assertions are leads, not evidence

**"Look up this variant in ClinVar"** -> Read WHO submitted, at what review status, on WHAT evidence -- then re-derive, do not adopt the conclusion.

| CLNREVSTAT | Stars | Usable as evidence? |
|------------|-------|---------------------|
| practice_guideline | 4 | Strongest single-DB signal; still verify vs current evidence |
| reviewed_by_expert_panel | 3 | VCEP; strong, often implies a gene specification |
| criteria_provided,_multiple_submitters,_no_conflicts | 2 | Consensus; check submitters shared no common error |
| criteria_provided,_single_submitter | 1 | A LEAD only -- not usable as evidence |
| criteria_provided,_conflicting_classifications | 1 | Conflict is an informative signal, not noise to average |
| no_assertion_criteria_provided | 0 | No weight |

Rules: 1-star / no-criteria is not evidence. Conflicting interpretations flag genuinely hard variants (penetrance, ancestry, mechanism) -- investigate, do not average. Concordance is not independence (two submitters can copy one original error). PP5/BP6 are retired precisely because an assertion cannot be an evidence input.

### Annotate and read ClinVar fields (bcftools / cyvcf2)

**Goal:** Attach ClinVar assertions as LEADS and surface review status alongside significance.

**Approach:** Annotate CLNSIG/CLNDN/CLNREVSTAT from the ClinVar VCF, then always carry CLNREVSTAT so a 1-star call is never mistaken for evidence. Download the build-matched ClinVar VCF first (the ClinVar download steps in this component's usage-guide.md).

```bash
bcftools annotate -a clinvar.vcf.gz \
    -c INFO/CLNSIG,INFO/CLNDN,INFO/CLNREVSTAT input.vcf.gz -Oz -o with_clinvar.vcf.gz

# Surface P/LP leads WITH their review status (never drop CLNREVSTAT)
bcftools view -i 'INFO/CLNSIG~"athogenic"' with_clinvar.vcf.gz \
  | bcftools query -f '%CHROM:%POS %REF>%ALT\t%INFO/CLNSIG\t%INFO/CLNREVSTAT\n'
```

## Population frequency: grpmax filtering-AF, not a global cutoff

**Goal:** Decide BA1/BS1 (or PM2_Supporting) correctly for THIS disease, not with a universal 1% line.

**Approach:** Compare the gnomAD grpmax filtering allele frequency to the maximum credible population AF derived from disease prevalence, heterogeneity, inheritance and penetrance (Whiffin 2017 *Genet Med* 19:1151). A flat cutoff is wrong in both directions.

- **Filtering AF (FAF)** is the LOWER bound of the 95% CI of the grpmax (genetic-ancestry-group max) AF -- gnomAD v4 exposes it as the `fafmax_faf95_max` INFO field (`fafmax_faf95_max_joint` in the joint exome+genome VCF). Using grpmax, not global AF, avoids diluting a variant common in one ancestry across the whole cohort; using the CI lower bound guards against a noisy small-subpopulation estimate.
- **Rule:** if FAF > the disease's maximum credible population AF, apply BA1/BS1. This is per-disease.
- **Presence in gnomAD is NOT benign.** Exceptions a director watches for: recessive carriers are healthy (pathogenic alleles sit at carrier frequency, e.g. CFTR); late-onset / reduced-penetrance alleles appear in adult cohorts (BRCA, Lynch); somatic / clonal-hematopoiesis contamination leaks low-AF calls in DNMT3A/TET2; artifacts in homopolymer/segdup regions -- respect gnomAD PASS/quality flags, not raw AF.
- gnomAD ancestry groups are unevenly sampled, so "absent" is much weaker evidence for an under-represented ancestry; PM2/BS1 strength is implicitly ancestry-dependent. gnomAD v2.1.1 is GRCh37 (Karczewski 2020 *Nature* 581:434); v3/v4 are GRCh38 -- never eyeball "absent" across builds without liftover.

```bash
# Illustrative: filter on a grpmax filtering-AF field, keeping absent sites (annotation-dependent)
bcftools view -i 'INFO/fafmax_faf95_max<0.0001 || INFO/fafmax_faf95_max="."' \
    input.vcf.gz -Oz -o faf_filtered.vcf.gz
```

## Classification has an expiry date

A classification is a snapshot relative to the evidence available on its date. Build a reanalysis loop: periodically re-annotate stored VCFs against the latest ClinVar and gnomAD releases and flag VUS whose evidence changed (new functional/segregation data, a new VCEP spec, a frequency that now crosses BA1/BS1). A one-time classification without reanalysis is a latent error.

**Goal:** Re-score stored VUS against a newer ClinVar release and surface those whose assertion has since become definitive.

**Approach:** Re-annotate the prior results with the current ClinVar under a distinct INFO tag, then select records that were Uncertain but now carry a pathogenic/benign assertion.

```bash
# Re-annotate against a newer ClinVar; find VUS that now carry a definitive assertion
bcftools annotate -a clinvar_latest.vcf.gz -c INFO/CLNSIG_NEW:=INFO/CLNSIG \
    prior_results.vcf.gz -Oz -o reannotated.vcf.gz
bcftools view -i 'INFO/CLNSIG~"Uncertain" && (INFO/CLNSIG_NEW~"athogenic" || INFO/CLNSIG_NEW~"enign")' \
    reannotated.vcf.gz -Oz -o reclassified.vcf.gz
```

## References for this file

- Landrum MJ, et al. ClinVar: improving access to variant interpretations and supporting evidence. *Nucleic Acids Research*. 2018;46(D1):D1062-D1067.
- Whiffin N, et al. Using high-resolution variant frequencies to empower clinical genome interpretation. *Genetics in Medicine*. 2017;19(10):1151-1158.
- Karczewski KJ, et al. The mutational constraint spectrum quantified from variation in 141,456 humans. *Nature*. 2020;581(7809):434-443.
- Biesecker LG, Harrison SM. The ACMG/AMP reputable source criteria for the interpretation of sequence variants. *Genetics in Medicine*. 2018;20(12):1687-1688.
