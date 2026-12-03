#!/usr/bin/env python3
"""Find transformed duplicate images or panels by feature matching with a geometric check.

For every pair, ORB keypoints are matched with a ratio test, then OpenCV's RANSAC fits a
homography and counts the matches that agree with it (inliers). The second image is also
matched as its horizontal mirror. Text-like regions (panel letters, axis labels, scale-bar
captions on a flat background) are masked out first, so glyphs that two figures share never
count as a match. Rotation, scale, crop and brightness change are tolerated.

  uv run --with opencv-python-headless==4.10.0.84 --with pillow --with numpy \
      python3 -I image_dup_orb.py panels/*.png --tsv orb_pairs.tsv --mask-report masks/

Only flagged pairs are printed; every pair goes to the TSV. Limits: at most --max-images
images (default 40), each at most 50 million pixels and downscaled to --max-dim.

Known limits. Text drawn over a textured background, and a lone panel letter, are not masked automatically; give them with --mask-box. The mask looks for thin
strokes on a flat background; check the mask pictures with --mask-report. A match is a
reason to compare the two images and the original files. It is not a finding. Panels from
one blot, or a disclosed reuse of a loading control, will match.
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _image_safe as isafe  # noqa: E402


def need_cv2():
    try:
        import cv2  # type: ignore
        return cv2
    except ImportError:
        sys.stderr.write("OpenCV is required. Run the script with:\n"
                         "  uv run --with opencv-python-headless==4.10.0.84 --with pillow --with numpy python3 -I <script> ...\n")
        raise SystemExit(2)


def text_mask(gray, tile=16, min_thin_px=3, thin_share=0.7, stroke_px=9):
    """Boolean array, True over lines of thin strokes (up to stroke_px wide) that sit beside flat background.

    Ink is any pixel more than 60 grey levels from the local median. Ink that disappears under a
    morphological opening of stroke_px is thin. A tile is text-like when most of its ink is thin and
    at least three of its eight neighbours are flat. Text-like tiles must form a run at least four
    tiles wide and at most four tall, so a lone speck or the rim of a blob is not text.
    """
    cv2 = need_cv2()
    np = isafe.need_numpy()
    h, w = gray.shape
    k = min(41, (min(h, w) // 2) * 2 - 1)
    k = max(k, 3)
    bg = cv2.medianBlur(gray, k)
    binary = (np.abs(gray.astype(np.int16) - bg.astype(np.int16)) > 60).astype(np.uint8)
    opened = cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((stroke_px, stroke_px), np.uint8))
    thin = binary.astype(bool) & ~opened.astype(bool)
    th, tw = (h + tile - 1) // tile, (w + tile - 1) // tile

    def tiles(a, fill=0):
        pad = np.full((th * tile, tw * tile), fill, dtype=a.dtype)
        pad[:h, :w] = a
        return pad.reshape(th, tile, tw, tile).transpose(0, 2, 1, 3).reshape(th, tw, tile * tile)

    thin_t = tiles(thin).sum(axis=2)
    ink_t = tiles(binary.astype(bool)).sum(axis=2)
    rng_t = tiles(gray, 128)
    spread = rng_t.max(axis=2).astype(np.int16) - rng_t.min(axis=2).astype(np.int16)
    flat_tile = (ink_t <= 0.01 * tile * tile) & (spread <= 12)
    near_flat = cv2.filter2D(flat_tile.astype(np.float32), -1, np.ones((3, 3), np.float32),
                             borderType=cv2.BORDER_CONSTANT) - flat_tile
    cand = (thin_t >= min_thin_px) & (thin_t >= thin_share * np.maximum(ink_t, 1)) & (near_flat >= 3)
    joined = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((1, 3), np.uint8))
    n_lab, lab, stats, _ = cv2.connectedComponentsWithStats(joined, connectivity=8)
    lines = np.zeros(cand.shape, dtype=bool)
    for i in range(1, n_lab):
        x, y, bw, bh, area = stats[i]
        if bw >= 4 and bh <= 4 and area >= 0.4 * bw * bh:
            lines[lab == i] = True
    grown = cv2.dilate(lines.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    return np.repeat(np.repeat(grown, tile, axis=0), tile, axis=1)[:h, :w]


def features(gray, mask_text, nfeatures, mask_dir=None, name="", stroke_px=9, boxes=None):
    cv2 = need_cv2()
    np = isafe.need_numpy()
    keep = np.full(gray.shape, 255, np.uint8)
    masked = 0.0
    if mask_text:
        tm = text_mask(gray, stroke_px=stroke_px)
        keep[tm] = 0
        masked = float(tm.mean())
        if mask_dir:
            os.makedirs(mask_dir, exist_ok=True)
            vis = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            vis[tm] = (0, 0, 255)
            cv2.imwrite(os.path.join(mask_dir, os.path.splitext(os.path.basename(name))[0] + "_mask.png"), vis)
    for fx0, fy0, fx1, fy1 in boxes or []:
        keep[int(fy0 * gray.shape[0]):int(fy1 * gray.shape[0]), int(fx0 * gray.shape[1]):int(fx1 * gray.shape[1])] = 0
    orb = cv2.ORB_create(nfeatures=nfeatures)
    kp, des = orb.detectAndCompute(gray, keep)
    return kp, des, masked


def inliers(kp_a, des_a, kp_b, des_b, ratio, ransac_px):
    cv2 = need_cv2()
    np = isafe.need_numpy()
    if des_a is None or des_b is None or len(des_a) < 8 or len(des_b) < 8:
        return 0, 0
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    good = []
    for pair in bf.knnMatch(des_a, des_b, k=2):
        if len(pair) == 2 and pair[0].distance < ratio * pair[1].distance:
            good.append(pair[0])
    if len(good) < 8:
        return len(good), 0
    src = np.float32([kp_a[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
    dst = np.float32([kp_b[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
    H, m = cv2.findHomography(src, dst, cv2.RANSAC, ransac_px)
    if H is None or m is None:
        return len(good), 0
    return len(good), int(m.sum())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("images", nargs="+")
    ap.add_argument("--strong", type=int, default=25, help="flag pairs with at least this many RANSAC inliers (default 25)")
    ap.add_argument("--max-features", type=int, default=1000)
    ap.add_argument("--ratio", type=float, default=0.75)
    ap.add_argument("--ransac-px", type=float, default=5.0)
    ap.add_argument("--max-dim", type=int, default=1024)
    ap.add_argument("--max-images", type=int, default=40)
    ap.add_argument("--stroke-px", type=int, default=9, help="widest text stroke to mask, in pixels after downscaling (default 9)")
    ap.add_argument("--mask-box", action="append", default=[], metavar="X0,Y0,X1,Y1",
                    help="also mask a box given as fractions of the image (0 to 1), for example a panel letter drawn over the picture; repeatable")
    ap.add_argument("--no-text-mask", action="store_true", help="do not mask text-like regions")
    ap.add_argument("--no-mirror", action="store_true")
    ap.add_argument("--mask-report", help="folder for pictures of what was masked")
    ap.add_argument("--tsv", help="write every pair to this file")
    a = ap.parse_args(argv)
    cv2 = need_cv2()
    boxes = []
    for b in a.mask_box:
        try:
            v = tuple(float(x) for x in b.split(","))
            assert len(v) == 4 and all(0.0 <= x <= 1.0 for x in v) and v[0] < v[2] and v[1] < v[3]
        except (ValueError, AssertionError):
            ap.error("--mask-box needs X0,Y0,X1,Y1 as fractions with X0 < X1 and Y0 < Y1")
        boxes.append(v)
    paths = [p for p in a.images if os.path.isfile(p)]
    if len(paths) < 2:
        print("need at least two image files", file=sys.stderr)
        return 2
    if len(paths) > a.max_images:
        print(f"{len(paths)} images is more than --max-images {a.max_images}; split the set", file=sys.stderr)
        return 2
    feats, skipped = [], []
    for p in paths:
        try:
            g = isafe.load_gray(p, a.max_dim)
        except (isafe.ImageLimit, OSError, ValueError) as e:
            skipped.append((p, str(e)))
            continue
        kp, des, mfrac = features(g, not a.no_text_mask, a.max_features, a.mask_report, p, a.stroke_px, boxes)
        kpm, desm, _ = features(cv2.flip(g, 1), not a.no_text_mask, a.max_features, None, "", a.stroke_px, [(1 - b[2], b[1], 1 - b[0], b[3]) for b in boxes])
        feats.append((p, kp, des, kpm, desm, mfrac))
        print(f"  {os.path.basename(p)}: {0 if des is None else len(des)} keypoints, {mfrac:.1%} masked as text")
    rows, flagged = [], 0
    for i in range(len(feats)):
        for j in range(i + 1, len(feats)):
            pa, kpa, da = feats[i][0], feats[i][1], feats[i][2]
            pb = feats[j][0]
            g_same, in_same = inliers(kpa, da, feats[j][1], feats[j][2], a.ratio, a.ransac_px)
            g_mir, in_mir = (0, 0) if a.no_mirror else inliers(kpa, da, feats[j][3], feats[j][4], a.ratio, a.ransac_px)
            best, orient, good = (in_mir, "mirror", g_mir) if in_mir > in_same else (in_same, "same", g_same)
            rows.append((pa, pb, good, best, orient))
            if best >= a.strong:
                flagged += 1
                print(f"MATCH  {os.path.basename(pa)}  {os.path.basename(pb)}  inliers {best} of {good} ratio-test matches ({orient})")
    for p, why in skipped:
        print(f"skipped {p}: {why}")
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as fh:
            fh.write("a\tb\tratio_matches\tinliers\torientation\n")
            for r in rows:
                fh.write("\t".join(str(x) for x in r) + "\n")
    print(f"{len(feats)} images, {len(rows)} pairs, {flagged} with at least {a.strong} inliers"
          + (f"; full table in {a.tsv}" if a.tsv else ""))
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
