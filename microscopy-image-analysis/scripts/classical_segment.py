#!/usr/bin/env python3
"""Classical nuclear segmentation baseline for one 2D grayscale image.

Gaussian smoothing, a threshold (Otsu or a fixed value), hole filling, a
distance-transform watershed to split touching nuclei, a size filter and an
optional border exclusion. Writes an integer label image and a JSON record of
the parameters and library versions.

This is a transparent baseline and a cross-check for Cellpose or StarDist, not
a validated assay. Inspect overlays before trusting any count.

Run with pinned dependencies (Python 3.12):

  uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 \
    --with scikit-image==0.26.0 --with tifffile==2026.11.26 \
    python -I scripts/classical_segment.py IMAGE.tif labels.tif --sigma 1.5
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np


def load_image(path: Path) -> np.ndarray:
    suffix = path.suffix.lower()
    if suffix == ".npy":
        return np.load(path, allow_pickle=False)
    if suffix in {".tif", ".tiff"}:
        import tifffile

        return tifffile.imread(path)
    raise ValueError(f"unsupported input type {suffix!r}; use .tif, .tiff or .npy")


def segment(
    image: np.ndarray,
    *,
    sigma: float = 1.0,
    threshold: float | None = None,
    min_area: int = 30,
    min_distance: int = 5,
    exclude_border: bool = False,
) -> tuple[np.ndarray, dict]:
    """Return (labels, info). Labels are int32, 0 is background."""

    from scipy import ndimage as ndi
    from skimage import feature, filters, segmentation

    if image.ndim != 2:
        raise ValueError(f"expected one 2D plane, got shape {image.shape}")
    if image.dtype.kind not in "uif":
        raise ValueError(f"unsupported pixel type {image.dtype}")
    img = image.astype(np.float64)
    if not np.isfinite(img).all():
        raise ValueError("image contains NaN or infinite values")
    if img.max() == img.min():
        raise ValueError("image is constant; nothing to segment")

    smooth = filters.gaussian(img, sigma=sigma, preserve_range=True) if sigma > 0 else img
    thr = float(filters.threshold_otsu(smooth)) if threshold is None else float(threshold)
    mask = smooth > thr
    mask = ndi.binary_fill_holes(mask)

    distance = ndi.distance_transform_edt(mask)
    peaks = feature.peak_local_max(
        distance, min_distance=min_distance, labels=mask.astype(np.int32), exclude_border=False
    )
    markers = np.zeros(mask.shape, dtype=np.int32)
    if len(peaks):
        markers[tuple(peaks.T)] = np.arange(1, len(peaks) + 1, dtype=np.int32)
    else:
        markers, _ = ndi.label(mask)
    labels = segmentation.watershed(-distance, markers, mask=mask).astype(np.int32)

    removed_small = 0
    areas = np.bincount(labels.ravel())
    for lab in np.nonzero((areas > 0) & (areas < min_area))[0]:
        if lab == 0:
            continue
        labels[labels == lab] = 0
        removed_small += 1

    removed_border = 0
    if exclude_border:
        edge = np.unique(
            np.concatenate([labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]])
        )
        for lab in edge:
            if lab != 0:
                labels[labels == lab] = 0
                removed_border += 1

    labels, _, _ = segmentation.relabel_sequential(labels)
    info = {
        "threshold": thr,
        "threshold_method": "otsu" if threshold is None else "fixed",
        "objects": int(labels.max()),
        "removed_below_min_area": removed_small,
        "removed_touching_border": removed_border,
    }
    return labels.astype(np.int32), info


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("image", type=Path, help="2D grayscale .tif, .tiff or .npy")
    ap.add_argument("labels_out", type=Path, help="output label image (.tif or .npy); not overwritten")
    ap.add_argument("--sigma", type=float, default=1.0, help="Gaussian sigma in pixels (default 1.0, 0 disables)")
    ap.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="fixed threshold in raw pixel units; default is Otsu per image. Use a fixed value when comparing images.",
    )
    ap.add_argument("--min-area", type=int, default=30, help="drop objects smaller than this many pixels (default 30)")
    ap.add_argument("--min-distance", type=int, default=5, help="minimum pixels between split seeds (default 5)")
    ap.add_argument("--exclude-border", action="store_true", help="drop objects touching the image edge")
    args = ap.parse_args(argv)

    try:
        if args.labels_out.exists():
            raise ValueError(f"{args.labels_out} exists; choose a new path")
        suffix = args.labels_out.suffix.lower()
        if suffix not in {".tif", ".tiff", ".npy"}:
            raise ValueError("labels_out must end in .tif, .tiff or .npy")
        image = load_image(args.image)
        labels, info = segment(
            image,
            sigma=args.sigma,
            threshold=args.threshold,
            min_area=args.min_area,
            min_distance=args.min_distance,
            exclude_border=args.exclude_border,
        )
        if suffix == ".npy":
            np.save(args.labels_out, labels, allow_pickle=False)
        else:
            import tifffile

            tifffile.imwrite(args.labels_out, labels.astype(np.uint32))
        import scipy
        import skimage

        record = {
            "input": str(args.image),
            "input_sha256": sha256(args.image),
            "parameters": {
                "sigma": args.sigma,
                "threshold": args.threshold,
                "min_area": args.min_area,
                "min_distance": args.min_distance,
                "exclude_border": args.exclude_border,
            },
            "result": info,
            "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "scikit-image": skimage.__version__},
        }
        args.labels_out.with_suffix(args.labels_out.suffix + ".json").write_text(
            json.dumps(record, indent=2, sort_keys=True) + "\n"
        )
        print(json.dumps(record["result"], sort_keys=True))
        return 0
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
