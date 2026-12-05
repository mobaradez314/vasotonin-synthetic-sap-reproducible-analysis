#!/usr/bin/env Rscript
# V2 Independent R Validation - focused output

.libPaths(c("~/R/library", .libPaths()))
library(mice)

cat("=== V2 Independent R Validation ===\n")
cat("mice version:", as.character(packageVersion("mice")), "\n\n")

df <- read.csv("inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv", stringsAsFactors = FALSE)

cat_vars <- c("randomization_stratum_sbp", "randomization_stratum_age", "site_id", 
              "sex", "race", "treatment_arm", "treatment_discontinued", "rescue_antihypertensive",
              "any_teae", "serious_ae")
for (v in cat_vars) {
  if (v %in% names(df)) {
    df[[v]] <- as.factor(df[[v]])
  }
}

imp_vars <- c("subject_id", "treatment_arm", "site_id",
              "randomization_stratum_sbp", "randomization_stratum_age",
              "age", "sex", "race", "bmi",
              "sbp_baseline", "dbp_baseline", "hr_baseline",
              "sbp_wk2", "sbp_wk4", "sbp_wk8", "sbp_wk12",
              "dbp_wk2", "dbp_wk4", "dbp_wk8", "dbp_wk12",
              "treatment_discontinued", "rescue_antihypertensive",
              "any_teae", "serious_ae")

imp_df <- df[, imp_vars]
pred <- make.predictorMatrix(imp_df)
pred["subject_id", ] <- 0
pred[, "subject_id"] <- 0

meth <- make.method(imp_df)
meth["sbp_wk2"] <- "pmm"
meth["sbp_wk4"] <- "pmm"
meth["sbp_wk8"] <- "pmm"
meth["sbp_wk12"] <- "pmm"
meth["dbp_wk2"] <- "pmm"
meth["dbp_wk4"] <- "pmm"
meth["dbp_wk8"] <- "pmm"
meth["dbp_wk12"] <- "pmm"
meth["treatment_arm"] <- ""
meth["site_id"] <- ""
meth["randomization_stratum_sbp"] <- ""
meth["randomization_stratum_age"] <- ""
meth["sex"] <- ""
meth["race"] <- ""
meth["treatment_discontinued"] <- ""
meth["rescue_antihypertensive"] <- ""
meth["any_teae"] <- ""
meth["serious_ae"] <- ""

cat("Running mice with 100 imputations, 10 iterations...\n")
set.seed(20261123)
imp <- mice(imp_df, m = 100, maxit = 10, method = meth, 
            predictorMatrix = pred, printFlag = FALSE, seed = 20261123)

fit <- with(imp, lm(sbp_wk12 ~ treatment_arm + sbp_baseline + 
                     randomization_stratum_sbp + randomization_stratum_age + site_id))
pooled <- pool(fit)
summary_pooled <- summary(pooled, conf.int = TRUE)

# Get FMI from pooled object
fmi_vals <- pooled$pooled$fmi
names(fmi_vals) <- pooled$pooled$term
treat_fmi <- fmi_vals["treatment_arm1"]

treat_row <- summary_pooled[summary_pooled$term == "treatment_arm1", ]
if (nrow(treat_row) > 0) {
  cat("\n=== R mice (100 imp, 10 it) Results ===\n")
  cat(sprintf("Treatment effect: %.4f mmHg\n", treat_row$estimate))
  cat(sprintf("SE: %.4f\n", treat_row$std.error))
  cat(sprintf("95%% CI: [%.4f, %.4f]\n", treat_row$conf.low, treat_row$conf.high))
  cat(sprintf("df: %.2f\n", treat_row$df))
  cat(sprintf("p-value: %.6f\n", treat_row$p.value))
  cat(sprintf("FMI: %.4f\n", treat_fmi))
}

# Convergence: R-hat for key variables
# chainMean is [variables, iterations, chains]
cat("\n=== Convergence Diagnostics (R-hat) ===\n")
for (var in c("sbp_wk12", "dbp_wk12")) {
  if (var %in% dimnames(imp$chainMean)[[1]]) {
    # Extract chains: [iterations, chains] for this variable
    chains <- imp$chainMean[var, , ]  # iterations x chains
    n_iter <- nrow(chains)
    n_chains <- ncol(chains)
    
    chain_means <- colMeans(chains, na.rm = TRUE)
    overall_mean <- mean(chain_means)
    
    # Between-chain variance
    B <- n_iter * var(chain_means, na.rm = TRUE)
    
    # Within-chain variance
    chain_vars <- apply(chains, 2, function(x) var(x, na.rm = TRUE))
    W <- mean(chain_vars, na.rm = TRUE)
    
    if (W > 0) {
      var_hat <- (n_iter - 1) / n_iter * W + B / n_iter
      rhat <- sqrt(var_hat / W)
      cat(sprintf("%s R-hat: %.4f (B=%.4f, W=%.4f)\n", var, rhat, B, W))
    }
    # Show last iteration means per chain
    cat(sprintf("%s last iteration chain means (first 5): ", var))
    cat(sprintf("%.2f ", tail(chains, 1)[1:min(5, n_chains)]))
    cat("\n")
  }
}

# V2 comparison
cat("\n=== Comparison ===\n")
cat("V2 Python:   -3.308 mmHg (SE 1.046), 95% CI [-5.358, -1.257], df=30098, FMI=0.0574\n")
if (nrow(treat_row) > 0) {
  cat(sprintf("R mice:      %.3f mmHg (SE %.3f), 95%% CI [%.3f, %.3f], df=%.1f, FMI=%.4f\n",
       treat_row$estimate, treat_row$std.error, treat_row$conf.low, treat_row$conf.high, 
       treat_row$df, treat_fmi))
  cat(sprintf("Difference:  %.3f mmHg (%.1f%% relative)\n", 
       abs(-3.308 - treat_row$estimate), abs(-3.308 - treat_row$estimate) / abs(treat_row$estimate) * 100))
}

cat("\n=== Validation Complete ===\n")