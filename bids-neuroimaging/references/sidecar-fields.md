# Metadata files and sidecar fields

> Rewritten in Biorouter's words from the K-Dense `bids` skill (Yaroslav Halchenko, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/); see `LICENSE-UPSTREAM` and `PROVENANCE.md` for the statement of changes. The specification itself is the authority: the tables below are a working summary. Read the datatype's own table for the BIDS version you validate against, because required and recommended fields change between releases.

## Dataset level

| File | Content |
|---|---|
| `dataset_description.json` | required: `Name`, `BIDSVersion`. Recommended: `DatasetType` (`raw` or `derivative`), `License`, `Authors`, `Acknowledgements`, `HowToAcknowledge`, `Funding`, `EthicsApprovals`, `ReferencesAndLinks`, `DatasetDOI`. A derivative also needs `GeneratedBy`. |
| `README` | what the study is, design, acquisition, known problems, deviations from BIDS, contact |
| `CHANGES` | version history of the dataset |
| `LICENSE` | the licence text, matching `License` |
| `participants.tsv` and `participants.json` | one row per participant; first column `participant_id` (`sub-<label>`); a data dictionary with `Description`, `Levels` and `Units` for each column |
| `.bidsignore` | patterns for files that are intentionally outside the validator's remit |

## Files with a row per recording

- `*_scans.tsv` (per subject or session): `filename` and, if you keep it, `acq_time` and quality notes. Acquisition times are dates; shift them consistently or replace them before sharing (see `defacing-and-privacy.md`).
- `*_events.tsv`: `onset` and `duration` first, in seconds; recommended `trial_type`, `response_time`, `stim_file`. Onsets are relative to the first stored data point of the recording.
- `*_sessions.tsv`: one row per session with a session id and optional acquisition time.

## MRI sidecars (the usual fields)

| Field | Where it matters |
|---|---|
| `RepetitionTime` | required for functional runs; seconds |
| `TaskName` | required for functional runs; matches the `task` entity |
| `SliceTiming` | slice-timing correction; offsets in seconds from the start of each volume; omit rather than guess |
| `EchoTime`, `FlipAngle` | quantitative and field-map work |
| `PhaseEncodingDirection` | `i`, `j`, `k` with an optional `-`; distortion correction |
| `TotalReadoutTime` or `EffectiveEchoSpacing` | distortion correction |
| `MultibandAccelerationFactor` | multiband acquisitions |
| `B0FieldIdentifier`, `B0FieldSource`, or the older `IntendedFor` | link a field map to the data it corrects |
| `Manufacturer`, `ManufacturersModelName`, `MagneticFieldStrength`, `SoftwareVersions` | reproducibility; check them against what you may share |

Diffusion data also needs the `.bval` and `.bvec` files beside each image. Field maps, perfusion and quantitative maps have their own suffixes and required fields.

## Electrophysiology sidecars

EEG, MEG and iEEG recordings carry a task name, sampling frequency, reference, power-line frequency and the filters applied in software, plus channel (`channels.tsv`), electrode (`electrodes.tsv`) and coordinate-system (`coordsystem.json`) files. Fields marked required differ by datatype; read the table for yours. Units, the reference of the coordinates and the clock the events use are the three most often left out.

## Inheritance

A JSON file at a higher level applies to every matching file below it. A file's merged metadata is the union of the applicable sidecars from the dataset root to its own folder, the most specific value winning. Use it to avoid repeating `TaskName` and scanner fields, and check the merged result of a few files from different subjects. A sidecar's name determines which files it applies to: it applies when its entities are a subset of the file's entities and the suffix matches.

## Dictionary hygiene

Describe every non-obvious column of every TSV in a sibling JSON. Use `n/a` for missing values; give `Levels` for categorical columns; give `Units` for numeric ones. Keep free-text columns out of shared datasets unless they have been reviewed for identifiers.
