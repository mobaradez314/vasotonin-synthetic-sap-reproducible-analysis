#!/usr/bin/env Rscript
# R Validation Script for VASOTONIN Primary MMRM
# This script runs the mmrm R package on the VASOTONIN data
# and compares with the Python implementation and reference R results.
#
# Usage: Rscript scripts/r_validation_mmrM.R [--library-path PATH]
#
# The script uses .libPaths() to find packages. If packages are installed
# in a project-specific library (e.g., via renv), set R_LIBS_USER or
# use --library-path to specify the library location.

# Parse command line arguments
args <- commandArgs(trailingOnly = TRUE)
lib_path <- NULL
for (i in seq_along(args)) {
  if (args[i] == "--library-path" && i < length(args)) {
    lib_path <- args[i + 1]
  }
}

# Set library path if provided
if (!is.null(lib_path)) {
  .libPaths(c(lib_path, .libPaths()))
  cat(sprintf("Using library path: %s\n", lib_path))
} else {
  cat(sprintf("Using default library paths: %s\n", paste(.libPaths(), collapse = ": ")))
}

# Load required packages
suppressPackageStartupMessages({
  library(jsonlite)
})

required_packages <- c("mmrm", "dplyr", "tidyr", "readr", "emmeans")
for (pkg in required_packages) {
  suppressPackageStartupMessages(library(pkg, character.only = TRUE))
}
cat("All required packages loaded successfully\n")

# Validation tolerances (declared upfront)
TOL_EST <- 1e-6
TOL_SE <- 1e-6
TOL_DF <- 1e-4
TOL_P <- 1e-6
TOL_COV_ABS <- 1e-4
TOL_COV_REL <- 1e-4
TOL_FIXEF_ABS <- 1e-4
TOL_FIXEF_REL <- 1e-4

# Read the data
df <- read_csv("inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv", show_col_types = FALSE)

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
    # Match reference factor coding: "high"/"old" as reference levels
    randomization_stratum_sbp = factor(randomization_stratum_sbp, levels = c("high", "low")),
    randomization_stratum_age = factor(randomization_stratum_age, levels = c("old", "young")),
    site_id = factor(site_id),
    sbp_baseline_centered = sbp_baseline - mean(sbp_baseline, na.rm = TRUE)
  ) %>%
  filter(!is.na(sbp))

# Print summary
cat(sprintf("Observations: %d\n", nrow(long_df)))
cat(sprintf("Subjects: %d\n", length(unique(long_df$subject_id))))
cat("Obs per visit:\n")
print(table(long_df$visit))
cat("Obs per arm:\n")
print(table(long_df$treatment_arm))

# Fit MMRM with Kenward-Roger df (as specified in SAP)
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
library(emmeans)
emm <- emmeans(fit_kr, ~ treatment_arm | visit)
cat("\n=== Estimated marginal means ===\n")
print(emm)

# Week 12 contrast - use emmeans subsetting
emm_wk12 <- emmeans(fit_kr, ~ treatment_arm | visit, at = list(visit = "sbp_wk12"))
contrast_wk12 <- contrast(emm_wk12, method = "pairwise")
cat("\n=== Week 12 contrast (KR) ===\n")
print(contrast_wk12)

# Extract contrast results properly using as.data.frame
kr_df <- as.data.frame(contrast_wk12)
kr_ci <- confint(contrast_wk12)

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

sat_df <- as.data.frame(contrast_wk12_sat)
sat_ci <- confint(contrast_wk12_sat)

# Extract covariance matrices (visit-level)
cov_kr <- as.matrix(vcov(fit_kr, type = "conditional"))
cov_sat <- as.matrix(vcov(fit_sat, type = "conditional"))

# Get visit-level covariance (4x4 for the 4 visits)
# The covariance matrix from vcov is for fixed effects. We need the visit covariance.
# For mmrm, the visit covariance is in the model object as fit$cov
visit_cov_kr <- fit_kr$cov
visit_cov_sat <- fit_sat$cov

# Fixed effects
fixef_kr <- as.data.frame(summary(fit_kr)$coefficients)
fixef_kr$`_row` <- rownames(fixef_kr)
fixef_sat <- as.data.frame(summary(fit_sat)$coefficients)
fixef_sat$`_row` <- rownames(fixef_sat)

# Save results for comparison (RDS format - original)
results_rds <- list(
  kr_contrast = list(
    estimate = as.numeric(kr_df$estimate),
    se = as.numeric(kr_df$SE),
    df = as.numeric(kr_df$df),
    t = as.numeric(kr_df$t.ratio),
    p = as.numeric(kr_df$p.value),
    ci_lower = as.numeric(kr_ci$lower.CL),
    ci_upper = as.numeric(kr_ci$upper.CL)
  ),
  sat_contrast = list(
    estimate = as.numeric(sat_df$estimate),
    se = as.numeric(sat_df$SE),
    df = as.numeric(sat_df$df),
    t = as.numeric(sat_df$t.ratio),
    p = as.numeric(sat_df$p.value),
    ci_lower = as.numeric(sat_ci$lower.CL),
    ci_upper = as.numeric(sat_ci$upper.CL)
  ),
  covariance = visit_cov_kr,
  fixed_effects = fixef_kr
)

saveRDS(results_rds, "results/local_only/r_mmrm_validation.rds")
cat("\n=== Results saved to r_mmrm_validation.rds ===\n")

# Also save as JSON for easier comparison
# Convert covariance matrices to proper nested list format
cov_kr_list <- lapply(1:nrow(visit_cov_kr), function(i) as.numeric(visit_cov_kr[i, ]))
cov_sat_list <- lapply(1:nrow(visit_cov_sat), function(i) as.numeric(visit_cov_sat[i, ]))
names(cov_kr_list) <- rownames(visit_cov_kr)
names(cov_sat_list) <- rownames(visit_cov_sat)
results_json <- list(
  r_mmrm_kenward_roger = list(
    estimate_treatment_effect = as.numeric(kr_df$estimate),
    se = as.numeric(kr_df$SE),
    df = as.numeric(kr_df$df),
    p_value = as.numeric(kr_df$p.value),
    method = paste("full Kenward-Roger (mmrm", packageVersion("mmrm"), ")"),
    contrast = "treatment_arm0 - treatment_arm1",
    ci_lower = as.numeric(kr_ci$lower.CL),
    ci_upper = as.numeric(kr_ci$upper.CL)
  ),
  r_mmrm_satterthwaite = list(
    estimate_treatment_effect = as.numeric(sat_df$estimate),
    se = as.numeric(sat_df$SE),
    df = as.numeric(sat_df$df),
    p_value = as.numeric(sat_df$p.value),
    method = paste("Satterthwaite (mmrm", packageVersion("mmrm"), ")"),
    contrast = "treatment_arm0 - treatment_arm1",
    ci_lower = as.numeric(sat_ci$lower.CL),
    ci_upper = as.numeric(sat_ci$upper.CL)
  ),
  covariance_kr = cov_kr_list,
  covariance_sat = cov_sat_list,
  fixed_effects_kr = fixef_kr,
  fixed_effects_sat = fixef_sat,
  package_versions = list(
    mmrm = as.character(packageVersion("mmrm")),
    emmeans = as.character(packageVersion("emmeans")),
    dplyr = as.character(packageVersion("dplyr")),
    tidyr = as.character(packageVersion("tidyr")),
    readr = as.character(packageVersion("readr")),
    TMB = as.character(packageVersion("TMB")),
    R = R.version.string
  )
)

write_json(results_json, "results/local_only/r_mmrm_validation.json", pretty = TRUE, digits = 10)
cat("=== Results saved to r_mmrm_validation.json ===\n")

# ==============================================================================
# VALIDATION FUNCTIONS
# ==============================================================================

# Compare two matrices element-wise
compare_matrices <- function(computed, reference, name, tol_abs = TOL_COV_ABS, tol_rel = TOL_COV_REL) {
  cat(sprintf("\n=== %s Matrix Comparison ===\n", name))
  
  # Convert reference to matrix if it's a list of lists
  if (is.list(reference) && !is.matrix(reference)) {
    reference <- do.call(rbind, reference)
  }
  
  # Check dimensions
  if (!is.matrix(computed) || !is.matrix(reference)) {
    cat(sprintf("FAIL: %s - one or both inputs are not matrices\n", name))
    return(list(pass = FALSE, max_abs_diff = NA, max_rel_diff = NA))
  }
  
  if (nrow(computed) != nrow(reference) || ncol(computed) != ncol(reference)) {
    cat(sprintf("FAIL: %s - dimension mismatch: computed %dx%d vs reference %dx%d\n",
                name, nrow(computed), ncol(computed), nrow(reference), ncol(reference)))
    return(list(pass = FALSE, max_abs_diff = NA, max_rel_diff = NA))
  }
  
  # Check 4x4 for visit covariance
  expected_dim <- 4
  if (nrow(computed) != expected_dim || ncol(computed) != expected_dim) {
    cat(sprintf("FAIL: %s - expected %dx%d matrix, got %dx%d\n",
                name, expected_dim, expected_dim, nrow(computed), ncol(computed)))
    return(list(pass = FALSE, max_abs_diff = NA, max_rel_diff = NA))
  }
  
  # Check finite values
  if (any(!is.finite(computed)) || any(!is.finite(reference))) {
    cat(sprintf("FAIL: %s - non-finite values detected\n", name))
    return(list(pass = FALSE, max_abs_diff = NA, max_rel_diff = NA))
  }
  
  # Check symmetry (within tolerance)
  sym_diff <- max(abs(computed - t(computed)))
  if (sym_diff > tol_abs) {
    cat(sprintf("FAIL: %s - matrix not symmetric (max asymmetry: %.2e)\n", name, sym_diff))
    return(list(pass = FALSE, max_abs_diff = NA, max_rel_diff = NA))
  }
  
  # Element-wise comparison
  abs_diff <- abs(computed - reference)
  rel_diff <- abs_diff / pmax(abs(reference), 1e-12)
  max_abs_diff <- max(abs_diff)
  max_rel_diff <- max(rel_diff)
  
  cat(sprintf("%s: %dx%d matrix, %d elements checked\n", name, nrow(computed), ncol(computed), nrow(computed) * ncol(computed)))
  cat(sprintf("  Max absolute difference: %.2e (tol: %.0e) %s\n",
              max_abs_diff, tol_abs, ifelse(max_abs_diff < tol_abs, "PASS", "FAIL")))
  cat(sprintf("  Max relative difference: %.2e (tol: %.0e) %s\n",
              max_rel_diff, tol_rel, ifelse(max_rel_diff < tol_rel, "PASS", "FAIL")))
  
  # Element-by-element detail for first few
  for (i in 1:min(3, nrow(computed))) {
    for (j in 1:min(3, ncol(computed))) {
      cat(sprintf("  [%d,%d]: computed=%.10f ref=%.10f abs=%.2e rel=%.2e\n",
                  i, j, computed[i,j], reference[i,j], abs_diff[i,j], rel_diff[i,j]))
    }
  }
  
  pass <- (max_abs_diff < tol_abs) && (max_rel_diff < tol_rel)
  if (!pass) {
    cat(sprintf("FAIL: %s - differences exceed tolerances\n", name))
  } else {
    cat(sprintf("PASS: %s - all elements within tolerances\n", name))
  }
  
  return(list(pass = pass, max_abs_diff = max_abs_diff, max_rel_diff = max_rel_diff))
}

# Compare fixed effects by matching coefficient names
compare_fixed_effects <- function(computed_df, reference_list, method_name, tol_abs = TOL_FIXEF_ABS, tol_rel = TOL_FIXEF_REL) {
  cat(sprintf("\n=== %s Fixed Effects Comparison ===\n", method_name))
  
  # Build reference lookup by coefficient name
  ref_lookup <- list()
  for (item in reference_list) {
    coef_name <- item$`_row`
    ref_val <- item$fixef_kr
    if (is.null(ref_val)) ref_val <- item$fixef_sat
    if (!is.null(coef_name) && !is.null(ref_val)) {
      ref_lookup[[coef_name]] <- ref_val
    }
  }
  
  if (length(ref_lookup) == 0) {
    cat(sprintf("FAIL: %s - no reference coefficients found\n", method_name))
    return(list(pass = FALSE, n_checked = 0, max_abs_diff = NA, max_rel_diff = NA))
  }
  
  cat(sprintf("Reference has %d coefficients\n", length(ref_lookup)))
  
  # Check computed dataframe has required columns
  if (!"_row" %in% names(computed_df) || !"Estimate" %in% names(computed_df)) {
    cat(sprintf("FAIL: %s - computed data frame missing _row or Estimate columns\n", method_name))
    return(list(pass = FALSE, n_checked = 0, max_abs_diff = NA, max_rel_diff = NA))
  }
  
  # Match by coefficient name
  n_checked <- 0
  max_abs_diff <- 0
  max_rel_diff <- 0
  all_pass <- TRUE
  missing_in_computed <- c()
  extra_in_computed <- c()
  
  # Check each reference coefficient exists in computed
  for (coef_name in names(ref_lookup)) {
    ref_val <- ref_lookup[[coef_name]]
    matches <- computed_df[computed_df$`_row` == coef_name, ]
    
    if (nrow(matches) == 0) {
      missing_in_computed <- c(missing_in_computed, coef_name)
      all_pass <- FALSE
    } else if (nrow(matches) > 1) {
      cat(sprintf("FAIL: %s - duplicate coefficient: %s\n", method_name, coef_name))
      all_pass <- FALSE
    } else {
      comp_val <- matches$Estimate[1]
      if (!is.finite(comp_val) || !is.finite(ref_val)) {
        cat(sprintf("FAIL: %s - non-finite value for %s\n", method_name, coef_name))
        all_pass <- FALSE
      } else {
        abs_diff <- abs(comp_val - ref_val)
        rel_diff <- abs_diff / max(abs(ref_val), 1e-12)
        max_abs_diff <- max(max_abs_diff, abs_diff)
        max_rel_diff <- max(max_rel_diff, rel_diff)
        n_checked <- n_checked + 1
        
        if (abs_diff >= tol_abs || rel_diff >= tol_rel) {
          cat(sprintf("  FAIL: %s - computed=%.10f ref=%.10f abs=%.2e rel=%.2e (tol_abs=%.0e tol_rel=%.0e)\n",
                      coef_name, comp_val, ref_val, abs_diff, rel_diff, tol_abs, tol_rel))
          all_pass <- FALSE
        }
      }
    }
  }
  
  # Check for extra coefficients in computed
  for (coef_name in computed_df$`_row`) {
    if (!coef_name %in% names(ref_lookup)) {
      extra_in_computed <- c(extra_in_computed, coef_name)
    }
  }
  
  if (length(extra_in_computed) > 0) {
    cat(sprintf("FAIL: %s - unexpected coefficients: %s\n", method_name, paste(extra_in_computed, collapse = ", ")))
    all_pass <- FALSE
  }
  
  if (length(missing_in_computed) > 0) {
    cat(sprintf("FAIL: %s - missing coefficients: %s\n", method_name, paste(missing_in_computed, collapse = ", ")))
    all_pass <- FALSE
  }
  
  cat(sprintf("Coefficients checked: %d (expected: %d)\n", n_checked, length(ref_lookup)))
  cat(sprintf("  Max absolute difference: %.2e (tol: %.0e) %s\n",
              max_abs_diff, tol_abs, ifelse(max_abs_diff < tol_abs, "PASS", "FAIL")))
  cat(sprintf("  Max relative difference: %.2e (tol: %.0e) %s\n",
              max_rel_diff, tol_rel, ifelse(max_rel_diff < tol_rel, "PASS", "FAIL")))
  
  if (all_pass) {
    cat(sprintf("PASS: %s - all %d coefficients match within tolerances\n", method_name, n_checked))
  } else {
    cat(sprintf("FAIL: %s - coefficient mismatch detected\n", method_name))
  }
  
  return(list(pass = all_pass, n_checked = n_checked, max_abs_diff = max_abs_diff, max_rel_diff = max_rel_diff))
}

# Load reference results for comparison
ref_path <- "audit/independent_statistical_validation/r_mmrm_validation_results.json"
if (!file.exists(ref_path)) {
  cat(sprintf("\nFAIL: Reference file not found: %s\n", ref_path))
  quit(status = 1)
}

ref <- read_json(ref_path)
cat("\n=== COMPARISON WITH REFERENCE RESULTS ===\n")
cat(sprintf("Reference file: %s\n", ref_path))

# Track all validation results
all_validations <- list()

# 1. Kenward-Roger contrast comparison
cat("\n--- Kenward-Roger Contrast ---\n")
kr_est_diff <- abs(results_json$r_mmrm_kenward_roger$estimate_treatment_effect[[1]] - ref$r_mmrm_kenward_roger$estimate_treatment_effect)
kr_se_diff <- abs(results_json$r_mmrm_kenward_roger$se[[1]] - ref$r_mmrm_kenward_roger$se)
kr_df_diff <- abs(results_json$r_mmrm_kenward_roger$df[[1]] - ref$r_mmrm_kenward_roger$df)
kr_p_diff <- abs(results_json$r_mmrm_kenward_roger$p_value[[1]] - ref$r_mmrm_kenward_roger$p_value)

cat(sprintf("KR Estimate diff: %.2e (tol: %.0e) %s\n", kr_est_diff, TOL_EST, ifelse(kr_est_diff < TOL_EST, "PASS", "FAIL")))
cat(sprintf("KR SE diff: %.2e (tol: %.0e) %s\n", kr_se_diff, TOL_SE, ifelse(kr_se_diff < TOL_SE, "PASS", "FAIL")))
cat(sprintf("KR DF diff: %.2e (tol: %.0e) %s\n", kr_df_diff, TOL_DF, ifelse(kr_df_diff < TOL_DF, "PASS", "FAIL")))
cat(sprintf("KR p-value diff: %.2e (tol: %.0e) %s\n", kr_p_diff, TOL_P, ifelse(kr_p_diff < TOL_P, "PASS", "FAIL")))

kr_pass <- (kr_est_diff < TOL_EST) && (kr_se_diff < TOL_SE) && (kr_df_diff < TOL_DF) && (kr_p_diff < TOL_P)
all_validations$kr_contrast <- kr_pass

# 2. Satterthwaite contrast comparison
cat("\n--- Satterthwaite Contrast ---\n")
sat_est_diff <- abs(results_json$r_mmrm_satterthwaite$estimate_treatment_effect[[1]] - ref$r_mmrm_satterthwaite$estimate_treatment_effect)
sat_se_diff <- abs(results_json$r_mmrm_satterthwaite$se[[1]] - ref$r_mmrm_satterthwaite$se)
sat_df_diff <- abs(results_json$r_mmrm_satterthwaite$df[[1]] - ref$r_mmrm_satterthwaite$df)
sat_p_diff <- abs(results_json$r_mmrm_satterthwaite$p_value[[1]] - ref$r_mmrm_satterthwaite$p_value)

cat(sprintf("SAT Estimate diff: %.2e (tol: %.0e) %s\n", sat_est_diff, TOL_EST, ifelse(sat_est_diff < TOL_EST, "PASS", "FAIL")))
cat(sprintf("SAT SE diff: %.2e (tol: %.0e) %s\n", sat_se_diff, TOL_SE, ifelse(sat_se_diff < TOL_SE, "PASS", "FAIL")))
cat(sprintf("SAT DF diff: %.2e (tol: %.0e) %s\n", sat_df_diff, TOL_DF, ifelse(sat_df_diff < TOL_DF, "PASS", "FAIL")))
cat(sprintf("SAT p-value diff: %.2e (tol: %.0e) %s\n", sat_p_diff, TOL_P, ifelse(sat_p_diff < TOL_P, "PASS", "FAIL")))

sat_pass <- (sat_est_diff < TOL_EST) && (sat_se_diff < TOL_SE) && (sat_df_diff < TOL_DF) && (sat_p_diff < TOL_P)
all_validations$sat_contrast <- sat_pass

# 3. Covariance matrix comparison - KR
cov_kr_computed <- visit_cov_kr
cov_kr_ref <- matrix(unlist(ref$covariance_kr), nrow = 4, ncol = 4, byrow = TRUE)
kr_cov_result <- compare_matrices(cov_kr_computed, cov_kr_ref, "Covariance (KR)")
all_validations$kr_cov <- kr_cov_result$pass

# 4. Covariance matrix comparison - Satterthwaite
cov_sat_computed <- visit_cov_sat
cov_sat_ref <- matrix(unlist(ref$covariance_sat), nrow = 4, ncol = 4, byrow = TRUE)
sat_cov_result <- compare_matrices(cov_sat_computed, cov_sat_ref, "Covariance (Satterthwaite)")
all_validations$sat_cov <- sat_cov_result$pass

# 5. Fixed effects comparison - KR
kr_fe_result <- compare_fixed_effects(fixef_kr, ref$fixed_effects_kr, "Fixed Effects (KR)")
all_validations$kr_fixef <- kr_fe_result$pass

# 6. Fixed effects comparison - Satterthwaite
sat_fe_result <- compare_fixed_effects(fixef_sat, ref$fixed_effects_sat, "Fixed Effects (Satterthwaite)")
all_validations$sat_fixef <- sat_fe_result$pass

# Overall result
cat("\n=== VALIDATION SUMMARY ===\n")
for (name in names(all_validations)) {
  status <- ifelse(all_validations[[name]], "PASS", "FAIL")
  cat(sprintf("  %s: %s\n", name, status))
}

overall_pass <- all(unlist(all_validations))

cat(sprintf("\n=== OVERALL: %s ===\n", ifelse(overall_pass, "PASS", "FAIL")))

if (!overall_pass) {
  cat("ERROR: One or more validations failed!\n")
  quit(status = 1)
}

cat("Done.\n")