# Multilevel regression and poststratification (MRP) on invented data, with lme4.
# Run: Rscript scripts/mrp_demo.R
# The model stage here is glmer so the file runs with lme4 alone. In a real analysis
# the same two stages are written with brms or rstanarm (see references/mrp-and-blavaan.md);
# only the model call and the way uncertainty is carried change.
suppressPackageStartupMessages(library(lme4))
set.seed(20261201)

## Population frame: every combination of the poststratification variables, with its true size.
frame <- expand.grid(age = c("18-39", "40-64", "65+"), sex = c("f", "m"),
                     region = paste0("r", 1:6), stringsAsFactors = TRUE)
frame$N <- round(runif(nrow(frame), 2000, 12000))
# invented truth: outcome probability depends on all three variables
age_eff <- c("18-39" = -0.6, "40-64" = 0, "65+" = 0.7)[as.character(frame$age)]
reg_eff <- rep(c(-0.5, -0.2, 0, 0.2, 0.4, 0.8), each = 6)
frame$p_true <- plogis(-0.3 + age_eff + ifelse(frame$sex == "m", 0.3, 0) + reg_eff)
truth <- sum(frame$N * frame$p_true) / sum(frame$N)

## Unrepresentative sample: the old and one region are over-represented, some cells are thin.
w <- frame$N * ifelse(frame$age == "65+", 3, 1) * ifelse(frame$region == "r6", 4, 1)
idx <- sample(nrow(frame), 900, replace = TRUE, prob = w / sum(w))
s <- frame[idx, c("age", "sex", "region")]
s$y <- rbinom(nrow(s), 1, frame$p_true[idx])
counts <- as.vector(table(s$age, s$sex, s$region))
cat("cells in the frame:", nrow(frame), " cells with no respondent:", sum(counts == 0),
    " smallest nonzero cell:", min(counts[counts > 0]), "\n")

## Stage 1: multilevel model. Partial pooling is what lets sparse cells borrow strength.
fit <- glmer(y ~ sex + (1 | age) + (1 | region) + (1 | age:region), family = binomial, data = s)
stopifnot(!isSingular(fit))

## Stage 2: predict every cell of the frame, then weight by the cell's population size.
frame$p_hat <- predict(fit, newdata = frame, type = "response", allow.new.levels = TRUE)
mrp <- sum(frame$N * frame$p_hat) / sum(frame$N)

cat(sprintf("true population value  %.3f\nraw sample mean         %.3f\nMRP estimate            %.3f\n",
            truth, mean(s$y), mrp))
stopifnot(abs(mrp - truth) < abs(mean(s$y) - truth))   # MRP moves toward the truth on these invented data
cat("OK\n")
