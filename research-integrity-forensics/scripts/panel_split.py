#!/usr/bin/env python3
"""Split a multi-panel figure into panels along clean background gutters.

Run this before any duplicate search: whole-figure comparison rarely finds a reused panel.
Rows are split first, then columns inside each row, repeated to a depth limit. A gutter is
a run of rows or columns that are almost all background (near white, or near black with
--dark). Panels smaller than --min-panel are dropped.

  uv run --with pillow --with numpy python3 -I panel_split.py figure.png out_dir/

Limits: input at most 50 million pixels; at most 200 panels written per figure.
This does not split tiled micrographs without gutters, and it can merge or over-split
panels with a blank interior. Look at the written crops before relying on them.
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _image_safe as isafe  # noqa: E402

MAX_PANELS = 200


def runs(mask, min_len):
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            if j - i >= min_len:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


def blocks(arr, axis, bg, frac, min_gutter, min_panel):
    np = isafe.need_numpy()
    prof = bg(arr).mean(axis=1 - axis)  # axis 0: one value per row
    gaps = runs(prof >= frac, min_gutter)
    if not gaps:
        return [(0, arr.shape[axis])]
    out, last = [], 0
    for s, e in gaps:
        if s - last >= min_panel:
            out.append((last, s))
        last = e
    if arr.shape[axis] - last >= min_panel:
        out.append((last, arr.shape[axis]))
    return out or [(0, arr.shape[axis])]


def split(arr, dark=False, thresh=240, frac=0.98, min_gutter=18, min_panel=80, depth=4):
    np = isafe.need_numpy()
    bg = (lambda a: a <= (255 - thresh)) if dark else (lambda a: a >= thresh)
    found = []

    def rec(sub, y0, x0, d):
        if d >= depth or len(found) >= MAX_PANELS:
            found.append((y0, y0 + sub.shape[0], x0, x0 + sub.shape[1]))
            return
        rows = blocks(sub, 0, bg, frac, min_gutter, min_panel)
        for ya, yb in rows:
            strip = sub[ya:yb]
            cols = blocks(strip, 1, bg, frac, min_gutter, min_panel)
            if len(cols) == 1 and len(rows) == 1:
                found.append((y0 + ya, y0 + yb, x0, x0 + sub.shape[1]))
                continue
            for xa, xb in cols:
                cell = strip[:, xa:xb]
                if len(rows) == 1 and len(cols) == 1:
                    found.append((y0 + ya, y0 + yb, x0 + xa, x0 + xb))
                else:
                    rec(cell, y0 + ya, x0 + xa, d + 1)

    rec(arr, 0, 0, 0)
    return list(dict.fromkeys(found))[:MAX_PANELS]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("figure")
    ap.add_argument("out_dir")
    ap.add_argument("--dark", action="store_true", help="background is dark")
    ap.add_argument("--min-gutter", type=int, default=18)
    ap.add_argument("--min-panel", type=int, default=80)
    ap.add_argument("--depth", type=int, default=4)
    a = ap.parse_args(argv)
    try:
        img = isafe.open_checked(a.figure).convert("RGB")
    except isafe.ImageLimit as e:
        print(f"stopped by a safety limit: {e}", file=sys.stderr)
        return 2
    np = isafe.need_numpy()
    arr = np.asarray(img.convert("L"), dtype=np.uint8)
    boxes = split(arr, a.dark, min_gutter=a.min_gutter, min_panel=a.min_panel, depth=a.depth)
    os.makedirs(a.out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(a.figure))[0]
    print(f"{a.figure}: {img.size[0]}x{img.size[1]}, {len(boxes)} panels")
    for i, (y0, y1, x0, x1) in enumerate(boxes):
        name = f"{stem}_p{i:03d}_y{y0}-{y1}_x{x0}-{x1}.png"
        img.crop((x0, y0, x1, y1)).save(os.path.join(a.out_dir, name))
        print(f"  {name}  ({x1 - x0}x{y1 - y0})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
