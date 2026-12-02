# The images track

Images in a paper (blots, micrographs, flow plots, tissue sections, animal photographs) can share pixels that independent experiments cannot share. The track compares pixels and records what matched. It does not say why. "Panel X and panel Y share region R after transformation T" is a finding. "This image was manipulated" is not.

## Look at what independent images do not share

Read the background noise, not the structure. Two exposures of one blot have different gel grain, dust and edge artefacts, even when the bands look alike. In a micrograph look at out-of-focus debris and the edges of the field. A match in those is far stronger than a match in a band shape or a cell outline.

## The checks

1. **Within-figure duplicates.** Compare every pair of panels in one figure.
2. **Cross-figure duplicates.** The same across figures. A loading control that appears in two figures is the usual case.
3. **Transformed reuse.** Flip (horizontal or vertical), rotation, scale, crop, and uniform brightness or contrast change.
4. **Local edits within a panel.** Band edges that are unnaturally sharp against their background, a background gradient that breaks at a boundary, a region whose noise differs from its neighbours, local brightening that erases nearby signal.
5. **Label and channel consistency** within a fluorescence panel (optional, below).

## Steps

Split first. Comparing whole figures almost never finds panel reuse.

```
uv run --with pillow --with numpy python3 -I scripts/panel_split.py figure.png panels/
uv run --with pillow --with numpy python3 -I scripts/image_dup.py panels/*.png --tsv results/hash_pairs.tsv
uv run --with opencv-python-headless==4.10.0.84 --with pillow --with numpy \
    python3 -I scripts/image_dup_orb.py panels/*.png --tsv results/orb_pairs.tsv --mask-report results/masks/
```

- `image_dup.py` prints only pairs whose 16x16 difference hash is closer than 16 of 256 bits, also against a mirrored copy, and writes every pair to the TSV. Use it first: it finds untransformed copies.
- `image_dup_orb.py` finds transformed copies. It matches ORB keypoints (with the mirrored image too), fits a homography with RANSAC and counts the inliers, so matches must agree on one geometric transformation. A pair with at least 25 inliers is printed. Text-like regions (panel letters, axis labels, caption text on a flat background) are masked first, so glyphs two figures share do not count. Look at `--mask-report` pictures to see what was masked. Text over a textured background and a lone panel letter are not found automatically: give them with `--mask-box`.
- Both refuse more than 80 and 40 images respectively, and any image over 50 million pixels. Split a large set into groups that you expect to share content.
- Panels with little texture (dark fluorescence fields, white backgrounds) give few keypoints and weak signal. Say so in the finding, and do not read a quiet result as clear.

Optional: `channel_check.py` compares the colour channels an image holds with the channels the person says it should hold (`--expect dapi=b --expect merge=bg`). It needs the original colour file and the person's expectations. It never guesses which stain is which colour.

## When a script flags a pair

Open both images next to each other. Confirm the matching region by eye, mark its box in each image in pixel coordinates, and note the transformation. Then try the benign readings in the next section. Only a pair that survives that goes into a finding.

## Benign readings, and what they do not change

- **Disclosed reuse.** The same loading control in two figures, with a statement in the legend or methods, is not a problem. The finding is "reused and not disclosed", and at Level 1 only.
- **One blot, cut for two panels.** Two panels from one membrane that are described as such. Look at the legend.
- **Shared furniture.** A logo, a scale bar, a template inset. The text mask handles most of it.
- **Compression.** A heavily compressed JPEG shows block boundaries that can look like a splice. If the artefact follows the 8-pixel block grid rather than an object, say so and keep the level at 1.
- **Uniform edits.** Cropping, a uniform brightness or contrast change, or colour mapping applied to a whole image is not a finding. A finding is an edit applied to one region, or one that hides a band or an object.
- **Rebuilt figures.** A figure redrawn from the same file shares pixels legitimately.

Do not mark every reuse of a control as a high level. Name a mechanism by which it matters, or keep it at Level 1.

## Recording

One file per finding in `findings/images/`, from `templates/finding_images.md`. Give the figure, panel and page, the box in each image, the source files, the script output row, the transformation (flip axis, rotation, scale, crop, brightness), the closest benign reading and why it does or does not fit, and the raw data that would settle it (the uncropped originals with acquisition metadata). If a full pass over all panels found nothing, write `findings/images/_clean.md` listing the panels, the scripts and settings, and what could not be examined (no originals, vector figures, low-texture panels). If the tools do not apply (a paper with only schematics and plots), write `_inapplicable.md` and say what you checked instead. The two files are not interchangeable: `_clean.md` says a check ran and found nothing, `_inapplicable.md` says it could not apply.

## What the track cannot see

Edits that survive only in the raw files, a region replaced from a different original at the same scale and noise, and a within-panel label swap when the colour image is not available. Say so in the report's "Not audited" section.
