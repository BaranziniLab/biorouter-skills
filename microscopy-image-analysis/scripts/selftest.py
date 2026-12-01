#!/usr/bin/env python3
"""Known-answer checks for classical_segment.py and segmentation_qc.py on invented images.

Every check can fail: wrong counts, a merge that is not reported, or a flag that
is not raised makes this exit non-zero.

  uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 \
    --with scikit-image==0.26.0 --with tifffile==2026.11.26 python -I scripts/selftest.py
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classical_segment as cs  # noqa: E402
import segmentation_qc as qc  # noqa: E402


def discs(shape, centres, radius):
    yy, xx = np.mgrid[: shape[0], : shape[1]]
    lab = np.zeros(shape, dtype=np.int32)
    for i, (cy, cx) in enumerate(centres, 1):
        lab[(yy - cy) ** 2 + (xx - cx) ** 2 <= radius**2] = i
    return lab


def main() -> int:
    failures = []

    def check(name, cond):
        print(("ok   " if cond else "FAIL ") + name)
        if not cond:
            failures.append(name)

    rng = np.random.default_rng(0)
    centres = [(30, 30), (30, 90), (90, 30), (90, 90), (60, 60)]
    truth = discs((120, 120), centres, 10)
    img = (truth > 0) * 3000.0 + 500.0 + rng.normal(0, 60, truth.shape)
    img = np.clip(img, 0, 65535).astype(np.uint16)

    labels, info = cs.segment(img, sigma=1.5, min_area=30)
    check("classical: five separate nuclei found", info["objects"] == 5)
    res = qc.compare_labels(labels, truth)
    check("classical: F1 at IoU 0.5 is 1.0", res["by_iou"]["0.5"]["f1"] == 1.0)

    # Two touching nuclei must be split by the watershed.
    touching = discs((80, 120), [(40, 40), (40, 62)], 12)
    timg = ((touching > 0) * 3000.0 + 500).astype(np.uint16)
    tl, tinfo = cs.segment(timg, sigma=1.0, min_area=30, min_distance=6)
    check("classical: touching pair split into two", tinfo["objects"] == 2)

    # compare: perfect, merged, split.
    perfect = qc.compare_labels(truth, truth)
    check("compare: identical labels give F1 1.0 at IoU 0.9", perfect["by_iou"]["0.9"]["f1"] == 1.0)
    check("compare: identical labels report no merge or split",
          perfect["merged_predictions"] == 0 and perfect["split_truth_objects"] == 0)
    merged = truth.copy()
    merged[merged == 2] = 1
    m = qc.compare_labels(merged, truth)
    check("compare: merged pair is reported as one merged prediction", m["merged_predictions"] == 1)
    check("compare: merged pair drops TP to 3 at IoU 0.5", m["by_iou"]["0.5"]["tp"] == 3)
    split = truth.copy()
    half = np.zeros_like(split, dtype=bool)
    half[:, :31] = True
    split[(truth == 1) & half] = 99
    s = qc.compare_labels(split, truth)
    check("compare: one nucleus cut in two is reported as a split", s["split_truth_objects"] == 1)

    # qc flags.
    clean = qc.qc_field(truth, img)
    check("qc: clean field raises no flags", clean["flags"] == [])
    edge = discs((120, 120), [(5, 60), (60, 5), (115, 60), (60, 115), (60, 60)], 10)
    check("qc: border contact is flagged", "many_objects_touch_border" in qc.qc_field(edge)["flags"])
    big = truth.copy()
    big[(np.arange(120)[:, None] > 100) & (np.arange(120)[None, :] < 118)] = 50
    check("qc: one very large object is flagged as a possible merge",
          "possible_merges_by_size" in qc.qc_field(big)["flags"])
    sat = img.copy()
    sat[truth == 1] = 65535
    check("qc: saturated pixels inside objects are flagged",
          "saturated_pixels_in_objects" in qc.qc_field(truth, sat)["flags"])
    s12 = img.copy()
    s12[truth > 0] = 4095
    r12 = qc.qc_field(truth, s12)
    check("qc: 12-bit ceiling is missed by the default but noted", "saturated_pixels_in_objects" not in r12["flags"]
          and "saturation_note" in r12["metrics"])
    check("qc: saturation_value 4095 flags 12-bit clipping",
          "saturated_pixels_in_objects" in qc.qc_field(truth, s12, saturation_value=4095)["flags"])
    check("qc: an empty field is flagged", "empty_or_low_count" in qc.qc_field(np.zeros((20, 20), int))["flags"])
    try:
        qc.as_labels(np.array([[0.5, 1.0]]), "x")
        check("qc: a float image is refused as labels", False)
    except ValueError:
        check("qc: a float image is refused as labels", True)

    import os, subprocess, sys
    here = os.path.dirname(os.path.abspath(__file__))
    cfg = os.path.join(here, "omero_check_config.py")
    base = {k: v for k, v in os.environ.items() if not k.startswith("OMERO_")}
    ok = subprocess.run([sys.executable, "-I", cfg, "--json"],
                        env={**base, "OMERO_HOST": "omero.example.org", "OMERO_SESSION_KEY": "x"},
                        capture_output=True).returncode
    bad = subprocess.run([sys.executable, "-I", cfg, "--json"],
                         env={**base, "OMERO_HOST": "omero.example.org", "OMERO_USER": "u"},
                         capture_output=True).returncode
    check("omero: documented host plus session key example is valid", ok == 0)
    check("omero: a user without a password is rejected", bad == 2)

    print("failures:", len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
