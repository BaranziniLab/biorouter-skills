# Segmentation routes: Cellpose, StarDist, scikit-image

Written for Biorouter from the public documentation of each tool, in original wording. The
snippets show the shape of a call; check the installed version's own help before running, because
all three tools change their arguments between major versions. Run a recipe only on images the
person named, and write results to a new folder.

## Which one

| Situation | Start with | Why |
|---|---|---|
| Mixed cell types or stains, irregular shapes, cytoplasm as well as nuclei | Cellpose | Generalist pretrained models, works with or without a size hint, 2D and 3D |
| Round or convex nuclei at high density | StarDist | Predicts star-convex polygons, separates touching round nuclei well |
| Elongated, branched or very irregular cells | Cellpose, or a model trained on your data | Star-convex shapes do not describe them |
| A few well-separated bright nuclei, a quick check | scikit-image | Transparent, no GPU, no model weights |
| You need a second opinion on a deep model's count | scikit-image | A different failure mode exposes systematic errors |

None of them is validated for your images until you score it against manual labels
([segmentation-qc.md](segmentation-qc.md)). Fine-tuning on a few dozen annotated crops usually
beats choosing between pretrained models.

## Prepare the image

- Segment one channel at a time. For a nuclear stain use the nuclear channel; for whole cells use
  a membrane or cytoplasm channel, with the nuclear channel as the second input where the tool
  accepts one.
- Keep a float or original-integer copy. Convert to display 8-bit only for overlays.
- Know the pixel size. A model's typical object size is in pixels, so resample or set the
  diameter in pixels from the physical size, not by guess.
- Flat-field and background problems are fixed before segmentation, and the same correction is
  applied to every image in a comparison.
- Normalisation is part of the method. Per-image percentile normalisation (the default in several
  tools) is fine for segmentation, but intensities you later measure come from the raw image, not
  the normalised one.

## Cellpose

Cellpose (BSD-3-Clause) has two API generations. Version 4 uses a single generalist model
(Cellpose-SAM) and does not need a diameter; versions 3 and earlier use `models.Cellpose` with a
model type such as `nuclei`, `cyto2` or `cyto3`, an optional `diameter` and a `channels` list.
Check the installed version with `pip show cellpose` and read `help(models.CellposeModel.eval)`.

```python
# Cellpose 4 (shape of the call; confirm argument names for your version)
import tifffile
from cellpose import models

img = tifffile.imread("field_dapi.tif")            # 2D (Y, X), or (Z, Y, X) with do_3D
model = models.CellposeModel(gpu=True)             # gpu=False works, slowly
masks, flows, styles = model.eval(
    img,
    flow_threshold=0.4,        # raise to be stricter about shape, lower to keep more cells
    cellprob_threshold=0.0,    # raise to drop dim or doubtful objects, lower to find more
)
tifffile.imwrite("labels.tif", masks.astype("uint32"))   # 0 is background
```

```python
# Cellpose 3 and earlier
model = models.Cellpose(gpu=True, model_type="nuclei")
masks, flows, styles, diams = model.eval(img, diameter=30, channels=[0, 0])  # diameter in pixels; None estimates it
```

Practical notes:

- Tune on a handful of representative fields, not per condition. The two thresholds trade
  missed cells against false objects; change one at a time and look at overlays.
- Estimated diameters (version 3) vary between images; for a batch, fix one diameter after the
  pilot so objects are treated the same way everywhere.
- Large fields: tile or crop and check seams; objects cut by a tile edge are the common error.
- 3D: pass the stack with `do_3D=True` and the z axis, and give the anisotropy through
  `anisotropy` (z step divided by xy pixel size) in versions that take it. See
  [tracking-3d-timelapse.md](tracking-3d-timelapse.md).
- The command-line entry point (`python -m cellpose --dir ... --pretrained_model ...`) is
  convenient for batches; list its flags with `--help` first and save the exact command.
- Pretrained weights have their own terms and training data. Record the model name and version,
  and read the weights' licence before redistributing results made with a custom model.

## StarDist

StarDist (BSD-3-Clause) needs TensorFlow. Its pretrained 2D fluorescence model is
`2D_versatile_fluo`; `2D_versatile_he` targets H&E nuclei; a small 3D demo model exists for
volumes. Each pretrained model assumes a typical nuclear size and a stain type.

```python
import tifffile
from csbdeep.utils import normalize
from stardist.models import StarDist2D

img = tifffile.imread("field_dapi.tif")
model = StarDist2D.from_pretrained("2D_versatile_fluo")
labels, details = model.predict_instances(
    normalize(img, 1, 99.8),     # percentile normalisation, as the model was trained
    prob_thresh=None,            # None uses the thresholds stored with the model
    nms_thresh=None,
)
tifffile.imwrite("labels.tif", labels.astype("uint32"))
```

Practical notes:

- `prob_thresh` (object confidence) and `nms_thresh` (how much overlap is allowed between
  candidate shapes) are the two knobs. Run `model.optimize_thresholds(X_val, Y_val)` on a few
  annotated images to set them for your data rather than guessing.
- Per-image percentile normalisation changes what "bright" means between images. For a quantity
  that compares images, measure on the raw image afterwards.
- For fields too large for memory use `predict_instances_big` with a block size and overlap, and
  check objects at block seams.
- Shapes are star-convex. Elongated, concave or touching non-round cells will be mis-shaped;
  look for this in the overlay before trusting areas.
- Training your own model needs paired images and labels and a TensorFlow environment; plan the
  annotation effort first.

## scikit-image classical pipeline

`scripts/classical_segment.py` is a runnable baseline of the standard steps: Gaussian smoothing,
threshold, hole filling, distance-transform watershed, size filter.

```bash
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 \
  --with scikit-image==0.26.0 --with tifffile==2026.11.26 \
  python -I scripts/classical_segment.py field_dapi.tif labels.tif --sigma 1.5 --min-area 40
```

Notes on each step:

- **Smoothing** removes noise so a threshold does not shatter objects. Sigma near 1 to 2 pixels
  for typical nuclei; too much blur merges neighbours.
- **Threshold.** Otsu is computed per image, so two images with different bright backgrounds get
  different cut points. For a comparison across images pick a fixed value from the pilot, or a
  local or background-corrected threshold, and state it.
- **Watershed** splits touching convex objects using the distance transform. `min_distance` is
  the smallest believable gap between nuclear centres in pixels. Too small over-splits; too large
  leaves merges.
- **Size filter** drops debris. Set `min_area` from the smallest real nucleus, in pixels.
- Shading, uneven illumination and out-of-focus haze break a global threshold. Correct them
  first or move to a deep model.

Use `skimage.measure.regionprops_table(labels, intensity_image=raw, properties=(...))` to turn
labels into a table of areas, positions and intensities, measured on the raw image. Check the
installed version's documentation for the property names it offers.

## From labels to measurements

- Save the integer label image with the raw image's identifier and pixel size. A label image is
  the result; counts and tables are derived from it.
- Measure intensity on the raw (or flat-field-corrected) image, never on the normalised copy.
- Report per-field, per-well and per-replicate summaries separately, and analyse at the
  replicate level.
- Re-run [segmentation-qc.md](segmentation-qc.md) on the final labels.
