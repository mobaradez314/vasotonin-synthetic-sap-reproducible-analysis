# R Validation Helper Functions
# Reusable comparison functions for R MMRM validation
# This module can be safely sourced without side effects (no analysis, no file I/O)

# Validation tolerances (declared upfront)
TOL_EST <- 1e-6
TOL_SE <- 1e-6
TOL_DF <- 1e-4
TOL_P <- 1e-6
TOL_COV_ABS <- 1e-4
TOL_COV_REL <- 1e-4
TOL_FIXEF_ABS <- 1e-4
TOL_FIXEF_REL <- 1e-4

# Compare two matrices element-wise
# Returns: list(pass, max_abs_diff, max_rel_diff)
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
# Returns: list(pass, n_checked, max_abs_diff, max_rel_diff)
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

# Test helper: verify no side effects from sourcing this module
# This should be called after sourcing to confirm isolation
test_helper_import_isolation <- function() {
  # Check that no analysis functions were run (no objects created in global env from analysis)
  # The only objects created should be the functions and constants defined above
  # We allow command-line args (args, lib_path, i) from calling scripts
  expected_objects <- c("TOL_EST", "TOL_SE", "TOL_DF", "TOL_P", "TOL_COV_ABS", "TOL_COV_REL",
                        "TOL_FIXEF_ABS", "TOL_FIXEF_REL",
                        "compare_matrices", "compare_fixed_effects", "load_reference", "test_helper_import_isolation",
                        "args", "lib_path", "i")  # args from calling script
  actual_objects <- ls(envir = .GlobalEnv)
  unexpected <- setdiff(actual_objects, expected_objects)
  
  if (length(unexpected) > 0) {
    cat(sprintf("WARNING: Unexpected objects in global env after sourcing helper: %s\n",
                paste(unexpected, collapse = ", ")))
    return(FALSE)
  }
  cat("Helper import isolation verified: no analysis side effects\n")
  return(TRUE)
}

# Load reference results with missing-reference validation
# Returns: parsed JSON reference object
# On missing/invalid reference: stops with error (catchable by tryCatch)
load_reference <- function(ref_path = "audit/independent_statistical_validation/r_mmrm_validation_results.json") {
  if (!file.exists(ref_path)) {
    stop(sprintf("Reference file not found: %s", ref_path))
  }
  ref <- read_json(ref_path)
  cat(sprintf("Reference file loaded: %s\n", ref_path))
  return(ref)
}
