"""Shrink an invented table: dtypes, categoricals, chunked reads and memmap, each checked.

Run: python3 -I memory_demo.py   (needs NumPy and pandas; writes only to a temporary folder)
"""
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd


def mb(df):
    return df.memory_usage(deep=True).sum() / 1e6


def main():
    rng = np.random.default_rng(0)
    n = 300_000
    genes = np.array([f"GENE{i}" for i in range(2_000)])
    df = pd.DataFrame({
        "gene": genes[rng.integers(0, genes.size, n)],
        "count": rng.integers(0, 60_000, n),
        "depth": rng.integers(1, 200, n),
        "flag": rng.integers(0, 2, n),
    })
    before = mb(df)

    small = df.astype({"gene": "category", "count": "uint16", "depth": "uint8", "flag": "bool"})
    after = mb(small)
    ok = (small["count"].to_numpy() == df["count"].to_numpy()).all() \
        and (small["gene"].astype(str).to_numpy() == df["gene"].to_numpy()).all() \
        and df["count"].max() <= np.iinfo("uint16").max and df["depth"].max() <= np.iinfo("uint8").max
    print(f"table: {before:.1f} MB -> {after:.1f} MB, values unchanged={ok}")

    with tempfile.TemporaryDirectory() as tmp:
        csv = Path(tmp) / "reads.csv"
        df.to_csv(csv, index=False)
        total = 0
        for chunk in pd.read_csv(csv, usecols=["count"], dtype={"count": "uint32"}, chunksize=50_000):
            total += int(chunk["count"].sum())
        chunked = total == int(df["count"].sum())
        print(f"chunked sum equals full sum: {chunked}")

        npy = Path(tmp) / "mat.npy"
        mat = np.lib.format.open_memmap(npy, mode="w+", dtype="float32", shape=(20_000, 50))
        mat[:] = rng.random((20_000, 50), dtype="float32")
        mat.flush()
        del mat
        view = np.load(npy, mmap_mode="r")
        block_sum = sum(float(view[i:i + 5_000].sum(dtype="float64")) for i in range(0, 20_000, 5_000))
        full_sum = float(np.load(npy).sum(dtype="float64"))
        mm = np.isclose(block_sum, full_sum, rtol=1e-9)
        print(f"memmap block sums equal full read: {mm}")
        del view

    good = ok and chunked and mm and after < before
    print("PASS" if good else "FAIL")
    raise SystemExit(0 if good else 1)


if __name__ == "__main__":
    main()
