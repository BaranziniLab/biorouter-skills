#!/usr/bin/env python3
"""Find untransformed duplicate images or panels by perceptual hash.

Each image gets a 16x16 difference hash and average hash (256 bits each), and also the
hash of its horizontal mirror. Pairs closer than --strong bits on the difference hash are
printed. The full pair table goes to a TSV file, never to the screen.

  uv run --with pillow --with numpy python3 -I image_dup.py panels/*.png --tsv pairs.tsv

Limits: at most --max-images images (default 80); each at most 50 million pixels.
Blank or nearly uniform images are skipped and listed. A close hash is a reason to look at
the two images, not a finding. Shared logos, scale bars and loading controls hash close.
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _image_safe as isafe  # noqa: E402


def hashes(path):
    np = isafe.need_numpy()
    Image = isafe.need_pillow()
    img = isafe.open_checked(path).convert("L")
    d = np.asarray(img.resize((17, 16), Image.Resampling.LANCZOS), dtype=np.float32)
    a = np.asarray(img.resize((16, 16), Image.Resampling.LANCZOS), dtype=np.float32)
    std = float(np.asarray(img.resize((64, 64)), dtype=np.float32).std())
    dh = (d[:, :-1] > d[:, 1:]).flatten()
    ah = (a >= a.mean()).flatten()
    dh_m = (d[:, ::-1][:, :-1] > d[:, ::-1][:, 1:]).flatten()
    return dh, ah, dh_m, std


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("images", nargs="+")
    ap.add_argument("--strong", type=int, default=16, help="print pairs below this difference-hash distance (default 16 of 256)")
    ap.add_argument("--max-images", type=int, default=80)
    ap.add_argument("--min-std", type=float, default=4.0, help="skip images flatter than this (default 4)")
    ap.add_argument("--tsv", help="write every pair to this file")
    a = ap.parse_args(argv)
    np = isafe.need_numpy()
    paths = [p for p in a.images if os.path.isfile(p)]
    if len(paths) > a.max_images:
        print(f"{len(paths)} images is more than --max-images {a.max_images}; split the set", file=sys.stderr)
        return 2
    items, skipped = [], []
    for p in paths:
        try:
            dh, ah, dhm, std = hashes(p)
        except (isafe.ImageLimit, OSError, ValueError) as e:
            skipped.append((p, str(e)))
            continue
        if std < a.min_std:
            skipped.append((p, "nearly uniform image"))
            continue
        items.append((p, dh, ah, dhm))
    rows, flagged = [], 0
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            d = int(np.count_nonzero(items[i][1] != items[j][1]))
            dm = int(np.count_nonzero(items[i][1] != items[j][3]))
            ah = int(np.count_nonzero(items[i][2] != items[j][2]))
            best, orient = (dm, "mirror") if dm < d else (d, "same")
            rows.append((items[i][0], items[j][0], d, dm, ah, orient))
            if best < a.strong:
                flagged += 1
                print(f"CLOSE  {os.path.basename(items[i][0])}  {os.path.basename(items[j][0])}  dHash {best} ({orient}), aHash {ah}")
    for p, why in skipped:
        print(f"skipped {p}: {why}")
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as fh:
            fh.write("a\tb\tdhash\tdhash_mirror\tahash\tbest_orientation\n")
            for r in rows:
                fh.write("\t".join(str(x) for x in r) + "\n")
    print(f"{len(items)} images, {len(rows)} pairs, {flagged} closer than {a.strong} bits"
          + (f"; full table in {a.tsv}" if a.tsv else ""))
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
