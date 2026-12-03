# Pipeline cards: rnaseq, sarek, atacseq

> Written for Biorouter, adapted in structure from the pipeline references of the `nextflow-development` skill in anthropics/knowledge-work-plugins (commit 5e504ae1, Apache-2.0, Anthropic, PBC), with facts corrected against the nf-core documentation read on 2026-12-01 (rnaseq 3.28.0, sarek usage page of 3.12.0, atacseq 2.1.2). These are cards, not the documentation: open the pinned release's usage and output pages and let them override anything here.

## nf-core/rnaseq

- **Samplesheet:** `sample`, `fastq_1`, `fastq_2`, `strandedness`. Optional columns include `seq_platform`, `seq_center`, `genome_bam`, `transcriptome_bam`, `percent_mapped`. Rows sharing a `sample` value are merged. A single-end sample leaves `fastq_2` empty.
- **Strandedness values:** `unstranded`, `forward`, `reverse`, `auto`. Reverse means the reverse orientation dominates; dUTP libraries and the common stranded kits (TruSeq Stranded among them) are reverse stranded, not forward. `auto` subsamples one million reads and infers it with Salmon. A sample that fits none of forward, reverse or unstranded is reported as undetermined, which can point to genomic DNA contamination. Do not set `forward` for a dUTP library: counts then land on the wrong strand.
- **References:** supply `--fasta` and `--gtf` for new analyses. The bundled iGenomes catalogue is legacy and its annotations can be out of date, and some GRCh38 entries use gene symbols as identifiers. Set `--igenomes_ignore` if you do not use it.
- **Aligner choice:** the default route (STAR with Salmon) suits most human and mouse work; HISAT2 uses less memory but gives alignments without quantification unless a pseudo-aligner is also set; a prokaryote needs the prokaryotic route.
- **Key outputs:** merged gene counts and TPM tables under the aligner-and-quantifier folder of the results (for example `salmon.merged.gene_counts.tsv`), the MultiQC report under `multiqc`, `pipeline_info`. The first columns of a merged table are the gene id and the gene name: when loading a count matrix for DESeq2, take the id as row names and drop the name column before rounding.
- **Hand-off:** counts go to differential-expression (rna-quantification for tximport routes). The pipeline does not do differential expression.

## nf-core/sarek

- **Samplesheet (FASTQ, the default `--step mapping`):** `patient`, `sample`, `lane`, `fastq_1`, `fastq_2`; spring-compressed reads use `spring_1`, `spring_2`; unaligned BAM uses `bam`. Optional: `status` (`0` normal, the default, `1` tumor) and `sex` (`XX`, `XY`, `NA`; used for copy-number analysis of a tumor and normal pair).
- **Aligned input:** `bam` with `bai`, or `cram` with `crai`; set `--step` to match what the input has already been through (`markduplicates`, `prepare_recalibration`, `variant_calling`); `recalibrate` also needs a `table` column; `annotation` starts from VCFs. Writing CRAM paths into `bam` and `bai` columns, or leaving `--step` at its default for aligned files, fails or repeats work.
- **Tumor and normal:** give each patient's normal and tumor samples the same `patient` and a different `sample`, with `status` 0 and 1. Never default an unknown to normal. Tumor-only runs are a different, weaker design: say so.
- **Callers:** pick them by the question, not by habit: germline (for example HaplotypeCaller or DeepVariant, which runs on CPU), somatic paired (for example Mutect2, Strelka, Manta). Exome or panel data needs the capture intervals (`--wes` and `--intervals`).
- **Flags that moved:** sarek 3 skips base recalibration through `--skip_tools baserecalibrator`; sarek 2 flags such as `--skip_bqsr` do not apply. Preprocessed reads are CRAM by default in sarek 3, not `*.recal.bam`.
- **Key outputs:** variant call folders per caller, preprocessing and recalibrated CRAM, `multiqc`, `pipeline_info`. Read the exact tree from the pinned release's output page.
- **Clinical use:** research use only here. Reports for patient care need a validated clinical process outside this skill.

## nf-core/atacseq

- **Samplesheet:** `sample`, `fastq_1`, `fastq_2`, `replicate`. The `sample` value is the group; give each replicate the same `sample` and a different `replicate`, otherwise each replicate is its own group and replicates are never merged. A `_rep1` suffix left on the sample name does exactly that.
- **Read length:** `--read_length` (50, 75, 100, 150 or 200) sets the effective genome size lookup for MACS2 when `--macs_gsize` is not given. It is not marked required, but ask for the true read length rather than leave it to a default.
- **Peaks:** MACS2 runs in broad mode unless `--narrow_peak` is set, so broad peaks are the default, not narrow. Thresholds are `--macs_fdr` or `--macs_pvalue` (mutually exclusive); `--macs_qvalue` and `--deseq2_design` are not parameters of this pipeline. Differential accessibility is not run by the pipeline beyond a DESeq2-based QC step.
- **Output layout:** the top folder is named after the aligner (`bwa` by default, or `bowtie2` and others); merged results are under `<aligner>/merged_library/`, and peak files under `<aligner>/merged_library/macs2/<broad_peak or narrow_peak>/`. The older `bwa/mergedLibrary` and `macs2/narrowPeak` names belong to 1.x.

## Reference table: which common genomes are valid iGenomes keys

The bundled catalogue (rnaseq's `conf/igenomes.config`, read 2026-12-01) holds, among others: `GRCh37`, `GRCh38`, `CHM13`, `GRCm38`, `TAIR10`, `WBcel235`, `CanFam3.1`, `GRCz10`, `BDGP6`, `Galgal4`, `Rnor_6.0`, `R64-1-1`, `Sscrofa10.2` and the UCSC names `hg19`, `hg38`, `mm10`, `dm6`, `sacCer3` and others.

- **Not present:** `GRCm39` (mouse) and `GRCz11` (zebrafish). `--genome GRCm39` fails. For these, and for any organism the catalogue lacks, give explicit Ensembl or GENCODE `--fasta` and `--gtf` with the release recorded.
- Read the current file for the pinned release before relying on a key; the catalogue changes.

## Platform notes

- **Apple Silicon:** many nf-core images are built for amd64 only. Check the release's arm profile (a `-profile arm64` style modifier exists in some pipelines) or run on Linux or a cluster.
- **Cluster:** use `-profile singularity` or `apptainer` with the site's institutional profile from nf-core/configs, and submit through the site's rules (see ucsf-hpc).
- **Network filesystems:** `-resume` may re-run everything because of timestamps; `cache 'lenient'` in a custom config is the usual fix.
