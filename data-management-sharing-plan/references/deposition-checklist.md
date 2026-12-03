# Deposition checklist

For the person to follow. This skill does not deposit, upload, register or release anything, and it never opens a private reviewer link. Each repository's current submission guide is the authority; the lines below are what to have ready and what to check. Items marked `[VERIFY]` were not re-read at the repository on 2026-12-02; read its current guide before relying on them.

## Before any deposit

- The plan, the consent and the IRB approval agree on what may be shared and at what access tier.
- Data that must stay controlled are not headed for an open repository.
- A data dictionary, a README and a file manifest exist. Units, missing-value codes, filtering and exclusion decisions are written down (counts and reasons, never identifiers).
- Names of files are descriptive. Raw and processed data are separate. Large or critical files have checksums.
- Software and code needed to use the data are archived with a version.
- A licence is chosen where the authors hold the right to choose one. Do not apply an open licence to third-party or participant data.
- Creators, affiliations and ORCID iDs are correct. Funding references name the award.
- Related items are linked: the paper or preprint, the code, the protocol, earlier datasets.

## README outline

Title and one-paragraph summary of what the dataset holds and which results it supports; files with contents, format, size and the figure or table each feeds; variables with definitions, units, allowed values and missing codes; how the data were produced and processed; software and versions; access terms and any embargo; the preferred citation.

## GEO and SRA (functional genomics and reads)

- Raw files, processed files and a metadata sheet describing samples, protocols and the link between samples and files. `[VERIFY]` exact fields.
- Release date or hold date set so that records go public at publication. `[VERIFY]`
- Checksums for raw files when the repository asks. `[VERIFY]`
- Human data: NCBI states that unconsented human data meant for dbGaP must not be sent to the public SRA, and that controlled-access human data go through dbGaP (read 2026-12-02). Confirm which route applies before you upload anything.

## dbGaP and other controlled-access repositories

- Study registration, institutional certification and the data use limits agree with the consent. For NIH-funded large-scale human genomic studies, registration in dbGaP is required.
- Name the institutional signing official and the data access committee, and who answers requests.
- Genotype and phenotype files are de-identified by a named method before submission. The investigator confirms the method. `[VERIFY]` repository steps.
- Controlled-access request steps for a requester, for the plan to describe: an account, a project description, the institution's signing official, approval by the data access committee, and a signed data use agreement. `[VERIFY]` against the repository's current guide.

## PRIDE and MassIVE (proteomics) and MetaboLights (metabolomics)

- Raw instrument files, result files and sample and assay metadata, using the repository's template. `[VERIFY]`
- Identifier assigned by the repository. Reviewer access, where offered, is set up by the person. `[VERIFY]`
- Study design, protocols and the software and search settings are described. `[VERIFY]`

## Generalist repositories (Zenodo, Dryad, Figshare, OSF, institutional)

- Check size limits, fees and curation rules in the current guide. `[VERIFY]`
- Make the record's title, description and keywords informative. Add a version when files change after review.
- Use the repository's licence field; do not rely on text in the manuscript alone.
- Keep one coherent dataset per record.

## Controlled access request steps (for a person who wants to use data)

Describe, do not automate: identify the repository's access page, read the use limits, prepare the project description and the institutional approvals, and submit through the repository. Never help anyone contact participants or re-identify records.

## After deposit

- The person opens the public record in a signed-out browser and checks the identifier, title, creators, licence and files.
- Public metadata stay available even when the data are restricted.
- The statement in the paper matches the record and the supplementary files.
- If the record is private during review, the person tests the reviewer link in a signed-out window. You do not.
- The record goes into the compliance tracker.

## Red flags

Data on GitHub with no archived release; a record with no licence or README; an archive with no manifest; an accession that is neither public nor reachable by reviewers; filenames in local shorthand; results that depend on datasets the statement does not list.
