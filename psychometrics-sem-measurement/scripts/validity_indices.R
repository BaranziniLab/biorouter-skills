# Convergent and discriminant validity numbers from a fitted lavaan CFA.
#
#   source("scripts/validity_indices.R")
#   v <- validity_indices(fit, data = dat)       # fit: lavaan::cfa(...) object
#   v$convergent      # per factor: AVE, composite reliability (omega from the loadings)
#   v$fornell_larcker # sqrt(AVE) on the diagonal, latent correlations off it
#   v$htmt            # heterotrait-monotrait ratios from the item correlations
#
# Demo on invented data: Rscript scripts/validity_indices.R
#
# Notes on use (also in references/validity-evidence.md):
# * AVE and composite reliability here use completely standardised loadings and assume
#   simple structure (every item loads on one factor, no residual covariances). With
#   cross-loadings or correlated residuals they are not defined by these formulas, and the
#   function stops rather than guess.
# * With ordinal items fitted by WLSMV, the loadings refer to the latent response variable,
#   so AVE and omega describe that scale, not the 1-5 scores. Report which.
# * HTMT is computed on the Pearson (or, with ordinal = TRUE, polychoric) item correlations.

stopifnot(requireNamespace("lavaan", quietly = TRUE))

validity_indices <- function(fit, data = NULL, ordinal = FALSE) {
  pt <- lavaan::parameterEstimates(fit, standardized = TRUE)
  ld <- pt[pt$op == "=~", ]
  if (any(table(ld$rhs) > 1)) stop("An item loads on more than one factor: AVE and composite reliability are not defined for this model.")
  res_cov <- pt[pt$op == "~~" & pt$lhs != pt$rhs & !(pt$lhs %in% ld$lhs) & !(pt$rhs %in% ld$lhs), ]
  if (nrow(res_cov) > 0) stop("The model has residual covariances: AVE and composite reliability are not defined for this model.")
  facs <- unique(ld$lhs)
  conv <- do.call(rbind, lapply(facs, function(f) {
    l <- ld$std.all[ld$lhs == f]
    th <- 1 - l^2
    data.frame(factor = f, items = length(l),
               AVE = mean(l^2),
               composite_reliability = sum(l)^2 / (sum(l)^2 + sum(th)),
               min_loading = min(l), row.names = NULL)
  }))
  lvcor <- lavaan::lavInspect(fit, "cor.lv")
  fl <- lvcor
  diag(fl) <- sqrt(conv$AVE[match(rownames(lvcor), conv$factor)])
  out <- list(convergent = conv, fornell_larcker = fl, latent_correlations = lvcor)
  # Fornell-Larcker: sqrt(AVE) of each factor should exceed its correlations with the others.
  fl_ok <- vapply(rownames(lvcor), function(f) {
    others <- setdiff(colnames(lvcor), f)
    all(abs(lvcor[f, others]) < sqrt(conv$AVE[conv$factor == f]))
  }, logical(1))
  out$fornell_larcker_ok <- fl_ok
  if (!is.null(data)) {
    items <- lapply(facs, function(f) ld$rhs[ld$lhs == f]); names(items) <- facs
    R <- if (ordinal) lavaan::lavCor(data[, unlist(items)], ordered = unlist(items)) else stats::cor(data[, unlist(items)], use = "pairwise.complete.obs")
    R <- abs(R)
    mono <- function(f) { it <- items[[f]]; if (length(it) < 2) NA else mean(R[it, it][lower.tri(diag(length(it)))]) }
    H <- matrix(NA_real_, length(facs), length(facs), dimnames = list(facs, facs))
    for (i in facs) for (j in facs) if (i != j) {
      hetero <- mean(R[items[[i]], items[[j]]])
      H[i, j] <- hetero / sqrt(mono(i) * mono(j))
    }
    out$htmt <- H
  }
  out
}

if (sys.nframe() == 0) {
  set.seed(11)
  n <- 500
  f <- MASS::mvrnorm(n, c(0, 0, 0), matrix(c(1, .45, .15, .45, 1, .20, .15, .20, 1), 3))
  mk <- function(f, l, k) sapply(seq_len(k), function(i) l[i] * f + sqrt(1 - l[i]^2) * rnorm(n))
  d <- data.frame(mk(f[, 1], c(.8, .75, .7, .7), 4), mk(f[, 2], c(.75, .7, .7, .65), 4), mk(f[, 3], c(.8, .8, .7), 3))
  names(d) <- c(paste0("a", 1:4), paste0("b", 1:4), paste0("c", 1:3))
  fit <- lavaan::cfa("A =~ a1+a2+a3+a4\nB =~ b1+b2+b3+b4\nC =~ c1+c2+c3", data = d)
  v <- validity_indices(fit, d)
  print(v$convergent, digits = 3)
  print(round(v$fornell_larcker, 3))
  print(v$fornell_larcker_ok)
  print(round(v$htmt, 3))
}
