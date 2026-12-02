# Reproducible parallel seeding for a simulation study in R: one L'Ecuyer-CMRG stream per replication.
# Run: Rscript scripts/seeding_demo.R
# The streams are fixed before any work starts, so the answer does not change with the
# number of cores or the order in which workers finish. set.seed(master + i) does not give
# independent streams, and seeding once before a parallel loop does not seed the workers.
library(parallel)
RNGkind("L'Ecuyer-CMRG")
set.seed(20261201)

B <- 40
streams <- vector("list", B)
s <- .Random.seed
for (b in seq_len(B)) {
  streams[[b]] <- s
  s <- nextRNGStream(s)       # a stream 2^127 steps ahead: non-overlapping for any realistic study
}

one_rep <- function(b) {
  assign(".Random.seed", streams[[b]], envir = .GlobalEnv)
  x <- rnorm(30); y <- 0.5 * x + rnorm(30)
  coef(lm(y ~ x))[["x"]]
}

one_core <- unlist(mclapply(seq_len(B), one_rep, mc.cores = 1))
two_cores <- unlist(mclapply(seq_len(B), one_rep, mc.cores = 2))
stopifnot(identical(one_core, two_cores))                 # same table whatever the core count
stopifnot(length(unique(round(one_core, 10))) == B)       # every replication drew different data
cat(sprintf("mean slope %.3f over %d replications, identical on 1 and 2 cores\nOK\n", mean(one_core), B))
