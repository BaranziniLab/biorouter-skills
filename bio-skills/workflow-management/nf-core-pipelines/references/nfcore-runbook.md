# A gated runbook for a standard nf-core analysis

> Written for Biorouter. The gate structure and the pipeline choices are adapted from the `nextflow-development` skill of anthropics/knowledge-work-plugins (commit 5e504ae1, Apache-2.0, Anthropic, PBC), with the facts corrected and the helper scripts left out. Facts about nf-core pipelines were checked against the nf-core documentation pages on 2026-12-01 (rnaseq 3.28.0, sarek usage page of 3.12.0, atacseq 2.1.2, fetchngs); read the pinned release's own pages at run time and trust them over this file.

For someone new to pipelines who wants a standard analysis (bulk RNA-seq, germline or somatic variant calling, ATAC-seq). The pipeline cards are in [pipeline-cards.md](pipeline-cards.md); the conduct and privacy rules that apply to every step are in [preflight-and-conduct.md](preflight-and-conduct.md); public data and intake are in [public-data-and-intake.md](public-data-and-intake.md).

```
[ ] 0  Acquire data (only for public data)
[ ] 1  Environment check, must pass
[ ] 2  Choose the pipeline and release, confirm with the person
[ ] 3  Test profile, must pass
[ ] 4  Samplesheet, validated against the pipeline's schema
[ ] 5  Configure and run, confirm reference and options with the person
[ ] 6  Verify outputs and record the run
```

## 0. Acquire data

Skip when the person has local FASTQ files. For a public study follow [public-data-and-intake.md](public-data-and-intake.md): show the runs grouped by library strategy and layout with sizes, and ask which subset to download before fetching anything.

## 1. Environment check

Read the floors from the pinned release rather than from memory: the pipeline's `nextflow.config` `manifest.nextflowVersion` and its documentation give the Nextflow version, and current Nextflow needs Java 17 or newer. Check:

| Check | Pass when |
|---|---|
| Nextflow | at or above the release's floor (`nextflow -version`) |
| Java | 17 or newer |
| Container engine | any one of Docker, Podman, Singularity, Apptainer works. A cluster with only Singularity or Apptainer is a pass, not a failure. Docker is not required |
| CPUs, memory, free disk | at or above the pipeline's typical footprint (rnaseq with STAR needs a large index and tens of GB of memory for human; say what you measured) |

If a check fails, say what is missing and offer the platform's approved install route. Do not run `curl ... | bash`, `sudo`, `apt`, `systemctl` or `usermod` yourself. Adding a user to the `docker` group gives root-equivalent access on that machine, so say that and leave the decision to the person. On a cluster use the site's modules or containers (see ucsf-hpc). Do not proceed until the checks pass.

## 2. Choose the pipeline and release

Confirm with the person, in words, before going on:

| Data | Pipeline | Question the pipeline answers |
|---|---|---|
| bulk RNA-seq FASTQ | rnaseq | expression and counts |
| WGS or WES FASTQ or aligned reads | sarek | germline or somatic variants |
| ATAC-seq FASTQ | atacseq | accessible chromatin peaks |
| 10x or other barcoded single-cell reads | scrnaseq (see the single-cell bundle) | never bulk rnaseq |

Do not decide the data type from file names alone. A public study labelled "RNA-Seq" may be single-cell with barcode and UMI reads; check read structure first. Take the release number from the pipeline's releases page at run time and record it, with the commit SHA, beside the results. Examples in this bundle may show an older number.

## 3. Test profile

```bash
nextflow run nf-core/<pipeline> -r <release> -profile test,<container-profile> --outdir test_output
```

The test profile must complete before any real data runs. It proves the install, the engine and the network paths for the pinned release. Confirm `multiqc_report.html` exists under `test_output/multiqc` and the log ends with the success line. A failed test is diagnosed from the log first; never move on to real data.

## 4. Samplesheet

Use the columns the pipeline's usage page lists for the pinned release (see the cards). Rules that hold for all three:

- Write the CSV with a CSV writer, not by joining strings: a path containing a comma corrupts a joined line, and a cell starting with `=`, `+`, `-` or `@` is a spreadsheet formula risk when opened later.
- Use absolute paths without whitespace in the file name.
- Sample and patient identifiers match `^[A-Za-z0-9._-]+$` and come from the person's own metadata, not from file text.
- For sarek, tumor or normal status is never guessed. A file name such as `patient1_tumor_R1.fastq.gz` is a hint to show, not a decision. Ask, and show the table you will write. An unmatched sample is not "normal".
- Validate with the pipeline's own schema (the launch step does this through nf-schema) and, where the pipeline has a `-stub` run, use it before spending an allocation.

## 5. Configure and run

Ask the person to confirm, and record the answers:

1. The reference build and where the annotation comes from. Prefer explicit `--fasta` and `--gtf` (or the pipeline's equivalents) and record their source and release; the bundled iGenomes catalogue is kept for legacy use, is not recommended for new analyses, and some of its names do not exist (see the table in [pipeline-cards.md](pipeline-cards.md)).
2. The pipeline-specific options (aligner for rnaseq, caller set and exome intervals for sarek, read length for atacseq).
3. Where the work directory and results go: a new or empty directory, local by default.

```bash
nextflow run nf-core/<pipeline> -r <release> -profile <container-profile> \
    -params-file params.yaml --outdir results -resume
```

Put the options in `params.yaml` so the run is recorded. Resource limits come from `process.resourceLimits` in a config file (`-c`) on pipelines built on the current template; the old `--max_cpus`, `--max_memory` and `--max_time` flags are ignored or refused there, so check which one the pinned release uses. Always give `-r` on a resume as well: a resume without it runs whatever the default branch is today.

## 6. Verify and record

- `multiqc_report.html` exists and was read; the Nextflow log ends with the completion line; each key output named in the card exists and is not empty.
- Read the General Statistics table for outlier samples before any downstream analysis.
- Keep `pipeline_info/` (parameters, software versions, trace, timeline), the `params.yaml`, the samplesheet checksum and the reference lock (see [public-data-and-intake.md](public-data-and-intake.md)).
- Cite the pipeline release, the nf-core paper (Ewels et al. 2020) and the tools in the pipeline's `CITATIONS.md`.
- Resuming a failed run: `nextflow run nf-core/<pipeline> -r <release> ... -resume`. Deleting `work/` or `results/` is a step the person confirms, never an automatic clean-up.

## Failure modes this runbook is built against

| What goes wrong | Why | What the runbook does |
|---|---|---|
| The check passes and the pipeline then refuses to start | floors taken from memory | read the floors from the pinned release |
| A cluster is told it fails because it has no Docker | Docker treated as required | any container engine passes |
| A tumor and normal pair runs as two normals | status guessed from names, underscores defeat word-boundary matching | status is asked, never defaulted |
| A resume runs a different pipeline version | `-r` dropped | `-r` on every run |
| Public data of 90 GB downloads instead of 5 GB | a download-all fallback | the subset is chosen first |
| Truncated downloads count as complete | no checksum, plain http | https and checksums, temp file then rename |
| Single-cell data runs through bulk rnaseq | the label "RNA-Seq" trusted | read structure checked first |
