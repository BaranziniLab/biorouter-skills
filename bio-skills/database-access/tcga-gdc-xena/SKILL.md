---
name: database-access-tcga-gdc-xena
description: Find and describe open-access cancer cohort data from the NCI Genomic Data Commons (GDC, including TCGA) with a metadata-only API script, and reach processed TCGA and GDC tables through UCSC Xena hubs. Covers projects, data categories, open versus controlled access, file records with checksums, the cohort usability ledger, and what a file count does not say. Use to plan a TCGA or GDC data pull before anything is downloaded.
license: Apache-2.0
tool_type: python
primary_tool: urllib
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.) and 1 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# TCGA, GDC and Xena

The GDC holds harmonised genomic and clinical data for large cancer programmes (TCGA, TARGET, CPTAC and others). Some files are open access and some are controlled access under a data use agreement. UCSC Xena serves processed matrices of TCGA and GDC data for direct download and visual analysis. This component plans a pull: what exists, what is open, how big it is, and whether the cohort is usable for the question.

## Where the query goes

| Item | Value |
|---|---|
| Destination | `https://api.gdc.cancer.gov` (`/projects`, `/files`) |
| Fixed host | `api.gdc.cancer.gov` only |
| Timeout and size | 30 seconds a request, replies over 8 MB refused |
| Caps | 100 records a page, offset up to 100,000, at most 50 requests a run (10 by default) |
| What is sent | a program name, a project id (such as TCGA-LUAD), a data category, data type, workflow type or strategy |
| Access | the script adds `access = open` to every file query and downloads nothing; controlled-access data need an approved request through dbGaP and are out of scope here |
| Data terms | GDC open-access data are released for unrestricted use; read the GDC data use and publication guidelines and cite the GDC and the TCGA network papers that apply to your cohorts. Xena hubs carry the terms of the data they serve; read each data page |

Nothing about your own patients goes into these queries. Only public project and file descriptors do.

## The script

```bash
python3 -I "$SKILL_DIR/scripts/gdc_query.py" projects --program TCGA --size 50 --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/gdc_query.py" files --project TCGA-LUAD --data-category "Transcriptome Profiling" \
  --data-type "Gene Expression Quantification" --workflow "STAR - Counts" --size 100 --send --confirm-public-query
```

Without `--send` it prints the URL. A reply gives each file's id, name, data type, format, workflow, size, MD5, access and case and sample type; the script adds a paging note: `complete: false` means the page is a lower bound of the matches.

## Downloading, after the plan

Downloading is a separate, deliberate step. Add up the sizes in the plan first and tell the person the total; large pulls (tens of gigabytes and above) need confirmation of disk and time. Use the GDC Data Transfer Tool or the `/data/<file id>` endpoint for open files, check each file against its MD5, and keep the manifest. This component's script does not download.

## Xena hubs

UCSC Xena lists datasets on `https://xenabrowser.net/datapages/` and serves them from hubs, among them the TCGA hub (`tcga.xenahubs.net`), the GDC hub (`gdc.xenahubs.net`) and the Toil hub (`toil.xenahubs.net`, uniformly reprocessed TCGA, TARGET and GTEx expression). Each dataset page names its source, version, normalisation and download link. Choose by the data page, not by the hub name, and record the dataset id, version and download date. TCGA data from the legacy hub and from the GDC hub come from different processing pipelines and are not interchangeable.

## Cohort usability ledger

Before using a cohort, write one row per project and data type:

| Column | What it holds |
|---|---|
| `project` and `data_type` | for example TCGA-LUAD, STAR counts |
| `cases_with_data` | number of cases, not files; one case can have several files and sample types |
| `sample_types` | primary tumour, normal tissue, metastatic; the contrast you need must exist |
| `clinical_fields` | which of age, sex, stage, treatment, survival are present and how complete |
| `batch_or_centre` | plates, centres or years that could confound the contrast |
| `exclusions` | cases removed (duplicates, wrong sample type, failed QC) with counts |
| `usable` | yes or no, with the reason |

A cohort with no normal samples cannot answer a tumour versus normal question; survival analysis needs follow-up time and event status; stage and treatment are often incomplete. Record these before any model.

## Failure modes

- Counting files as patients.
- Mixing tumour and normal or primary and metastatic samples without a label.
- Using the "total" of a partial page.
- Treating TCGA as a population sample: it is a convenience cohort with referral and ancestry biases.
- Merging expression from different workflows or hubs without a batch term.
- Assuming open access also means re-identification is permitted; do not try to link cases to other data.

## Related skills

- `database-access-archive-samplesheets` for sequence-archive data, `database-access-tissue-expression-atlases` for normal tissue, `geo-data` for GEO series, `cancer-genomics` components for analysis, `clinical-biostatistics` for survival.

Method ideas follow the K-Dense `database-lookup` skill's GDC notes (MIT) and the Genomic Multi-agent System (GenoMAS) TCGA action units (MIT); the code and text are original.
