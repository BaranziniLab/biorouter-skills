# PROCESS-style mediation and moderation models written as plain lavaan syntax.
#
# Usage from R:
#   source("scripts/process_models.R")
#   res <- fit_process(data, model = 14, x = "X", y = "Y", m = "M", w = "W",
#                      covs = c("age"), R = 5000, seed = 20261)
#   print(res$effects)      # percentile bootstrap intervals for every defined effect
#   cat(res$syntax)         # the exact lavaan syntax that was fitted
#
# Demo on invented data (no files read or written):
#   Rscript scripts/process_models.R
#
# Supported numbers: 1, 4, 6, 7, 8, 14, 15, 21. They follow the model numbers in Hayes,
# Introduction to Mediation, Moderation, and Conditional Process Analysis (3rd ed., 2022).
# This is not the PROCESS macro: it writes the model out as lavaan syntax so every path can
# be read, and it uses percentile bootstrap intervals.
#
# Needs: lavaan (>= 0.6-17). Optional check against a second implementation: see
# references/process-models.md.

stopifnot(requireNamespace("lavaan", quietly = TRUE))

# Moderators are mean-centred; X and M are left alone unless asked.
.center <- function(v) v - mean(v, na.rm = TRUE)

# Values at which conditional effects are reported: mean - 1 SD, mean, mean + 1 SD of the
# (centred) moderator, so on the centred scale they are -sd, 0 and +sd.
.probe_values <- function(v) {
  s <- stats::sd(v, na.rm = TRUE)
  c(low = -s, mean = 0, high = s)
}

.cov_terms <- function(covs) if (length(covs)) paste0(" + ", paste(covs, collapse = " + ")) else ""

#' Build the lavaan syntax for one PROCESS model.
#' Product terms are columns made by fit_process(): XW = X*W, MW = M*W, XZ, MZ.
#' w_vals and z_vals hold the probe values on the centred scale.
process_syntax <- function(model, covs = character(), w_vals = NULL, z_vals = NULL) {
  cv <- .cov_terms(covs)
  cond <- function(prefix, expr_fn, vals) {
    paste0(prefix, "_", names(vals), " := ", vapply(vals, expr_fn, ""), collapse = "\n")
  }
  num <- function(x) format(x, digits = 10, scientific = FALSE)
  switch(as.character(model),
    "1" = paste0(
      "Y ~ b1*X + b2*W + b3*XW", cv, "\n",
      cond("effect_X_on_Y", function(w) paste0("b1 + b3*(", num(w), ")"), w_vals)),
    "4" = paste0(
      "M ~ a*X", cv, "\n",
      "Y ~ b*M + cp*X", cv, "\n",
      "indirect := a*b\n",
      "total := cp + a*b"),
    "6" = paste0(
      "M1 ~ a1*X", cv, "\n",
      "M2 ~ a2*X + d21*M1", cv, "\n",
      "Y ~ b1*M1 + b2*M2 + cp*X", cv, "\n",
      "ind_X_M1_Y := a1*b1\n",
      "ind_X_M2_Y := a2*b2\n",
      "ind_X_M1_M2_Y := a1*d21*b2\n",
      "total_indirect := a1*b1 + a2*b2 + a1*d21*b2\n",
      "total := cp + a1*b1 + a2*b2 + a1*d21*b2"),
    "7" = paste0(
      "M ~ a1*X + a2*W + a3*XW", cv, "\n",
      "Y ~ b*M + cp*X", cv, "\n",
      cond("indirect", function(w) paste0("(a1 + a3*(", num(w), "))*b"), w_vals), "\n",
      "index_mod_med := a3*b"),
    "8" = paste0(
      "M ~ a1*X + a2*W + a3*XW", cv, "\n",
      "Y ~ b*M + cp1*X + cp2*W + cp3*XW", cv, "\n",
      cond("indirect", function(w) paste0("(a1 + a3*(", num(w), "))*b"), w_vals), "\n",
      cond("direct", function(w) paste0("cp1 + cp3*(", num(w), ")"), w_vals), "\n",
      "index_mod_med := a3*b"),
    "14" = paste0(
      "M ~ a*X", cv, "\n",
      "Y ~ b1*M + b2*W + b3*MW + cp*X", cv, "\n",
      cond("indirect", function(w) paste0("a*(b1 + b3*(", num(w), "))"), w_vals), "\n",
      "index_mod_med := a*b3"),
    "15" = paste0(
      "M ~ a*X", cv, "\n",
      "Y ~ b1*M + b2*W + b3*MW + cp1*X + cp3*XW", cv, "\n",
      cond("indirect", function(w) paste0("a*(b1 + b3*(", num(w), "))"), w_vals), "\n",
      cond("direct", function(w) paste0("cp1 + cp3*(", num(w), ")"), w_vals), "\n",
      "index_mod_med := a*b3"),
    "21" = {
      grid <- expand.grid(wi = names(w_vals), zi = names(z_vals), stringsAsFactors = FALSE)
      lines <- vapply(seq_len(nrow(grid)), function(i) {
        w <- w_vals[[grid$wi[i]]]; z <- z_vals[[grid$zi[i]]]
        paste0("indirect_W", grid$wi[i], "_Z", grid$zi[i], " := (a1 + a3*(", num(w), "))*(b1 + b3*(", num(z), "))")
      }, "")
      paste0(
        "M ~ a1*X + a2*W + a3*XW", cv, "\n",
        "Y ~ b1*M + b2*Z + b3*MZ + cp*X", cv, "\n",
        paste(lines, collapse = "\n"), "\n",
        # (a1 + a3 W)(b1 + b3 Z). The index of moderated mediation for W is the change in the
        # indirect effect per unit of W at a fixed Z: a3*(b1 + b3 Z). For Z it is
        # (a1 + a3 W)*b3 at a fixed W. Each depends on the other moderator, so each is given at
        # the probe values. a3*b3 alone is only the W by Z product term of the indirect effect.
        paste(vapply(names(z_vals), function(zi) paste0("index_W_at_Z", zi, " := a3*(b1 + b3*(", num(z_vals[[zi]]), "))"), ""), collapse = "\n"), "\n",
        paste(vapply(names(w_vals), function(wi) paste0("index_Z_at_W", wi, " := (a1 + a3*(", num(w_vals[[wi]]), "))*b3"), ""), collapse = "\n"), "\n",
        "interaction_a3b3 := a3*b3")
    },
    stop("Model ", model, " is not supported. Use 1, 4, 6, 7, 8, 14, 15 or 21.")
  )
}

#' Fit a PROCESS-style model with lavaan and a percentile bootstrap.
#'
#' data: data frame. x, y: names. m: mediator name (models 4, 7, 8, 14, 15, 21) or a
#' length-2 vector c(M1, M2) for model 6. w, z: moderator names. covs: covariate names.
#' R: bootstrap draws (5000 for exploration, 10000 or more for a reported result).
#' center: centre the moderators (default TRUE). seed: for the bootstrap.
#' level: confidence level.
fit_process <- function(data, model, x, y, m = NULL, w = NULL, z = NULL,
                        covs = character(), R = 5000, seed = 1, center = TRUE, level = 0.95) {
  d <- data.frame(X = data[[x]], Y = data[[y]])
  if (model == 6) { stopifnot(length(m) == 2); d$M1 <- data[[m[1]]]; d$M2 <- data[[m[2]]] }
  else if (!is.null(m)) d$M <- data[[m]]
  if (!is.null(w)) d$W <- if (center) .center(data[[w]]) else data[[w]]
  if (!is.null(z)) d$Z <- if (center) .center(data[[z]]) else data[[z]]
  for (cc in covs) d[[cc]] <- data[[cc]]
  if (!is.null(w)) { d$XW <- d$X * d$W; if (!is.null(m) && model != 6) d$MW <- d$M * d$W }
  if (!is.null(z)) d$MZ <- d$M * d$Z
  w_vals <- if (!is.null(w)) .probe_values(d$W)
  z_vals <- if (!is.null(z)) .probe_values(d$Z)
  syntax <- process_syntax(model, covs, w_vals, z_vals)
  set.seed(seed)
  fit <- lavaan::sem(syntax, data = d, se = "bootstrap", bootstrap = R, fixed.x = FALSE)
  # The default interval type is the percentile interval, in lavaan 0.6 and 0.7.
  pe <- lavaan::parameterEstimates(fit, level = level)
  defined <- pe[pe$op == ":=", c("label", "est", "se", "ci.lower", "ci.upper")]
  names(defined) <- c("effect", "estimate", "boot_se", "ci_lower", "ci_upper")
  paths <- pe[pe$op == "~", c("lhs", "label", "rhs", "est", "se", "pvalue", "ci.lower", "ci.upper")]
  list(fit = fit, syntax = syntax, effects = defined, paths = paths,
       probe_values = list(W = w_vals, Z = z_vals), data = d)
}

#' Johnson-Neyman region for model 1 (the effect of X on Y across the moderator).
#' The bootstrap covariance in a bootstrapped lavaan fit is not the covariance a t interval
#' needs, so this refits the Y equation by ordinary least squares on the fitted model's data
#' (same point estimates, covariates included) and uses that covariance and the residual
#' degrees of freedom. It is therefore a different interval from the percentile bootstrap
#' one, and says so. Returns the moderator values (on the centred scale) where the
#' conditional effect crosses significance, or NA when it does not.
johnson_neyman <- function(fit, level = 0.95) {
  dat <- as.data.frame(lavaan::lavInspect(fit, "data"))
  ols <- stats::lm(Y ~ ., data = dat)
  est <- stats::coef(ols)[c("X", "XW")]
  V <- stats::vcov(ols)[c("X", "XW"), c("X", "XW")]
  tcrit <- stats::qt(1 - (1 - level) / 2, df = ols$df.residual)
  A <- est[["XW"]]^2 - tcrit^2 * V["XW", "XW"]
  B <- 2 * (est[["X"]] * est[["XW"]] - tcrit^2 * V["X", "XW"])
  C <- est[["X"]]^2 - tcrit^2 * V["X", "X"]
  disc <- B^2 - 4 * A * C
  if (abs(A) < 1e-12 || disc < 0) return(c(lower = NA_real_, upper = NA_real_))
  roots <- sort((-B + c(-1, 1) * sqrt(disc)) / (2 * A))
  c(lower = roots[1], upper = roots[2])
}

# ---- demo on invented data -------------------------------------------------------------
if (sys.nframe() == 0) {
  set.seed(7)
  n <- 400
  W <- rnorm(n)
  X <- rnorm(n)
  M <- 0.5 * X + rnorm(n)
  Y <- 0.4 * M + 0.3 * M * W + 0.1 * X + rnorm(n)
  df <- data.frame(X, M, W, Y, age = rnorm(n, 40, 10))
  cat("Model 4 (simple mediation), 2000 draws\n")
  r4 <- fit_process(df, 4, x = "X", y = "Y", m = "M", covs = "age", R = 2000, seed = 11)
  print(r4$effects, digits = 3, row.names = FALSE)
  cat("\nModel 14 (W moderates the M to Y path), 2000 draws\n")
  r14 <- fit_process(df, 14, x = "X", y = "Y", m = "M", w = "W", covs = "age", R = 2000, seed = 11)
  print(r14$effects, digits = 3, row.names = FALSE)
  cat("\nModel 1 (simple moderation) and its Johnson-Neyman region (least squares covariance)\n")
  df$Y1 <- 0.2 * df$X + 0.3 * df$W + 0.35 * df$X * df$W + rnorm(n)
  r1 <- fit_process(df, 1, x = "X", y = "Y1", w = "W", R = 500, seed = 3)
  print(r1$effects, digits = 3, row.names = FALSE)
  print(round(johnson_neyman(r1$fit), 3))
}
