# Tracking, 3D and time-lapse

Written for Biorouter from the public documentation of TrackMate, btrack, trackpy, Cellpose and
StarDist, in original wording. TrackMate is a Fiji plugin under its own licence; it is run as a
tool by the person, never vendored here.

## Time-lapse: segment, then link

Tracking has two separate steps and each has its own error. First detect or segment objects in
every frame, then link them across frames. A tracking error is usually a detection error in
disguise, so QC the per-frame segmentation first
([segmentation-qc.md](segmentation-qc.md)).

Before linking, write down:

- the frame interval in seconds and the pixel size in micrometres;
- the fastest believable displacement per frame (cell speed times interval), which sets the
  maximum linking distance;
- whether cells divide, die, enter or leave the field, which decides how gaps and splits are
  handled;
- how dense the field is. If the typical gap between cells is smaller than the typical
  displacement per frame, linking is ambiguous and the interval should be shorter or the result
  treated as unreliable.

### Choose a tracker

| Need | Tool | Notes |
|---|---|---|
| Interactive tracking with a GUI and visual review, spots or segmented objects | TrackMate (Fiji) | Detectors include thresholding, LoG and label-image import (so Cellpose or StarDist labels can feed it); linkers include a simple LAP and a Kalman option; exports spots, edges and tracks tables |
| Python, many cells, divisions and lineages | btrack | Bayesian tracker that takes segmentation or detections and a configuration; handles gaps and division hypotheses and can output lineage trees |
| Point-like particles (single molecules, vesicles) rather than whole cells | trackpy | Locates blob-like features and links them by nearest neighbour with memory for gaps |

Check each tool's own documentation for the current API and file formats; the notes above say
what each is for, not how its calls look today.

### Linking settings that matter

- **Maximum linking distance.** Too small breaks tracks at fast cells; too large links
  neighbours and swaps identities. Set it from the pilot's displacement distribution, not from
  a default.
- **Gap closing.** Allowing a missing frame or two bridges a detection drop but can bridge to
  the wrong cell in a crowd. Keep it short and report how many links used it.
- **Splits and merges.** Divisions are real splits; merges are usually segmentation errors
  (two cells touching). Prefer a tracker mode and a segmentation that do not invent merges.
- **Edge and field exits.** Tracks that start or end at the image edge are truncated, not short;
  keep them out of duration statistics or mark them.

### Validate tracks

- Pick a small subset of tracks (stratified by density and by region), and follow them by eye
  through the movie. Count identity swaps, premature endings and false links.
- Report the fraction of cells tracked for the whole movie, the track-length distribution, and
  the swap rate in the checked subset. A mean speed without these is not interpretable.
- Do not compare track properties between conditions imaged at different frame intervals or
  pixel sizes.
- Derived quantities come with caveats: speed from noisy centroids is biased high; mean squared
  displacement needs long, uninterrupted tracks; persistence depends on the interval.
- As elsewhere, statistics belong at the replicate level: tracks from one movie are not
  independent samples.

## 3D volumes

Check the voxel size before anything else. Confocal and light-sheet stacks are almost always
anisotropic (the z step is larger than the xy pixel), and treating voxels as cubes distorts
shapes, volumes and neighbour distances.

Two ways to segment a volume:

1. **Native 3D.** Cellpose accepts a stack with its 3D mode and the anisotropy (z step divided
   by xy pixel size); StarDist has a 3D model class that needs training or a suitable pretrained
   model. Best for dense tissue, at the cost of memory and time. Tile large volumes and check
   the seams in all three planes.
2. **Slice-wise 2D, then stitch.** Segment each plane in 2D and link objects across planes by
   overlap. Cheaper and often adequate for sparse nuclei, but object extents in z are rough and
   stitching errors split or merge cells.

Notes:

- Resample to isotropic voxels only after deciding the method; record the interpolation used,
  and keep measurements on the original sampling where possible.
- Report volume in cubic micrometres, never in voxels, and state the voxel size.
- Intensity falls off with depth in scattering tissue. Compare intensities only at matched
  depth ranges or after a stated correction.
- For overlays, view orthogonal slices and a few cells in 3D; a 2D maximum projection hides
  merges along z.
- Deconvolution or denoising changes pixel values. If applied, apply the same recipe to every
  image, and measure on the version the question requires.
- Memory: a stack of a few thousand pixels per side by hundreds of planes does not fit in
  memory. Use a chunked store ([formats-ome-zarr-bioimageio.md](formats-ome-zarr-bioimageio.md))
  and process by block with overlap.

## Time-lapse plus 3D

Four-dimensional data (time, z, y, x) multiply every cost. Reduce first: crop to the region
of interest, choose the channels you need, and subsample frames for the pilot. Run the 3D
segmentation per time point, link in 3D with the displacement limit scaled to physical units,
and QC a few time points at the start, middle and end, where bleaching and drift are worst.
Correct drift and photobleaching explicitly and say so; do not let a tracker absorb them.
