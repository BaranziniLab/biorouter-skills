---
name: bids-neuroimaging
description: "Organise, convert, validate, query, de-identify, document and deposit neuroimaging and neurophysiology datasets in the Brain Imaging Data Structure (BIDS): MRI, fMRI, diffusion, PET, EEG, MEG, iEEG and others. Covers DICOM conversion with dcm2niix, HeuDiConv and dcm2bids, the BIDS validator 2.x, PyBIDS queries, sidecar metadata, events and participants files, defacing and header privacy, derivative datasets and their provenance, and an OpenNeuro deposit checklist. Use when someone mentions BIDS, dataset_description.json, participants.tsv, a sub- folder layout, DICOM to NIfTI conversion, fMRIPrep or MRIQC inputs, or sharing a brain-imaging dataset."
user-invocable: true
license: Apache-2.0 AND CC-BY-4.0
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (CC-BY-4.0)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# BIDS Neuroimaging

BIDS is a community standard for naming files, arranging folders and describing a neuroscience dataset so that people and programs can read it without asking the person who made it. A dataset that passes the validator is not automatically ready to analyse or safe to share. This skill covers the whole path from scanner output to a checked, documented, de-identified dataset, and the derivatives built from it.

## When to use it

Use it for organising raw data into BIDS, converting DICOM, validating or repairing a BIDS tree, querying one, writing sidecar metadata, preparing a BIDS-App run, building a derivative dataset, and preparing a deposit.

Hand over when the work is something else:

- DICOM files, PACS, or image quality control of a clinical study: `biomedical-imaging-pathology`.
- Analysis of the data once it is in BIDS (general linear models, connectivity, tractography, source analysis), which the neuroimaging-analysis skill covers once it is published.
- Spikes, ECG, EDA and other biosignal analysis: `neurophysiology-analysis`.
- Microscopy and cell imaging: `microscopy-image-analysis`.
- Cluster submission of preprocessing jobs: `ucsf-hpc`.

## Order of work

1. **Intake.** Modality (MRI, fMRI, dMRI, PET, EEG, MEG, iEEG, NIRS, microscopy, behaviour), source format and path to conversion, subject, session, task and run structure, raw BIDS or derivative or both, intended pipeline (fMRIPrep, MRIQC, QSIPrep, MNE-BIDS, custom, archive deposit), and privacy constraints (consent wording, data-use agreement, site rules).
2. **Keep the source.** Source DICOM and conversion logs go in `sourcedata/` or controlled storage. `sourcedata/` is outside raw BIDS validation and is not de-identified; do not publish it.
3. **Convert.** See `references/conversion.md`. Use a heuristic or config file so the mapping is written down and rerunnable, never hand-renaming at scale.
4. **Write metadata.** Sidecars with acquisition parameters, a `dataset_description.json`, `participants.tsv` with a data dictionary, `README`, `CHANGES`, and a licence. See `references/sidecar-fields.md`.
5. **Pre-check offline** with `scripts/bids_lint.py`, then **validate** with the BIDS validator 2.x and triage every warning. See `references/validation-and-querying.md`.
6. **Index and query** with PyBIDS to confirm subject, session, task and run counts match the study plan.
7. **De-identify.** Defacing, header and sidecar identifiers, dates, free text. See `references/defacing-and-privacy.md`. Validation says nothing about privacy.
8. **Run pipelines** as BIDS-Apps, writing outputs to a separate derivatives dataset with provenance. See `references/derivatives-and-provenance.md`.
9. **Deposit** only after a data-use and consent check. See `references/openneuro-deposit.md`.

## Quality gates

Do not call a dataset analysis-ready unless:

1. The validator version and BIDS schema version are recorded, and its result is reported.
2. Every warning is triaged: fixed, accepted with a reason, or listed in `.bidsignore` with a reason.
3. Subject, session, task and run counts match the study design, and missing data is documented in `participants.tsv` or `scans.tsv`.
4. The metadata the chosen preprocessing tool needs is present (repetition time, slice timing or its absence, phase encoding direction, readout time, field-map links).
5. Privacy status is stated: defaced or not, identifiers checked in headers and sidecars, dates handled, consent covers the planned sharing.
6. Derivatives never overwrite raw data and name their source and software.

## What the validator and PyBIDS do not tell you

- **Indexing is not compliance.** PyBIDS will index a dataset the validator rejects. Run both.
- **A passing validator is not de-identification.** It does not look for faces in images or names in free text.
- **Metadata inheritance can hide errors.** A sidecar placed high in the tree applies to every matching file below it; a wrong value there is wrong everywhere. Read the merged metadata of a few files.
- **BIDS Extension Proposals (BEPs) are proposals, not the standard.** Do not use draft entities or suffixes in a dataset you plan to deposit unless the target archive accepts them.

## Output shape

Return a dataset map, the validation findings with severity and the fix for each, required metadata still missing, the preprocessing route, the privacy status, and the readiness verdict for analysis and for sharing, as separate answers.

## Files

- `references/conversion.md`: dcm2niix, HeuDiConv, dcm2bids and BIDScoin; naming, slice timing, phase encoding, conversion logs.
- `references/validation-and-querying.md`: the validator 2.x, `.bidsignore`, common warnings, PyBIDS indexing and metadata inheritance.
- `references/sidecar-fields.md`: required and recommended fields by datatype, events and participants files.
- `references/derivatives-and-provenance.md`: derivative layout, `GeneratedBy`, `SourceDatasets`, BIDS URIs, BIDS-Apps.
- `references/defacing-and-privacy.md`: defacing tools and their limits, header and sidecar identifiers, dates, consent.
- `references/openneuro-deposit.md`: a pre-deposit checklist for OpenNeuro and other archives.
- `scripts/bids_lint.py`, `scripts/test_bids_lint.py`: an offline structural pre-check and its tests, run on invented datasets with `python3 -I scripts/test_bids_lint.py`.
