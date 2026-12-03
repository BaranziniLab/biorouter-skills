# Repository selection

The person chooses the repository. Offer a short list, the reasons, and the questions that decide it. Confirm each name against the repository's own site before it goes into a plan, and write `[VERIFY]` until then.

## NIH order of consideration

Source: NIH, Selecting a Data Repository (read 2026-12-02; see `nih-policy-facts.md`).

1. A repository that an NIH institute, center or office policy or the funding opportunity names. Use it.
2. Otherwise, give primary consideration to repositories specific to the discipline or data type. NIH keeps a list of NIH-supported repositories.
3. If none fits: datasets up to 2 GB can go with the article as supplementary material in PubMed Central, or use a generalist or institutional repository, or a cloud repository for very large data.

Do not use a personal or lab web page, an ad hoc cloud folder or a private drive as the only route to the data.

## What a repository should offer (FAIR criteria)

NIH lists these desirable characteristics. Map each to a FAIR letter when you compare repositories.

| Criterion | FAIR |
|---|---|
| Persistent, citable identifiers (DOI or accession number) | Findable |
| Metadata suited to the community; rich description that names the identifier | Findable, Interoperable |
| Searchable record that stays public even if the files are restricted | Findable, Accessible |
| Free, timely access within legal and ethical limits; standard open protocol | Accessible |
| Clear use terms: licence or data use committee approval | Reusable |
| Common, preferably non-proprietary formats; links to related data, code and the paper | Interoperable |
| Provenance tracking; curation and quality assurance | Reusable |
| Long-term sustainability, contingency plan, documented retention policy | Accessible, Reusable |
| Security, integrity and confidentiality safeguards | Accessible |

For human data, add: access limited to what consent allows; enforcement of use restrictions, such as no re-identification; tiered access and user credentialing; a breach plan; control and audit of downloads; handling of violations; a transparent process to review access requests.

## Common repositories by data type

This is a starting list, not a recommendation. Rules and what a repository accepts change, so read its current guide.

| Data | Repositories to look at | Notes for the plan |
|---|---|---|
| Functional genomics (arrays, RNA-seq, ChIP-seq and similar), processed and raw | GEO with SRA for reads; ArrayExpress as an alternative | Raw reads of human data that need controlled access do not go to the public archive. |
| Sequencing reads | SRA, ENA | NCBI states that unconsented human data meant for dbGaP must not go to the public SRA, and that controlled-access human data goes through dbGaP (read 2026-12-02). |
| Controlled human genomic and phenotype data | dbGaP, AnVIL, EGA for non-US studies | Registration, institutional certification and a data access process apply; see below. |
| Proteomics | PRIDE and MassIVE, both in ProteomeXchange | Raw and result files with sample metadata. |
| Metabolomics | MetaboLights, Metabolomics Workbench | |
| Structures | wwPDB | |
| Imaging and neuroimaging | OpenNeuro, DANDI, NDA, Image Data Resource | Human data may need controlled access. |
| General datasets | Zenodo, Dryad, Figshare, OSF, Harvard Dataverse, an institutional repository | Check size limits, fees and curation. A generalist repository is not a place for controlled human data. |
| Code | A release archived with a persistent identifier, for example through Zenodo or an institutional repository | Archive the release the paper used. |
| Clinical trial results | ClinicalTrials.gov results database, plus a repository for individual participant data | Registration timing belongs to `human-subjects-research-protocols`. |

## Controlled-access routes

- Study registration, the data use limits from consent and the institution's certification come first. For human genomic data, NIH requires registration in dbGaP and expects an Institutional Certification.
- Describe the access route in the plan: the repository, who reviews requests (the repository's data access committee or the institution), what a requester must sign, and what restricts use. Never name one person as the only durable route when an institution can be named.
- A metadata record can be public when the data are not. Plan for it.
- Do not tell a requester how to reach participants, and do not describe how to re-identify.

## Questions that decide the choice

- Does a funder, institute, journal or consortium mandate a repository?
- Is the data type covered by a domain repository?
- What do the consent form and the data use agreements allow: open, controlled, none?
- How big is it, and what does deposit cost?
- Will the repository keep the data as long as the plan promises?
- Who at the institution can sign what the repository requires?

## Output

A table of two or three candidates per data type with the reason, the FAIR gaps, the cost, the access tier and the open questions. The person picks.
