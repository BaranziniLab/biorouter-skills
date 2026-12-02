---
name: neurophysiology-analysis
description: Analyse extracellular electrophysiology and physiological signals, from Neuropixels spike sorting and unit curation with SpikeInterface and Kilosort4 to ECG, heart-rate variability, EDA, respiration, PPG, EMG and EEG features with NeuroKit2, neural population analysis, voice acoustics (F0, jitter, shimmer, HNR) and conversion to Neurodata Without Borders (NWB). Use for spike sorting, curation records, drift correction, quality metrics, population trajectories, peak detection, HRV, event-locked epochs, multimodal signal alignment, speech-recording features, or packaging recordings for DANDI.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.2.0"
  origin: "adapted"
  upstream: "K-Dense-AI/scientific-agent-skills@ec59a29a03d5c40f73ab40878df04860bc00e876 (skills/neurokit2, skills/neuropixels-analysis, skills/nwb-conversion)"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT) and 1 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Neurophysiology Analysis

Recorded signals carry their acquisition history: sampling rate, filters, clock, reference and
channel map. This skill keeps that history attached while signals become features, units and
shareable files. The three guides under `references/` are adapted from K-Dense Scientific Agent
Skills (MIT; see `LICENSE-UPSTREAM`).

## Identify the recording

Collect before processing:

- **Modality and device**: Neuropixels 1.0 or 2.0 (SpikeGLX or Open Ephys), other silicon
  probes, ECG, PPG, EDA, respiration, EMG, EOG or scalp EEG.
- **Sampling rate and units** for every stream, read from the file headers, plus any hardware
  filters already applied.
- **Clocks**: which device timestamps each stream, and the sync pulses or TTL events that tie
  them together.
- **Events**: stimulus onsets, trial structure and behaviour logs, with their own timebase.
- **Subject and session metadata** needed later for NWB (species, age, sex, session start time
  with time zone, experimenter, protocol).

## Choose the path

| Task | Use | Guide |
| --- | --- | --- |
| Load, preprocess, motion-correct and spike-sort Neuropixels or other probe recordings; quality metrics; curation; export to Phy | SpikeInterface with Kilosort4 (or a CPU sorter), UnitRefine for model-based curation | `references/neuropixels-analysis.md` |
| ECG peaks and HRV, EDA tonic and phasic decomposition, respiration rate and RSA, PPG, EMG onsets, EOG blinks, complexity indices | NeuroKit2 | `references/neurokit2.md` |
| Convert sessions to NWB with metadata and timestamps; validate with NWB Inspector before DANDI upload | NeuroConv and PyNWB | `references/nwb-conversion.md` |
| Clean, merge, label and record the curation of sorted units | SpikeInterface curation, threshold and Bombcell labels, reviewed merges | `references/spike-curation-records.md` |
| Low-dimensional structure of many simultaneously recorded neurons (PCA, GPFA, dPCA, jPCA) | Population methods with trial-based cross-validation | `references/population-analysis.md` |
| F0, jitter, shimmer, HNR and speech tempo from speech recordings | `praat-parselmouth`, installed by the person | `references/voice-acoustics.md` |
| Behaviour video keypoints and light-stimulation experiments next to a recording | Planning notes only; the lab's approved protocol governs | `references/animal-pose-optogenetics.md` |

The NWB guide's tested converter covers planar two-photon TIFF imaging plus behavioural
position CSV; other streams use the same NeuroConv pattern with the interface for that format,
and must be validated the same way.

Calcium imaging populations and MRI, fMRI, EEG and MEG analysis belong to `neuroimaging-analysis`.

Route elsewhere for:

- MRI, fMRI, and EEG/MEG datasets organised as BIDS: `bids-neuroimaging`.
- Forecasting future values of a physiological series: `general-time-series-forecasting`.
- Statistical comparison of extracted features across groups: `statistical-modeling-bayes`.
- Decoding or classification from neural features: `scientific-machine-learning`.

## Spike sorting rules

1. Look at the raw traces and the probe geometry before sorting; bad channels and noise bands
   are easier to see than to infer from metrics.
2. Apply preprocessing in a fixed, logged order (phase-shift correction for multiplexed
   Neuropixels ADCs, band-pass,
   bad-channel removal, common reference) and estimate drift before sorting; correct it if the
   drift map shows movement.
3. Record the sorter name, version and full parameters with the output; Kilosort4 results are
   not comparable across versions without that.
4. Curate with explicit, pre-stated thresholds (for example ISI violation ratio, presence
   ratio, amplitude cutoff, SNR) and keep the metric table. Model-based or visual curation is a
   second pass for borderline units, not a replacement for metrics.
5. Report how many units passed each criterion; "good units" without the criteria is not
   reproducible.
6. Load a curation model only from the private copy that
   `references/neuropixels-analysis/scripts/model_folder_check.py stage` makes in the same step,
   after checking the folder against its recorded manifest and that manifest's SHA-256, and only
   with the object types it returns. Never pass `trust_model=True` or a Hugging Face `repo_id`:
   loading a `.skops` file can run code it names.

## Curation and population rules

1. Keep a curation record for every sorting: versions, parameters, cleaning order, thresholds, label
   counts, reviewed merges and the hashes of any curation file or model folder
   (`references/spike-curation-records.md`).
2. Merges are proposals a person accepts, never an automatic step. Review manually on the local
   machine; do not create cloud viewer links for data from a private chat.
3. Population dimensionality is chosen by shuffled-data comparison or by cross-validation over trials,
   never by a fixed share of variance, and an embedding for display carries no distance claim
   (`references/population-analysis.md`).
4. Recordings from people are health data: work on them only in a chat on a private model, refer to
   sessions by a study code, and never print NWB subject or free-text session fields.

## Voice acoustics rules

1. `praat-parselmouth` is GPL-3.0-or-later and is not bundled: the person installs it, pinned with
   hashes, into a project environment.
2. Raw audio is read in place and only in a private-model chat. Word counts come from a transcript the
   person supplies, never from a cloud speech service.
3. A feature table with dates finer than a year, names, free text or identifying file names is health
   data: run `scripts/feature_table_check.py` and `phi-deidentification` before it leaves a private
   chat. Features describe a recording, not a person's mood or health.

## Physiological signal rules

1. Inspect the raw signal and its sampling rate before cleaning
   (`references/neurokit2/scripts/inspect_signal.py`); a resampled or clipped signal changes every
   downstream index.
2. Keep cleaning, peak detection and artefact correction as separate, logged steps, and keep
   corrected peak indices so HRV can be recomputed.
3. HRV metrics depend on recording length: compare time-domain metrics only across equal
   durations, and do not report low-frequency power from windows shorter than about two
   minutes.
4. Epochs need a stated baseline window and an event table whose times share the signal's clock
   (`references/neurokit2/scripts/plan_epochs.py`).
5. These analyses are research measurements, not diagnosis. Do not interpret an individual's
   ECG or EEG clinically.

## Sharing

Convert to NWB with complete subject and session metadata (keep the subject and session fields out of the
chat transcript when the recording is from a person), run NWB Inspector and fix every
critical and best-practice violation before upload to DANDI. Raw data layout and versioning
(DataLad for DANDI datasets) are covered in `scientific-data-engineering`.

## In Biorouter

Run pipelines with the Developer shell in a pinned environment. Kilosort4 needs an NVIDIA GPU:
use `ucsf-hpc` for a UCSF CoreHPC (CHPC) GPU job, and `gpu-compute-optimization` if a custom step is slow.

## Guides in this skill

| Guide | Covers |
| --- | --- |
| `references/neuropixels-analysis.md` | Loading, preprocessing, motion correction, Kilosort4, quality metrics, curation (threshold, UnitRefine, visual), export |
| `references/neurokit2.md` | ECG and HRV, EDA, RSP, PPG, EMG, EOG, EEG, epochs and events, complexity, signal processing |
| `references/nwb-conversion.md` | NeuroConv and PyNWB conversion, timebase alignment, schema validation, NWB Inspector, round-trip checks |
| `references/spike-curation-records.md` | Curation record, cleaning order, reviewed merges, threshold and Bombcell labels, model rules, local review |
| `references/population-analysis.md` | Method choice, normalisation, dimensionality, GPFA and dPCA procedures, privacy rule for human recordings |
| `references/voice-acoustics.md` | F0, jitter, shimmer, HNR and tempo with parselmouth, privacy rules, procedure |
| `references/animal-pose-optogenetics.md` | Pose-tracking and optogenetics analysis planning notes |
