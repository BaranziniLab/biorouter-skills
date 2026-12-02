# Segmentation QC and measurement validity

Written for Biorouter in original wording, with the helper `scripts/segmentation_qc.py`. The
helper's flags are screening cues that tell you where to look. They never replace looking.

## Step 1: look at overlays, on a planned sample

- Draw label outlines (not filled masks) over the raw image at a display contrast that shows the
  dimmest real objects. A filled mask hides the pixels you need to judge.
- Sample so the review can find the failure: controls and treated, sparse and dense fields,
  dim and bright images, plate edges and centres, early and late batches, and the fields the
  helper flags. Do not review only the cleanest fields.
- Look for five error types: missed objects, false objects (debris, out-of-focus haze),
  merges, splits, and wrong boundaries (too tight or too loose). Note which dominates; each
  harms a different measurement.
- If someone else's conclusion rests on the segmentation, have the reviewer blind to condition.

## Step 2: screen every field with the helper

```bash
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scikit-image==0.26.0 \
  --with tifffile==2026.11.26 python -I scripts/segmentation_qc.py qc labels.tif --image raw.tif
```

It reports the object count, size spread, objects touching the border, and, with the raw image,
saturation and background. Flags:

| Flag | Meaning | Check |
|---|---|---|
| `empty_or_low_count` | no or few objects | blank field, failed focus, or a missed stain; look at the raw image |
| `many_objects_touch_border` | a large share of objects are cut by the edge | edge objects are truncated: exclude them from size and shape, and decide the policy before the run |
| `possible_merges_by_size` | objects much larger than the field median | merged nuclei, or real large cells; confirm in the overlay |
| `possible_fragments_by_size` | objects much smaller than the median | over-splitting, debris or apoptotic bodies |
| `low_solidity_objects` | concave or ragged shapes | often a merged pair |
| `saturated_pixels_in_objects` | pixels at the saturation value inside objects | intensity there is clipped and unusable. The default value is the dtype maximum (65535 for uint16), which is not the detector ceiling for a 12-bit camera stored as uint16 (4095); pass `--saturation-value` with the camera's real ceiling |
| `few_objects_size_cues_unreliable` | under five objects | the median is not a baseline; do not read size flags |

The size cues use the field's own median, so a field where most objects are merged looks normal
to them. Compare medians across fields too: a field whose median area is far from the batch is a
reason to look. Defaults (`--merge-factor 2.5`, `--fragment-factor 0.25`, `--low-solidity 0.85`,
`--max-border-fraction 0.3`) are starting values; set your own from the pilot and write them down.

## Step 3: score against manual labels

For any claim that a method works on your images, annotate a few dozen representative objects
or crops by hand (more for heterogeneous data), keep them out of any tuning, and score:

```bash
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scikit-image==0.26.0 \
  --with tifffile==2026.11.26 python -I scripts/segmentation_qc.py compare predicted.tif manual.tif
```

An object matches when its intersection over union (IoU) with a manual object is above the
threshold (strictly above, so a match is one to one). The output gives, at each threshold, true
positives, false positives, false negatives, precision, recall, F1 and the average-precision
style score TP / (TP + FP + FN), plus the number of predictions that merge two or more manual
objects and the number of manual objects that were split.

How to read it:

- IoU 0.5 asks whether the object was found; 0.75 and above ask whether its boundary is right.
  Counting needs the first, shape and intensity measurement need the second.
- A high recall with low precision means false objects; the reverse means misses. Merges and
  splits show up directly in the two extra counts.
- Annotators disagree. Two people annotating the same crops give an upper bound on achievable
  agreement; report it if the method is being compared with people.
- Scores from one cell type or stain do not carry to another. Re-score when the sample or the
  acquisition changes.

## Step 4: is the measurement valid?

A correct segmentation can still give a wrong number.

- **Counts.** Define the unit (per field, per well, per area) and the policy for border objects.
  Counts across fields of different area or different density need the same rules. A cell count
  from nuclei is a nuclei count: multinucleate and mitotic cells break it.
- **Area and shape.** Convert pixels to micrometres with the real pixel size. Boundary choice
  moves area a lot for small objects; a one-pixel change in radius on a ten-pixel nucleus is a
  large change in area. Compare only images segmented the same way at the same scale.
- **Intensity.** Mean intensity depends on where the boundary falls, because edge pixels are
  dimmer. Integrated intensity depends on both boundary and area. Both need: no saturation,
  background subtraction or a stated reason for none, flat-field correction where illumination
  is uneven, and the same exposure, gain and bit depth across the compared images. Normalised
  display copies are never the measurement source.
- **Ratios between channels.** Check bleed-through and registration between channels; a
  few-pixel shift changes per-cell ratios.
- **Bleaching and drift.** In time series, a falling intensity may be bleaching, not biology.
- **Selection by the model.** If a threshold drops dim objects, the surviving population is
  biased toward bright ones, and treatments that dim cells look like they killed them.
- **Batch effects.** Plate position, staining batch and acquisition date can differ more than
  the treatment. Include controls on every plate and look at them first.

## Step 5: report what was done

State the tool and version, model name, parameters, normalisation, the QC thresholds, how many
fields were reviewed and how, the match score on manual labels with the number of objects it
rests on, border and exclusion rules, and the unit of analysis. Statistics use the biological
replicate as the unit; cells within a well or a plate are not independent observations (use a
nested or mixed model, see `statistical-modeling-bayes`).
