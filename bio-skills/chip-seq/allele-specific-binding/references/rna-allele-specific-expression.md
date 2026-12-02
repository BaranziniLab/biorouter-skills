# Allele-specific expression from RNA-seq

> Written for Biorouter by the Baranzini Lab (Wanjun Gu, UCSF). Research use. It extends the shared allele-specific component to RNA-seq; the machinery is the same as for ChIP-seq and ATAC-seq and is described in the main SKILL.md and in `allele-specific-accessibility.md`.

Allelic imbalance in RNA reads uses the same four steps as binding and accessibility data:

1. **Remove reference-allele mapping bias first.** Run the WASP filter at alignment time, for example STAR with `--varVCFfile` and `--waspOutputMode SAMtag`, then keep reads that pass the `vW` tag. Counting alleles on unfiltered alignments over-counts the reference allele.
2. **Count alleles at heterozygous sites.** Take genotypes from DNA (whole-genome sequencing, exome or array), not from the RNA reads that are being tested; a genotype inferred from the same reads manufactures imbalance. GATK `ASEReadCounter` reports reference and alternate counts per site.
3. **Test with an overdispersed model.** A plain binomial test against 0.5 is anti-conservative because RNA counts vary more than binomial. Use a beta-binomial or a method that estimates overdispersion, set a minimum total depth per site, and aggregate sites to the gene or transcript only through phased haplotypes or a model that handles correlated sites.
4. **Annotate the known sources of true skew before calling a cis effect.** Imprinted genes and X-inactivation are monoallelic by biology (see the pitfalls in the main SKILL.md); RNA editing sites, especially A-to-I editing, mimic imbalance and should be masked with a curated editing catalogue; copy-number imbalance in tumors shifts the expected ratio (use a copy-number-aware model such as the BaalChIP approach in the main SKILL.md).

What differs from ChIP-seq and ATAC-seq:

- Read depth is set by expression, so low-expressed genes cannot be tested; report how many genes had enough heterozygous coverage.
- Allele-specific splicing can look like allele-specific expression at the exon level; check the junctions before calling an expression effect.
- Pooled replicates need one test per individual or a model with an individual term; counting reads from several people as one sample inflates significance.

Hand off to `causal-genomics` and `population-genetics` for QTL and fine-mapping use of the result.
