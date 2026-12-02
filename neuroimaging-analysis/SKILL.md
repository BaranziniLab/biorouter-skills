---
name: neuroimaging-analysis
description: "Analyse human and animal brain imaging and neural recordings for research, from consuming fMRIPrep derivatives to first and second level GLMs, confound and censoring choices, connectivity, decoding and RSA, structural and MS lesion MRI with QC, lesion-symptom mapping, diffusion preprocessing and tractography, EEG and MEG with MNE-Python, two-photon calcium imaging with Suite2p or CaImAn, and multiple comparison control (cluster inference, FDR, TFCE). Research analysis only, never a radiology read or a diagnosis. Use for fMRI, MRI, DWI, EEG, MEG or calcium imaging analysis plans and reviews; use bids-neuroimaging for dataset layout and validation."
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.0.0"
  origin: "adapted"
  upstream: "NeuroAIHub/awesome_cognitive_and_neuroscience_skills@7034c3549c9a9b2efd22839ed60f27986a8842f2 (skills/fmri-glm-analysis-guide, fmri-preprocessing-pipeline-guide, fmriprep, eeg-preprocessing-pipeline-guide, mne-python-guide, neural-decoding-analysis, lesion-symptom-mapping-guide, brain-connectivity-modeler, calcium-imaging-analysis-guide)"
  credit: "Adapted from awesome_cognitive_and_neuroscience_skills by Awesome Cognitive Science Skills Contributors (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Neuroimaging Analysis

This skill helps a research team plan, run and review the analysis of brain imaging and neural recording data: fMRI, structural and lesion MRI, diffusion MRI, EEG and MEG, and two-photon calcium imaging. It covers the decisions that decide whether the result can be trusted: which preprocessing output to start from, which confounds to remove, which model to fit, how to control false positives, and what to report.

Source adaptation: rewritten for Biorouter from nine skills of NeuroAIHub/awesome_cognitive_and_neuroscience_skills (MIT; see `LICENSE-UPSTREAM`). Every upstream skill was labelled AI-generated and carried errors, so the text, numbers and citations here were rewritten and rechecked rather than copied. The tools named below (fMRIPrep, MRIQC, nilearn, MNE-Python, MRtrix3, DIPY, FreeSurfer, FSL, ANTs, Suite2p, CaImAn) are installed and run by the person; none of their code is in this skill.

## Scope rules

These hold in every use of the skill.

1. **Research analysis only.** This is not a radiology read, a diagnosis, a prognosis or a treatment aid. Do not say whether a scan is normal, whether a lesion is a particular disease, or what a result means for one person's care. Send those questions to a licensed clinician. Lesion counts and volumes from a pipeline are research measurements, not clinical findings.
2. **Participant-level data is PHI.** Images, derived maps, connectivity matrices, surfaces, dates, scanner serial numbers and sidecar files about identifiable people stay in a chat that runs on a private model, and cohort pulls go through the private data extensions. A 3D head image can be turned back into a face. A connectivity matrix or a cortical surface can identify the person it came from, so derivatives are not automatically safe to share. Run `phi-deidentification` before any such text reaches a model that is not private. Planning from the study question alone needs none of this data.
3. **Defacing and DICOM header removal belong to `biomedical-imaging-pathology`.** Send any request to deface a head image, strip or rewrite DICOM tags, or check a header for identifiers there, and do the analysis on the de-identified copy. This skill only reminds the team to do it before sharing, and to look at the brain mask and surfaces again after defacing. See the privacy section of `references/inference-and-reporting.md`.
4. **fMRIPrep and MRIQC are always run with `--notrack`.** Both send usage information to their developers unless told not to. Put the flag in every command, wrapper script and job template, including re-runs and test runs. Add MRIQC's `--no-sub` as well, which stops it submitting image quality metrics to a public web service. For any other containerised pipeline (for example a diffusion preprocessing container), read its `--help` for a tracking or submission option and switch it off before the first run.
5. **GPL tools run as tools, never vendored.** Suite2p (GPL-3.0) and CaImAn (GPL-2.0) are installed by the person from their own releases and driven through their command lines or Python interfaces. Do not paste their source into a skill, a script or a repository, and do not write wrappers that bundle their code. Check the licence of FSL, FreeSurfer and any model weights before a commercial use.
6. **Every number here is an orientation value.** Filter cutoffs, thresholds, motion limits and parameter defaults are starting points. Check each against the documentation of the installed version and the cited paper, and write down the value actually used. Option names change between releases.
7. **Decide the analysis before looking at the result.** Brain imaging has large analytic flexibility: different reasonable pipelines gave different conclusions on the same data (Botvinik-Nezer et al., 2020). Fix the pipeline, the confound set, the contrasts, the regions and the inference method in a written plan, and mark every later change as exploratory.
8. **Ask for the planning facts first.** If they are missing, ask: modality and field strength, sample size and design, population (patients, controls, children, animals), site and scanner count, what BIDS or derivatives exist, the hypothesis, and the compute available.

## Route the question

| The question is about | Read |
|---|---|
| Using fMRIPrep output, confounds, censoring, task GLMs, group models, functional connectivity, graph measures | `references/fmri-preprocessing-glm-connectivity.md` |
| Decoding, MVPA, searchlight, RSA, encoding models, temporal generalisation | `references/decoding-and-rsa.md` |
| T1, FLAIR and MS lesion segmentation, volumetry, lesion-symptom mapping, diffusion preprocessing, tractography, white matter measures | `references/structural-lesion-diffusion.md` |
| EEG or MEG: cleaning, ERP, time-frequency, source estimation, sensor statistics | `references/eeg-meg.md` |
| Two-photon or miniscope calcium imaging, Suite2p, CaImAn, deconvolution, photometry | `references/calcium-imaging.md` |
| Multiple comparisons, power, circularity, reporting checklists, privacy of derivatives | `references/inference-and-reporting.md` |

## Where this skill stops

| Task | Use instead |
|---|---|
| Organising a dataset in BIDS, running the BIDS validator, `dataset_description.json`, sidecars, deciding what to convert | `bids-neuroimaging` |
| Spike sorting, Neuropixels, ECG, EDA, PPG, NWB conversion | `neurophysiology-analysis` |
| DICOM reading and de-identification, defacing, public cancer imaging, whole slide pathology | `biomedical-imaging-pathology` |
| CellProfiler and other fluorescence microscopy of cells and tissue (not calcium imaging) | `microscopy-image-analysis` |
| Submitting SLURM jobs, containers and software on the UCSF cluster | `ucsf-hpc` |
| Removing identifiers from text, tables or notes | `phi-deidentification` |

Calcium imaging, decoding and connectivity are owned here even when the recording is in an animal or the signal comes from EEG.

## Default sequence

1. **Inventory.** Confirm the data are valid BIDS (`bids-neuroimaging`), list scanners, sequences and sessions, and note anything that changed mid-study (a coil, a software upgrade, a sequence edit). A change that coincides with a group difference is a confound.
2. **Quality control before analysis.** Run MRIQC (with `--notrack --no-sub`) or an equivalent on raw images, decide exclusion rules before looking at outcomes, and keep a table of who was excluded and why.
3. **Preprocess once, with a maintained pipeline.** Prefer fMRIPrep for fMRI, a documented diffusion pipeline for DWI, and FreeSurfer or a comparable tool for structural measures. Do not hand-build a pipeline when a maintained one covers the case. Record the version, the command and the container digest.
4. **Look at the data.** Open the pipeline's reports for every participant, or a pre-registered random subset plus all outliers. Automated QC numbers do not replace seeing a failed registration.
5. **Fit the planned model.** Use the reference for the modality. Keep confound and censoring rules fixed across groups.
6. **Control false positives properly.** Choose the correction before the analysis and use one the data support (`references/inference-and-reporting.md`).
7. **Check robustness.** Re-run with one reasonable alternative (a different confound set, a different atlas, a different threshold) and say what changes.
8. **Report.** Use the checklist in `references/inference-and-reporting.md`, name every software version, and share code and derived group maps where consent allows.

## Compute

Image analysis is heavy. Route compute through `ucsf-hpc`: submit per-participant jobs rather than one long interactive session, write working files to scratch rather than the home directory, and run pipelines from a container so the version is fixed and recorded. Fetch anything a job downloads (templates, atlases, model weights) on a node that has network access before the job runs, because compute nodes may not have it. Never put a FreeSurfer licence file, an API token or a password in a script that is shared. A fMRIPrep job template that keeps tracking off and records its inputs:

```bash
# Per-participant fMRIPrep run inside an Apptainer image (adjust paths and SLURM lines per ucsf-hpc).
apptainer run --cleanenv \
  -B "$BIDS_DIR":/data:ro -B "$OUT_DIR":/out -B "$WORK_DIR":/work \
  -B "$FS_LICENSE":/opt/freesurfer/license.txt:ro \
  -B "$TEMPLATEFLOW_HOME":/opt/templateflow --env TEMPLATEFLOW_HOME=/opt/templateflow \
  "$FMRIPREP_SIF" /data /out participant \
  --participant-label "$SUB" \
  --output-spaces MNI152NLin2009cAsym:res-2 \
  --nthreads 8 --omp-nthreads 4 --mem-mb 24000 \
  --fs-license-file /opt/freesurfer/license.txt \
  -w /work --notrack
```

This command is a template and was not run here: it needs a container image, a BIDS dataset and a FreeSurfer licence that cannot be supplied offline. Pin the image tag, read `fmriprep --help` for the installed version, and keep `--notrack` in place.

## Bundled helpers

Two small Python scripts in `scripts/` run with the standard library and NumPy and were tested on invented data.

- `scripts/motion_report.py` reads one or more fMRIPrep confounds files, applies a framewise displacement cutoff, and reports volumes lost, the longest clean stretch and whether a run meets exclusion rules you set in advance.
- `scripts/signflip_maxt.py` runs a one-sample sign-flip permutation test across features (regions, edges or time points) with maximum-statistic family-wise error control and Benjamini-Hochberg false discovery rate, for second level analyses on tables of values rather than voxel images.

`assets/example_confounds.tsv` is invented data for trying the first script.
