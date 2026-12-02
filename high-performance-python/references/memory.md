# Memory

Memory problems come from the data being larger than needed (wide dtypes, repeated strings), from
copies (each pandas or NumPy step making a new frame), and from loading everything when only a
part is needed. First measure, then shrink, then stream.

## Measure

- `df.memory_usage(deep=True).sum()` counts string contents; without `deep=True` pandas counts
  only the pointers. `arr.nbytes` for arrays. `sys.getsizeof` is shallow and misleading for
  containers.
- Peak, not final: `tracemalloc` (quick) or `memray` / `scalene` (by line), see profiling.md. A
  pipeline that ends at 3 GB can peak at 9 GB inside a merge.
- Resident memory of the process: `/usr/bin/time -l python script.py` (macOS) or
  `/usr/bin/time -v python script.py` (Linux) prints the maximum resident set size.

## Shrink the data

1. **Read only needed columns and rows**: `usecols=`, `nrows=`, a Parquet column list, a Polars
   `scan_*` with `select` and `filter`.
2. **Downcast numbers** with a range check:
   `pd.to_numeric(s, downcast="integer")`, `downcast="float"` (float32 only if the analysis allows
   it; keep float64 for sums and means). Counts that fit in 0 to 65,535 fit in `uint16`.
3. **Categoricals for repeated strings**: `df["gene"] = df["gene"].astype("category")` stores each
   distinct value once with small integer codes. A column of 10 million rows with 20,000 distinct
   gene symbols falls from hundreds of megabytes to tens. Use `groupby(..., observed=True)`.
4. **Booleans and flags** as `bool`, not `int64` or the strings "yes" and "no".
5. **Dates** as `datetime64`, not strings.
6. **Sparse data** (mostly zeros, as in count matrices): `scipy.sparse` (CSR or CSC) instead of a
   dense array.

## Do not copy

- Chained pandas steps each make a new frame; assign back to the same name and let the old one
  be freed, or chain with `.pipe`. `del big; gc.collect()` after the last use.
- In NumPy, slices are views and fancy indexing copies. `np.shares_memory(a, b)` tells which.
- `df.copy()` only when you will modify a frame that others share.
- Build large tables from arrays, not from a list of Python objects or dicts: a list of a million
  small dicts costs hundreds of bytes per row.

## Stream it

```python
total = 0
for chunk in pd.read_csv(path, usecols=["sample", "value"], chunksize=500_000,
                          dtype={"sample": "category", "value": "float32"}):
    total += chunk["value"].sum()
```

- Keep running aggregates (sums, counts, min, max); do not keep the chunks. Means come from sum
  and count, not from averaging chunk means unless the chunks are equal sized.
- Categorical levels can differ between chunks; fix them up front with an explicit
  `CategoricalDtype(categories=[...])`.
- Polars lazy plans and Parquet row groups do this for you (polars.md).

## Memory-mapped arrays

```python
a = np.lib.format.open_memmap(path, mode="w+", dtype="float32", shape=(n, k))   # write once
b = np.load(path, mmap_mode="r")                                                  # read lazily
```

The operating system pages data in as it is touched, so a file larger than RAM can be read in
blocks (`b[i:i+block]`). Keep access sequential; random access across a huge file is slow. Memmap
also lets several processes share one read-only copy.

## Check

After shrinking, compare results with the original on a sample (`allclose` for floats, exact for
integers and categories) and confirm no value was clipped: for downcast integers check
`s.min()` and `s.max()` against the new type's range before casting.
`scripts/memory_demo.py` shows each step with the savings and the check.
