# Provenance and credits: Neurophysiology Analysis

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/neurokit2` | version v2.72.0, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text: skills/neurokit2 at ec59a29, as this item's references/neurokit2.md, references/neurokit2/references/bio_module.md, references/neurokit2/references/complexity.md and 17 more files | `references/neurokit2.md`, `references/neurokit2/references/bio_module.md`, `references/neurokit2/references/complexity.md`, `references/neurokit2/references/ecg_cardiac.md`, `references/neurokit2/references/eda.md`, `references/neurokit2/references/eeg.md`, `references/neurokit2/references/emg.md`, `references/neurokit2/references/eog.md`, `references/neurokit2/references/epochs_events.md`, `references/neurokit2/references/hrv.md`, `references/neurokit2/references/ppg.md`, `references/neurokit2/references/rsp.md`, `references/neurokit2/references/signal_processing.md`, `references/neurokit2/scripts/_common.py`, `references/neurokit2/scripts/ecg_hrv_pipeline.py`, `references/neurokit2/scripts/eda_pipeline.py`, `references/neurokit2/scripts/generate_synthetic.py`, `references/neurokit2/scripts/inspect_signal.py`, `references/neurokit2/scripts/plan_epochs.py`, `references/neurokit2/scripts/validate_multimodal.py` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/neuropixels-analysis` | version v2.72.0, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner, Robert | code, text: skills/neuropixels-analysis at ec59a29, as this item's references/neuropixels-analysis.md, references/neuropixels-analysis/assets/analysis_template.py, references/neuropixels-analysis/references/AI_CURATION.md and 16 more files | `references/neuropixels-analysis.md`, `references/neuropixels-analysis/assets/analysis_template.py`, `references/neuropixels-analysis/references/AI_CURATION.md`, `references/neuropixels-analysis/references/ANALYSIS.md`, `references/neuropixels-analysis/references/AUTOMATED_CURATION.md`, `references/neuropixels-analysis/references/MOTION_CORRECTION.md`, `references/neuropixels-analysis/references/PREPROCESSING.md`, `references/neuropixels-analysis/references/QUALITY_METRICS.md`, `references/neuropixels-analysis/references/SPIKE_SORTING.md`, `references/neuropixels-analysis/references/api_reference.md`, `references/neuropixels-analysis/references/plotting_guide.md`, `references/neuropixels-analysis/references/standard_workflow.md`, `references/neuropixels-analysis/scripts/_common.py`, `references/neuropixels-analysis/scripts/compute_metrics.py`, `references/neuropixels-analysis/scripts/explore_recording.py`, `references/neuropixels-analysis/scripts/export_to_phy.py`, `references/neuropixels-analysis/scripts/neuropixels_pipeline.py`, `references/neuropixels-analysis/scripts/preprocess_recording.py`, `references/neuropixels-analysis/scripts/run_sorting.py` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/nwb-conversion` | version v2.72.0, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text, data: skills/nwb-conversion at ec59a29, as this item's references/nwb-conversion.md, references/nwb-conversion/assets/session-template.json, references/nwb-conversion/references/input-contract.md and 2 more files | `references/nwb-conversion.md`, `references/nwb-conversion/assets/session-template.json`, `references/nwb-conversion/references/input-contract.md`, `references/nwb-conversion/references/upstream-review.md`, `references/nwb-conversion/scripts/convert_session.py` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: Version 1.1.0: SKILL.md is written for Biorouter; edited: references/neurokit2.md, references/neuropixels-analysis.md and references/nwb-conversion.md; 3 files renamed from their source names. Version 1.1.1 rewrites the model-based curation steps of references/neuropixels-analysis.md and its AUTOMATED_CURATION.md, standard_workflow.md and api_reference.md so that a model loads only from a private copy of a local folder checked, in the same step, against a recorded SHA-256 manifest whose own SHA-256 is pinned, never with trust_model=True or a Hugging Face repository id, and adds references/neuropixels-analysis/scripts/model_folder_check.py (316 lines, written for Biorouter by the Baranzini Lab, Apache-2.0), which records the manifest, checks it and makes that private copy. Counted on version 1.1.1: of 7888 lines taken from its sources, 7831 are kept unchanged and 57 changed; 617 lines are written for Biorouter. Version 1.1.1 rewords the source-change note at the top of 2 reference guides; no upstream text changes.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
