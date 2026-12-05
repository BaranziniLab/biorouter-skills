---
name: single-cell-raw-to-counts
description: Turn raw single-cell sequencing reads into a counts matrix with Cell Ranger, STARsolo, alevin-fry or kb-python, and make the choices that change the result. Covers reference and annotation matching, chemistry and whitelist, intronic reads for single nucleus, ambient RNA and empty droplets, cell calling, and the QC summary to read before any downstream step. Use before preprocessing, when you hold FASTQ files and no counts yet.
license: Apache-2.0
tool_type: cli
primary_tool: cellranger
user-invocable: false
metadata:
  version: "1.3.2"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

## Untrusted HDF5 Input

Written for Biorouter. Before reading an `.h5ad` or other HDF5 file you did not create, run the
bundle's shared guard and stop if it refuses the file (see the data-io skill):

```bash
python3 -I "$SKILL_DIR/../data-io/scripts/check_hdf5_input.py" received.h5ad
```

`SKILL_DIR` is the absolute directory Biorouter lists for this skill. An HDF5 file can make the
reader load other local files through external links, external storage or virtual datasets.

# Raw reads to counts

The counts matrix fixes what every later step can see. Decisions made here (reference, chemistry, intron handling, cell calling) cannot be reversed downstream.

## Version compatibility

Written for Cell Ranger 8, STAR 2.7.11 (STARsolo), alevin-fry 0.9 with simpleaf, and kb-python 0.28. Commands follow each tool's documentation and were not run in this build; check each `--help`. Cell Ranger needs the vendor's licence terms accepted by the person who installs it.

## Settle first

1. **Chemistry and layout.** 10x 3' v2, v3, v3.1, 5' v1 or v2, multiome, or another protocol, and the read structure (cell barcode and UMI length). A wrong chemistry gives few valid barcodes; most tools can detect it, but check the valid-barcode fraction.
2. **Reference and annotation.** One genome build and one annotation release, built into an index with the same tool and version that will map. Keep the FASTA and GTF versions in the notes. Filter the annotation to the biotypes you want counted; mixing a lncRNA-rich annotation with a protein-coding-only one changes totals.
3. **Cells or nuclei.** For single nucleus, count intronic reads as well (Cell Ranger `--include-introns true`, which is the default from version 7; STARsolo `--soloFeatures GeneFull`; alevin-fry with an intron-aware reference such as the `spliceu` index in simpleaf). Without it, nuclei give low counts.
4. **Hashing, feature barcoding and multiplexed samples** need their own library definitions; see the hashing component.
5. **Species mixes** (human and mouse) need a combined reference to measure doublets.

## Cell Ranger

```bash
cellranger count --id=SAMPLE --transcriptome=REF_DIR --fastqs=FASTQ_DIR --sample=SAMPLE_PREFIX --create-bam=false --localcores=16 --localmem=64
```

Read `outs/web_summary.html` before anything else: the fraction of reads in cells, the valid barcodes, the reads mapped to the transcriptome (above about 70 percent for good libraries), the median genes per cell and the knee plot. Use `outs/raw_feature_bc_matrix` (all barcodes) when you will estimate ambient RNA or call cells yourself, and `filtered_feature_bc_matrix` only when you accept the vendor's cell calling.

## STARsolo

```bash
STAR --genomeDir STAR_INDEX --readFilesIn cDNA_R2.fastq.gz barcode_R1.fastq.gz --readFilesCommand zcat \
  --soloType CB_UMI_Simple --soloCBwhitelist whitelist.txt --soloUMIlen 12 --soloFeatures Gene GeneFull SJ \
  --soloCellFilter EmptyDrops_CR --soloMultiMappers EM --outSAMtype BAM Unsorted --runThreadN 16
```

The cDNA read comes first and the barcode read second. Match the whitelist to the chemistry. `EmptyDrops_CR` follows Cell Ranger's cell calling. The `Solo.out/Gene/raw` folder is the raw matrix.

## alevin-fry (simpleaf) and kb-python

`simpleaf index` then `simpleaf quant` give fast, low-memory counts from a splici or spliceu index; `kb ref` and `kb count` (kallisto and bustools) with `--workflow nac` give nascent, mature and ambiguous counts that suit RNA velocity. Pick one tool for a project and keep it fixed; counts from different tools differ and are not interchangeable in one analysis.

## After counting

- **Empty droplets and ambient RNA.** Call cells with the raw matrix (`EmptyDrops`, or the tool's cell calling), then estimate ambient contamination (SoupX, DecontX or CellBender) when marker genes of one cell type appear in others. State the correction used; do not apply two.
- **Basic QC to record.** Cells before and after calling, median UMIs and genes per cell, fraction of mitochondrial reads (for cells, not nuclei), and the doublet expectation for the loading. Per-cell filtering belongs in preprocessing.
- **Output format.** Write the matrix as an AnnData `.h5ad` or a 10x `.h5`. Run the HDF5 guard of the data-io component (`$SKILL_DIR/../data-io/scripts/check_hdf5_input.py`) on a `.h5ad` you did not make yourself before reading it.

## Failure modes

- A reference built with another annotation version than the one named in the report.
- Nuclei counted without introns.
- Using the vendor filtered matrix and then calling cells again.
- Merging samples counted with different tools or references.
- Reading a high "reads in cells" fraction as proof of good cells; check the knee plot.

## Related skills

- `single-cell-data-io` to read and write the matrix safely, `single-cell-preprocessing` for QC and normalisation, `single-cell-doublet-detection`, `single-cell-hashing-demultiplexing` and `single-cell-trajectory-inference` (velocity needs the spliced and unspliced layers).
- `database-access-archive-samplesheets` to build the FASTQ sample sheet from a public archive.
