# Frequentist mixed models on invented data: lme4, lmerTest, emmeans, mgcv, DHARMa.
# Run: Rscript scripts/r_models_demo.R   (needs lme4, lmerTest, emmeans, mgcv, DHARMa)
# glmmTMB and marginaleffects are shown in references/r-frequentist-models.md but are
# not used here, so this file runs with the packages a base R install plus CRAN's
# recommended set usually has.
suppressPackageStartupMessages({
  library(lme4); library(lmerTest); library(emmeans); library(mgcv); library(DHARMa)
})
set.seed(20261201)

## 1. Invented repeated-measures study: 30 animals, 4 timepoints, 2 diets -----------------
animals <- data.frame(animal = factor(1:30), diet = rep(c("control", "treated"), each = 15))
animals$u0 <- rnorm(30, 0, 1.0)           # animal-level intercept
animals$u1 <- rnorm(30, 0, 0.3)           # animal-level slope over time
d <- merge(animals, data.frame(time = 0:3))
d$y <- 5 + d$u0 + (0.5 + d$u1 + ifelse(d$diet == "treated", 0.4, 0)) * d$time + rnorm(nrow(d), 0, 0.7)
d$y_count <- rpois(nrow(d), exp(1 + 0.2 * d$time + 0.5 * d$u0 + 0.3 * (d$diet == "treated")))

## 2. Linear mixed model: the structure follows the design, not the p-value -----------------
fit <- lmer(y ~ diet * time + (1 + time | animal), data = d)   # REML, Satterthwaite df via lmerTest
print(summary(fit)$coefficients)
stopifnot(!isSingular(fit))                                     # a singular fit means a simpler random part

## 3. What the model says, on the scale people care about (emmeans) ------------------------
slopes <- emtrends(fit, ~ diet, var = "time")
print(summary(pairs(slopes), infer = TRUE))                     # difference in slopes with interval and test

## 4. Residual checks that work for any family (DHARMa) -----------------------------------
sim <- simulateResiduals(fit, n = 500, seed = 1)
print(testUniformity(sim, plot = FALSE)$p.value)
print(testDispersion(sim, plot = FALSE)$p.value)

## 5. A count outcome with an observation-level check for overdispersion ------------------
fit_pois <- glmer(y_count ~ diet + time + (1 | animal), family = poisson, data = d)
sim_p <- simulateResiduals(fit_pois, n = 500, seed = 1)
cat("count model dispersion test p =", signif(testDispersion(sim_p, plot = FALSE)$p.value, 3), "\n")

## 6. A smooth effect of time with mgcv (random intercept as a smooth) ---------------------
g <- gam(y ~ diet + s(time, k = 4) + s(animal, bs = "re"), data = d, method = "REML")
print(round(summary(g)$p.table, 3))
cat("k.check (a low k-index on a four-point time axis is expected here):\n")
print(round(k.check(g), 3))
cat("OK\n")
