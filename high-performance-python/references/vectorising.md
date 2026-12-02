# Vectorising NumPy and pandas code

Vectorising means the loop runs inside compiled code over whole arrays. Typical gain is 10 to
200 times for arithmetic loops. It does not help when each step depends on the previous result
(use Numba, see numba.md) or when the arrays would not fit in memory (see memory.md).

## NumPy patterns

**Replace a double loop with broadcasting.**

```python
# slow: n*m Python iterations
for i in range(n):
    for j in range(m):
        d[i, j] = np.sqrt(((a[i] - b[j]) ** 2).sum())

# fast: shape (n, 1, k) minus (1, m, k) gives (n, m, k)
d = np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(axis=2))
```

Broadcasting builds an (n, m, k) temporary. If that is too large, process `a` in blocks of rows, or
use the expansion `|a|^2 + |b|^2 - 2 a.b` with a matrix product (`a @ b.T`), which uses BLAS and no
big temporary. Clip tiny negatives to zero before the square root, because rounding can produce
`-1e-16`.

**Grouped sums and counts.** Use `np.bincount(codes, weights=values, minlength=n_groups)` where
`codes` are integer group labels. It is much faster than a loop and faster than `np.add.at`.
For sorted keys, `np.add.reduceat` works on slices.

**Conditionals.** `np.where(cond, x, y)` and boolean masks replace `if` inside a loop.
`np.select` handles several conditions.

**Avoid temporaries and copies.**

- Use in-place operators and `out=`: `np.multiply(a, b, out=a)`.
- Slicing gives a view (no copy); fancy indexing and boolean masks copy.
- `np.ascontiguousarray` once, before a loop that needs contiguous rows, is cheaper than a
  strided access every pass.
- Preallocate (`np.empty(n)`) and fill; never grow with `np.append` in a loop, which copies every
  time.

**Reductions on one axis** (`axis=`) beat Python loops over rows. `np.einsum` and `np.matmul`
cover many contractions; `optimize=True` in `einsum` picks a better order for three or more
operands.

## pandas patterns

| Slow | Faster |
|---|---|
| `for _, row in df.iterrows()` | column arithmetic: `df["a"] * df["b"]` |
| `df.apply(f, axis=1)` | vectorised expressions, `np.where`, `np.select`, or `Series.map` with a dict |
| `df["s"].apply(lambda x: x.lower())` | `df["s"].str.lower()` |
| growing a DataFrame with `concat` in a loop | collect pieces in a list, `pd.concat(list)` once |
| `df[df.a > 0]["b"] = 1` (chained assignment) | `df.loc[df.a > 0, "b"] = 1` |
| `groupby(...).apply(f)` with a Python function | built-in aggregations (`sum`, `mean`, `agg` with named aggregations) or `transform` |
| string keys repeated millions of times | `astype("category")`, see memory.md |
| repeated `df.loc[i, "x"]` scalar reads in a loop | pull the column to NumPy once: `x = df["x"].to_numpy()` |

Other pandas points:

- Read only what you need: `usecols=`, `dtype=`, and `nrows=` while developing. For large CSVs,
  `engine="pyarrow"` is often faster.
- `df.merge` on a sorted or categorical key is faster than on strings; set the key dtype first.
- `groupby(..., observed=True)` on categorical keys avoids building empty groups.
- `eval` and `query` rarely beat plain vectorised code and add risk with untrusted strings; do not
  pass user text into them.
- If a pandas pipeline is still too slow or too large after the above, move the heavy step to
  Polars (polars.md) and convert the small result back.

## Check before and after

```python
np.testing.assert_allclose(fast, slow, rtol=1e-9)
pd.testing.assert_frame_equal(fast_df, slow_df, check_dtype=False)
```

Compare on a small input where the slow version finishes, then time on the full input with the fast
version only.
