# Polars

Polars is a columnar DataFrame library with a multi-threaded engine and a lazy query planner. It
suits tables that are slow or too big in pandas, and pipelines of filter, join and group. Check it
is installed first; it is not part of a base Python. API names below are for current Polars 1.x.
Older releases differ in places (for example `groupby` was renamed `group_by`, and the streaming
option moved), so check `pl.__version__` and the release notes when a call is missing.

## Use expressions, not Python functions

```python
import polars as pl

out = (
    df.lazy()
      .filter(pl.col("depth") >= 10)
      .with_columns((pl.col("alt") / pl.col("depth")).alias("vaf"))
      .group_by("sample")
      .agg(
          pl.len().alias("n"),
          pl.col("vaf").mean().alias("mean_vaf"),
          pl.col("vaf").median().alias("median_vaf"),
      )
      .sort("sample")
      .collect()
)
```

- Expressions run in the multi-threaded engine. `map_elements` (a Python function per value) runs
  one value at a time at Python speed and is the usual reason a Polars script is slow; replace it
  with expressions, `when/then/otherwise`, or a join against a lookup table.
- `pl.when(cond).then(a).otherwise(b)` is the vectorised `if`.
- Window work: `pl.col("x").sum().over("group")` replaces a group-then-join.
- Strings: the `.str` namespace; dates: `.dt`; lists: `.list`.

## Lazy queries

- `pl.scan_csv(path)`, `pl.scan_parquet(path)` build a plan; nothing is read until `.collect()`.
  The planner pushes filters and column selections into the reader, so only needed rows and columns
  are loaded.
- `lazy_frame.explain()` prints the optimised plan. Look for the filter and the column list inside
  the scan line; if they are missing, something in the query blocked pushdown (often a
  `map_elements` or a `collect` too early).
- For results larger than memory try the streaming engine:
  `lf.collect(engine="streaming")` (older versions: `collect(streaming=True)`). Not every operation
  streams; a plan that cannot will fall back or raise, so test on the real size.
- Write results with `sink_parquet` or `write_parquet` instead of collecting a huge frame.
- Parquet beats CSV for repeated work: typed, compressed, and column-selective. Convert once:
  `pl.scan_csv(p).sink_parquet(q)`.

## Types and memory

- Pass `schema_overrides={"col": pl.Int32}` when reading, or cast with `.cast(pl.Float32)`.
- `pl.Categorical` or `pl.Enum([...])` for repeated strings; Enum has a fixed, ordered set and is
  the safer choice when the levels are known.
- `df.estimated_size("mb")` reports the frame's size.

## Threads

Polars sizes its pool at import time from `POLARS_MAX_THREADS` (set it in the environment before
`import polars`, or in the launching shell). Set it to 1 inside process workers that already run in
parallel. See parallel-and-threads.md.

## Moving data between libraries

- `df.to_pandas()` and `pl.from_pandas()` copy (and pandas needs pyarrow for some types). Convert
  once at the boundary, after the heavy reduction, not inside a loop.
- `series.to_numpy()` is zero-copy only for a single chunk with no nulls; otherwise it copies.
- Do not mix: do the join and group in Polars, hand the small result to plotting or modelling
  code.

## Check

Run the same query on a small input in pandas and Polars and compare:

```python
pd.testing.assert_frame_equal(polars_out.to_pandas().sort_values("sample").reset_index(drop=True),
                              pandas_out.sort_values("sample").reset_index(drop=True),
                              check_dtype=False)
```

Group order, null handling and the default for sample versus population statistics can differ
between libraries (for example standard deviation uses `ddof=1` in both by default, but check each
aggregate you use), so confirm the ones that matter. Quantiles are one such case: Polars
`quantile` defaults to `interpolation="nearest"` while pandas interpolates linearly, so for an
even group size they differ. Use `median()` for the median, or pass `interpolation="linear"` to
match pandas.
