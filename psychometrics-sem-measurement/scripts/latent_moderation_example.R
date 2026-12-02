# Two ways to ask "does the effect differ?" when the variables are latent, on invented data.
#   Rscript scripts/latent_moderation_example.R
# (a) a categorical moderator: multi-group SEM with an equality test on one structural path
# (b) a continuous moderator: a latent interaction by the double mean-centring product-indicator
#     method (Lin et al., 2010), then simple slopes.
# Needs lavaan and semTools.

stopifnot(requireNamespace("lavaan", quietly = TRUE), requireNamespace("semTools", quietly = TRUE))
suppressPackageStartupMessages({ library(lavaan); library(semTools) })

set.seed(99)
n <- 600
ind <- function(f, l) sapply(l, function(li) li * f + sqrt(1 - li^2) * rnorm(length(f)))

# ---- (a) multi-group SEM -------------------------------------------------------------------
g <- rep(c("ctrl", "trt"), each = n / 2)
xi <- rnorm(n); eta <- ifelse(g == "ctrl", 0.2, 0.6) * xi + rnorm(n, sd = 0.8)
d1 <- data.frame(ind(xi, c(.8, .75, .7)), ind(eta, c(.8, .7, .75)), group = g)
names(d1) <- c("x1", "x2", "x3", "y1", "y2", "y3", "group")
mod_a <- "X =~ x1 + x2 + x3
          Y =~ y1 + y2 + y3
          Y ~ c(b_ctrl, b_trt) * X"
# Measurement invariance first (loadings and intercepts equal), then test the path.
fit_free <- sem(mod_a, d1, group = "group", group.equal = c("loadings", "intercepts"))
fit_eq <- sem(paste(mod_a, "\n b_ctrl == b_trt"), d1, group = "group", group.equal = c("loadings", "intercepts"))
cat("(a) Path X to Y by group (scalar invariance imposed):\n")
print(subset(parameterEstimates(fit_free), label %in% c("b_ctrl", "b_trt"), select = c(label, est, se, ci.lower, ci.upper)), digits = 3)
cat("\nChi-square difference test, equal vs free path:\n")
print(anova(fit_eq, fit_free), digits = 3)

# ---- (b) latent interaction ----------------------------------------------------------------
x <- rnorm(n); w <- rnorm(n)
y <- 0.4 * x + 0.2 * w + 0.3 * x * w + rnorm(n, sd = 0.8)
d2 <- data.frame(ind(x, c(.8, .75, .7)), ind(w, c(.8, .75, .7)), ind(y, c(.8, .75, .7)))
names(d2) <- c("x1", "x2", "x3", "w1", "w2", "w3", "y1", "y2", "y3")
# Product indicators matched in pairs, double mean-centred; the cross-product items are
# added as columns, and each gets its own loading on the interaction factor.
d2 <- indProd(d2, var1 = c("x1", "x2", "x3"), var2 = c("w1", "w2", "w3"), match = TRUE,
              meanC = TRUE, residualC = FALSE, doubleMC = TRUE, namesProd = c("xw1", "xw2", "xw3"))
mod_b <- "X =~ x1 + x2 + x3
          W =~ w1 + w2 + w3
          XW =~ xw1 + xw2 + xw3
          Y =~ y1 + y2 + y3
          Y ~ bx*X + bw*W + bxw*XW"
fit_b <- sem(mod_b, d2)
cat("\n(b) Latent interaction, structural paths:\n")
print(subset(parameterEstimates(fit_b), op == "~", select = c(lhs, rhs, est, se, pvalue)), digits = 3)
cat("\nSimple slopes of X on Y at W = -1, 0, +1 (latent SD units):\n")
v <- vcov(fit_b); cf <- coef(fit_b)
sd_w <- sqrt(lavInspect(fit_b, "cov.lv")["W", "W"])
for (k in c(-1, 0, 1)) {
  s <- cf["bx"] + cf["bxw"] * k * sd_w
  se <- sqrt(v["bx", "bx"] + (k * sd_w)^2 * v["bxw", "bxw"] + 2 * k * sd_w * v["bx", "bxw"])
  cat(sprintf("W = %+d: slope %.2f (SE %.2f)\n", k, s, se))
}
