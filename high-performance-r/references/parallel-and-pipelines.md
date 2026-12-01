# Parallel workers and pipelines

## Choose a back-end

| Need | Use | Notes |
|---|---|---|
| Map a function over inputs, any OS | `mirai::daemons(n)` + `mirai::mirai_map(x, f, ...)[]` | low per-task overhead; `purrr::map(x, in_parallel(f))` (purrr >= 1.1.0, needs the `carrier` package) uses the same daemons |
| Code that already uses futures (Seurat, furrr, future.apply) | `future::plan(future::multisession, workers = n)` | `future.mirai::mirai_multisession` is a faster drop-in plan |
| Base R only | `cl = parallel::makeCluster(n); parallel::parLapply(cl, x, f); parallel::stopCluster(cl)` | PSOCK works on every OS |
| Fork on Linux/macOS terminal only | `parallel::mclapply(x, f, mc.cores = n)` | fastest start-up; not on Windows; unsafe in RStudio/GUIs and after multi-threaded code |
| Bioconductor functions with `BPPARAM` | `BiocParallel::SnowParam(n)` (all OS) or `MulticoreParam(n)` (Unix) | |
| Cached multi-step pipeline | `targets` + `crew::crew_controller_local(workers = n)` | re-runs only outdated steps |

Measured on an 8-core laptop (loaded machine, indicative only): starting 4 workers took
about 0.3 s (PSOCK), 0.8 s (mirai with dispatcher, future multisession) and 0.02 s
(fork); 200 tiny tasks on warm workers took 1-60 ms; sending an 80 MB data frame to 4
workers took 1.4-2.4 s. So: start workers once, reuse them, and send data once.

## Rules

- Worker count: stay within the available cores; leave one core for the session. Under
  `R CMD check` use at most 2.
- Do not nest parallelism: inside workers set `data.table::setDTthreads(1)`, arrow
  `arrow::set_cpu_count(1)`, duckdb `SET threads = 1`, qs2 `nthreads = 1`.
- Pass what the function needs explicitly (`mirai_map(x, f, big = big)`,
  `in_parallel(f, big = big)`); workers do not see the session's global environment.
  Named `...` objects become free variables of `f`, not arguments: write `f = function(i) g(i, big)`;
  constant *arguments* go in `mirai_map(x, f, .args = list(k = 2))`.
- mirai returns task errors as values (`miraiError`), not as R errors: collect with `[.stop]`
  (or check `mirai::is_error_value()`) so a failure is not mistaken for a result.
- Workers are fresh R processes: they do not inherit `.libPaths()` changes made at run time.
  Before starting them: `Sys.setenv(R_LIBS = paste(.libPaths(), collapse = .Platform$path.sep))`.
- Large shared inputs: write once to disk (Parquet/qs2) and let each worker read its slice,
  instead of serialising the object to every worker.
- `future` blocks globals above 500 MiB: `options(future.globals.maxSize = 8 * 1024^3)` only
  if memory allows (each worker gets a copy).
- Always shut down: `mirai::daemons(0)`, `parallel::stopCluster(cl)`, `future::plan(future::sequential)`.

## Recipes

```r
# mirai
mirai::daemons(2)
sq = mirai::mirai_map(1:8, function(i, k) i^k, .args = list(k = 2))[.stop]   # errors stop
mirai::everywhere(library(stats))                             # set up each worker
mirai::daemons(0)
```

```r
# future + future.apply
future::plan(future::multisession, workers = 2)
r = future.apply::future_lapply(1:8, function(i) i^2, future.seed = TRUE)
future::plan(future::sequential)
```

```r
# base R, portable
cl = parallel::makeCluster(2)
parallel::clusterExport(cl, character(0))                     # export what workers need
r = parallel::parLapply(cl, 1:8, function(i) i^2)
parallel::stopCluster(cl)
```

```r
# BiocParallel
r = BiocParallel::bplapply(1:8, function(i) i^2, BPPARAM = BiocParallel::SnowParam(2))
```

```r
# targets: write _targets.R in the project, then run tar_make()
dir = tempfile()
dir.create(dir)
res = withr::with_dir(dir, {
  writeLines(c(
    'library(targets)',
    'tar_option_set(packages = "stats")',
    'list(',
    '  tar_target(raw, data.frame(x = rnorm(100), g = sample(letters[1:3], 100, TRUE))),',
    '  tar_target(fit, lm(x ~ g, data = raw)),',
    '  tar_target(summary_tbl, coef(summary(fit)))',
    ')'), "_targets.R")
  targets::tar_make(reporter = "silent")
  targets::tar_read(summary_tbl)
})
# parallel targets: tar_option_set(controller = crew::crew_controller_local(workers = 2))
```

## On a cluster

Run these on a Slurm cluster such as UCSF CoreHPC (see `ucsf-hpc` for partitions, modules and log paths). Start the
controlling R session as its own small batch job, or on a login node only for light work, and let the workers be
separate jobs. Create the log folder first (`mkdir -p /mnt/home/$USER/slurm_logs`): Slurm opens log files before the
worker starts.

| Need | Use | Notes |
|---|---|---|
| Cores inside one job | `parallelly::availableCores()` | reads the job's allocation; `detectCores()` counts the node |
| Futures as batch jobs | `future::plan(future.batchtools::batchtools_slurm, template = "slurm.tmpl", resources = list(ncpus = 4, memory = "8G", walltime = 3600))` | one job per future; the template file holds the `#SBATCH` lines |
| `targets` pipeline | `targets::tar_option_set(controller = crew.cluster::crew_controller_slurm(workers = 10, slurm_log_output = "/mnt/home/<user>/slurm_logs/crew_%j.out"))` | workers are jobs that come and go; set the partition and memory through the controller's `slurm_*` arguments |
| `mirai` workers | `mirai::daemons(n = 4, url = mirai::host_url(tls = TRUE), remote = mirai::cluster_config(command = "sbatch", options = "#SBATCH --partition=cpu\n#SBATCH --output=/mnt/home/<user>/slurm_logs/mirai_%j.out"))` | the options string becomes the worker job's `#SBATCH` header. `tls = TRUE` encrypts the link and authenticates the workers with a certificate; without it the listener is plain TCP that any user on the cluster could connect to and receive tasks, so never use the plain `host_url()` form with PHI or other restricted data |

Rules for cluster workers:

- Write the real user name or a fixed path, not `$USER`, in an `#SBATCH` or launcher option string. Slurm does not
  expand shell variables there, and `%u` is a Slurm filename pattern that works only in the file names.
- Ask for a short walltime and few workers first. Every worker is a queued job, and each one has start-up cost.
- A worker receives the code and data of every task you send it. Do not send PHI or other restricted data to workers over an unencrypted or unauthenticated link, and keep it on approved storage (see `ucsf-hpc`, section 11).
- Check the argument names against the installed package's help page. These packages change faster than this skill.
- Shut workers down when the work is done (`mirai::daemons(0)`, `future::plan(future::sequential)`, or end the
  `targets` run), or the jobs wait out their walltime.
- Do not mix data.table, arrow or duckdb threads with many workers without lowering their threads (see Rules above).
- These launchers submit jobs. Show the person the exact settings before the first run, as `ucsf-hpc` section 11 asks.
