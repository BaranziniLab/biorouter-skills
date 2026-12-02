#!/usr/bin/env python3
"""Tile slide images into one contact sheet. Needs Pillow.

  python3 -I contact_sheet.py page-1.png page-2.png ... out.png [--cols 4] [--width 1600]

Written for Biorouter. The last argument is the output file; it must not
already exist, and no input is changed. Exits 1 if an input cannot be read.
"""
import argparse
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("Pillow is required (python3 -m pip install pillow)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", help="slide images, then the output path")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--width", type=int, default=1600, help="sheet width in pixels")
    a = ap.parse_args()
    *inputs, out = a.files
    out = Path(out)
    if not inputs or out.exists():
        sys.exit("give at least one input, and an output path that does not exist yet")
    gap, cols = 12, max(1, a.cols)
    cell_w = (a.width - gap * (cols + 1)) // cols
    thumbs = []
    for i, f in enumerate(inputs, 1):
        try:
            im = Image.open(f).convert("RGB")
        except OSError as e:
            sys.exit(f"cannot read {f}: {e}")
        im.thumbnail((cell_w, cell_w * 2))
        ImageDraw.Draw(im).text((6, 4), str(i), fill=(200, 0, 0))
        thumbs.append(im)
    cell_h = max(t.height for t in thumbs)
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (a.width, gap + rows * (cell_h + gap)), "white")
    for n, t in enumerate(thumbs):
        r, c = divmod(n, cols)
        sheet.paste(t, (gap + c * (cell_w + gap), gap + r * (cell_h + gap)))
    sheet.save(out)
    print(f"wrote {out} ({len(thumbs)} slides, {cols} columns)")


if __name__ == "__main__":
    main()
