#!/usr/bin/env Rscript
# Test a processed, log-scale gene matrix for a trait with limma.
# Written for Biorouter (Baranzini Lab, UCSF). Needs R with the limma package.
#
#   Rscript processed_limma.R genes.csv covariates.csv out.csv [--assume-log | --log2] [--quantile] [--adjust age,sex]
#   Rscript processed_limma.R --demo
#
# genes.csv: genes by samples, first column the gene symbol. covariates.csv: columns
# sample, trait (0/1 or numeric) and optionally age, sex. The matrix scale must be stated:
# --assume-log says the values are already log-scale; --log2 applies log2(x + 1) to a
# non-negative linear matrix. With neither flag the script stops if the range looks linear.
# Writes one CSV (gene, logFC, SE, t, P.Value, adj.P.Val, AveExpr, n) that must not exist.
# It never overwrites and never reads anything as code. Counts data are not for this
# script: use voom, DESeq2 or edgeR (see the other components of this bundle).

suppressPackageStartupMessages(library(limma))

run_limma <- function(genes, cov, assume_log, do_log2, do_quantile, adjust) {
  genes <- as.matrix(genes)
  storage.mode(genes) <- "double"
  common <- intersect(colnames(genes), cov$sample)
  if (length(common) < 6) stop("fewer than 6 samples match between expression and covariates")
  cov <- cov[match(common, cov$sample), , drop = FALSE]
  genes <- genes[, common, drop = FALSE]
  ok <- !is.na(cov$trait)
  cov <- cov[ok, , drop = FALSE]; genes <- genes[, ok, drop = FALSE]
  if (length(unique(cov$trait)) < 2) stop("the trait is constant after matching")

  mx <- max(genes, na.rm = TRUE); mn <- min(genes, na.rm = TRUE)
  if (do_log2) {
    if (mn < 0) stop("--log2 needs non-negative values")
    genes <- log2(genes + 1)
  } else if (!assume_log && (mx > 50 || (mx - mn) > 100)) {
    stop(sprintf("range %.1f to %.1f looks linear. Pass --log2 to transform, or --assume-log if it is already log-scale.", mn, mx))
  }
  med <- apply(genes, 2, median, na.rm = TRUE)
  if (diff(range(med)) > 1) {
    message(sprintf("NOTE: sample medians span %.2f log units; consider --quantile (between-array normalization).", diff(range(med))))
  }
  if (do_quantile) {
    if (anyNA(genes)) stop("--quantile needs a matrix without missing values")
    genes <- normalizeBetweenArrays(genes, method = "quantile")
  }

  use <- intersect(adjust, setdiff(colnames(cov), c("sample", "trait")))
  for (a in use) {
    lost <- sum(is.na(cov[[a]]))
    if (lost / nrow(cov) > 0.2) stop(sprintf("%s is missing for %d of %d samples: drop it with --adjust", a, lost, nrow(cov)))
  }
  if (length(use)) {
    keep <- stats::complete.cases(cov[, use, drop = FALSE])
    if (any(!keep)) message(sprintf("complete-case: %d samples dropped for missing %s", sum(!keep), paste(use, collapse = ", ")))
    cov <- cov[keep, , drop = FALSE]; genes <- genes[, keep, drop = FALSE]
  }
  use <- use[vapply(use, function(a) length(unique(cov[[a]])) > 1, logical(1))]
  d <- data.frame(trait = as.numeric(cov$trait), cov[, use, drop = FALSE])
  design <- model.matrix(~ ., data = d)
  if (nrow(design) - ncol(design) < 3) stop("fewer than 3 residual degrees of freedom: too many covariates for these samples")
  fit <- lmFit(genes, design)
  fit <- eBayes(fit, trend = TRUE, robust = TRUE)
  tt <- topTable(fit, coef = "trait", number = Inf, sort.by = "none", adjust.method = "BH")
  se <- sqrt(fit$s2.post) * fit$stdev.unscaled[, "trait"]
  data.frame(gene = rownames(tt), logFC = tt$logFC, SE = as.numeric(se[rownames(tt)]), t = tt$t,
             P.Value = tt$P.Value, adj.P.Val = tt$adj.P.Val, AveExpr = tt$AveExpr, n = nrow(design),
             stringsAsFactors = FALSE)
}

demo <- function() {
  set.seed(11)
  n <- 30; g <- 300
  trait <- rep(c(1, 0), each = n / 2)
  m <- matrix(rnorm(g * n, 8, 1), g, n, dimnames = list(sprintf("G%03d", 1:g), sprintf("S%02d", 1:n)))
  m[1:15, trait == 1] <- m[1:15, trait == 1] + 2
  cov <- data.frame(sample = colnames(m), trait = trait, age = round(rnorm(n, 60, 8)),
                    sex = rbinom(n, 1, 0.5), stringsAsFactors = FALSE)
  res <- run_limma(m, cov, TRUE, FALSE, FALSE, c("age", "sex"))
  hits <- res$gene[res$adj.P.Val < 0.05]
  planted <- sprintf("G%03d", 1:15)
  stopifnot(all(planted %in% hits), sum(!(hits %in% planted)) <= 3)
  stopifnot(all(abs(res$logFC[1:15] - 2) < 0.9), all(res$SE > 0))
  # a linear-looking matrix is refused without a flag
  lin <- m * 0 + exp(m)
  r <- tryCatch(run_limma(lin, cov, FALSE, FALSE, FALSE, character()), error = function(e) "refused")
  stopifnot(identical(r, "refused"))
  cat("DEMO PASS\n")
}

main <- function() {
  a <- commandArgs(trailingOnly = TRUE)
  if (identical(a, "--demo")) return(demo())
  if (length(a) < 3) stop("usage: processed_limma.R genes.csv covariates.csv out.csv [--assume-log | --log2] [--quantile] [--adjust age,sex]")
  if (file.exists(a[3])) stop(a[3], " already exists; this script never overwrites")
  adj <- c("age", "sex")
  if ("--adjust" %in% a) { v <- a[which(a == "--adjust") + 1]; adj <- if (is.na(v) || v == "") character() else strsplit(v, ",")[[1]] }
  genes <- read.csv(a[1], check.names = FALSE, row.names = 1)
  cov <- read.csv(a[2], stringsAsFactors = FALSE)
  res <- run_limma(genes, cov, "--assume-log" %in% a, "--log2" %in% a, "--quantile" %in% a, adj)
  write.csv(res, a[3], row.names = FALSE)
  cat(sprintf("wrote %s: %d genes, %d with adj.P.Val < 0.05\n", a[3], nrow(res), sum(res$adj.P.Val < 0.05, na.rm = TRUE)))
}
main()
