#!/usr/bin/env Rscript
# Negative tests for R MMRM validation
# These tests verify that the validator correctly detects failures
# Uses reusable helper module for comparison functions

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

# Source the reusable validation helper module (should have NO side effects)
source("scripts/r_validation_helpers.R", local = FALSE)

# Verify helper import has no side effects
if (!test_helper_import_isolation()) {
  cat("FAIL: Helper import produced side effects\n")
  quit(status = 1)
}

cat("=== NEGATIVE TESTS FOR R MMRM VALIDATION ===\n\n")

# First, run the normal analysis to get baseline computed results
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

# Load reference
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
  # Verify the mutation was introduced
  if (abs(corrupted[1, 1] - cov_kr_ref[1, 1]) < 1e-10) stop("Mutation not introduced")
  result <- compare_matrices(visit_cov_kr, corrupted, "Covariance (KR) - corrupted")
  if (result$pass) stop("Should have failed")
})

# Test 2: Covariance dimensions wrong
run_test("Covariance dimensions wrong", function() {
  wrong_dim <- cov_kr_ref[1:3, 1:3]  # 3x3 instead of 4x4
  # Verify the mutation was introduced
  if (nrow(wrong_dim) == 4) stop("Mutation not introduced")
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
  # Verify the mutation was introduced
  if (abs(changed_fixef$Estimate[idx[1]] - fixef_kr$Estimate[idx[1]]) < 1e-10) stop("Mutation not introduced")
  result <- compare_fixed_effects(changed_fixef, ref$fixed_effects_kr, "Fixed Effects (KR) - changed")
  if (result$pass) stop("Should have failed")
})

# Test 4: Missing coefficient
run_test("Missing coefficient", function() {
  missing_fixef <- fixef_kr[fixef_kr$`_row` != "treatment_arm1", ]
  # Verify the mutation was introduced
  if ("treatment_arm1" %in% missing_fixef$`_row`) stop("Mutation not introduced")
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
  # Verify the mutation was introduced
  if (!"fake_coefficient" %in% extra_fixef$`_row`) stop("Mutation not introduced")
  result <- compare_fixed_effects(extra_fixef, ref$fixed_effects_kr, "Fixed Effects (KR) - extra")
  if (result$pass) stop("Should have failed")
})

# Test 6: Missing reference file - invokes production load_reference function
run_test("Reference file absent", function() {
  # Create a temporary directory for test fixtures
  tmp_dir <- tempfile("rval_test_")
  dir.create(tmp_dir, recursive = TRUE)
  on.exit(unlink(tmp_dir, recursive = TRUE), add = TRUE)
  
  # Test with a NONEXISTENT path inside isolated temp dir
  nonexistent_path <- file.path(tmp_dir, "nonexistent_reference.json")
  
  # Verify the file truly doesn't exist
  if (file.exists(nonexistent_path)) stop("Test fixture setup failed: file unexpectedly exists")
  
  # Invoke the production reference-loading validator with nonexistent path
  # This should fail with missing reference error and quit(status=1)
  # We need to call it in a way that captures the quit
  result <- tryCatch({
    # Source the helper and call load_reference with our nonexistent path
    load_reference(nonexistent_path)
    FALSE  # Should not reach here
  }, error = function(e) {
    # quit() throws an error that we can catch
    # Check that it's the expected missing-reference error
    msg <- e$message
    if (grepl("Reference file not found", msg)) {
      cat("  Production validator correctly detected missing reference\n")
      TRUE
    } else {
      cat(sprintf("  UNEXPECTED ERROR TYPE: %s\n", msg))
      FALSE
    }
  })
  
  if (!result) stop("Should have detected missing reference")
})

# Test 7: Non-finite comparison value
run_test("Non-finite comparison value", function() {
  nonfinite <- cov_kr_ref
  nonfinite[1, 1] <- NaN
  # Verify the mutation was introduced
  if (is.finite(nonfinite[1, 1])) stop("Mutation not introduced")
  result <- compare_matrices(visit_cov_kr, nonfinite, "Covariance (KR) - NaN")
  if (result$pass) stop("Should have failed")
})

# Test 8: Non-finite computed value
run_test("Non-finite computed value", function() {
  nonfinite_computed <- visit_cov_kr
  nonfinite_computed[1, 1] <- Inf
  # Verify the mutation was introduced
  if (is.finite(nonfinite_computed[1, 1])) stop("Mutation not introduced")
  result <- compare_matrices(nonfinite_computed, cov_kr_ref, "Covariance (KR) - Inf computed")
  if (result$pass) stop("Should have failed")
})

# Test 9: Asymmetric matrix
run_test("Asymmetric matrix", function() {
  asymmetric <- cov_kr_ref
  asymmetric[1, 2] <- asymmetric[1, 2] * 2  # Break symmetry
  # Verify the mutation was introduced
  if (abs(asymmetric[1, 2] - asymmetric[2, 1]) < 1e-10) stop("Mutation not introduced")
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
  # Verify the mutation was introduced
  if (is.finite(nan_fixef$Estimate[idx[1]])) stop("Mutation not introduced")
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
