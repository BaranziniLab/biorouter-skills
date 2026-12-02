# Provenance and credits: Neuroimaging Analysis

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from awesome_cognitive_and_neuroscience_skills by Awesome Cognitive Science Skills Contributors (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [awesome_cognitive_and_neuroscience_skills](https://github.com/NeuroAIHub/awesome_cognitive_and_neuroscience_skills): `NeuroAIHub/awesome_cognitive_and_neuroscience_skills`, `skills` | commit `7034c3549c9a`, taken 2026-12-01 | MIT; Copyright (c) 2026 Awesome Cognitive Science Skills Contributors | Awesome Cognitive Science Skills Contributors; people: bondingelectron, LeavesLi, Jianhe Li | text: nine skills at 7034c35 (fmri-glm-analysis-guide, fmri-preprocessing-pipeline-guide, fmriprep, eeg-preprocessing-pipeline-guide, mne-python-guide, neural-decoding-analysis, lesion-symptom-mapping-guide, brain-connectivity-modeler, calcium-imaging-analysis-guide), rewritten as this item's SKILL.md and references | `SKILL.md`, `references/fmri-preprocessing-glm-connectivity.md`, `references/decoding-and-rsa.md`, `references/structural-lesion-diffusion.md`, `references/eeg-meg.md`, `references/calcium-imaging.md`, `references/inference-and-reporting.md` |  |

Changes for Biorouter: Rewritten for Biorouter in new wording and reorganised from nine upstream skills into one skill with six reference files. Every upstream skill was labelled AI-generated and carried errors, so numbers, thresholds and citations were rechecked rather than carried over. Corrections include: Suite2p applies a fixed neuropil coefficient and does not estimate it per cell; the cluster-forming threshold advice now states what Eklund et al. measured; the proportional thresholding paper is cited with its correct volume; per-method sample-size minimums were replaced by a statement that none is universal; the average reference is no longer tied to a fixed channel count. Added: fMRIPrep and MRIQC always with --notrack (and MRIQC --no-sub), GPL tools run as tools and never vendored, structural and MS lesion MRI with QC, diffusion preprocessing and tractography with QC and limits, MNE-Python unit and source-model cautions, cluster test limits, pseudoreplication in calcium imaging, privacy of images and derivatives, routing of defacing and DICOM header removal to biomedical-imaging-pathology, compute through ucsf-hpc, and two scripts (framewise displacement censoring report, sign-flip max-T permutation test) written for Biorouter and tested on invented data. The upstream research-planning protocol, dependency field, AI-generated verification notice and issue-tracker links were dropped. The upstream fmriprep and mne-python-guide skills say they derive from fMRIPrep (Apache-2.0) and MNE-Python (BSD-3-Clause) source; none of that material was carried over. Measured 2026-12-01: 49 of 11618 six-word runs in the new Markdown files outside the reference lists match the nine upstream skills (mostly the source name, confound column names and shared citations); 876 of 17918 including the reference lists.

## References

- [fMRIPrep and MRIQC](https://fmriprep.org), by NiPreps developers (Apache-2.0); Esteban et al., Nature Methods 16:111 (2019): Tools the skill tells the person to run, with --notrack. Command-line options are described from the tools' public documentation in original words; no text or code was copied.
- [nilearn](https://nilearn.github.io), by nilearn contributors (BSD-3-Clause): Python library named for GLM, masker and connectivity steps; function names are described in original words, no text or code copied.
- [MNE-Python](https://mne.tools), by MNE-Python contributors (BSD-3-Clause): Python library named for EEG and MEG steps; function names and the SI-unit rule are described in original words, no text or code copied.
- [MRtrix3](https://www.mrtrix.org), by MRtrix3 contributors (MPL-2.0): Diffusion preprocessing and tractography tool named by command; no code copied.
- [Suite2p](https://github.com/MouseLand/suite2p), by Marius Pachitariu, Carsen Stringer and the Suite2p authors (GPL-3.0): Calcium imaging tool the person installs and runs; named as a tool, never vendored or copied. Cite: Pachitariu et al., bioRxiv 2017, doi:10.1101/061507.
- [CaImAn](https://github.com/flatironinstitute/CaImAn), by Andrea Giovannucci, Eftychios Pnevmatikakis and the CaImAn authors (GPL-2.0): Calcium imaging tool the person installs and runs; named as a tool, never vendored or copied. Cite: Giovannucci et al., eLife 8:e38173 (2019).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
