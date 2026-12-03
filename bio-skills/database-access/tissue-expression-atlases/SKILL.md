---
name: database-access-tissue-expression-atlases
description: Look up where a gene is expressed and which variants regulate it, using the GTEx portal API (median bulk RNA by tissue, single-tissue eQTLs in adult non-diseased tissue) and the Human Protein Atlas gene record (tissue and cell-type specificity, protein evidence). Fixed hosts, caps, dry run by default. Use to ask whether a gene is expressed in the tissue of interest before interpreting a variant or a signal.
license: Apache-2.0
tool_type: python
primary_tool: urllib
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Tissue expression atlases (GTEx and Human Protein Atlas)

Two reference atlases answer different questions. GTEx measures RNA in adult post-mortem tissues from donors without the disease of interest and links expression to genotype (eQTLs). The Human Protein Atlas combines RNA from several sources with antibody-based protein evidence and single-cell data. Neither measures disease tissue, development or fetal tissue.

## Where the query goes

| Item | Value |
|---|---|
| Destinations | `https://gtexportal.org/api/v2` and `https://www.proteinatlas.org` |
| Fixed hosts | `gtexportal.org`, `www.proteinatlas.org`; no others |
| Timeout and size | 30 seconds a request, replies over 8 MB refused |
| Caps | up to 250 items a page, 10 pages for eQTLs, at most 50 requests a run (10 by default) |
| What is sent | a gene symbol, a GENCODE or Ensembl gene identifier, a tissue name, nothing else |
| Data terms | GTEx data and portal terms of use apply (read gtexportal.org/home/license; cite the GTEx Consortium, Science 2020); Human Protein Atlas data are CC BY-SA 4.0, so a derivative you share must carry the same licence and credit the Atlas (cite Uhlen et al., Science 2015 and the current Atlas version) |

Never send a person's variant or genotype to a public API. GTEx eQTL queries here ask for a gene and a tissue, not for a variant.

## The script

```bash
python3 -I "$SKILL_DIR/scripts/atlas_query.py" gtex-gene TP53 --send --confirm-public-query            # resolve to a versioned GENCODE id
python3 -I "$SKILL_DIR/scripts/atlas_query.py" gtex-median ENSG00000141510.16 --items 54 --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/atlas_query.py" gtex-eqtl ENSG00000141510.16 --tissue Liver --pages 2 --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/atlas_query.py" hpa-gene ENSG00000141510 --send --confirm-public-query --fields "Gene|RNA tissue specificity|RNA tissue specific nTPM"
```

Without `--send` it prints the URLs and stops. `--dataset` is `gtex_v8` (default) or `gtex_v10`; record which. The Atlas reply is very large, so the script keeps only the fields you name (a short default list otherwise).

## Reading the result

- **Exact symbol.** The GTEx gene search matches substrings; a search for `TP53` also returns `TP53BP2` and others. The script keeps only the exact symbol and says how many other hits it ignored. Pin the versioned GENCODE identifier (`ENSG00000141510.16`) in your notes, since the version decides which annotation the numbers use.
- **Units.** GTEx medians are TPM across samples of one tissue; a median of 0.1 TPM is effectively not expressed. The Atlas uses nTPM (normalised) and its own specificity classes (tissue enriched, group enriched, enhanced, low tissue specificity, not detected).
- **Tissues.** GTEx v8 has 54 tissue sites with very different sample sizes (blood has hundreds, some brain regions about a hundred or fewer); a "not significant" eQTL in a small tissue is not evidence of absence.
- **Empty eQTL result.** No significant single-tissue eQTL in that tissue for that gene; it does not mean the gene has no regulatory variants.
- **Protein evidence.** The Atlas separates RNA and protein; a tissue with RNA and no antibody staining is not "no protein". Check the reliability score.
- **Sample composition.** Bulk tissue mixes cell types; a gene expressed in a rare cell type can look low. Use the single-cell fields for cell-type questions.

## Failure modes

- Using a gene symbol alone in a pipeline: symbols change; carry the identifier.
- Comparing TPM between GTEx and nTPM in the Atlas; they are different normalisations.
- Calling a gene "not expressed in disease tissue" from GTEx.
- Treating the eQTL lead variant as causal; colocalization and fine-mapping are the next step.

## Related skills

- `causal-genomics-qtl-mapping` for your own QTLs, `causal-genomics-colocalization-analysis` for linking a GWAS signal to a GTEx eQTL, `causal-genomics-transcriptome-wide-association`, `database-access-regulatory-element-databases` for the regulatory elements nearby, and `single-cell-cell-annotation` for cell-type markers.

Method ideas follow Google DeepMind's science-skills `gtex_database` and `human_protein_atlas_database` skills and the two portals' documentation; the code is original.
