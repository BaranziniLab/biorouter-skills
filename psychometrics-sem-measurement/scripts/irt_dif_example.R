# Item response theory, item fit, and differential item functioning with mirt, on invented data.
#
#   Rscript scripts/irt_dif_example.R
#
# Replace the simulated block with your own item data frame (items scored 0/1 or 1..k, one
# column per item, one row per person) and a grouping vector. Everything below the
# "analysis" line is the pattern to reuse. Needs mirt.

stopifnot(requireNamespace("mirt", quietly = TRUE))
suppressPackageStartupMessages(library(mirt))

# ---- invented data: 8 graded items (5 categories), two groups, one item with DIF -----------
set.seed(2026)
n <- 1200
group <- factor(rep(c("A", "B"), each = n / 2))
a <- matrix(c(1.6, 1.3, 1.9, 1.1, 1.5, 1.4, 1.7, 1.2), ncol = 1)
d <- cbind(c(2, 1.5, 2.5, 1.8, 2.2, 1.6, 2.4, 1.9),
           c(0.8, 0.5, 1.0, 0.6, 0.9, 0.4, 1.1, 0.7),
           c(-0.6, -0.8, -0.4, -0.7, -0.5, -0.9, -0.3, -0.6),
           c(-2.0, -2.2, -1.8, -2.0, -2.1, -2.4, -1.9, -2.0))
dA <- d; dB <- d
dB[3, ] <- d[3, ] - 0.9                      # item 3 is harder for group B at the same trait level
xA <- simdata(a, dA, n / 2, itemtype = "graded")
xB <- simdata(a, dB, n / 2, itemtype = "graded", mu = 0)
dat <- as.data.frame(rbind(xA, xB))
colnames(dat) <- paste0("item", 1:8)

# ---- analysis -------------------------------------------------------------------------------
# 1. Dimensionality first: a one-factor graded response model and its limited-information fit.
grm <- mirt(dat, 1, itemtype = "graded", verbose = FALSE)
print(M2(grm, type = "C2"))                     # use C2 for ordinal items; look at RMSEA_5, SRMSR
cat("\nItem fit (S-X2 with RMSEA):\n")
print(itemfit(grm, fit_stats = "S_X2")[, c("item", "S_X2", "df.S_X2", "RMSEA.S_X2", "p.S_X2")], digits = 3)

# 2. Item parameters in the usual a (slope) and b (thresholds) parametrisation.
cat("\nItem parameters (IRT parametrisation):\n")
print(round(coef(grm, IRTpars = TRUE, simplify = TRUE)$items, 2))

# 3. Test information and the standard error of theta: where the scale measures well.
theta <- matrix(seq(-3, 3, by = 1))
info <- testinfo(grm, theta)
cat("\nSE of theta at theta = -3..3 (1/sqrt(information)):\n")
print(round(setNames(1 / sqrt(info), theta[, 1]), 2))

# 4. Scores: expected a posteriori trait estimates with their standard errors.
sc <- fscores(grm, method = "EAP", full.scores.SE = TRUE)
cat("\nFirst scores (theta, SE):\n"); print(round(head(sc, 3), 2))

# 5. DIF by a likelihood-ratio test: anchor on all other items, free the studied item's
#    slope and thresholds across groups, then correct the p values for the number of items.
mg <- multipleGroup(dat, 1, group = group, itemtype = "graded",
                    invariance = c("free_means", "free_variances", paste0("item", 1:8)),
                    verbose = FALSE)
dif <- DIF(mg, which.par = c("a1", "d1", "d2", "d3", "d4"), scheme = "drop",
           p.adjust = "holm", verbose = FALSE)
cat("\nLikelihood-ratio DIF, one item at a time (Holm-adjusted p):\n")
print(round(dif[, c("X2", "df", "adj_p")], 4))
# 6. Purify the anchor. A studied item is tested against all others, so one item with strong
#    DIF can make a clean item look flagged (item 5 above). Free the worst item, test the rest
#    against the remaining anchor, and repeat until the flagged set stops changing.
worst <- rownames(dif)[which.max(dif$X2)]
anchor <- setdiff(paste0("item", 1:8), worst)
mg2 <- multipleGroup(dat, 1, group = group, itemtype = "graded",
                     invariance = c("free_means", "free_variances", anchor), verbose = FALSE)
dif2 <- DIF(mg2, which.par = c("a1", "d1", "d2", "d3", "d4"), items2test = which(colnames(dat) %in% anchor),
            scheme = "drop", p.adjust = "holm", verbose = FALSE)
cat("\nAfter freeing", worst, "(remaining items tested against the rest, Holm-adjusted p):\n")
print(round(dif2[, c("X2", "df", "adj_p")], 4))
cat("\nA flagged item is a question, not a verdict: look at the size of the difference (how far\n",
    "apart the two item curves are, in score units) and at the content before dropping it.\n", sep = "")
