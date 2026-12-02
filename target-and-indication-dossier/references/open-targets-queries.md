# Open Targets queries, checked against the live schema

These templates were run against the public endpoint `https://api.platform.opentargets.org/api/v4/graphql` on 2026-12-01 (API 26.9.0, data release 26.09). No key is needed. The Platform marks its data CC0 1.0. Its licence page also lists the licence of each underlying source (ChEMBL is CC BY-SA 3.0, Europe PMC depends on each paper), so quoting facts in a dossier is fine, but check that table before republishing a bulk extract. Cite the Platform (Buniello et al., Nucleic Acids Research, 2025, the paper its citation page names) and quote the data release you read.

Release numbers change about quarterly and the schema moves with them. The templates below are a starting point, not a contract. If a query fails, introspect the type before guessing:

```graphql
# Variables: {"name": "Target"}
query Fields($name: String!) {
  __type(name: $name) { fields { name args { name } } }
}
```

Two older habits no longer work in release 26.09. The `knownDrugs` field is gone from `Target` and `Disease`; the clinical stage of a compound against a target or disease now sits under `drugAndClinicalCandidates`. The `associationDatasources` root returned an empty list, so take datasource and datatype ids from the `datasourceScores` and `datatypeScores` of the rows you fetch. Public guides and older skills that still mention `knownDrugs` describe a previous schema.

Rules for every query below:

- Send only public identifiers (an Ensembl gene id, a MONDO or EFO id, a ChEMBL id, a variant id). Never send a patient value, a private cohort label or text from a private chat.
- Ask for a small page, read `count`, then decide whether to page further. A reply with fewer `rows` than `count` is a partial reply and must be reported as one.
- Use the exact id strings. A gene symbol is not an id for `target(...)`.
- Pull `meta` first and write the release into the dossier.

## 1. Release

```graphql
# Variables: {}
{ meta { apiVersion { x y z } dataVersion { year month } } }
```

## 2. Resolve names to ids

`mapIds` turns free-text terms into ids. It can return an entity of the wrong kind for a term (a disease phrase that is also a synonym of a gene returned the gene as well), so filter hits on `entity` and confirm the id by reading its name back.

```graphql
# Variables: {"terms": ["PCSK9", "familial hypercholesterolemia"]}
query Resolve($terms: [String!]!) {
  mapIds(queryTerms: $terms, entityNames: ["target", "disease"]) {
    mappings { term hits { id name entity score } }
  }
}
```

For one disease with several close neighbours, use `search`:

```graphql
# Variables: {"q": "familial hypercholesterolemia"}
query Find($q: String!) {
  search(queryString: $q, entityNames: ["disease"], page: { index: 0, size: 5 }) {
    total hits { id name entity }
  }
}
```

## 3. Target card

```graphql
# Variables: {"id": "ENSG00000169174"}
query TargetCard($id: String!) {
  target(ensemblId: $id) {
    id approvedSymbol approvedName biotype
    functionDescriptions
    geneticConstraint { constraintType oe oeLower oeUpper score upperBin6 }
    isEssential
    subcellularLocations { location }
  }
}
```

## 4. Association by datatype, with the count-versus-rows rule

A target's `associatedDiseases` carries one overall score per disease and a breakdown by datatype and by datasource. The overall score is a harmonic sum over the evidence and is a ranking aid, not a probability, an effect size or a measure of clinical benefit.

```graphql
# Variables: {"id": "ENSG00000169174", "page": 0, "size": 25}
query Associations($id: String!, $page: Int!, $size: Int!) {
  target(ensemblId: $id) {
    approvedSymbol
    associatedDiseases(page: { index: $page, size: $size }) {
      count
      rows {
        score
        disease { id name }
        datatypeScores { id score }
        datasourceScores { id score }
      }
    }
  }
}
```

`count` is the number of associated diseases in the whole database; `rows` holds only the requested page. A target with `count` 926 and a page of 25 shows under three percent of its associations. State both numbers in the dossier. By default the call includes diseases reached by ontology propagation (a child term's evidence counts toward its parents), so a broad parent term can score high from evidence on a narrow child. Pass `enableIndirect: false` to see direct evidence only when that distinction matters.

The same shape runs from the disease side with `disease(efoId: ...) { associatedTargets(page: ...) { count rows { score target { id approvedSymbol } } } }`.

## 5. Evidence for one target and disease pair, by source

```graphql
# Variables: {"id": "ENSG00000169174", "efo": "MONDO_0005439", "sources": ["gwas_credible_sets", "gene_burden", "eva"], "size": 10}
query PairEvidence($id: String!, $efo: String!, $sources: [String!], $size: Int!) {
  target(ensemblId: $id) {
    evidences(efoIds: [$efo], datasourceIds: $sources, size: $size) {
      count
      rows {
        datasourceId datatypeId score
        publicationYear literature
        directionOnTarget directionOnTrait
        variantRsId clinicalSignificances
      }
    }
  }
}
```

Fields that apply to one datasource are null for the others, so ask for the few you will read, not the whole record. `count` again counts all evidence strings for the pair. Read the rows of each datasource separately: two hundred literature mentions and two curated clinical variants are different kinds of support, and the overall score hides that.

## 6. Tractability

```graphql
# Variables: {"id": "ENSG00000169174"}
query Tractability($id: String!) {
  target(ensemblId: $id) { tractability { modality label value } }
}
```

The modalities are small molecule (SM), antibody (AB), PROTAC (PR) and other (OC). A `false` value means the assessment found no support for that bucket, not that the target cannot be drugged by that route. Report the true buckets and say that the rest are unsupported by the data, not excluded.

## 7. Safety liabilities

```graphql
# Variables: {"id": "ENSG00000169174"}
query Safety($id: String!) {
  target(ensemblId: $id) {
    safetyLiabilities {
      event eventId datasource literature url
      effects { direction dosing }
      studies { name type description }
      biosamples { tissueLabel cellLabel }
    }
  }
}
```

An empty list means no curated safety entry in the Platform. It does not mean the target is safe. For PCSK9 the list is empty while the target has approved antibodies, so the absence is a gap in curation, not a finding. Add what other sources say (mouse phenotypes through `mousePhenotypes`, human loss-of-function tolerance through `geneticConstraint`, label warnings of approved drugs through section 9) and hand the signals to `drug-safety-pharmacovigilance` for the adverse-event side.

## 8. Clinical candidates for a target or a disease

```graphql
# Variables: {"id": "ENSG00000169174"}
query TargetClinical($id: String!) {
  target(ensemblId: $id) {
    drugAndClinicalCandidates {
      count
      rows {
        maxClinicalStage
        drug { id name drugType maximumClinicalStage }
        diseases { diseaseFromSource disease { id name } }
        clinicalReports { id source clinicalStage }
      }
    }
  }
}
```

```graphql
# Variables: {"efo": "MONDO_0005439"}
query DiseaseClinical($efo: String!) {
  disease(efoId: $efo) {
    name
    drugAndClinicalCandidates {
      count
      rows { maxClinicalStage drug { id name drugType } }
    }
  }
}
```

`maxClinicalStage` is the highest stage reached by that compound, taken across all of its trials, so it is not the stage for the disease you asked about unless the row says so. Values seen include `APPROVAL`, `PHASE_3`, `PHASE_2`, `PHASE_1_2` and `PHASE_1`. A `diseaseFromSource` with a null `disease` is a trial condition the Platform could not map to an ontology term; keep it and say so. Each report links a source record (a ClinicalTrials.gov registration number, or a database entry); open the registry record before quoting a trial.

## 9. One compound

```graphql
# Variables: {"chembl": "CHEMBL2364655"}
query Compound($chembl: String!) {
  drug(chemblId: $chembl) {
    id name drugType maximumClinicalStage
    mechanismsOfAction { rows { mechanismOfAction actionType targetName } }
    indications { count rows { maxClinicalStage disease { id name } } }
    drugWarnings { warningType description }
  }
}
```

## 10. Locus-to-gene (L2G) predictions, two entry points

L2G scores say how likely a gene is the causal gene at a GWAS credible set. They are model predictions built from distance, molecular QTL, chromatin and variant effect features. Treat them as a ranking of candidates for follow-up, not as proof of causality, and hand a serious candidate to `causal-genomics` for colocalisation and effector-gene work.

Mode A starts from a variant and returns every credible set that contains it, across all studies. This can be thousands of rows (rs7412 in the APOE region sits in 2,627 GWAS credible sets), so always filter to `gwas` and page.

```graphql
# Variables: {"variant": "19_44908822_C_T", "size": 5}
query L2GByVariant($variant: String!, $size: Int!) {
  variant(variantId: $variant) {
    id rsIds
    credibleSets(page: { index: 0, size: $size }, studyTypes: [gwas]) {
      count
      rows {
        studyLocusId
        study { id traitFromSource }
        l2GPredictions(page: { index: 0, size: 3 }) {
          count
          rows { score target { id approvedSymbol } }
        }
      }
    }
  }
}
```

Mode B starts from a target and a disease and reads the genetic evidence rows, each of which names its credible set. The result is small and already tied to the disease.

```graphql
# Variables: {"id": "ENSG00000169174", "efo": "MONDO_0005439"}
query L2GByPair($id: String!, $efo: String!) {
  target(ensemblId: $id) {
    evidences(efoIds: [$efo], datasourceIds: ["gwas_credible_sets"], size: 10) {
      count
      rows {
        score
        credibleSet {
          studyLocusId studyType
          l2GPredictions(page: { index: 0, size: 3 }) {
            count
            rows { score target { approvedSymbol } }
          }
        }
      }
    }
  }
}
```

Size warning: Mode A returns hundreds or thousands of credible sets for a variant in a busy region, and `target { credibleSets }` returned only molecular QTL sets for the target tried. Read `count` before paging, cap the page, and say in the dossier which mode was used and whether the reply was complete. `studyLocusId` values are not stable across data releases, so store the study id, the variant id and the release rather than only the locus id.

## Not in the Platform

The Platform does not hold an effect size in people for a drug, a dose, a label, or a regulatory decision. Those come from the primary sources in `indication-landscape.md`.
