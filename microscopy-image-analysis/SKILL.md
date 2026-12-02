---
name: microscopy-image-analysis
description: "Routes microscopy image analysis to the right method and checks it: Cellpose, StarDist and scikit-image segmentation recipes, a CellProfiler nuclei assay, cell tracking, 3D and time-lapse notes, OME-Zarr and bioimage.io model use, OMERO image servers, and segmentation QC with measurement validity. For fluorescence and brightfield cell images, not clinical imaging or whole-slide pathology."
license: Apache-2.0 AND MIT
compatibility: "Python 3.12 with numpy, scipy, scikit-image and tifffile for the bundled helpers (pinned uv run lines in each script). Cellpose, StarDist, CellProfiler, TrackMate, btrack and omero-py are separate installs the person chooses; a GPU helps Cellpose and StarDist. Network access is needed for installation only. No credentials are required except for an OMERO server the person names."
user-invocable: true
metadata:
  version: "1.1.0"
  origin: "adapted"
  upstream: "K-Dense-AI/scientific-agent-skills/skills/cellprofiler@ec59a29a03d5c40f73ab40878df04860bc00e876; skills/omero-integration@c21d13b3cc2894680229ba9959a53281acb9200e"
  upstream_version: "1.1; 1.6"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Microscopy image analysis

Start here, pick one route, then read only that route's reference. Every route ends in the same
two checks: look at overlays on a stratified sample, and confirm that the number you report
means what its name says (see [references/segmentation-qc.md](references/segmentation-qc.md)).

## Choose a route

| You have | Route | Read |
|---|---|---|
| Fluorescence nuclei, 2D, one channel, a repeatable plate or batch count | CellProfiler assay (kept as one route) | [references/cellprofiler-assay.md](references/cellprofiler-assay.md) |
| Cells or nuclei of varied shape or stain, 2D or 3D, a pretrained generalist is acceptable | Cellpose | [references/segmentation-routes.md](references/segmentation-routes.md) |
| Round or star-convex nuclei, crowded, fluorescence or H&E nuclei patches | StarDist | [references/segmentation-routes.md](references/segmentation-routes.md) |
| Clean, high-contrast objects, a quick baseline, or a cross-check of a deep model | scikit-image classical pipeline | [references/segmentation-routes.md](references/segmentation-routes.md) |
| A time series where cells must be followed, or divisions and lineages | Tracking | [references/tracking-3d-timelapse.md](references/tracking-3d-timelapse.md) |
| A z-stack or volume, anisotropic voxels, light-sheet or confocal | 3D | [references/tracking-3d-timelapse.md](references/tracking-3d-timelapse.md) |
| Large or multiscale data, a shared pretrained model, an OME-TIFF or Zarr store | Formats and models | [references/formats-ome-zarr-bioimageio.md](references/formats-ome-zarr-bioimageio.md) |
| Images that live on an OMERO server | OMERO | [references/omero-image-servers.md](references/omero-image-servers.md) |
| An existing segmentation to screen or to score against manual labels | QC | [references/segmentation-qc.md](references/segmentation-qc.md) |

If the request is better served elsewhere, say so and route it:

- Clinical imaging, DICOM, radiology and whole-slide pathology go to `biomedical-imaging-pathology`.
- MRI, EEG, MEG, diffusion and brain calcium imaging go to `neuroimaging-analysis`; datasets organised in BIDS go to `bids-neuroimaging`.
- Multiplexed IMC data go to `imaging-mass-cytometry`.
- Cell images inside a spatial transcriptomics experiment (nuclei for transcript assignment, tissue alignment) go to `spatial-transcriptomics`.
- Screening published figures for duplicated or manipulated panels is not measurement and goes to `research-integrity-forensics`.

## Before choosing a method

1. Write down the acquisition unit: plate, well, field, z, channel, time point, pixel size and
   z step in physical units, bit depth, exposure, and the biological replicate. Segmentation
   settings depend on pixel size, and a count is only meaningful against a defined unit.
2. Keep the original pixel values. Work on a copy for display. Convert proprietary formats once
   with Bio-Formats (or bioio) and record the tool and version.
3. Decide the measurement before the method: a count, an area, a mean or integrated intensity,
   a ratio between channels, a track property. The measurement decides which errors matter.
   Intensity needs good boundaries and no saturation; a count tolerates a ragged boundary but not
   merges.
4. Pilot on a small set that spans controls, sparse and dense fields, dim images and edges. Fix
   the settings, then run the batch. Never tune settings per condition to make groups agree.
5. Segment, then QC, then measure. Save the label image next to the raw image, with the command,
   tool versions, model name and parameters, so a result can be rebuilt.

## What this skill will not do for you

- It does not declare a segmentation correct. A count or a model score is not proof.
- It does not pool cells as if independent. Inference runs on the biological replicate, with
  cells nested inside wells and wells inside replicates.
- It does not run a pretrained model or script of unknown origin; see the model notes in
  [references/formats-ome-zarr-bioimageio.md](references/formats-ome-zarr-bioimageio.md).
- It never connects to an image server the person has not named, and never reads credentials
  outside the named OMERO_* variables.

## Bundled helpers

All run offline and print JSON. Each states its pinned `uv run --with` line in its header.

- `scripts/classical_segment.py`: Gaussian, threshold, watershed baseline for one 2D image.
- `scripts/segmentation_qc.py`: `qc` screens a label image; `compare` scores it against manual labels.
- `scripts/selftest.py`: known-answer checks on invented images; run it after installing the pins.
- `scripts/omero_check_config.py`: validates named OMERO_* settings locally, contacting nothing.
- `scripts/nuclei_assay.py` and `assets/nuclei.cppipe`: the CellProfiler route.

## Related skills

`biomedical-imaging-pathology`, `neuroimaging-analysis`, `imaging-mass-cytometry`,
`spatial-transcriptomics`, `figure-qa` (publication panels), `statistical-modeling-bayes`
(nested designs), `ucsf-hpc` (GPU and cluster runs).

## Sources

See `LICENSE-UPSTREAM` and `PROVENANCE.md`. Cellpose, StarDist, scikit-image, TrackMate, btrack,
OME-NGFF and bioimage.io are described from their public documentation, in original wording.
