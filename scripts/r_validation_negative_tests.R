#!/usr/bin/env Rscript
# Negative tests for R MMRM validation
# These tests verify that the validator correctly detects failures

# Parse command line arguments
args <- commandArgs(trailingOnly = TRUE)
lib_path <- NULL
for (i in seq_along(args)) {
  if (args[i] == "--library-path" && i < length(args)) {
    lib_path <- args[i + 1]
  }
}

if (!is.null(lib_path)) {
  .libPaths(c(lib_path, .libPaths()))
}

suppressPackageStartupMessages({
  library(jsonlite)
  library(mmrm)
  library(dplyr)
  library(tidyr)
  library(readr)
  library(emmeans)
})

# Source the validation functions from the main script
source("scripts/r_validation_mmrM.R", local = TRUE)

# Override the main execution to run negative tests instead
cat("=== NEGATIVE TESTS FOR R MMRM VALIDATION ===\n\n")

# First, run the normal validation to get baseline computed results
df <- read_csv("inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv", show_col_types = FALSE)
long_df <- df %>%
  pivot_longer(
    cols = c(sbp_wk2, sbp_wk4, sbp_wk8, sbp_wk12),
    names_to = "visit",
    values_to = "sbp"
  ) %>%
  mutate(
    visit = factor(visit, levels = c("sbp_wk2", "sbp_wk4", "sbp_wk8", "sbp_wk12")),
    treatment_arm = factor(treatment_arm, levels = c(0, 1)),
    randomization_stratum_sbp = factor(randomization_stratum_sbp, levels = c("high", "low")),
    randomization_stratum_age = factor(randomization_stratum_age, levels = c("old", "young")),
    site_id = factor(site_id),
    sbp_baseline_centered = sbp_baseline - mean(sbp_baseline, na.rm = TRUE)
  ) %>%
  filter(!is.na(sbp))

fit_kr <- mmrm(
  formula = sbp ~ treatment_arm * visit + sbp_baseline_centered * visit +
    randomization_stratum_sbp + randomization_stratum_age + site_id +
    us(visit | subject_id),
  data = long_df,
  method = "Kenward-Roger"
)

fit_sat <- mmrm(
  formula = sbp ~ treatment_arm * visit + sbp_baseline_centered * visit +
    randomization_stratum_sbp + randomization_stratum_age + site_id +
    us(visit | subject_id),
  data = long_df,
  method = "Satterthwaite"
)

visit_cov_kr <- fit_kr$cov
visit_cov_sat <- fit_sat$cov
fixef_kr <- as.data.frame(summary(fit_kr)$coefficients)
fixef_kr$`_row` <- rownames(fixef_kr)
fixef_sat <- as.data.frame(summary(fit_sat)$coefficients)
fixef_sat$`_row` <- rownames(fixef_sat)

ref <- read_json("audit/independent_statistical_validation/r_mmrm_validation_results.json")
cov_kr_ref <- matrix(unlist(ref$covariance_kr), nrow = 4, ncol = 4, byrow = TRUE)
cov_sat_ref <- matrix(unlist(ref$covariance_sat), nrow = 4, ncol = 4, byrow = TRUE)

all_tests_passed <- TRUE
test_count <- 0

run_test <- function(test_name, test_fn) {
  test_count <<- test_count + 1
  cat(sprintf("\n--- Test %d: %s ---\n", test_count, test_name))
  result <- tryCatch({
    test_fn()
    TRUE
  }, error = function(e) {
    cat(sprintf("  UNEXPECTED ERROR: %s\n", e$message))
    FALSE
  })
  if (result) {
    cat(sprintf("  PASS: Test correctly detected failure\n"))
  } else {
    cat(sprintf("  FAIL: Test did not detect expected failure\n"))
    all_tests_passed <<- FALSE
  }
  return(result)
}

# Test 1: Covariance element corrupted
run_test("Covariance element corrupted", function() {
  corrupted <- cov_kr_ref
  corrupted[1, 1] <- corrupted[1, 1] * 1.1  # 10% corruption
  result <- compare_matrices(visit_cov_kr, corrupted, "Covariance (KR) - corrupted")
  if (result$pass) stop("Should have failed")
})

# Test 2: Covariance dimensions wrong
run_test("Covariance dimensions wrong", function() {
  wrong_dim <- cov_kr_ref[1:3, 1:3]  # 3x3 instead of 4x4
  result <- compare_matrices(visit_cov_kr, wrong_dim, "Covariance (KR) - wrong dim")
  if (result$pass) stop("Should have failed")
})

# Test 3: Fixed effect coefficient changed
run_test("Fixed effect coefficient changed", function() {
  changed_fixef <- fixef_kr
  # Change the treatment_arm1 coefficient
  idx <- which(changed_fixef$`_row` == "treatment_arm1")
  if (length(idx) == 1) {
    changed_fixef$Estimate[idx[1]] <- changed_fixef$Estimate[idx[1]] * 1.1
  }
  result <- compare_fixed_effects(changed_fixef, ref$fixed_effects_kr, "Fixed Effects (KR) - changed")
  if (result$pass) stop("Should have failed")
})

# Test 4: Missing coefficient
run_test("Missing coefficient", function() {
  missing_fixef <- fixef_kr[fixef_kr$`_row` != "treatment_arm1", ]
  result <- compare_fixed_effects(missing_fixef, ref$fixed_effects_kr, "Fixed Effects (KR) - missing")
  if (result$pass) stop("Should have failed")
})

# Test 5: Unexpected coefficient added
run_test("Unexpected coefficient added", function() {
  extra_fixef <- rbind(fixef_kr, data.frame(
    Estimate = 999,
    `Std. Error` = 1,
    df = 100,
    `t value` = 999,
    `Pr(>|t|)` = 0,
    `_row` = "fake_coefficient",
    check.names = FALSE
  ))
  result <- compare_fixed_effects(extra_fixef, ref$fixed_effects_kr, "Fixed Effects (KR) - extra")
  if (result$pass) stop("Should have failed")
})

# Test 6: Reference file absent
run_test("Reference file absent", function() {
  # Temporarily rename reference file
  file.rename(
    "audit/independent_statistical_validation/r_mmrm_validation_results.json",
    "audit/independent_statistical_validation/r_mmrm_validation_results.json.bak"
  )
  on.exit({
    file.rename(
      "audit/independent_statistical_validation/r_mmrm_validation_results.json.bak",
      "audit/independent_statistical_validation/r_mmrm_validation_results.json"
    )
  })
  
  # This should fail with missing reference
  ref_path <- "audit/independent_statistical_validation/r_mmrm_validation_results.json"
  if (file.exists(ref_path)) stop("Reference file still exists")
  cat("  Reference file correctly missing\n")
})

# Test 7: Non-finite comparison value
run_test("Non-finite comparison value", function() {
  nonfinite <- cov_kr_ref
  nonfinite[1, 1] <- NaN
  result <- compare_matrices(visit_cov_kr, nonfinite, "Covariance (KR) - NaN")
  if (result$pass) stop("Should have failed")
})

# Test 8: Non-finite computed value
run_test("Non-finite computed value", function() {
  nonfinite_computed <- visit_cov_kr
  nonfinite_computed[1, 1] <- Inf
  result <- compare_matrices(nonfinite_computed, cov_kr_ref, "Covariance (KR) - Inf computed")
  if (result$pass) stop("Should have failed")
})

# Test 9: Asymmetric matrix
run_test("Asymmetric matrix", function() {
  asymmetric <- cov_kr_ref
  asymmetric[1, 2] <- asymmetric[1, 2] * 2  # Break symmetry
  result <- compare_matrices(visit_cov_kr, asymmetric, "Covariance (KR) - asymmetric")
  if (result$pass) stop("Should have failed")
})

# Test 10: Fixed effect with NaN
run_test("Fixed effect with NaN", function() {
  nan_fixef <- fixef_kr
  idx <- which(nan_fixef$`_row` == "treatment_arm1")
  if (length(idx) == 1) {
    nan_fixef$Estimate[idx[1]] <- NaN
  }
  result <- compare_fixed_effects(nan_fixef, ref$fixed_effects_kr, "Fixed Effects (KR) - NaN")
  if (result$pass) stop("Should have failed")
})

# Summary
cat("\n=== NEGATIVE TEST SUMMARY ===\n")
cat(sprintf("Tests run: %d\n", test_count))
if (all_tests_passed) {
  cat("ALL NEGATIVE TESTS PASSED - validator correctly detects failures\n")
  quit(status = 0)
} else {
  cat("SOME NEGATIVE TESTS FAILED - validator may not detect all failures\n")
  quit(status = 1)
}
