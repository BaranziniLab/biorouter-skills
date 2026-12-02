---
name: database-access-regulatory-element-databases
description: Find regulatory elements and transcription-factor binding evidence in public resources, using JASPAR (motifs and frequency matrices), UniBind (ChIP-seq derived binding sites) and the ENCODE portal (released experiments), with pointers to the ENCODE candidate cis-regulatory element registry. Fixed hosts, key allowlists, dry run by default. Use to ask what regulates a locus or which factors bind a motif.
license: Apache-2.0
tool_type: python
primary_tool: urllib
user-invocable: false
metadata:
  version: "1.2.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Regulatory element databases

Four kinds of evidence get confused: a motif (a sequence preference), a predicted site (a motif match in the genome), a binding site (ChIP-seq signal) and a regulatory element (an accessible region with histone marks). They are different, and agreement among them is the finding.

## Where the query goes

| Item | Value |
|---|---|
| Destinations | `https://jaspar.elixir.no/api/v1`, `https://unibind.uio.no/api/v1`, `https://www.encodeproject.org/search/` |
| Fixed hosts | `jaspar.elixir.no`, `unibind.uio.no`, `www.encodeproject.org` |
| Timeout and size | 30 seconds a request, replies over 8 MB refused |
| Caps | 100 records a page, at most 50 requests a run (10 by default); only released ENCODE records; only the listed ENCODE filter keys |
| What is sent | a transcription factor name, a motif id, an assay, a target, a cell type or an assembly |
| Data terms | JASPAR is CC BY 4.0 (cite the JASPAR paper of the release you use); UniBind states its own terms on its site (read them before reuse); ENCODE data are released without restriction on use, ask that ENCODE and the data producers be cited (read the ENCODE data use policy); the ENCODE cCRE registry on SCREEN has its own terms |

The ENCODE SCREEN GraphQL service is not called by this component: it is not a documented public API. Use the SCREEN web interface, the downloadable registry files from the ENCODE portal, or the UCSC cCRE tracks (see `database-access-ucsc-genome-browser-api`).

## The script

```bash
python3 -I "$SKILL_DIR/scripts/regulatory_query.py" jaspar-search TP53 --collection CORE --latest --limit 10 --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/regulatory_query.py" jaspar-matrix MA0106.3 --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/regulatory_query.py" unibind-datasets CTCF --limit 20 --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/regulatory_query.py" encode-search --type Experiment --param "assay_title=TF ChIP-seq" --param "target.label=CTCF" --param assembly=GRCh38 --limit 25 --send --confirm-public-query
```

Without `--send` it prints the URLs. `--param` takes `key=value` for these keys only: `assay_title`, `target.label`, `biosample_ontology.term_name`, `assembly`, `annotation_type`, `organism.scientific_name`, `lab.title`, `award.project`. A reply holds a short field list per ENCODE record; fetch a record's page for the rest.

## Reading the result

- **JASPAR.** Matrix ids are `MA0106.3` (base id, then version). Always name the version; matrices are revised. A position frequency matrix is not a binding site; scanning it needs a background model and a threshold, and gives many false matches at default settings.
- **UniBind.** Reports TF binding sites supported by ChIP-seq and a motif, per dataset (experiment, cell type, factor). Many datasets per factor: choose by cell type that matches your question and state the dataset ids.
- **ENCODE.** Records are experiments (an assay on a biosample with a target); a file is a processed result. Quality metrics matter: check the audit flags and the replicate concordance on the experiment page. An accession (`ENCSR...`) is the stable reference.
- **cCRE classes.** The registry calls elements promoter-like, enhancer-like, CTCF-bound and so on, from DNase and histone signal; these are candidates, not demonstrated function.
- **Assembly.** Match the assembly (GRCh38 or hg19) to your coordinates; the ENCODE `assembly` filter names it.

## Failure modes

- A motif match taken as binding, or a ChIP peak taken as regulation of the nearest gene.
- Mixing assemblies between your variants and the tracks.
- Using one cell type's binding data to explain another tissue's variant.
- Picking the experiment that shows the signal you want; list all experiments for the factor and cell type first.

## Related skills

- `database-access-ucsc-genome-browser-api` for conservation and binding tracks over a region, `database-access-tissue-expression-atlases` for expression, `chip-seq` and `atac-seq` components for your own data, `gene-regulatory-networks`, `variant-calling-regulatory-variant-effect` and `causal-genomics-effector-gene-prioritization`.

Method ideas follow Google DeepMind's science-skills `encode_ccres_database`, `jaspar_database` and `unibind_database` skills and the three services' documentation; the code is original.
