# Derivatives and provenance

> Rewritten in Biorouter's words from the K-Dense `bids` skill (Yaroslav Halchenko, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/); see `LICENSE-UPSTREAM` and `PROVENANCE.md` for the statement of changes. Not run in the Biorouter build of this page.

A derivative dataset holds the output of a pipeline run on a BIDS dataset: preprocessed images, masks, confound tables, quality reports, statistical maps. Keep it apart from the raw data so a rerun can never overwrite what was measured.

## Layout

```
dataset/
  sub-01/ ...                       raw data
  derivatives/
    fmriprep-24.0.1/                one folder per pipeline and version
      dataset_description.json      DatasetType: derivative, GeneratedBy, SourceDatasets
      sub-01/ ...
```

A derivative folder is a BIDS dataset in its own right. Without its own `dataset_description.json` (with `DatasetType` set to `derivative`), PyBIDS and the validator do not treat it as one.

## `dataset_description.json` for a derivative

- `Name`, `BIDSVersion`, `DatasetType: "derivative"`.
- `GeneratedBy`: a list with, for each program, its `Name`, `Version`, a description, and a `Container` entry (type and tag, or a content digest) if it ran in one. A tag can move; a digest cannot.
- `SourceDatasets`: where the input came from (URL, DOI, version), so the chain from derivative to raw is traceable.
- `DatasetLinks`: a name-to-location map for the BIDS URIs below.
- A `License` and `Authors` if the derivative will be shared.

## Naming outputs

Derivative files keep the raw file's entities and add what changed: `space-` for a template space, `desc-` for a free-form description of the processing, `res-` or `den-` for resolution. A preprocessed run might be `sub-01_task-rest_space-MNI152NLin2009cAsym_desc-preproc_bold.nii.gz`. Use the specification's entity list, not private additions.

## Pointing at sources: BIDS URIs

Within a sidecar's `Sources` or `RawSources` list, refer to inputs with a BIDS URI of the form `bids:raw:sub-01/anat/sub-01_T1w.nii.gz` for the dataset named `raw` in `DatasetLinks`. For a derivative at `raw/derivatives/pipeline/`, define `"DatasetLinks": {"raw": "../.."}` so the URI resolves. Check that the link points where you think by resolving one by hand.

## BIDS-Apps

BIDS-Apps are containerised pipelines with one calling convention: an input BIDS folder, an output folder and an analysis level (`participant` or `group`), plus options such as a participant label. fMRIPrep (functional preprocessing), MRIQC (quality metrics) and QSIPrep (diffusion preprocessing) are the usual ones.

- **Pin the exact version or digest** and write it in `GeneratedBy`; outputs change between releases.
- **Read the app's own licence and data terms.** fMRIPrep, for example, needs a FreeSurfer licence file for its surface reconstruction; a licence file is a credential and does not go into the dataset.
- **Check the supported inputs and output conventions** of the release you run; software output follows its own version of the conventions, which may lag the specification.
- **Run the validator on the derivative** and check subject counts against the raw data. A pipeline that quietly skipped three subjects is a finding.
- **Keep the logs and the command line** with the derivative, and make the working directory disposable.

## Provenance checklist

Raw dataset version or commit, derivative software and version or digest, command line and configuration, run date, hardware and thread settings where results are not bit-reproducible, and the list of subjects excluded with the reason for each. DataLad can record all of this as version-controlled history and is worth using for datasets that change.
