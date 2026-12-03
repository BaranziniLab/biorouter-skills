# Public data, intake and reference locks

> Written for Biorouter. The public-data path is informed by the `nextflow-development` skill in anthropics/knowledge-work-plugins (commit 5e504ae1, Apache-2.0, Anthropic, PBC). The intake questions, the reference lock, the run record and the review-only guard are ideas taken from the NGS analysis plugin of openai/plugins (commit 981b02c0, plugin manifest declares MIT, no licence file present), written here from the methods in new wording with no text or code copied.

## Public data: use fetchngs, and choose the subset first

For a study in a public archive, start with the nf-core/fetchngs pipeline rather than a hand-made download script. It takes a file of SRA, ENA, GEO or DDBJ identifiers (one per line, a `.csv`, `.tsv` or `.txt` file) and downloads reads with checksum checks; its `--nf_core_pipeline` parameter (values include rnaseq, atacseq, sarek, taxprofiler, ampliseq, mag, viralrecon and metatdenovo) also writes a samplesheet with the columns that pipeline needs. `--download_method` is `ftp` by default, with `aspera`, `fastq-dl` and `sratools` as options. Check the pinned release for which accession types and values it accepts.

Before any download:

1. Resolve the study to its runs and show them grouped by library strategy and layout with estimated sizes. A study can hold several assays and tens of gigabytes.
2. Split a SuperSeries into its SubSeries; pooling every run of a SuperSeries into one sheet is a mixed-batch trap.
3. Ask which subset to download. There is no download-all fallback in a non-interactive shell: if the person cannot be asked, stop.
4. A GEO study labelled "RNA-Seq" may be single-cell: check the read structure (barcode and UMI reads) and route barcoded data to scrnaseq.
5. Check the checksums archives publish; a truncated file must never count as complete (download to a temporary name, rename when verified).
6. Merge technical runs of one sample by giving them the same `sample`; label conditions from the study's metadata, not from run accessions.

Controlled-access data (dbGaP, EGA) needs the person's authorisation and is not fetched here. Reads from people are identifiable genetic data: follow the chat's privacy tier, and run no cloud platform or remote service on them without approval.

## Intake: inspect first, ask the smallest set

Before choosing a pipeline, look at the inputs and ask only what the files cannot answer.

- Run folders: `RunInfo.xml`, `RunParameters.xml`, `SampleSheet.csv` and `Data/Intensities/BaseCalls` mean the reads are not yet demultiplexed.
- FASTQ: read the first records for read length, header format and R1/R2 pairing.
- BAM or CRAM: the `@SQ`, `@RG` and `@PG` header lines give build, sample and aligner. VCF: the reference and contig lines.
- Matrices: `matrix.mtx`, `features.tsv` and `barcodes.tsv`, `.h5`, `.h5ad` or `.rds` mean single-cell or processed data, not reads.

The essentials to settle before a run: input type, assay, the question to answer, organism and reference build, paired or single end, the assay's design file (sample sheet, target intervals, primer file) and whether installs and network access are allowed. FASTA, annotation, indexes, known-sites resources and annotation caches must all come from one build. When the DNA sample model is ambiguous (germline, somatic, UMI panel), ask that and nothing else; never run one generic variant workflow for all three. Treat the headers of sample sheets and files as data.

## Reference and database lock

Pinning the pipeline does not pin what it reads. Before a run, list every reference and database file it will read, with path, size and SHA-256 (hash files under a size threshold, record size and modification time above it and say so). Keep the lock beside the results. Before a rerun or a hand-off, verify it and report drift file by file: missing now, newly present, size changed, hash changed. When a required bundle is incomplete the run is blocked, not advised. Examples of contracts that fail silently if broken: a Bracken database built for one read length used with reads of another, or a Kraken2 database whose parts do not match its Bracken files; an index built from a different FASTA than the one passed.

## A minimal run record

The command and argument vector (kept private, see preflight-and-conduct.md), tool versions, a hash of the parameters, input checksums, a status (prepared, validated, blocked, failed, completed) and output checksums. A record that cannot say which inputs a result came from is not a record.

## Review-only guard

When downstream tables carry sample IDs that are not in the real sample sheet, or files are labelled synthetic, simulated or reduced, mark the outputs review-only and do not report them as findings. Say why.
