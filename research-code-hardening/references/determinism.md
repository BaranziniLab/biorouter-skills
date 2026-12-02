# Determinism

Part of `research-code-hardening`. "Reproducible" has levels. Decide which one the result needs, test that level, and write it down.

| Level | Meaning | Usually needs |
|---|---|---|
| Same process, same seed | Two calls in one session agree | A local generator, no global state |
| Same machine, new process | Two runs agree to the last bit | Pinned thread counts, sorted inputs, fixed hash seed |
| Same results to a tolerance on another machine | Agree within a derived bound | Seeds, a tolerance from the numerics, recorded versions |
| Same bits on another machine or library version | Rarely worth promising | A frozen generator and pinned libraries and hardware |

Most papers need the third level. Promise it, and say so.

## Random numbers

- **Python and numpy.** Use a local generator, `rng = np.random.default_rng(seed)`, and pass it to functions. Do not call `np.random.seed` or the module-level draws (`np.random.normal`): that is hidden global state, shared by everything in the process. For parallel work, spawn independent streams from one root, `children = np.random.SeedSequence(seed).spawn(n)`, one per task or replication, not `seed + i`. The `Generator` stream is allowed to change between numpy releases; the older `RandomState` stream is frozen. If a stored number must survive a numpy upgrade, record the numpy version, or save the draws.
- **Standard library.** `random.Random(seed)` is a local generator; `random.seed` is global.
- **R.** `set.seed(seed)` sets the stream for the current session only. The generator kinds are read with `RNGkind()`. R 3.6.0 changed the default `sample.kind` from `"Rounding"` to `"Rejection"`, so `sample()` after the same seed gives different draws in R 3.5 and R 3.6 or later; to reproduce an older result, call `RNGkind(sample.kind = "Rounding")` (it warns) or `set.seed(seed, sample.kind = "Rounding")`, and record the kinds with the seed. For parallel work, use `RNGkind("L'Ecuyer-CMRG")` with `parallel`, or the `future` framework with `future.seed = TRUE`; `set.seed` in the parent does not reach the worker processes.
- **Julia.** The default generator's stream can change between Julia versions. `StableRNGs.jl` (`StableRNG(seed)`) gives a stream that is stable across versions, which is what a test with pinned expected draws needs. Use a generator per task, not one shared across threads.
- **Machine learning loops.** A data loader with worker processes needs its own seeding (in PyTorch, a `generator` and a `worker_init_fn`). Shuffling, dropout and augmentation each draw from some generator; name which.
- **Record the seed in the output**, in the file or its metadata, not only in a comment.

## Threads and floating-point order

Floating-point addition is not associative. A sum computed with 1 thread and with 8 adds the same numbers in a different order, so it can differ in the last digits, and an optimiser can then walk to a slightly different answer.

- Pin the thread counts the numerical libraries read, **before** numpy or its relatives are imported: `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, and `VECLIB_MAXIMUM_THREADS` on macOS.
- Inside a running process, `threadpoolctl.threadpool_limits(limits=1)` as a context manager limits the BLAS and OpenMP pools for a block.
- Compare runs at different thread counts with a tolerance derived from the sum, as in `techniques.md`. A change near the derived bound is expected; a larger one is a finding.
- Parallel reductions in Dask, Spark or a worker pool depend on how the work was split. If the partitioning is not fixed, the order is not.

## GPUs

GPU kernels that accumulate with atomic additions (scatter and index operations, some convolution back-passes) are not deterministic run to run.

- PyTorch: `torch.use_deterministic_algorithms(True)` makes such operations raise an error or switch to a deterministic version; with CUDA, set `CUBLAS_WORKSPACE_CONFIG=:4096:8`; set `torch.backends.cudnn.deterministic = True` and `torch.backends.cudnn.benchmark = False`.
- TensorFlow: `tf.config.experimental.enable_op_determinism()`.
- JAX: random keys are explicit values you split, so thread them through; for GPU operations set the XLA deterministic-ops flag your version documents.
- Deterministic mode is often slower, and some operations have no deterministic version. Say which setting the result was produced with. Even then, different GPU models can give different low digits, so the tolerance still applies.

## Order that is not stated

- Directory listings and `glob` results come back in no promised order: sort them.
- Dictionary and set iteration of strings depends on the hash seed in Python unless `PYTHONHASHSEED` is fixed; do not let an output depend on the iteration order of a set.
- Ties: numpy `argsort` and pandas `sort_values` default to a sort that is not stable, so pass `kind="stable"`; R's `order` leaves ties in their original order. Ties in a ranking, a top-k or an argmax are broken by input order unless you break them yourself.
- A group-by may return groups in first-seen order or sorted order depending on the option; state it.
- Floating-point keys in a join or a set are a fault: round them to the precision they were measured at, or use integer identifiers.

## Test it

1. **Same process.** Call the function twice with the same seed and require identical output. Then call it with another seed and require the output to differ; a result that does not respond to its seed is not using it.
2. **New process.** Run the script twice as separate processes and compare the output files with a hash. If they differ, bisect: threads, hash seed, unsorted listing, time stamps in the output.
3. **Thread count.** Run with one thread and with four and compare within the derived tolerance.
4. **Environment.** Record the interpreter, library versions and operating system beside the result. A lockfile is the record; the `setting-up-reproducible-analysis` skill of science-superpowers writes one.

## What to report

The level of reproducibility the result needs, the settings that provide it, the seeds and generator kinds, the largest difference seen between thread counts and between runs, and anything that stays nondeterministic with the reason.
