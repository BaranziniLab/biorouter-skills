---
name: database-access-ucsc-genome-browser-api
description: Read conservation (phyloP, phastCons) and binding-site or regulatory tracks over a small genomic region from the public UCSC Genome Browser API, and list which tracks exist for a genome. Fixed host, region and item caps, one request a second, dry run by default. Use for conservation scores at a locus and for tracks that other APIs do not offer, with the commercial-use limits noted per track.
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

# UCSC Genome Browser API

The UCSC REST API serves the tracks behind the Genome Browser: conservation scores, transcription-factor binding sites, regulatory elements, gene models. It is a good source for a small region and a poor one for a genome-wide table; for bulk data use the downloads and the Table Browser.

## Where the query goes

| Item | Value |
|---|---|
| Destination | `https://api.genome.ucsc.edu` (`getData/track` and `list/tracks`) |
| Fixed host | `api.genome.ucsc.edu` only |
| Timeout and pace | 30 seconds a request, one request a second, replies over 8 MB refused |
| Caps | a region of at most 100,000 bases, at most 5,000 items, at most 50 requests a run (10 by default); a track name must be one specific track |
| What is sent | a genome name, a track name and a region |
| Data terms | UCSC's conditions of use apply (read genome.ucsc.edu/conditions.html). The tracks have their own sources and licences; some are free for academic use only and need a licence for commercial use. Read the track's description page before you use its data in anything commercial, and cite UCSC and the track's source |

Do not send regions taken from a person's own data. A published or catalogued locus is fine.

## The script

```bash
python3 -I "$SKILL_DIR/scripts/ucsc_query.py" list-tracks --genome hg38 --search jaspar --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/ucsc_query.py" track --genome hg38 --track phyloP100way --region chr17:7676001-7676100 --send --confirm-public-query
python3 -I "$SKILL_DIR/scripts/ucsc_query.py" track --genome hg38 --track encRegTfbsClustered --region chr11:1001001-1010000 --max-items 500 --send --confirm-public-query
```

Genomes: hg38, hg19, hs1, mm39, mm10. Without `--send` it prints the URLs. The region is one-based and inclusive as the Browser shows it; the script converts it to the API's zero-based half-open form (so `chr17:7676001-7676005` becomes `start=7676000;end=7676005`) and refuses a region above the cap.

## Tracks used most

- **Conservation (hg38)**: `phyloP100way` (per-base, 100 vertebrates; positive is conserved, negative is fast-evolving) and `phastCons100way` (a probability of conservation per base). Other alignments exist (mammal, primate); list tracks to find them and say which you used.
- **Binding sites**: `encRegTfbsClustered` (ENCODE ChIP-seq clusters), JASPAR prediction tracks named with a year (for example `jaspar2024`). A name without a year is often a container track and fails with HTTP 400; ask for the specific subtrack.
- **Regulatory elements**: the ENCODE cCRE tracks, listed under the regulation group.

## Reading the result

- A conservation score is a per-base statistic of a model, not a probability that a variant is damaging; combine it with other evidence and with the tissue question.
- A high phyloP value at one base is a stronger statement than a mean over a window; say which you report, and the window.
- A binding-site track says where a factor was seen in the assays that built the track, not in your cell type.
- Note the track's data time (`dataTime` in the reply) and the genome version; tracks are updated.

## Failure modes

- A region past the cap, or a whole-gene request: split it or use a download.
- A container track name, or a track that does not exist for the genome (HTTP 400): list tracks first.
- Mixing hg19 coordinates with an hg38 query.
- Running requests in a tight loop; the API is a shared service and the script waits a second on purpose.

## Related skills

- `database-access-regulatory-element-databases` for JASPAR, UniBind and ENCODE, `ensembl-rest` for genes and variants, `variant-calling-regulatory-variant-effect` for model-based effect, `comparative-genomics` for conservation analysis on your own alignments, `genome-intervals` for interval arithmetic.

Method ideas follow Google DeepMind's science-skills `ucsc_conservation_and_tfbs` skill and the UCSC API documentation; the code is original.
