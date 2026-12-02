---
name: chemoinformatics-bioactivity-data-curation
description: Pull bioactivity records from ChEMBL, PubChem BioAssay and BindingDB and curate them for modelling. Covers finding a paper's curated data by DOI or PubMed id, activity types and units, pChEMBL, censored values, validity flags, duplicate and replicate handling, and leakage-aware splits with Therapeutics Data Commons. Use before QSAR, benchmarking or any model trained on literature activities.
license: Apache-2.0
tool_type: mixed
primary_tool: chembl_webresource_client
user-invocable: false
metadata:
  version: "1.2.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from research-superpower (Kurt Thorn) and Scientific Agent Skills (Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner, K-Dense Inc.)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Bioactivity data curation

Literature activities are heterogeneous: different assays, units, censored values and duplicated rows. A model trained on them learns the curation as much as the chemistry. This component sets the rules for building a clean activity table with every drop counted.

## Version compatibility

The ChEMBL web services were checked for the document and activity queries named below (ChEMBL 36 at the time of writing; the document filter by DOI and by PubMed id both returned the same record for one paper). The bundled script uses only the Python 3 standard library and was tested offline on invented rows. The PubChem, BindingDB and Therapeutics Data Commons notes follow their documentation and were not run in this build.

## Is a paper in ChEMBL

ChEMBL's document resource filters on both identifiers:

```text
https://www.ebi.ac.uk/chembl/api/data/document.json?doi=10.1021/jm401507s
https://www.ebi.ac.uk/chembl/api/data/document.json?pubmed_id=24446688
```

Use either one; if a record exists, `page_meta.total_count` is above zero and `document_chembl_id` names it. Some write-ups say ChEMBL can be queried only by DOI. That is wrong: the PubMed identifier works as a filter. A paper that is not found may be too recent (curation lags publication), outside medicinal chemistry, or without extractable structures; say which you could tell, and do not conclude that the paper has no data.

The script does the planning and sends nothing unless you ask it to:

```bash
python3 -I "$SKILL_DIR/scripts/bioactivity_curate.py" document --pmid 24446688            # prints the URL only
python3 -I "$SKILL_DIR/scripts/bioactivity_curate.py" document --pmid 24446688 --send --confirm-public-query
```

The fixed host is www.ebi.ac.uk, the timeout is 30 seconds, a response over 8 MB is refused and the request count is capped. Only public identifiers go in; a structure, a sequence or a compound from private work never goes into a query to a public service.

## Pulling activities

Ask for one bounded set at a time: `activities --document CHEMBL...`, `--target CHEMBL...` or `--molecule CHEMBL...`, with `--standard-type` for IC50, Ki, Kd or EC50 and a page `--limit` of at most 1000. An unbounded query is refused. Save the response (`--output` writes a wrapper with the replies under `results`; `curate` reads that file, a bare list, or an object with an `activities` list), then curate offline. `curate` stops with an error when it reads no rows rather than reporting an empty result.

## Curation rules (what the script applies)

1. Keep potency and affinity types only (IC50, Ki, Kd, EC50, XC50, AC50, Potency); other types are not comparable.
2. Drop rows with a `data_validity_comment` (ChEMBL's own flag for out-of-range, missing or suspect values), and count them.
3. Keep only exact measurements (`standard_relation` is `=`). Censored values (greater than, less than) are not points; keep them in a separate table if the model handles censoring.
4. Convert units to nM (pM, nM, uM, mM, M); drop rows with a unit that is not a concentration (mg/mL, percent) or a value that is not positive.
5. Group by molecule, target and type, report the median activity in nM and in pActivity (9 minus log10 of nM), the number of measurements and documents, and flag groups whose spread exceeds one log unit. A large spread means different assays or an error, and the assays should be read before the values are merged.
6. Flag ChEMBL's `potential_duplicate` marker; the same measurement can be in two documents.
7. pChEMBL is ChEMBL's own `-log10` of the molar value for exact IC50, Ki, Kd and EC50 records; when it is present, check that it agrees with your conversion.

## Data terms

ChEMBL data are released under CC BY-SA 3.0, so a curated table you share must carry the same licence and credit ChEMBL (EMBL-EBI); the web services fall under EMBL-EBI's terms of use. PubChem BioAssay records carry the depositing source's own terms, so read the assay's source page before you redistribute a table. BindingDB publishes its data under its own stated licence (read bindingdb.org before you redistribute) and asks for citation. These terms were not read in full for this build; check each current statement before you share a derived table.

## Other sources

- **PubChem BioAssay.** Activity outcomes (active, inactive, inconclusive) are assay-specific and depend on the depositor's cut-off; outcomes are not potencies. Use the numeric potency fields only.
- **BindingDB.** Affinities with the measurement type and the source article; apply the same unit and censoring rules. Say which release.
- **Therapeutics Data Commons (PyTDC).** Provides benchmark tasks and splits (scaffold, cold-drug, cold-target). Use a split that matches the deployment question: a random split on an assay series overstates performance. Record the split and the seed; report the data licence of each dataset you use.

## Failure modes

- Pooling IC50 from enzyme assays with cell-based IC50 values. They answer different questions.
- Treating "active" labels as potencies.
- Training and testing on analogues of one series (leakage); split by scaffold or by series.
- Counting a molecule once per measurement; weight by group.
- Keeping salts, mixtures and tautomers unstandardised; standardise structures first (see `molecular-standardization`).

## Related skills

- `molecular-standardization` before grouping by structure.
- `qsar-modeling` for the model and its validation; `similarity-searching` and `scaffold-analysis` for series and splits.
- `database-access-ontology-term-resolution` when target or assay names must be mapped to identifiers.

Method ideas: the paper-to-ChEMBL check follows the `checking-chembl` skill by Kurt Thorn (MIT), whose DOI-only statement is corrected here; the dataset notes follow the K-Dense `pytdc` skill (MIT). No text or code was taken.
