#!/usr/bin/env python3
"""Optional: compare the colour channels an image shows with the channels the person says it should show.

The person sets the expectation; nothing here assumes which stain is which colour. An
expectation is NAME=CHANNELS, matched against the file name (case-insensitive), where
CHANNELS is any of r, g, b joined together: --expect dapi=b --expect merge=bg.
A channel counts as present when its 99th percentile is at least --min-signal and at
least --relative of the strongest channel's 99th percentile.

  uv run --with pillow --with numpy python3 -I channel_check.py cells/*.png --expect dapi=b --expect merge=bg

Prints only images whose observed channels differ from the expectation. Needs the original
colour image: a grayscale or colour-mapped export carries no channel information.
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _image_safe as isafe  # noqa: E402


def observed(path, min_signal, relative):
    np = isafe.need_numpy()
    img = isafe.open_checked(path).convert("RGB")
    arr = np.asarray(img, dtype=np.uint8)
    p99 = [float(np.percentile(arr[:, :, c], 99)) for c in range(3)]
    top = max(p99)
    if top < min_signal:
        return "", p99
    return "".join(n for n, v in zip("rgb", p99) if v >= min_signal and v >= relative * top), p99


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("images", nargs="+")
    ap.add_argument("--expect", action="append", default=[], metavar="NAME=CHANNELS")
    ap.add_argument("--min-signal", type=float, default=40.0)
    ap.add_argument("--relative", type=float, default=0.25)
    ap.add_argument("--max-images", type=int, default=400)
    a = ap.parse_args(argv)
    exp = []
    for e in a.expect:
        if "=" not in e:
            ap.error("--expect needs NAME=CHANNELS")
        k, v = e.split("=", 1)
        if not set(v.lower()) <= set("rgb") or not v:
            ap.error("CHANNELS must be made of r, g and b")
        exp.append((k.lower(), "".join(sorted(v.lower()))))
    if not exp:
        ap.error("give at least one --expect; this script does not guess which stain is which colour")
    paths = [p for p in a.images if os.path.isfile(p)][: a.max_images]
    bad = 0
    for p in paths:
        want = next((v for k, v in exp if k in os.path.basename(p).lower()), None)
        if want is None:
            continue
        try:
            got, p99 = observed(p, a.min_signal, a.relative)
        except (isafe.ImageLimit, OSError, ValueError) as e:
            print(f"skipped {p}: {e}")
            continue
        if "".join(sorted(got)) != want:
            bad += 1
            print(f"DIFFERS  {os.path.basename(p)}: expected {want}, observed {''.join(sorted(got)) or 'none'} (99th percentiles r,g,b = {p99[0]:.0f}, {p99[1]:.0f}, {p99[2]:.0f})")
    print(f"{len(paths)} images checked, {bad} differ from the stated expectation")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
