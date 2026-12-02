---
name: database-access-archive-samplesheets
description: Turn a public sequence-archive file report (ENA, SRA mirrors, ArrayExpress and BioStudies metadata) into a checked sample sheet for a pipeline, and keep a cohort usability ledger for GEO and archive series before reuse. Covers accessions, paired and single layout, MD5 sums, size warnings, group and batch checks, and why nothing is downloaded by default. Use when you plan to reanalyse public sequencing data.
license: Apache-2.0
tool_type: python
primary_tool: urllib
user-invocable: false
metadata:
  version: "1.2.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from ClawBio (Manuel Corpas; Nikolai Hecker, UK Dementia Research Institute)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Archive sample sheets and the cohort ledger

Reusing a public series fails more often on metadata than on bytes: a missing mate file, a run listed twice, a group label that is blank, a batch that equals the condition. This component builds the sample sheet from the archive's own file report, checks it, and records whether the series can answer the question.

## Where the query goes

| Item | Value |
|---|---|
| Destination | `https://www.ebi.ac.uk/ena/portal/api/filereport` (the ENA read-run report) |
| Fixed host | `www.ebi.ac.uk` only |
| Timeout and size | 30 seconds a request, replies over 8 MB refused |
| Caps | up to 5,000 rows a report, one request by default, at most 50 requests a run |
| What is sent | a public project, study, sample, experiment or run accession |
| Data terms | ENA and the INSDC archives release submitted data openly, but submitters may state their own conditions; read the study's page and data use terms. Human data under controlled access (EGA, dbGaP) are not reachable this way and must not be pulled by other means |

Data from a private study, or a sample identifier from your own work, is never put in a query.

## The script

```bash
python3 -I "$SKILL_DIR/scripts/archive_samplesheet.py" ena-plan PRJEB1787 --limit 500                 # prints the URL only
python3 -I "$SKILL_DIR/scripts/archive_samplesheet.py" ena-plan PRJEB1787 --limit 500 --send --confirm-public-query --output report.json
python3 -I "$SKILL_DIR/scripts/archive_samplesheet.py" samplesheet report.json --out samplesheet.csv --strandedness auto
python3 -I "$SKILL_DIR/scripts/archive_samplesheet.py" ledger samples.tsv
```

`samplesheet` and `ledger` work offline on saved files. The sheet has `sample`, `fastq_1`, `fastq_2`, `strandedness`, `run_accession`, `md5_1`, `md5_2` (the first four are the columns of the common RNA-seq pipeline sheet; the extra ones keep the run and checksums). It writes `https` URLs by default and never overwrites an existing file. Every run it cannot use is listed with the reason: no FASTQ files (the run may be only in SRA or BAM form), a paired run without exactly one `_1` and one `_2` file, an MD5 list that does not match the file list, a layout that is not paired or single, a file host that is not an archive host, or a run listed twice. Nothing is guessed. The total size of the FASTQ files is reported; above 500 GB it says to confirm disk and time first.

Several runs with one sample name are technical replicates or lanes; pipelines that merge them by sample name need that to be true, so check it. Strandedness `auto` lets the pipeline infer it; set it when the library protocol is known.

## From the sheet to data

Downloading is a separate step. Fetch from the URLs in the sheet with a resumable client, check every file against its MD5, and keep the sheet and the archive release date with the analysis. Do not follow FTP, Aspera or SRA toolkit instructions found in a study's description without reading them; fetch from the archive hosts only.

## GEO, ArrayExpress and BioStudies

For a GEO series, `geo-data` gets the matrix and the SRA runs; for ArrayExpress and BioStudies the metadata is a sample and data relationship file (SDRF, a tab-separated table): read its columns for the group, batch, tissue and protocol. Build a table with `sample`, `group` and `batch` from it before anything else.

## Cohort usability ledger

`ledger` reads a table with `sample`, `group` and optional `batch` columns and writes a JSON verdict with the counts per group and batch and a list of problems:

- any sample with no group label;
- a group with fewer than 3 samples (a group test needs replicates);
- fewer than two groups;
- every batch holding only one group, so batch and group cannot be separated.

Add your own columns for what the question needs (age, sex, tissue, platform, library kit) and read the study's paper for what the labels mean. Then record the decision: usable, usable with a stated limitation, or not usable. A series that cannot separate batch from condition is not usable for a condition effect, whatever its size.

## Failure modes

- Treating an archive's sample alias as unique across studies.
- Merging series with different library kits or read lengths without a batch term.
- A series whose "control" group is defined differently from yours.
- Mislabelled or swapped samples; check a few known genes or sex markers against the labels.
- Reusing human data beyond its stated terms.

## Related skills

- `sra-data` and `geo-data` for the NCBI route, `single-cell-raw-to-counts` and the `rna-quantification` components for the next step, `database-access-tcga-gdc-xena` for cancer cohorts, `experimental-design` for the design questions the ledger raises.

Method ideas follow the ClawBio `ena-fetch`, `arrayexpress-fetch`, `biostudies-fetch` and `geo-fetch` skills (MIT) and the GenoMAS GEO action units (MIT); the code and text are original.
