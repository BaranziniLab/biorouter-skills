---
name: expression-matrix-probe-collapse
description: Collapses a probe-level microarray or processed expression table to one value per gene with the choices stated and checked. Covers deciding first whether values are log or linear, reading symbols from the platform annotation's symbol column instead of scanning free text, splitting multi-gene annotation fields, what to do with probes that name several genes or none, choosing between keeping the highest-mean probe, a per-gene median or mean, and splitting and summing (valid only on a linear scale), updating old symbols against a current gene table, and reporting how many probes and genes were lost. Ships a Python script that writes a gene matrix, a probe-to-gene audit table and a report into a new folder. Use when a public series ships probe IDs, before differential expression, regression or meta-analysis across platforms.
license: Apache-2.0 AND MIT
tool_type: python
primary_tool: probe_collapse.py
user-invocable: false
metadata:
  version: "1.3.1"
  origin: "adapted"
  credit: "Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Probe Collapse

**"My series has probe IDs; I need one row per gene"** -> Settle the value scale, take gene symbols from the annotation's symbol column, decide how to treat probes with no gene or several genes, pick one collapse rule, and report what was lost.

Microarray series and some processed RNA tables are measured per probe. Differential expression, regression and cross-cohort comparison need one value per gene. The way probes are collapsed changes the numbers, so it is a recorded choice, not a clean-up detail.

The sequence here (read the annotation, find the identifier and symbol columns, map probes to genes, normalize symbols, merge duplicates) follows the preprocessing described with GenoMAS (Liu, Li and Wang, arXiv 2507.21035). Where its default is unsafe on log-scale data, this component says so and gives the safer rule.

## Decide the scale first

Every rule below depends on whether values are log-transformed (typical for a processed GEO microarray series: values mostly between 2 and 16) or linear (intensities or counts-like values running into the hundreds or thousands). Check the series description and the range. The script requires `--scale` and warns when the range disagrees.

## Read symbols from the symbol column

- Use the platform annotation (the platform table in the series SOFT file, or the manufacturer file) and name the column that holds the symbol, for example `Gene Symbol` or `GENE_SYMBOL`.
- Split the field on the delimiters that platform uses (`///` for Affymetrix, `//`, `;`, `|`, `,`) and keep only tokens that look like a symbol. Treat `---`, `NA` and blanks as no gene.
- Do not scan free-text annotation (gene titles, descriptions, GenBank notes) for upper-case words. A pattern that picks up anything upper-case and short also picks up accession fragments and lab abbreviations, and it will invent genes.
- Annotation is tied to a genome build and a date. An old platform file carries retired symbols; update them in the next section.

## Probes with no gene or several genes

| Case | Default here | Why |
|------|--------------|-----|
| No gene symbol, control and spike-in probes | Drop, and count them | Nothing to attach the value to |
| One probe, several genes | Drop (`--multi drop`) | A probe that cannot tell its genes apart cannot give a gene-specific value |
| Same, kept deliberately | `--multi all` | The probe then counts for every gene it names; say so, because those genes' values are not independent |

Report how many probes fell in each row. Losing a third of the probes is normal on an old platform; losing most of them means the wrong column or delimiter.

## Choose one collapse rule

| Rule | What it does | Use when | Not for |
|------|--------------|----------|---------|
| `max-mean` (default) | Keep the probe with the highest mean across samples | Log or linear data, one real measurement per gene | Tiny cohorts where the mean is dominated by one outlier sample |
| `median` | Per sample, the median of the gene's probes | Several good probes per gene, you want a smoother value | Genes with one bad probe among two |
| `mean` | Per sample, the mean of the gene's probes | Linear data | Log data, where it is a geometric mean (say so) |
| `sum-split` | Divide each probe among its genes, sum per gene | Linear, counts-like data only | Log data, where adding values is not a meaningful sum; the script refuses |

Keeping the highest-mean probe is the usual, simple recommendation, and its behaviour against other rules is compared in Miller et al. 2011, BMC Bioinformatics 12:322 (the collapseRows function). Confirm the citation before it goes in a manuscript. Whatever rule is chosen, use the same rule in every cohort that will be compared or combined.

## Update symbols, then merge repeats

After collapsing, map symbols to a current table (see gene-id-mapping for HGNC renames and the spreadsheet-corrupted names such as SEPT and MARCH).

- Take the update from a dated, versioned gene table and record its date.
- An alias can belong to two genes. Drop ambiguous aliases or flag them; do not pick one silently.
- Symbols the table does not know are removed and counted. If many are lost, suspect the annotation, not the data.
- If two symbols update to the same current symbol, merge them with the same rule used above, once, and note it. Merging by mean twice (probes, then aliases) is allowed but should be one line in the methods text.

## What to record

Platform ID and annotation file with its date, scale, collapse rule, multi-gene policy, the probe counts at each stage (all, annotated, with one gene, with several, used), the gene count, and the gene table and its date. Keep `probe_to_gene.csv` with the result so another person can see which probe stands for each gene.

## Running the script

```bash
python3 -I examples/probe_collapse.py --expression probes.csv --annotation annot.csv \
  --probe-col ID --gene-col "Gene Symbol" --scale log --out-dir collapsed
python3 -I examples/probe_collapse.py --demo
```

Needs numpy and pandas. It reads two tables, never runs what it reads, and writes `gene_matrix.csv`, `probe_to_gene.csv` and `report.txt` into a folder that must not exist. `--demo` builds an invented platform and checks the highest-mean choice, the dropped two-gene probe, the refusal of `sum-split` on log data, and the refusal to overwrite.

## Related components

- characteristics-to-covariates builds the matching sample table.
- feasibility-gates checks the linked result before analysis.
- gene-id-mapping owns identifier systems, HGNC renames and Ensembl versions.
- normalization owns between-sample normalization of the collapsed matrix.
