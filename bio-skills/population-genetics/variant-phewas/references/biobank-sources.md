# Biobank sources and access terms

Written for Biorouter from the public descriptions of each resource and the ClawBio snp-phewas skill (MIT). Counts and builds below were true for the releases named; check the resource page before quoting a number.

| Resource | Release the text was written against | Build | Population groups | Access and terms to state in a report |
|---|---|---|---|---|
| Pan-UK Biobank | manifest of 2024 | GRCh37 | six genetic ancestry groups; the European group is the large one | Open Data hosting; the analysis asks users to say the work used the UK Biobank Resource |
| FinnGen | R12 (a newer release exists; read the current one) | GRCh38 | Finnish | FinnGen asks users to fill its online access form before downloading summary statistics and to acknowledge the participants and investigators; the files may sit in a public bucket, but the request and acknowledgment still apply |
| Million Veteran Program | deposits in the GWAS Catalog, one study per trait and population | GRCh38, autosomes only | four ancestry groups plus a multi-population meta-analysis | read through the GWAS Catalog's public summary-statistics area under EMBL-EBI terms of use; cite Verma et al. 2024; a study the Catalog has not harmonized has no position-indexed file and is a `source_file_not_readable` row |

## Practical limits to state

- A fresh read needs per-outcome index files. Gigabytes for the matched outcomes of three biobanks, tens of gigabytes for every outcome. A first run is dominated by download speed, not by computation.
- A web service for one biobank may return values only for part of the range (FinnGen's variant service returns beta, standard error and p only where p is below 0.05). The rest must come from the files, or be reported as `above_api_reporting_threshold`.
- X, Y and mitochondrial variants are absent from some resources by rule (the Million Veteran Program deposits are autosomal).
- Outcome counts differ by release and by ancestry group. Quote the number from the release read, with its date.

## What each source can and cannot be compared on

Same outcome name does not mean same case definition. FinnGen endpoints add register sources and control exclusions; phecodes exclude related codes from controls; Million Veteran Program phecodes come from health-system records. Join on an explicit key and record the basis of the join. A broader or narrower counterpart is not a match.

## Credits

ClawBio snp-phewas by Aviv Madar, under the ClawBio MIT licence (Copyright (c) 2026 Manuel Corpas). Pan-UK Biobank, FinnGen and the Million Veteran Program belong to their consortia and participants; this component carries no data from them.
