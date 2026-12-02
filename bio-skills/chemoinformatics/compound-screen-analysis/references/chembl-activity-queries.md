# ChEMBL activity queries

Notes for pulling reference actives with the ChEMBL web services. The calls below were not run for this text; check each filter against the current documentation (https://chembl.gitbook.io/chembl-interface-documentation/web-services) and record the ChEMBL release you query.

## Endpoints

Base address: `https://www.ebi.ac.uk/chembl/api/data`

| Need | Path | Notes |
|------|------|-------|
| Find a target by name | `/target/search.json?q=<text>` | Several targets can match; pick by id, organism and type |
| One target | `/target/<CHEMBL id>.json` | Read the target type (single protein, complex, family) |
| Target from a UniProt accession | `/target.json?target_components__accession=<accession>` | Preferred over a name |
| Activities of a target | `/activity.json?target_chembl_id=<id>` | Add the filters below |
| Activities of a molecule | `/activity.json?molecule_chembl_id=<id>` | Gives the molecule's target profile |
| One molecule | `/molecule/<CHEMBL id>.json` | Max phase and structure |
| Molecule by name | `/molecule/search.json?q=<name>` | Check the returned id and structure |
| Indications | `/drug_indication.json?mesh_heading__icontains=<term>` | Uses MeSH headings; "neoplasm" works where "cancer" may not |

## Filters on activity

| Filter | Meaning | Example |
|--------|---------|---------|
| `standard_type` | Activity type | `IC50`, `Ki`, `Kd`, `EC50` |
| `standard_relation` | Keep exact values only | `=` |
| `standard_units` | Concentration unit | `nM` |
| `pchembl_value__gte` | Minimum pChEMBL | `6` |
| `assay_type` | B binding, F functional, A ADME, T toxicity | `B` |
| `limit`, `offset` | Paging | `limit=1000` |

The service pages its results. Read the total the response reports, then page until you hold that many rows; a stopped page loop looks like a small target.

## pChEMBL reading table

| pChEMBL | Approximate IC50 or Ki | Reading |
|---------|------------------------|---------|
| 9 or more | 1 nM or less | Extremely potent |
| 8 to 9 | 1 to 10 nM | Very potent |
| 7 to 8 | 10 to 100 nM | Potent |
| 6 to 7 | 0.1 to 1 uM | Moderate |
| 5 to 6 | 1 to 10 uM | Weak |
| under 5 | over 10 uM | Inactive for most purposes |

The labels are rules of thumb. Potency in an assay is not selectivity or efficacy in a cell or a person.

## Clinical phase field

`max_phase` on a molecule is ChEMBL's highest recorded clinical phase (4 is approved in at least one place). It is a curated field with a release date. For an approval claim, go to the regulator's own label or record.

## Common problems

- No molecule for a SMILES: the exact match needs the same canonical form and stereochemistry. Try the name or the ChEMBL id.
- The wrong target: a generic name matches many. Use the accession and check the organism.
- A disease term returns nothing: use a MeSH-style term and check the EFO term field.
- A timeout: reduce `limit` and page.
- The service limits request rates; keep to a few requests per second and cache what you fetch.

## Record to keep

Date of query, ChEMBL release, the exact URL or filter set, the number of rows returned and the number left after each of the cleaning steps in SKILL.md.
