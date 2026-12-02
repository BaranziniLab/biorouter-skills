---
name: cancer-genomics-driver-gene-detection
description: Finds genes under positive selection in a cohort of tumour exomes or genomes with dNdScv, OncodriveFML and MutSig2CV, and explains what each model tests. Use when preparing a mutation table for dNdScv, choosing between a dN/dS model, a functional-impact bias model and a background-rate model, handling hypermutated samples and covariates, reading q-values and per-gene dN/dS ratios, testing non-coding elements, or separating a recurrent passenger from a driver. Not for calling the mutations (see variant-calling), a single patient (drivers are a cohort property), signature extraction (see somatic-signatures), or ranking a variant's clinical significance (see clinical-databases).
license: Apache-2.0
tool_type: mixed
primary_tool: dNdScv
user-invocable: false
metadata:
  version: "1.0.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

## Version Compatibility

Driver-gene tools are sensitive to the genome build, the transcript set and the mutation filters. Record the package version, the reference database (dNdScv ships with GRCh37 and needs one built for GRCh38 or another species), the gene list and every mutation filter next to each result.

- R: `packageVersion("dndscv")` then `?dndscv`
- Python: `oncodrivefml --version` (OncodriveFML) and its configuration file, which names the scoring files it reads
- MutSig2CV runs through the Broad or GenePattern service, and its terms and inputs are the service's. Check them before sending data anywhere.

Research use only. A statistical driver candidate is a hypothesis for follow-up, not a clinical finding.

# Driver Gene Detection

**"Which genes are mutated more often than chance in this cohort?"** -> Build one clean mutation table, remove samples that would drown the signal, fit a model of the background mutation process, and test each gene against it. Report the model, the covariates, the filters and the multiple-testing threshold with the gene list.

## What each model asks

| Tool | Question | Needs | Good for | Watch for |
|------|----------|-------|----------|-----------|
| dNdScv | Is the ratio of non-synonymous to synonymous changes in this gene above what the trinucleotide-context background predicts? | Substitutions and small indels with sample, chromosome, position, reference and alternate | Coding genes in exomes and genomes, with separate rates for missense, truncating and splice sites | Hypermutated samples, a reference database that does not match the build, small cohorts |
| OncodriveFML | Do the mutations in an element have a higher functional-impact score than the same positions would give by chance? | Mutations, a set of elements (genes, promoters, enhancers) and precomputed impact scores such as CADD | Non-coding elements and any element type with an impact score | The score decides what it finds; scores trained on coding data say little about non-coding sites |
| MutSig2CV | Is the mutation count in this gene above a background that is estimated per gene from covariates and nearby synonymous and non-coding rates? | Coverage-aware mutation data in its own input format | Comparison with published TCGA-style gene lists | A hosted service; see the version note above |

Different models disagree for reasons, so run two when the result matters. A gene that passes dNdScv but not a background-rate test often sits in a region with an unusual mutation rate. A hotspot gene that fails a dN/dS test may still be a driver, because a single recurrent change can be strongly selected without the gene-wide ratio rising.

## Prepare the mutation table

1. Use one build and one transcript set for every sample.
2. Keep somatic substitutions and small indels. Drop germline-looking calls, calls with strong strand or mapping artifacts, and anything not in the callable region of every sample.
3. Remove or model hypermutated samples. A mismatch-repair deficient or POLE-mutant tumour carries thousands of mutations and can create "significant" genes on its own. Either exclude samples over a mutation-count cap, or analyse the hypermutated group separately.
4. One row per mutation per sample. dNdScv wants five columns: `sampleID`, `chr`, `pos`, `ref`, `mut`, with chromosome names without a `chr` prefix when the reference database uses that form.
5. Write the cohort size and the mutation count per sample next to the result, because power depends on both.

`examples/maf_to_dndscv_input.py` converts a MAF-style table into that five-column input, drops samples above a mutation cap, and writes a per-sample count table so the filtering is visible.

## Run dNdScv

```r
library(dndscv)
mut <- read.delim("dndscv_input.tsv", stringsAsFactors = FALSE)
res <- dndscv(mut, max_muts_per_gene_per_sample = 3, max_coding_muts_per_sample = 3000)
head(res$sel_cv[order(res$sel_cv$qglobal_cv), ], 20)
res$globaldnds
```

`sel_cv` holds one row per gene. `qglobal_cv` is the combined test across missense, truncating and splice sites, and a q-value below 0.1 is the usual threshold. The columns `wmis_cv`, `wnon_cv`, `wspl_cv` and `wind_cv` are the dN/dS ratios for each class, so a gene driven by truncating mutations (tumour suppressor pattern) looks different from a gene driven by missense hotspots (oncogene pattern). The two `max_muts_*` arguments are limits on repeated or very large contributions and their defaults are described in the package help.

For hg38 or another species, build a reference database from the matching FASTA and transcript annotation with the package's `buildref` function, and pass it with `refdb`. Using the shipped GRCh37 database on GRCh38 coordinates gives wrong results without any warning.

## Non-coding elements and impact bias

OncodriveFML takes the elements you name and a scoring source, so the same run can score promoters, enhancers or splice regions. Define the elements in a file, choose the signature setting that matches the sequencing type (exome, genome or targeted), and read the output as an element-level q-value. Recurrent promoter mutations in a few well-known genes are real, and most other non-coding hits in a small cohort are noise from mutation-rate variation, so ask for replication in a second cohort before believing a new one.

## Read the result

- **Threshold.** Use a false-discovery threshold (q below 0.1 is common), and say how many genes were tested. A restricted gene list raises power and must be stated.
- **Direction.** A dN/dS above one in missense mutations only means positive selection on missense changes, which suggests an activating role. Truncating enrichment suggests loss of function.
- **Recurrence against selection.** A gene with many mutations and a dN/dS near one is usually a high-rate, long or late-replicating gene. Recurrent does not mean driver.
- **Known genes.** Compare with a published cancer gene list. Check the list's licence terms before redistributing it. A known gene missing from your hits says something about power or filters.
- **Sub-cohorts.** Run by tumour type. A pan-cancer run finds genes common in many types and can hide genes that matter in one.

## Common mistakes

- Feeding hypermutated samples in with the rest.
- Mixing build versions between the mutation file and the reference database.
- Counting synonymous, UTR and intronic changes as if they were coding calls.
- Treating a q-value as an effect size.
- Concluding that a gene is not a driver because a small cohort did not reach significance.

## Related skills

- cancer-genomics/somatic-signatures - Mutation processes that shape the background
- cancer-genomics/tumor-mutational-burden - Mutation counts and hypermutated samples
- cancer-genomics/gene-fusion-detection - Recurrent fusion partners across the cohort
- cancer-genomics/clonal-architecture - Whether a driver is clonal or subclonal
- variant-calling/somatic-variant-calling - Producing the mutation calls (when installed)
- copy-number/recurrent-cnv - Recurrent copy-number drivers, a separate test
- clinical-databases/acmg-classification - Interpreting a variant after a gene is nominated

## References

- Martincorena I et al. Universal patterns of selection in cancer and somatic tissues. Cell 171, 1029 (2017). The dNdScv method.
- Mularoni L et al. OncodriveFML: a general framework to identify coding and non-coding regions with cancer driver mutations. Genome Biology 17, 128 (2016).
- Lawrence MS et al. Mutational heterogeneity in cancer and the search for new cancer-associated genes. Nature 499, 214 (2013). The background-rate model behind MutSig.
