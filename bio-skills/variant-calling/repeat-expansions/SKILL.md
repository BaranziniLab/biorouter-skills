---
name: variant-calling-repeat-expansions
description: Genotype short tandem repeats and pathogenic repeat expansions from short or long reads with ExpansionHunter, STRling, TRGT, LongTR and Straglr, and say what each can and cannot call. Covers the locus catalogue, read length against repeat length, interruptions and mosaicism, and how to report an expansion as a size range with its caveats. Use for repeat-expansion disorders and for genome-wide repeat surveys.
license: Apache-2.0
tool_type: cli
primary_tool: ExpansionHunter
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Repeat expansions

A repeat count is a measurement with a range, not a point. The tool, the read length and the locus decide how much of the range you can see.

This component is for research data. A repeat size from this workflow is not a diagnosis; a clinical statement needs an orthogonal assay (repeat-primed PCR or Southern blot, or long-read sequencing of the locus) and a qualified reviewer.

## Version compatibility

Written for ExpansionHunter 5.0, STRling 0.5 or later, TRGT 1.x (PacBio HiFi), LongTR 1.x and Straglr 1.5 (Oxford Nanopore and HiFi). Command shapes follow each tool's documentation and were not run in this build; check each `--help`.

## Choose the tool by read length and goal

| Goal | Short reads (150 bp) | Long reads |
|---|---|---|
| Known pathogenic loci with a catalogue | ExpansionHunter | TRGT (HiFi), Straglr or LongTR |
| Expansions at unknown loci | STRling (outlier detection) | LongTR genome-wide |
| Repeats longer than the read | Only a lower bound, shown as "larger than the read" | Full spanning reads, if the read is long enough |

A 150 bp read cannot span a 200-unit repeat. Short-read tools estimate large repeats from reads that lie inside the repeat and from flanking pairs, so the call for a full-length expansion is "above the spanning range", never an exact length.

## ExpansionHunter

```bash
ExpansionHunter --reads sample.bam --reference REF.fa --variant-catalog catalog.json --output-prefix sample.eh --sex female --threads 4
```

Use a catalogue built for your reference build (the project publishes catalogues for the known pathogenic loci); a catalogue for another build misplaces the flanks. Read the VCF and JSON together: the genotype gives repeat counts for each allele with confidence intervals, `LocusId` names the locus, and a long allele can be reported with a wide interval. Keep the interval in any table you show.

## STRling and long-read tools

STRling first builds a reference-specific table of repeats (`strling index`, then `strling extract` and `strling call`), and reports outliers against a set of control samples; it needs controls from the same sequencing design. TRGT genotypes each repeat in a BED definition file from HiFi reads (`trgt genotype --genome REF.fa --reads reads.bam --repeats repeats.bed --output-prefix sample`) and returns spanning reads and per-allele sequences, which show interruptions. LongTR and Straglr estimate repeat length from long reads with different error models; compare them with a known sample before relying on one.

## What to report

- The locus, the tool and version, the catalogue and the reference build.
- Each allele as a count with its confidence interval, or as "larger than the read" or "not spanned".
- Whether the repeat is interrupted (an interruption such as an AGG within a CGG tract changes the risk), which short reads often cannot show.
- Mosaicism: long-read data can show a spread of lengths in one person; report the spread, not the mean.
- The thresholds you used for normal, intermediate and expanded, taken from a cited source for each locus, not from this file.

## Failure modes

- Low coverage at the locus gives a missing or unstable genotype; report the depth.
- GC-rich repeats (such as FMR1 and C9orf72) are poorly covered by PCR-based libraries; compare with an unbiased library.
- A catalogue locus on a patched or alternate contig is missed when the BAM was aligned to a different build.
- Female and male samples differ at X-linked loci; pass the sex.
- A tool's "expanded" label depends on its thresholds, which can differ from the clinical thresholds.

## Related skills

- `variant-calling-structural-variant-calling` for larger rearrangements.
- `long-read-sequencing` components for alignment, phasing and methylation of long reads at a locus.
- `variant-calling-filtering-best-practices` for the standard filters applied to the small variants nearby.
