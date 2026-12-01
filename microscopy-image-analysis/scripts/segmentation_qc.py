#!/usr/bin/env python3
"""Segmentation QC for label images: per-field screening and comparison to manual labels.

Subcommands
  qc       one label image (optionally with its intensity image): counts, size
           spread, border contact, shape cues for merges and fragments, and
           saturation. Flags are screening cues to direct a visual check, not a
           pass or fail verdict.
  compare  a predicted label image against a manually annotated one: matched
           objects at one or more IoU thresholds, precision, recall, F1, the
           average-precision style score TP/(TP+FP+FN), and merged or split
           objects.

Inputs are .tif, .tiff or .npy integer label images (0 is background). Both
2D and 3D labels work; for 3D, only the last two axes count as the border.

Run with pinned dependencies (Python 3.12):

  uv run --no-project --python 3.12 --with numpy==2.5.5 --with scikit-image==0.26.0 \
    --with tifffile==2026.11.26 python -I scripts/segmentation_qc.py qc labels.tif --image raw.tif
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np


def load_array(path: Path) -> np.ndarray:
    suffix = path.suffix.lower()
    if suffix == ".npy":
        return np.load(path, allow_pickle=False)
    if suffix in {".tif", ".tiff"}:
        import tifffile

        return tifffile.imread(path)
    raise ValueError(f"unsupported input type {suffix!r}; use .tif, .tiff or .npy")


def as_labels(arr: np.ndarray, name: str) -> np.ndarray:
    if arr.dtype.kind == "f":
        if not np.isfinite(arr).all() or not np.array_equal(arr, np.round(arr)):
            raise ValueError(f"{name} is a float image with non-integer values, not a label image")
    elif arr.dtype.kind not in "iub":
        raise ValueError(f"{name} has unsupported dtype {arr.dtype}")
    out = arr.astype(np.int64)
    if out.size and out.min() < 0:
        raise ValueError(f"{name} has negative labels")
    return out


def qc_field(
    labels: np.ndarray,
    image: np.ndarray | None = None,
    *,
    saturation_value: float | None = None,
    pixel_size: float | None = None,
    min_count: int = 1,
    max_border_fraction: float = 0.3,
    merge_factor: float = 2.5,
    fragment_factor: float = 0.25,
    low_solidity: float = 0.85,
) -> dict:
    from skimage.measure import regionprops_table

    ids = np.unique(labels)
    ids = ids[ids > 0]
    n = int(ids.size)
    flags: list[str] = []
    metrics: dict = {"objects": n, "shape": list(labels.shape)}
    if n < min_count:
        flags.append("empty_or_low_count")
    if pixel_size is not None and labels.ndim != 2:
        raise ValueError("--pixel-size is only supported for 2D labels")

    if n:
        props = regionprops_table(labels, properties=("label", "area", "bbox", "solidity"))
        area = props["area"].astype(float)
        nd = labels.ndim
        mins = np.stack([props[f"bbox-{i}"] for i in range(nd)], axis=1)
        maxs = np.stack([props[f"bbox-{i + nd}"] for i in range(nd)], axis=1)
        lateral = range(nd - 2, nd)
        touch = np.zeros(n, dtype=bool)
        for ax in lateral:
            touch |= (mins[:, ax] == 0) | (maxs[:, ax] == labels.shape[ax])
        med = float(np.median(area))
        mad = float(np.median(np.abs(area - med)))
        metrics.update(
            area_median_px=med,
            area_mad_px=mad,
            area_min_px=float(area.min()),
            area_max_px=float(area.max()),
            border_touching=int(touch.sum()),
            border_fraction=float(touch.mean()),
        )
        if pixel_size is not None:
            metrics["area_median_um2"] = med * pixel_size**2
        if touch.mean() > max_border_fraction:
            flags.append("many_objects_touch_border")
        if n < 5:
            flags.append("few_objects_size_cues_unreliable")
        else:
            big = int((area > merge_factor * med).sum())
            small = int((area < fragment_factor * med).sum())
            lowsol = int((props["solidity"] < low_solidity).sum())
            metrics.update(possible_merges_by_size=big, possible_fragments_by_size=small, low_solidity_objects=lowsol)
            if big:
                flags.append("possible_merges_by_size")
            if small:
                flags.append("possible_fragments_by_size")
            if lowsol:
                flags.append("low_solidity_objects")

    if image is not None:
        if image.shape != labels.shape:
            raise ValueError(f"image shape {image.shape} does not match labels {labels.shape}")
        args_default = saturation_value is None
        if saturation_value is None:
            if image.dtype.kind in "ui":
                saturation_value = float(np.iinfo(image.dtype).max)
            else:
                saturation_value = None
        fg = labels > 0
        metrics["background_median"] = float(np.median(image[~fg])) if (~fg).any() else None
        metrics["foreground_median"] = float(np.median(image[fg])) if fg.any() else None
        if saturation_value is not None:
            sat = image >= saturation_value
            metrics["saturation_value"] = saturation_value
            metrics["saturated_fraction_image"] = float(sat.mean())
            if image.dtype.kind in "ui" and args_default and float(image.max()) < 0.5 * saturation_value:
                metrics["saturation_note"] = (
                    "saturation value is the dtype maximum but the image maximum is far below it; "
                    "if the detector has a lower ceiling (for example 4095 for 12-bit), pass --saturation-value")
            metrics["saturated_fraction_in_objects"] = float(sat[fg].mean()) if fg.any() else 0.0
            if sat[fg].any():
                flags.append("saturated_pixels_in_objects")
        else:
            metrics["saturation_note"] = "float image: pass --saturation-value to check saturation"
    return {"metrics": metrics, "flags": flags}


def _match(pairs_p, pairs_t, inter, area_p, area_t, thr):
    iou = inter / (area_p[pairs_p] + area_t[pairs_t] - inter)
    order = np.argsort(-iou, kind="stable")
    used_p: set[int] = set()
    used_t: set[int] = set()
    tp = 0
    for k in order:
        if iou[k] <= thr:
            break
        p, t = int(pairs_p[k]), int(pairs_t[k])
        if p in used_p or t in used_t:
            continue
        used_p.add(p)
        used_t.add(t)
        tp += 1
    return tp


def compare_labels(pred: np.ndarray, truth: np.ndarray, thresholds=(0.5, 0.75, 0.9)) -> dict:
    if pred.shape != truth.shape:
        raise ValueError(f"shape mismatch: predicted {pred.shape}, truth {truth.shape}")
    if not all(0 < t < 1 for t in thresholds):
        raise ValueError("IoU thresholds must be strictly between 0 and 1")
    p = pred.ravel()
    t = truth.ravel()
    npred = int(np.unique(p[p > 0]).size)
    ntruth = int(np.unique(t[t > 0]).size)
    area_p = np.bincount(p, minlength=int(p.max()) + 1 if p.size else 1).astype(float)
    area_t = np.bincount(t, minlength=int(t.max()) + 1 if t.size else 1).astype(float)
    both = (p > 0) & (t > 0)
    stride = int(t.max()) + 1
    code = p[both] * stride + t[both]
    uniq, counts = np.unique(code, return_counts=True)
    pairs_p = uniq // stride
    pairs_t = uniq % stride
    inter = counts.astype(float)

    result: dict = {"predicted_objects": npred, "truth_objects": ntruth, "by_iou": {}}
    for thr in thresholds:
        tp = _match(pairs_p, pairs_t, inter, area_p, area_t, thr) if len(inter) else 0
        fp = npred - tp
        fn = ntruth - tp
        prec = tp / npred if npred else None
        rec = tp / ntruth if ntruth else None
        f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else None
        ap = tp / (tp + fp + fn) if (tp + fp + fn) else None
        result["by_iou"][f"{thr:g}"] = {
            "tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec, "f1": f1, "ap": ap,
        }
    # A merge: one predicted object holds most of two or more truth objects.
    # A split: one truth object is mostly covered by two or more predicted objects.
    in_t = inter / area_t[pairs_t]
    in_p = inter / area_p[pairs_p]
    merged = {}
    split = {}
    for k in range(len(inter)):
        if in_t[k] >= 0.5:
            merged.setdefault(int(pairs_p[k]), set()).add(int(pairs_t[k]))
        if in_p[k] >= 0.5:
            split.setdefault(int(pairs_t[k]), set()).add(int(pairs_p[k]))
    result["merged_predictions"] = sum(1 for v in merged.values() if len(v) >= 2)
    result["split_truth_objects"] = sum(1 for v in split.values() if len(v) >= 2)
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("qc", help="screen one label image")
    q.add_argument("labels", type=Path)
    q.add_argument("--image", type=Path, help="matching intensity image (same shape)")
    q.add_argument("--saturation-value", type=float, help="detector ceiling; default is the dtype maximum")
    q.add_argument("--pixel-size", type=float, help="pixel size in micrometres (2D only), adds area in um2")
    q.add_argument("--min-count", type=int, default=1)
    q.add_argument("--max-border-fraction", type=float, default=0.3)
    q.add_argument("--merge-factor", type=float, default=2.5)
    q.add_argument("--fragment-factor", type=float, default=0.25)
    q.add_argument("--low-solidity", type=float, default=0.85)
    q.add_argument("--fail-on-flags", action="store_true", help="exit 1 when any flag is raised")
    c = sub.add_parser("compare", help="compare predicted labels with manual labels")
    c.add_argument("predicted", type=Path)
    c.add_argument("truth", type=Path)
    c.add_argument("--iou", type=float, nargs="+", default=[0.5, 0.75, 0.9])
    args = ap.parse_args(argv)
    try:
        if args.cmd == "qc":
            labels = as_labels(load_array(args.labels), "labels")
            image = load_array(args.image) if args.image else None
            out = qc_field(
                labels, image,
                saturation_value=args.saturation_value, pixel_size=args.pixel_size,
                min_count=args.min_count, max_border_fraction=args.max_border_fraction,
                merge_factor=args.merge_factor, fragment_factor=args.fragment_factor,
                low_solidity=args.low_solidity,
            )
            print(json.dumps(out, indent=2, sort_keys=True))
            return 1 if (args.fail_on_flags and out["flags"]) else 0
        pred = as_labels(load_array(args.predicted), "predicted")
        truth = as_labels(load_array(args.truth), "truth")
        print(json.dumps(compare_labels(pred, truth, tuple(args.iou)), indent=2, sort_keys=True))
        return 0
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
