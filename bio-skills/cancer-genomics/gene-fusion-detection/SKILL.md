---
name: cancer-genomics-gene-fusion-detection
description: Detects and triages gene fusions in tumour RNA-seq, with long-read and DNA breakpoint evidence as cross-checks, using STAR-Fusion, Arriba, FusionCatcher, FusionInspector and the long-read callers LongGF, JAFFAL and CTAT-LR-fusion. Use when choosing a fusion caller for a library type, setting STAR chimeric options for Arriba, running STAR-Fusion on a CTAT genome library, removing read-through, paralog and recurrent-in-normal artifacts, confirming a candidate with FusionInspector or a genomic breakpoint, or judging whether a fusion keeps the reading frame and the domain that matters. Not for point mutations (see variant-calling), copy number (see copy-number), expression outliers on their own, or reporting a fusion as a clinical result.
license: Apache-2.0
tool_type: mixed
primary_tool: STAR-Fusion
user-invocable: false
metadata:
  version: "1.0.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

## Version Compatibility

Fusion callers are tied to one genome build and one annotation release. Write down the caller version, the reference FASTA, the GTF release and the CTAT genome library (or Arriba reference bundle) next to every result, and never compare calls made against different builds.

- CLI: `STAR-Fusion --version`, `arriba -h`, `FusionInspector --version`, `STAR --version`
- Each caller documents its own required STAR version. A STAR index built by one version is usually not readable by another, so build the index with the STAR version the caller names.

Research use only. A fusion called here is a candidate until a validated clinical assay confirms it.

# Gene Fusion Detection

**"Find the fusions in these tumour RNA-seq samples"** -> Align with settings that keep chimeric reads, run two callers, remove the artifact classes below, confirm what is left with a second kind of evidence, then read each survivor for frame and domains.

## Choose the caller for the data

| Data | Start with | Why and what to watch |
|------|------------|-----------------------|
| Paired-end short-read tumour RNA-seq, 75 bp or longer | Arriba and STAR-Fusion, both | Both run on STAR alignments. A fusion both report is stronger than one only reports. |
| FFPE or degraded RNA | Two callers, then a targeted check | Reads are short and fragments broken at random, so sensitivity falls and breakpoints move. Do not read a missing fusion as absent. |
| A candidate list to confirm | FusionInspector | Re-aligns reads to a small reference of the candidate fusion contigs and reports split and spanning support again, independent of the first aligner's choices. |
| PacBio Iso-Seq or Nanopore cDNA | LongGF, JAFFAL or CTAT-LR-fusion | A long read can cross both partners, so one read is real evidence about structure, but long-read error rates raise false calls near repeats. |
| Matched whole-genome or capture DNA | Structural variant calls (see variant-calling/structural-variant-calling) | A genomic breakpoint in the same two genes is the strongest orthogonal support. |
| Extra caller for sensitivity | FusionCatcher | An older multi-aligner tool. Check that it is still maintained before building a pipeline on it. |

Library type matters before the caller does. Stranded libraries tell you which strand the fusion transcript came from. Poly(A) selection loses fusions from non-polyadenylated or very 3' biased transcripts. Ribo-depleted libraries keep more intronic reads and so more false chimeras.

## Align with chimeric reads kept

Arriba needs STAR to write chimeric alignments into the main BAM. The settings below are the ones Arriba's documentation gives; re-read them for the version you install.

```bash
STAR --runThreadN 8 --genomeDir star_index --readFilesIn R1.fastq.gz R2.fastq.gz \
  --readFilesCommand zcat --outSAMtype BAM Unsorted --outSAMunmapped Within \
  --outBAMcompression 0 --outFilterMultimapNmax 50 --peOverlapNbasesMin 10 \
  --alignSplicedMateMapLminOverLmate 0.5 --alignSJstitchMismatchNmax 5 -1 5 5 \
  --chimSegmentMin 10 --chimOutType WithinBAM HardClip --chimJunctionOverhangMin 10 \
  --chimScoreDropMax 30 --chimScoreJunctionNonGTAG 0 --chimScoreSeparation 1 \
  --chimSegmentReadGapMax 3 --chimMultimapNmax 50
arriba -x Aligned.out.bam -g annotation.gtf -a genome.fa -b blacklist.tsv -o fusions.tsv -O discarded.tsv
```

STAR-Fusion uses a different STAR run (`--chimOutJunctionFormat 1`, writing `Chimeric.out.junction`) and a CTAT genome library that matches the reference. Either feed it FASTQ files and let it run STAR, or give it an existing `Chimeric.out.junction`:

```bash
STAR-Fusion --genome_lib_dir ctat_genome_lib_build_dir --left_fq R1.fastq.gz --right_fq R2.fastq.gz \
  --output_dir star_fusion_out --CPU 8
```

Confirm a short candidate list with FusionInspector, which is part of the same CTAT toolkit:

```bash
FusionInspector --fusions candidates.txt --genome_lib_dir ctat_genome_lib_build_dir \
  --left_fq R1.fastq.gz --right_fq R2.fastq.gz --out_prefix fi --CPU 8
```

## Remove the artifact classes

Almost every raw call list is mostly artifact. Work through these in order and keep a reason for each call you drop.

1. **Weak support.** Require split reads at the junction and spanning (discordant) read pairs, not one kind alone. A common starting rule is at least three split reads and at least one spanning pair, and loosen it only with a reason and a second kind of evidence.
2. **Read-through and transcription-induced chimeras.** Two neighbouring genes on the same strand, a few hundred kilobases apart or less, joined by a deletion-sized gap are usually one long transcript, not a fusion. Arriba labels these `read-through` in its `type` column. They are real biology sometimes (CCDC6 neighbours, for example) and an artifact far more often.
3. **Recurrence in normal tissue.** A pair seen in many normal samples (GTEx or your own panel of normals) is a germline or technical event. Build a blocklist of pairs seen in at least a few normals and apply it.
4. **Paralogs and repeats.** Fusions between close paralogs, immunoglobulin and T-cell receptor loci, histone clusters, mitochondrial genes and HLA genes are mapping artifacts unless a second assay confirms them.
5. **Low breakpoint quality.** In STAR-Fusion output, check the breakpoint dinucleotides and entropy columns: a GT/AG splice pair is the expected kind, and low entropy on either side points to a repeat artifact. FusionInspector's large-anchor support flag says whether reads anchor well on both sides.
6. **Single-caller calls with low confidence.** Arriba's `confidence` column (`high`, `medium`, `low`) already folds in several of the points above. Keep `high` and `medium`, and look at `low` only for a fusion you have a prior reason to expect.

The script `examples/filter_fusion_calls.py` merges Arriba and STAR-Fusion tables into one common table and applies the support, read-through and blocklist rules, writing a reason for every call it drops. It reads plain text only.

## Read each survivor

- **Frame.** Arriba reports `reading_frame` (`in-frame`, `out-of-frame`, `stop-codon`). An out-of-frame fusion can still be real when it drives expression of a 3' partner from a strong promoter, so treat frame as a clue, not a gate.
- **Domains.** Does the 3' partner keep the domain that makes the fusion matter (a kinase domain, a DNA-binding domain)? Arriba lists retained protein domains; check that the breakpoint falls outside them.
- **Partner role.** A strong promoter or a dimerisation domain in the 5' partner is the usual mechanism for kinase fusions. An enhancer-hijacking event shows as overexpression with no chimeric transcript at all, and a fusion caller will not find it.
- **Expression.** Compare the 3' partner's expression with the cohort. A fusion that does not change expression or structure of a gene known to matter is a weaker finding.
- **Second evidence.** Prefer one of: a DNA breakpoint in the same two genes, the same junction in FusionInspector, or RT-PCR across the junction followed by Sanger sequencing.

## Common mistakes

- Reading the caller's `high` confidence as validation. It is a ranking, not a test.
- Running one caller, filtering hard, and reporting the absence of a fusion. Report which callers ran and at what thresholds.
- Mixing builds: a GRCh37 blocklist applied to GRCh38 calls.
- Treating a fusion in a hypermutated or heavily rearranged tumour as a driver without checking recurrence across samples (see driver-gene-detection).
- Passing patient-level calls to a model on a public service. Fusion tables with sample identifiers are patient-level data; follow the project's privacy rules.

## Related skills

- cancer-genomics/driver-gene-detection - Which fusion partners recur across a cohort
- cancer-genomics/clonal-architecture - Whether a fusion is clonal
- copy-number/hrd-scoring - Genomic scars, and copy-number context for a fusion region
- variant-calling/structural-variant-calling - Genomic breakpoints as DNA evidence
- variant-calling/somatic-variant-calling - Somatic SNV and indel calling in the same tumour (when installed)
- alternative-splicing - Splice outliers that are not fusions
- clinical-databases/acmg-classification - Somatic tier frameworks for interpretation

## References

- Haas BJ et al. Accuracy assessment of fusion transcript detection via read-mapping and de novo fusion transcript assembly-based methods. Genome Biology 20, 213 (2019). Compares STAR-Fusion and other callers.
- Uhrig S et al. Accurate and efficient detection of gene fusions from RNA sequencing data. Genome Research 31, 448 (2021). The Arriba method.
- Each tool's repository holds its current usage, filters and citation: STAR-Fusion and FusionInspector (the CTAT project), Arriba, FusionCatcher, LongGF, JAFFAL and CTAT-LR-fusion.
