#!/usr/bin/env Rscript
# V2 Independent R Validation using mice package
# Compares V2 PMM/MICE implementation against R's established mice package

.libPaths(c("~/R/library", .libPaths()))
library(mice)

cat("=== V2 Independent R Validation ===\n")
cat("mice version:", as.character(packageVersion("mice")), "\n\n")

# Load the synthetic dataset
df <- read.csv("inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv", stringsAsFactors = FALSE)

# Convert categorical variables properly
cat_vars <- c("randomization_stratum_sbp", "randomization_stratum_age", "site_id", 
              "sex", "race", "treatment_arm", "treatment_discontinued", "rescue_antihypertensive",
              "any_teae", "serious_ae")
for (v in cat_vars) {
  if (v %in% names(df)) {
    df[[v]] <- as.factor(df[[v]])
  }
}

# Check missingness at Week 12
cat("Missing SBP Week 12:", sum(is.na(df$sbp_wk12)), "\n")
cat("Missing DBP Week 12:", sum(is.na(df$dbp_wk12)), "\n\n")

# Prepare data for mice - select relevant variables for imputation
imp_vars <- c("subject_id", "treatment_arm", "site_id",
              "randomization_stratum_sbp", "randomization_stratum_age",
              "age", "sex", "race", "bmi",
              "sbp_baseline", "dbp_baseline", "hr_baseline",
              "sbp_wk2", "sbp_wk4", "sbp_wk8", "sbp_wk12",
              "dbp_wk2", "dbp_wk4", "dbp_wk8", "dbp_wk12",
              "treatment_discontinued", "rescue_antihypertensive",
              "any_teae", "serious_ae")

imp_df <- df[, imp_vars]

# Set up predictor matrix for mice
# We want to impute SBP/DBP at visits 2,4,8,12 using all other variables
pred <- make.predictorMatrix(imp_df)

# Don't impute subject_id
pred["subject_id", ] <- 0
pred[, "subject_id"] <- 0

# For outcomes at each visit, use all other variables as predictors
# (mice will handle the chaining automatically)

# Set method to PMM for continuous outcomes
meth <- make.method(imp_df)
meth["sbp_wk2"] <- "pmm"
meth["sbp_wk4"] <- "pmm"
meth["sbp_wk8"] <- "pmm"
meth["sbp_wk12"] <- "pmm"
meth["dbp_wk2"] <- "pmm"
meth["dbp_wk4"] <- "pmm"
meth["dbp_wk8"] <- "pmm"
meth["dbp_wk12"] <- "pmm"

# For categorical variables, use appropriate methods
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

# Run mice
set.seed(20261123)
imp <- mice(imp_df, m = 100, maxit = 10, method = meth, 
            predictorMatrix = pred, printFlag = TRUE, seed = 20261123)

cat("\nMICE completed. Pooling results...\n")

# Fit ANCOVA in each imputed dataset
# Week 12 SBP ~ treatment_arm + sbp_baseline + randomization_stratum_sbp + 
#   randomization_stratum_age + site_id

fit <- with(imp, lm(sbp_wk12 ~ treatment_arm + sbp_baseline + 
                     randomization_stratum_sbp + randomization_stratum_age + site_id))

# Pool using Rubin's rules
pooled <- pool(fit)

# Extract treatment effect
summary_pooled <- summary(pooled, conf.int = TRUE)
cat("\n=== R mice Pooled Results (Week 12 SBP) ===\n")
print(summary_pooled)

# Get treatment arm coefficient
treat_row <- summary_pooled[summary_pooled$term == "treatment_arm", ]
if (nrow(treat_row) > 0) {
  cat("\nTreatment effect (R mice):", treat_row$estimate, "\n")
  cat("SE:", treat_row$std.error, "\n")
  cat("95% CI: [", treat_row$`2.5 %`, ",", treat_row$`97.5 %`, "]\n")
  cat("df:", treat_row$df, "\n")
  cat("p-value:", treat_row$p.value, "\n")
  
  # FMI
  fmi <- treat_row$fmi
  cat("FMI:", fmi, "\n")
}

# Convergence diagnostics
cat("\n=== Convergence Diagnostics ===\n")
# Plot trace lines (just print first few iterations)
for (var in c("sbp_wk12", "dbp_wk12")) {
  if (var %in% names(imp$chainMean)) {
    cat("\n", var, "chain means (first 5 iterations, first 5 imputations):\n")
    print(imp$chainMean[[var]][1:5, 1:5])
    cat(var, "chain vars (first 5 iterations, first 5 imputations):\n")
    print(imp$chainVar[[var]][1:5, 1:5])
  }
}

# Save imputed datasets for comparison
imp_datasets <- complete(imp, "all")
cat("\nNumber of imputed datasets:", length(imp_datasets), "\n")

# Compare V2 results
cat("\n=== V2 Python Results (for comparison) ===\n")
cat("V2 MAR MI: -3.308 mmHg (SE 1.046), 95% CI [-5.358, -1.257], df=30098, FMI=0.0574\n")

# Compute R-hat manually for key variables
cat("\n=== Manual R-hat Calculation (Gelman-Rubin) ===\n")
for (var in c("sbp_wk12", "dbp_wk12")) {
  if (var %in% names(imp$chainMean)) {
    chains <- imp$chainMean[[var]]  # iterations x imputations
    m <- ncol(chains)  # number of imputations (chains)
    n <- nrow(chains)  # number of iterations
    
    chain_means <- colMeans(chains)
    overall_mean <- mean(chain_means)
    
    # Between-chain variance
    B <- n * var(chain_means)
    
    # Within-chain variance
    chain_vars <- apply(chains, 2, var)
    W <- mean(chain_vars)
    
    if (W > 0) {
      var_hat <- (n - 1) / n * W + B / n
      rhat <- sqrt(var_hat / W)
      cat(var, "R-hat:", rhat, "\n")
    }
  }
}

# Also run with fewer imputations for quick comparison
cat("\n=== Quick comparison with 20 imputations ===\n")
set.seed(20261123)
imp20 <- mice(imp_df, m = 20, maxit = 10, method = meth, 
              predictorMatrix = pred, printFlag = FALSE, seed = 20261123)
fit20 <- with(imp20, lm(sbp_wk12 ~ treatment_arm + sbp_baseline + 
                         randomization_stratum_sbp + randomization_stratum_age + site_id))
pooled20 <- pool(fit20)
summary20 <- summary(pooled20, conf.int = TRUE)
treat_row20 <- summary20[summary20$term == "treatment_arm", ]
if (nrow(treat_row20) > 0) {
  cat("20 imputations - Treatment effect:", treat_row20$estimate, "\n")
  cat("SE:", treat_row20$std.error, "\n")
  cat("95% CI: [", treat_row20$`2.5 %`, ",", treat_row20$`97.5 %`, "]\n")
  cat("df:", treat_row20$df, "\n")
  cat("FMI:", treat_row20$fmi, "\n")
}

cat("\n=== Validation Complete ===\n")