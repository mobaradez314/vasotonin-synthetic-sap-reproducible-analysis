# R Validation Script for VASOTONIN Primary MMRM
# This script runs the mmrm R package on the VASOTONIN data
# and compares with the Python implementation.

.libPaths(c("~/R/library", .libPaths()))

library(mmrm, lib.loc = "~/R/library")
library(dplyr)
library(tidyr)
library(readr)

# Read the data
df <- read_csv("inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv")

# Convert to long format
long_df <- df %>%
  pivot_longer(
    cols = c(sbp_wk2, sbp_wk4, sbp_wk8, sbp_wk12),
    names_to = "visit",
    values_to = "sbp"
  ) %>%
  mutate(
    visit = factor(visit, levels = c("sbp_wk2", "sbp_wk4", "sbp_wk8", "sbp_wk12")),
    treatment_arm = factor(treatment_arm, levels = c(0, 1)),
    randomization_stratum_sbp = factor(randomization_stratum_sbp, levels = c("low", "high")),
    randomization_stratum_age = factor(randomization_stratum_age, levels = c("young", "old")),
    site_id = factor(site_id),
    sbp_baseline_centered = sbp_baseline - mean(sbp_baseline, na.rm = TRUE)
  ) %>%
  filter(!is.na(sbp))

# Print summary
cat("Observations:", nrow(long_df), "\n")
cat("Subjects:", length(unique(long_df$subject_id)), "\n")
cat("Obs per visit:\n")
print(table(long_df$visit))
cat("Obs per arm:\n")
print(table(long_df$treatment_arm))

# Fit MMRM with Kenward-Roger df (as specified in SAP)
# mmrm::mmrm(sbp ~ treatment_arm * visit + sbp_baseline_centered * visit +
#   randomization_stratum_sbp + randomization_stratum_age + site_id +
#   us(visit | subject_id), data = long_df, method = "KR")

fit_kr <- mmrm(
  formula = sbp ~ treatment_arm * visit + sbp_baseline_centered * visit +
    randomization_stratum_sbp + randomization_stratum_age + site_id +
    us(visit | subject_id),
  data = long_df,
  method = "Kenward-Roger"
)

cat("\n=== Kenward-Roger fit ===\n")
print(summary(fit_kr))

# Get the Week 12 contrast
# Contrast: treatment_arm1 + treatment_arm1:visitsbp_wk12
# (difference at Week 12)

# Using emmeans for contrast
library(emmeans)

emm <- emmeans(fit_kr, ~ treatment_arm | visit)
cat("\n=== Estimated marginal means ===\n")
print(emm)

# Week 12 contrast - use emmeans subsetting
emm_wk12 <- emmeans(fit_kr, ~ treatment_arm | visit, at = list(visit = "sbp_wk12"))
contrast_wk12 <- contrast(emm_wk12, method = "pairwise")
cat("\n=== Week 12 contrast (KR) ===\n")
print(contrast_wk12)

# Also fit with Satterthwaite for comparison
fit_sat <- mmrm(
  formula = sbp ~ treatment_arm * visit + sbp_baseline_centered * visit +
    randomization_stratum_sbp + randomization_stratum_age + site_id +
    us(visit | subject_id),
  data = long_df,
  method = "Satterthwaite"
)

cat("\n=== Satterthwaite fit ===\n")
print(summary(fit_sat))

emm_sat <- emmeans(fit_sat, ~ treatment_arm | visit, at = list(visit = "sbp_wk12"))
contrast_wk12_sat <- contrast(emm_sat, method = "pairwise")
cat("\n=== Week 12 contrast (Satterthwaite) ===\n")
print(contrast_wk12_sat)

# Extract contrast results properly using as.data.frame
kr_df <- as.data.frame(contrast_wk12)
sat_df <- as.data.frame(contrast_wk12_sat)

# Save results for comparison
results <- list(
  kr_contrast = list(
    estimate = as.numeric(kr_df$estimate),
    se = as.numeric(kr_df$SE),
    df = as.numeric(kr_df$df),
    t = as.numeric(kr_df$t.ratio),
    p = as.numeric(kr_df$p.value),
    ci_lower = as.numeric(kr_df$lower.CL),
    ci_upper = as.numeric(kr_df$upper.CL)
  ),
  sat_contrast = list(
    estimate = as.numeric(sat_df$estimate),
    se = as.numeric(sat_df$SE),
    df = as.numeric(sat_df$df),
    t = as.numeric(sat_df$t.ratio),
    p = as.numeric(sat_df$p.value),
    ci_lower = as.numeric(sat_df$lower.CL),
    ci_upper = as.numeric(sat_df$upper.CL)
  ),
  covariance = as.matrix(vcov(fit_kr, type = "conditional")),
  fixed_effects = as.data.frame(summary(fit_kr)$coefficients)
)

saveRDS(results, "results/local_only/r_mmrm_validation.rds")

cat("\n=== Results saved to r_mmrm_validation.rds ===\n")
cat("Done.\n")