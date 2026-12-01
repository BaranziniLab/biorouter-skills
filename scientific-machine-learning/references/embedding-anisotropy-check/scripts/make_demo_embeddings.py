#!/usr/bin/env python3
"""Write invented paired embeddings to a folder, to try anisotropy_check.py without any real data.

  python make_demo_embeddings.py OUTDIR [--shared-offset 12.0]

It writes A.npy and B.npy (200 paired rows, 64 dimensions), plus trainA.npy and trainB.npy (a separate
population drawn the same way). Every row carries one large shared direction (the offset), so raw cosines
between unrelated rows are high, and a smaller pair-specific signal, so matched rows are only a little closer.
That is the shape that makes a raw cosine look reassuring when it is not. Needs numpy only.
"""
import argparse
import os

import numpy as np


def draw(rng, n, d, offset, signal):
    direction = np.zeros(d)
    direction[0] = 1.0
    item = rng.normal(size=(n, d))
    a = offset * direction + signal * item + rng.normal(size=(n, d))
    b = offset * direction + signal * item + rng.normal(size=(n, d))
    return a, b


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("outdir")
    ap.add_argument("--shared-offset", type=float, default=12.0, help="length of the shared direction (0 gives isotropic rows)")
    ap.add_argument("--signal", type=float, default=0.8, help="strength of the pair-specific signal")
    ap.add_argument("--seed", type=int, default=0)
    o = ap.parse_args()
    rng = np.random.default_rng(o.seed)
    os.makedirs(o.outdir, exist_ok=True)
    a, b = draw(rng, 200, 64, o.shared_offset, o.signal)
    ta, tb = draw(rng, 400, 64, o.shared_offset, o.signal)
    for name, x in (("A", a), ("B", b), ("trainA", ta), ("trainB", tb)):
        np.save(os.path.join(o.outdir, name + ".npy"), x)
    print(f"wrote A.npy, B.npy, trainA.npy and trainB.npy to {o.outdir}")


if __name__ == "__main__":
    main()
