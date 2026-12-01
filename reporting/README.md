# reporting

## Overview

Reproducible report generation for bioinformatics analyses: literate-programming documents, QC aggregation, and publication-ready figures and tables. The cross-cutting principle is that a report, figure, or table is only as reproducible as the environment that produced it - the document captures code, not the package versions, so pin the environment (lockfile/container) and seed stochastic steps alongside.

**Tool type:** mixed | **Primary tools:** RMarkdown, Quarto, Jupyter/papermill, MultiQC, matplotlib, gtsummary

## Skills

| Skill | Description |
|-------|-------------|
| rmarkdown-reports | Reproducible R Markdown reports: render pipeline, the interactive-vs-knit trap, cache invalidation, bookdown cross-references |
| jupyter-batch-reports | Parameterized notebook execution with papermill: clean-kernel reproducibility, batch reports, aggregation |
| automated-qc-reports | Aggregate QC across samples with MultiQC: scrapes-not-computes, sample-name resolution, report-to-gate |
| figure-export | Publication figures: hybrid rasterization, editable fonts, RGB/CMYK, perceptual colormaps, journal specs |
| publication-tables | Table 1 and result tables: descriptive-vs-inferential statistics, the baseline p-value fallacy, Word/Excel export, gene-symbol safety |
| quarto-authoring | Author Quarto documents: code cells, figures, tables, callouts, cross-references, citations, layout and conversion from R Markdown or Jupyter |
| jupyter-notebook | Create and structure clean Jupyter notebooks for experiments and tutorials |
| marimo-notebook | Write reactive marimo notebooks in the right file format |

## Method Selection

Report framework:

| Situation | Use |
|-----------|-----|
| R-only analysis | rmarkdown-reports (or quarto-authoring with the knitr engine) |
| Python or mixed R/Python, multi-format, websites, native cross-refs | quarto-authoring |
| Batch per-sample reports from a Python notebook template | jupyter-batch-reports (papermill) |
| Heavy multi-hour compute | a workflow manager (Snakemake/Nextflow), with a notebook/Quarto report on top |

Deliverable:

| Deliverable | Use |
|-------------|-----|
| Cross-tool QC summary across samples | automated-qc-reports (MultiQC) |
| Publication figure (PDF/TIFF) | figure-export |
| Table 1 / results / supplementary table | publication-tables |
| Excel sheet to a LaTeX table | publication-tables (references/excel-to-latex.md) |

## Example Prompts

- "Create an RMarkdown report for my RNA-seq analysis"
- "Set up a Quarto document with freeze so CI renders without a kernel"
- "Run my analysis notebook on all samples with papermill"
- "Generate a MultiQC report from my pipeline outputs and gate on mapping rate"
- "Export my UMAP figure for Nature without making an unopenable vector file"
- "Make a Table 1 by treatment arm with SMD instead of p-values"
- "Write a gene-symbol-safe supplementary table to Excel"
- "Convert this R Markdown report to Quarto with cross-references"
- "Convert this Excel results sheet to a LaTeX table without the hidden columns"
- "Work through this analysis in a notebook one cell at a time, rerunning after each change"
- "Create a tutorial notebook for this analysis"
- "Write a marimo notebook for this exploration"
- "Convert this notebook to marimo"

## Requirements

```bash
# R packages
install.packages(c('rmarkdown', 'knitr', 'bookdown', 'gtsummary', 'flextable', 'gt', 'kableExtra', 'ggrastr', 'ragg', 'showtext'))

# Quarto
# Download from https://quarto.org/docs/download/

# Python
pip install jupyter papermill nbconvert multiqc matplotlib great_tables openpyxl
```

## Related Skills

- **differential-expression** - Analysis to report
- **pathway-analysis** - Enrichment results
- **data-visualization** - Plots feeding figure-export
- **read-qc** - QC outputs MultiQC aggregates
- **clinical-biostatistics** - CONSORT trial reporting context for Table 1
