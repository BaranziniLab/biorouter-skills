---
name: pathway-python-enrichment
description: Run gene-set over-representation and ranked enrichment in Python with gseapy (Enrichr, prerank GSEA, ssGSEA) and the g:Profiler service, without R. Covers choosing and writing down the background, gene identifier mapping, gene-set library versions, the one-sided test, multiple-testing correction, and sending gene lists to public services. Use when the pipeline is already in Python and a clusterProfiler workflow is not available.
license: Apache-2.0
tool_type: python
primary_tool: gseapy
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Gene-set enrichment in Python

The R workflows of this bundle (clusterProfiler, fgsea) are the reference. This component gives the Python route and the checks that matter wherever the code runs.

## Version compatibility

Written for gseapy 1.1.x and gprofiler-official 1.0.x on Python 3.10 or later. The calls follow each package's documentation and were not run in this build; run `python3 -c "import gseapy; print(gseapy.__version__)"` first and read the signature of the function you call.

## Decide before you run

1. **The question.** A list of genes (hits, a module, markers) calls for over-representation analysis (ORA). A ranked vector of all measured genes calls for prerank GSEA. One sample at a time calls for ssGSEA. Do not run ORA on the top of a ranking when the ranking is available.
2. **The background.** ORA tests a list against a background. The background is the genes that could have been in the list: the genes measured and expressed in the experiment, not the whole genome. Write it into the report. Enrichr-style web calls use all genes of the library unless a background is given; pass one (`background=` in `gseapy.enrichr`) or use g:Profiler's custom background.
3. **Identifiers.** Map to the gene symbols or Ensembl identifiers the library uses; count the genes that did not map. Mixed-case symbols, retired symbols and Excel date corruption (SEPT2 to a date) silently remove genes.
4. **The library and its version.** Name the gene-set library (GO Biological Process, Reactome, KEGG, MSigDB Hallmark) and the release or download date. Libraries change; a result without a version cannot be reproduced.

## gseapy

```python
import gseapy as gp
# over-representation against a named library, with a stated background
res = gp.enrichr(gene_list=genes, gene_sets=["GO_Biological_Process_2023"], background=background_genes, outdir=None)
table = res.results.query("`Adjusted P-value` < 0.05")

# prerank GSEA on a ranked series (index gene, value a signed statistic such as the t value)
pre = gp.prerank(rnk=ranked, gene_sets="MSigDB_Hallmark_2020", min_size=15, max_size=500, permutation_num=1000, seed=7, outdir=None)
```

`gp.enrichr` sends the gene list to the Enrichr service unless you give a local gene-set file; treat that as an upload (see below). `gp.prerank` runs locally on a downloaded library.

## g:Profiler

`from gprofiler import GProfiler; GProfiler(return_dataframe=True).profile(organism="hsapiens", query=genes, sources=["GO:BP", "REAC"], user_threshold=0.05, significance_threshold_method="g_SCS", background=background_genes)`. The g_SCS method corrects for the dependence among the nested gene sets. Pin the data version the service reports (it is in the response metadata) and record it.

## Sending genes to a public service

Both routes send your gene list to a third party (Enrichr at Mount Sinai, g:Profiler at the University of Tartu). Gene lists from public experiments or catalogues are fine. A list that could identify a person (rare variant genes from one patient, for example) is not: use a local gene-set file with `gp.prerank` or `gp.enrichr(gene_sets=<local .gmt>)` without a network call, and keep the analysis offline. Check the privacy tier of the chat before uploading.

## Reading the result

- Report the test, the correction (Benjamini-Hochberg or g_SCS), the gene-set size limits and the overlap counts, not only the P values.
- Gene sets are nested and overlap; many significant terms are one signal. Collapse redundant terms before interpreting (see the enrichment-visualization component).
- An enrichment says the list is unusual for a set, not that the pathway is active. Name what would be needed to claim activity.
- Small lists (under 10 genes) and very large lists (over 2000) give unstable results.

## Failure modes

- No background, or the whole genome as background for an RNA-seq experiment, inflates results for tissue-specific genes.
- Running every library and reporting the best hit.
- Mixing up the direction: split up- and down-regulated lists or use a ranked method; a combined list answers a different question.
- Using a library from another species through ortholog symbols without saying so.

## Related skills

- `pathway-go-enrichment`, `pathway-gsea`, `pathway-kegg-pathways`, `pathway-reactome` and `pathway-wikipathways` are the R and database-specific routes.
- `pathway-gene-set-interpretation` names what a small gene set does and checks the claim against evidence.
- `pathway-enrichment-visualization` shows results without redundancy.
- `pathway-gene-set-retrieval` finds and records the gene sets used here.

Method ideas follow the K-Dense `pathway-enrichment` skill (MIT) and the gseapy and g:Profiler documentation; no text or code was taken.
