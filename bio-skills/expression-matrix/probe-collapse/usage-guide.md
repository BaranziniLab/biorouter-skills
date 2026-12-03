# Probe Collapse: usage guide

## When to use

A series gives probe-level values and you need genes. Typical sources are GEO microarray series and older processed tables.

## Example prompts

- "Collapse this Affymetrix series matrix to genes and tell me how many probes I lost."
- "This annotation has a gene column with several symbols per probe; what should I do with them?"
- "Why do my gene values look wrong after I summed probes? The data are log2."

## What you need

- The probe-by-sample expression table, first column probe IDs.
- The platform annotation as a table, with a probe column and a symbol column.
- Python 3.9 or later with numpy and pandas.

## Typical session

1. Open the platform annotation and find the symbol column and its delimiter.
2. Confirm the scale from the series description and the value range.
3. Run the script with `--scale`, read `report.txt`, and check the probe counts at each stage.
4. Update symbols against a dated gene table (gene-id-mapping), then continue to feasibility-gates.

## Output files

- `gene_matrix.csv`: genes by samples.
- `probe_to_gene.csv`: every probe and gene pair, the number of genes on the probe, and whether the probe was used.
- `report.txt`: counts, rule and scale.

## Limits

The script does not fetch annotation, does not update symbols and does not normalize between samples. Merging two probes of one gene by `mean` on log data gives a geometric mean; the report says which rule ran, and the methods text should too.
