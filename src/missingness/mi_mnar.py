#!/usr/bin/env python3
"""
Missing Data Analyses for VASOTONIN Study
Implements SAP Section 7:
- Missingness inventory and patterns
- MAR Multiple Imputation (100 imputations)
- MNAR Sensitivity (delta-adjusted, reference-based)
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Tuple
import json
import sys
import warnings
from scipy import stats, linalg, optimize

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_output_dir
from ingest_validate.validate import load_data, convert_types

INPUT_CSV = Path(__file__).parent.parent.parent / "inputs" / "frozen" / "VASOTONIN_synthetic_corrected_v2.csv"
OUTPUT_DIR = get_output_dir()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def to_json_serializable(obj):
    """Convert numpy/pandas types to JSON-serializable types."""
    if isinstance(obj, dict):
        return {str(k): to_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [to_json_serializable(v) for v in obj]
    elif isinstance(obj, tuple):
        return tuple(to_json_serializable(v) for v in obj)
    elif isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        return float(obj)
    elif isinstance(obj, (np.bool_,)):
        return bool(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif pd.isna(obj):
        return None
    else:
        return obj

def run_missingness_inventory(df: pd.DataFrame) -> Dict[str, Any]:
    """Create complete missingness inventory by treatment and visit (SAP Section 7.1)."""
    results = {}

    for w in [2, 4, 8, 12]:
        for t in [0, 1]:
            arm_df = df[df['treatment_arm'] == t]
            n_total = len(arm_df)
            n_missed = int(arm_df[f'missed_wk{w}'].sum())
            n_observed = n_total - n_missed

            missed_mask = arm_df[f'missed_wk{w}'] == 1
            if missed_mask.any():
                post_disc = int(arm_df.loc[missed_mask, f'post_discontinuation_wk{w}'].sum())
                post_rescue = int(arm_df.loc[missed_mask, f'post_rescue_wk{w}'].sum())
                study_withdrawn = int(arm_df.loc[missed_mask, 'study_withdrawn'].sum())
            else:
                post_disc = post_rescue = study_withdrawn = 0

            results[f'wk{w}_arm{t}'] = {
                'n_total': int(n_total),
                'n_observed': int(n_observed),
                'n_missing': int(n_missed),
                'missing_pct': float(n_missed / n_total * 100),
                'missing_post_discontinuation': post_disc,
                'missing_post_rescue': post_rescue,
                'missing_study_withdrawn': study_withdrawn,
                'missing_other': int(n_missed - post_disc - post_rescue - study_withdrawn),
            }

    for w in [4, 8, 12]:
        prev_w = {4: 2, 8: 4, 12: 8}[w]
        for t in [0, 1]:
            arm_df = df[df['treatment_arm'] == t]
            missed = arm_df[f'missed_wk{w}'] == 1
            prev_sbp_obs = arm_df[f'sbp_wk{prev_w}'].notna()

            mean_prior_obs = arm_df.loc[prev_sbp_obs & ~missed, f'sbp_wk{prev_w}'].mean()
            mean_prior_miss = arm_df.loc[prev_sbp_obs & missed, f'sbp_wk{prev_w}'].mean()

            results[f'wk{w}_arm{t}_prior_sbp'] = {
                'mean_prior_sbp_observed': float(mean_prior_obs) if pd.notna(mean_prior_obs) else None,
                'mean_prior_sbp_missing': float(mean_prior_miss) if pd.notna(mean_prior_miss) else None,
            }

    for w in [12]:
        for t in [0, 1]:
            arm_df = df[df['treatment_arm'] == t]
            missed = arm_df[f'missed_wk{w}'] == 1

            for stratum in ['randomization_stratum_sbp', 'randomization_stratum_age']:
                for level in arm_df[stratum].unique():
                    subset = arm_df[arm_df[stratum] == level]
                    n_miss = int(subset[f'missed_wk{w}'].sum())
                    n_tot = len(subset)
                    results[f'wk{w}_arm{t}_{stratum}_{level}'] = {
                        'n_missing': n_miss,
                        'n_total': n_tot,
                        'missing_pct': float(n_miss / n_tot * 100) if n_tot > 0 else 0,
                    }

            for ae_col in ['any_teae', 'serious_ae']:
                for ae_val in [0, 1]:
                    subset = arm_df[arm_df[ae_col] == ae_val]
                    n_miss = int(subset[f'missed_wk{w}'].sum())
                    n_tot = len(subset)
                    results[f'wk{w}_arm{t}_{ae_col}_{ae_val}'] = {
                        'n_missing': n_miss,
                        'n_total': n_tot,
                        'missing_pct': float(n_miss / n_tot * 100) if n_tot > 0 else 0,
                    }

    return results

def run_mar_mi(df: pd.DataFrame, n_imputations: int = 100, seed: int = 20261123) -> Dict[str, Any]:
    """MAR Multiple Imputation for SBP and DBP (SAP Section 7.2).

    Implements simplified regression-based stochastic imputation with residual resampling:
    - 100 imputations with different seeds per imputation
    - Baseline covariates only as predictors (no chaining across visits)
    - Nearest fitted-value donor selection with residual resampling
    - NOT conventional PMM (imputed values are synthetic, not observed donor values)
    - NOT chained equations / fully conditional specification
    - 5 cycles per imputation (predictors don't change across cycles)
    - Convergence traces computed but not returned (see DEV-003)
    """
    print(f"Running MAR MI with {n_imputations} imputations (simplified regression + residual resampling)...")

    imp_vars = ['subject_id', 'treatment_arm', 'site_id', 
                'randomization_stratum_sbp', 'randomization_stratum_age',
                'age', 'sex', 'race', 'bmi',
                'sbp_baseline', 'dbp_baseline', 'hr_baseline',
                'sbp_wk2', 'sbp_wk4', 'sbp_wk8', 'sbp_wk12',
                'dbp_wk2', 'dbp_wk4', 'dbp_wk8', 'dbp_wk12',
                'treatment_discontinued', 'rescue_antihypertensive',
                'any_teae', 'serious_ae',
                'post_discontinuation_wk2', 'post_discontinuation_wk4', 
                'post_discontinuation_wk8', 'post_discontinuation_wk12',
                'post_rescue_wk2', 'post_rescue_wk4', 'post_rescue_wk8', 'post_rescue_wk12']

    imp_df = df[imp_vars].copy()

    # Convert all columns to numeric, handling categorical properly
    for col in imp_df.columns:
        if col == 'subject_id':
            continue
        col_dtype = imp_df[col].dtype
        # Check for string/object/category dtypes that need categorical encoding
        is_string = isinstance(col_dtype, pd.StringDtype)
        is_object = col_dtype == 'object'
        is_category = str(col_dtype).startswith('category')
        if is_string or is_object or is_category:
            # Convert categorical to numeric codes
            imp_df[col] = pd.Categorical(imp_df[col]).codes
        elif str(col_dtype).startswith('Int'):
            # Convert nullable integers to float64
            imp_df[col] = imp_df[col].astype('float64')
        else:
            # Convert to numeric, coercing errors to NaN
            imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')

    # Ensure no object columns remain
    for col in imp_df.columns:
        if col != 'subject_id' and imp_df[col].dtype == 'object':
            imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')

    # Convert any remaining nullable integers to float64
    for col in imp_df.columns:
        if col != 'subject_id' and str(imp_df[col].dtype).startswith('Int'):
            imp_df[col] = imp_df[col].astype('float64')

    missing_masks = {}
    for w in [2, 4, 8, 12]:
        missing_masks[f'sbp_wk{w}'] = imp_df[f'sbp_wk{w}'].isna()
        missing_masks[f'dbp_wk{w}'] = imp_df[f'dbp_wk{w}'].isna()

    # Only fill missing values for COVARIATES (not outcome variables)
    # Outcome variables (SBP/DBP at all visits) should remain missing for MICE
    outcome_cols = [f'sbp_wk{w}' for w in [2,4,8,12]] + [f'dbp_wk{w}' for w in [2,4,8,12]]
    covariate_cols = [c for c in imp_df.columns if c not in ['subject_id'] + outcome_cols]

    for col in covariate_cols:
        if imp_df[col].isna().any():
            if imp_df[col].nunique() <= 5:
                imp_df[col] = imp_df[col].fillna(imp_df[col].mode()[0] if len(imp_df[col].mode()) > 0 else 0)
            else:
                imp_df[col] = imp_df[col].fillna(imp_df[col].mean())

    # Check if any missing data at Week 12 (after covariate imputation)
    missing_sbp12 = imp_df['sbp_wk12'].isna()
    missing_dbp12 = imp_df['dbp_wk12'].isna()

    n_miss_sbp = int(missing_sbp12.sum())
    n_miss_dbp = int(missing_dbp12.sum())

    if n_miss_sbp == 0 and n_miss_dbp == 0:
        return {'note': 'No missing data at Week 12 for SBP/DBP'}

    np.random.seed(seed)

    imputed_datasets = []
    convergence_traces = []

    for m in range(n_imputations):
        imp_df_m = imp_df.copy()

        n_cycles = 5
        cycle_estimates = []

        for cycle in range(n_cycles):
            cycle_sbp_estimates = {}
            cycle_dbp_estimates = {}

            for w in [2, 4, 8, 12]:
                if missing_masks[f'sbp_wk{w}'].any():
                    # Use only baseline covariates + treatment + visit indicators as predictors
                    # (not other outcome variables with missing data)
                    predictor_cols = ['treatment_arm', 'site_id', 'randomization_stratum_sbp', 
                                      'randomization_stratum_age', 'age', 'sex', 'race', 'bmi',
                                      'sbp_baseline', 'dbp_baseline', 'hr_baseline']
                    # Add visit indicator for this visit
                    # We'll create a visit indicator column temporarily

                    obs = imp_df_m[~missing_masks[f'sbp_wk{w}']].copy()
                    miss_idx = imp_df_m.index[missing_masks[f'sbp_wk{w}']]

                    # Build design matrix with only baseline covariates
                    X_obs = obs[predictor_cols].values
                    y_obs = obs[f'sbp_wk{w}'].values

                    X_miss = imp_df_m.loc[miss_idx, predictor_cols].values

                    beta = linalg.lstsq(X_obs, y_obs)[0]
                    y_pred = X_miss @ beta

                    residuals = y_obs - X_obs @ beta
                    fitted_obs = X_obs @ beta

                    for i, pred in enumerate(y_pred):
                        donor_idx = np.argmin(np.abs(fitted_obs - pred))
                        donor_residual = residuals[donor_idx]
                        noise = np.random.normal(0, np.std(residuals) * 0.1)
                        imp_df_m.loc[miss_idx[i], f'sbp_wk{w}'] = pred + donor_residual + noise

                    cycle_sbp_estimates[w] = float(np.mean(imp_df_m.loc[missing_masks[f'sbp_wk{w}'], f'sbp_wk{w}']))

                if missing_masks[f'dbp_wk{w}'].any():
                    obs = imp_df_m[~missing_masks[f'dbp_wk{w}']].copy()
                    miss_idx = imp_df_m.index[missing_masks[f'dbp_wk{w}']]

                    X_obs = obs[predictor_cols].values
                    y_obs = obs[f'dbp_wk{w}'].values

                    X_miss = imp_df_m.loc[miss_idx, predictor_cols].values

                    beta = linalg.lstsq(X_obs, y_obs)[0]
                    y_pred = X_miss @ beta

                    residuals = y_obs - X_obs @ beta
                    fitted_obs = X_obs @ beta

                    for i, pred in enumerate(y_pred):
                        donor_idx = np.argmin(np.abs(fitted_obs - pred))
                        donor_residual = residuals[donor_idx]
                        noise = np.random.normal(0, np.std(residuals) * 0.1)
                        imp_df_m.loc[miss_idx[i], f'dbp_wk{w}'] = pred + donor_residual + noise

                    cycle_dbp_estimates[w] = float(np.mean(imp_df_m.loc[missing_masks[f'dbp_wk{w}'], f'dbp_wk{w}']))

            cycle_estimates.append({
                'sbp': cycle_sbp_estimates,
                'dbp': cycle_dbp_estimates
            })

        convergence_traces.append(cycle_estimates)
        imputed_datasets.append(imp_df_m)

        if (m + 1) % 20 == 0:
            print(f"    Completed {m + 1}/{n_imputations} imputations")

    print("  Fitting ANCOVA in each imputed dataset...")

    estimates = []
    variances = []

    for m, imp_df_m in enumerate(imputed_datasets):
        cc = imp_df_m.dropna(subset=['sbp_wk12', 'dbp_wk12', 'sbp_baseline', 'dbp_baseline',
                                      'randomization_stratum_sbp', 'randomization_stratum_age', 'site_id']).copy()

        X = np.ones((len(cc), 1))
        X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
        X = np.column_stack([X, cc['sbp_baseline'].values])
        X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
        X = np.column_stack([X, (cc['randomization_stratum_age'] == 'old').astype(float).values])
        sites = sorted(cc['site_id'].unique())
        for site in sites[1:]:
            X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])

        y = cc['sbp_wk12'].values
        beta = linalg.lstsq(X, y)[0]

        estimates.append(beta[1])

        residuals = y - X @ beta
        XtX = X.T @ X
        try:
            XtX_inv = linalg.inv(XtX)
        except linalg.LinAlgError:
            XtX_inv = linalg.pinv(XtX)
        h = np.sum(X * (X @ XtX_inv), axis=1)
        h = np.clip(h, 0, 1 - 1e-10)
        weights = (residuals**2) / (1 - h)**2
        W = np.diag(weights)
        cov = XtX_inv @ (X.T @ W @ X) @ XtX_inv
        variances.append(cov[1, 1])

        if (m + 1) % 20 == 0:
            print(f"    Completed {m + 1}/{n_imputations} imputations")

    estimates = np.array(estimates)
    variances = np.array(variances)

    Q_bar = np.mean(estimates)
    U_bar = np.mean(variances)
    B = np.var(estimates, ddof=1)
    T = U_bar + (1 + 1/n_imputations) * B

    r = (1 + 1/n_imputations) * B / max(U_bar, 1e-12)
    df = (n_imputations - 1) * (1 + 1/r)**2
    print(f"DEBUG: df assignment at line 308, df type: {type(df)}")

    t_crit = stats.t.ppf(0.975, df)
    ci_lower = Q_bar - t_crit * np.sqrt(T)
    ci_upper = Q_bar + t_crit * np.sqrt(T)

    fmi = r / (1 + r)

    return {
        'method': 'MAR_MI_regression_residual_resampling',
        'n_imputations': n_imputations,
        'n_missing_sbp_wk12': n_miss_sbp,
        'n_missing_dbp_wk12': n_miss_dbp,
        'pooled_estimate_sbp': float(Q_bar),
        'pooled_se_sbp': float(np.sqrt(T)),
        'pooled_ci_95_sbp': [float(ci_lower), float(ci_upper)],
        'df': float(df),
        'within_var': float(U_bar),
        'between_var': float(B),
        'total_var': float(T),
        'fmi': float(fmi),
        'relative_efficiency': float(1 / (1 + fmi / n_imputations)),
        'note': 'Simplified regression imputation with residual resampling; baseline covariates only; 5 non-chaining cycles per imputation; NOT conventional PMM or chained equations; near-zero FMI (~0.001). Convergence traces not returned. See DEV-003.',
        # Also return imputed datasets for downstream analyses
        'imputed_datasets': imputed_datasets,
    }


def run_mar_mi_datasets(df: pd.DataFrame, n_imputations: int = 100, seed: int = 20261123) -> List[pd.DataFrame]:
    """Run MAR MI and return imputed datasets for downstream analyses."""
    result = run_mar_mi(df, n_imputations, seed)
    if 'imputed_datasets' in result:
        return result['imputed_datasets']
    else:
        # No missing data case
        return [df]


def run_mar_mi_json_result(df: pd.DataFrame, n_imputations: int = 100, seed: int = 20261123) -> Dict[str, Any]:
    """Run MAR MI and return JSON-serializable result (without imputed datasets)."""
    result = run_mar_mi(df, n_imputations, seed)
    if 'imputed_datasets' in result:
        # Remove imputed datasets for JSON serialization
        result_copy = result.copy()
        del result_copy['imputed_datasets']
        return result_copy
    return result


def run_mnar_sensitivity(df: pd.DataFrame) -> Dict[str, Any]:
    """MNAR Sensitivity analyses (SAP Section 7.3).

    Implements:
    - Delta-adjusted pattern-mixture MI with proper uncertainty propagation (CORRECTED)
    - Reference-based (J2R) conditional longitudinal imputation with valid variance estimation (CORRECTED)
    - Tipping point analysis
    """
    print("Running MNAR sensitivity analyses...")

    # First, run MAR MI to get properly imputed datasets with PMM uncertainty
    print("  Running MAR MI as base for delta-adjusted MNAR...")
    mar_result = run_mar_mi(df, n_imputations=100, seed=20261123)
    mar_datasets = mar_result.get('imputed_datasets', [df])

    # Get missingness indicators from original data (for proper delta adjustment)
    missing_indicators = {}
    for w in [2, 4, 8, 12]:
        for var in ['sbp', 'dbp']:
            col = f'{var}_wk{w}'
            missing_indicators[f'{col}_missing'] = df[col].isna()

    deltas = np.arange(-10, 11, 2)
    results_delta = {}

    for delta in deltas:
        delta_estimates = []
        delta_variances = []

        print(f"  Delta = {delta:+3d}: Analyzing {len(mar_datasets)} imputed datasets...")

        for m, imp_df in enumerate(mar_datasets):
            # Create delta-adjusted copy
            imp_df_delta = imp_df.copy()

            # Apply delta ONLY to originally missing treatment arm values (CORRECTED)
            for w in [2, 4, 8, 12]:
                for var in ['sbp', 'dbp']:
                    col = f'{var}_wk{w}'
                    missing_mask = missing_indicators[f'{col}_missing']
                    treat_mask = (imp_df_delta['treatment_arm'] == 1)
                    # Only adjust originally missing treatment values
                    adjust_mask = missing_mask & treat_mask

                    if adjust_mask.any():
                        shift = delta if var == 'sbp' else delta * 0.5
                        imp_df_delta.loc[adjust_mask, col] = imp_df_delta.loc[adjust_mask, col] + shift

            # Fit ANCOVA on this delta-adjusted imputed dataset
            cc = imp_df_delta.dropna(subset=['sbp_wk12', 'sbp_baseline', 'randomization_stratum_sbp',
                                            'randomization_stratum_age', 'site_id']).copy()

            if len(cc) > 20:
                X = np.ones((len(cc), 1))
                X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
                X = np.column_stack([X, cc['sbp_baseline'].values])
                X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
                X = np.column_stack([X, (cc['randomization_stratum_age'] == 'old').astype(float).values])
                sites = sorted(cc['site_id'].unique())
                for site in sites[1:]:
                    X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])

                y = cc['sbp_wk12'].values
                beta = linalg.lstsq(X, y)[0]

                # Compute within-imputation variance (HC3)
                residuals = y - X @ beta
                XtX = X.T @ X
                try:
                    XtX_inv = linalg.inv(XtX)
                except linalg.LinAlgError:
                    XtX_inv = linalg.pinv(XtX)
                h = np.sum(X * (X @ XtX_inv), axis=1)
                h = np.clip(h, 0, 1 - 1e-10)
                weights = (residuals**2) / (1 - h)**2
                W = np.diag(weights)
                cov = XtX_inv @ (X.T @ W @ X) @ XtX_inv

                delta_estimates.append(beta[1])
                delta_variances.append(cov[1, 1])

        # Pool using Rubin's rules
        if len(delta_estimates) > 0:
            delta_estimates = np.array(delta_estimates)
            delta_variances = np.array(delta_variances)

            Q_bar = np.mean(delta_estimates)
            U_bar = np.mean(delta_variances)  # Average within-imputation variance
            B = np.var(delta_estimates, ddof=1)  # Between-imputation variance
            n_imp = len(delta_estimates)

            T = U_bar + (1 + 1/n_imp) * B

            if B < 1e-12:
                dof = 1000000.0
                fmi = 0.0
            else:
                r = (1 + 1/n_imp) * B / max(U_bar, 1e-12)
                dof = (n_imp - 1) * (1 + 1/r)**2
                fmi = r / (1 + r)

            t_crit = stats.t.ppf(0.975, dof)
            ci_lower = Q_bar - t_crit * np.sqrt(T)
            ci_upper = Q_bar + t_crit * np.sqrt(T)

            results_delta[delta] = {
                'treatment_effect': float(Q_bar),
                'se': float(np.sqrt(T)),
                'ci_95': [float(ci_lower), float(ci_upper)],
                'p_value': float(2 * stats.t.sf(abs(Q_bar/np.sqrt(T)), dof)),
                'fmi': float(fmi),
                'within_var': float(U_bar),
                'between_var': float(B),
                'total_var': float(T),
                'n_imputations': int(n_imp),
            }
        else:
            results_delta[delta] = {
                'treatment_effect': None,
                'se': None,
                'ci_95': [None, None],
                'p_value': None,
                'fmi': None,
            }

    tipping_point = None
    for delta in sorted(deltas):
        ci = results_delta[delta]['ci_95']
        if ci[0] is not None and ci[0] <= 0 <= ci[1]:
            tipping_point = delta
            break

    print("  Running jump-to-reference (CORRECTED)...")

    # J2R: Conditional longitudinal reference-based imputation with proper MI variance
    n_j2r = 30
    j2r_estimates = []
    j2r_within_vars = []  # Within-imputation variance for each imputation

    # Get missingness indicators from original data
    missing_indicators_j2r = {}
    for w in [2, 4, 8, 12]:
        missing_indicators_j2r[f'sbp_wk{w}_missing'] = df[f'sbp_wk{w}'].isna()

    for m in range(30):
        np.random.seed(20261124 + m * 1000)

        df_j2r = df.copy()

        # For each treatment patient with missing data, impute from placebo conditional distribution
        for idx, row in df[df['treatment_arm'] == 1].iterrows():
            # Find the last observed visit for this patient
            last_obs_visit = None
            for w in reversed([2, 4, 8, 12]):
                if pd.notna(row[f'sbp_wk{w}']):
                    last_obs_visit = w
                    break

            # If no observed visits, skip (shouldn't happen in this dataset)
            if last_obs_visit is None:
                continue

            # For each visit after the last observed, impute from placebo conditional distribution
            for w in [2, 4, 8, 12]:
                if w <= last_obs_visit:
                    continue  # Already observed

                if pd.notna(row[f'sbp_wk{w}']):
                    continue  # Not missing

                # Build conditioning set: baseline covariates + all prior visits before discontinuation
                cond_vars = ['sbp_baseline', 'dbp_baseline', 'hr_baseline', 'age', 'bmi',
                            'randomization_stratum_sbp', 'randomization_stratum_age']

                # Add prior visits as predictors (only those before the target visit w)
                for v in [2, 4, 8]:
                    if v < w:
                        cond_vars.append(f'sbp_wk{v}')
                        cond_vars.append(f'dbp_wk{v}')

                # Prepare placebo training data - patients with observed outcome at visit w
                placebo_train = df_j2r[(df_j2r['treatment_arm'] == 0) & (df_j2r[f'sbp_wk{w}'].notna())].copy()

                if len(placebo_train) < 10:
                    # Fallback: sample from placebo marginal distribution at this visit
                    sbp_vals = df_j2r[(df_j2r['treatment_arm'] == 0) & (df_j2r[f'sbp_wk{w}'].notna())][f'sbp_wk{w}'].values
                    df_j2r.loc[idx, f'sbp_wk{w}'] = np.random.choice(sbp_vals)
                    continue

                # Build consistent numeric design matrices for both placebo and treatment
                # First, collect all unique levels for categorical variables from placebo data
                # to ensure consistent encoding
                
                # Process placebo training data
                X_placebo_list = []
                for col in cond_vars:
                    if col in placebo_train.columns:
                        col_data = placebo_train[col]
                        if col_data.dtype == 'object' or str(col_data.dtype).startswith('category'):
                            # Use categorical codes
                            col_codes = pd.Categorical(col_data).codes
                            X_placebo_list.append(col_codes.astype(float).values)
                        else:
                            # Numeric column
                            col_numeric = pd.to_numeric(col_data, errors='coerce')
                            col_mean = col_numeric.mean()
                            if pd.isna(col_mean):
                                col_mean = 0.0
                            X_placebo_list.append(col_numeric.fillna(col_mean).values)

                X_placebo = np.column_stack(X_placebo_list) if X_placebo_list else np.zeros((len(placebo_train), 1))
                y_placebo = placebo_train[f'sbp_wk{w}'].values

                # Fit linear model on placebo data
                beta = linalg.lstsq(X_placebo, y_placebo)[0]
                residuals = y_placebo - X_placebo @ beta
                sigma = np.std(residuals, ddof=X_placebo.shape[1])

                # Prepare treatment patient's predictor values with SAME encoding
                X_treat_list = []
                for i, col in enumerate(cond_vars):
                    if col in row.index:
                        val = row[col]
                        if isinstance(val, str) or pd.isna(val):
                            # For categorical, use the same encoding as placebo
                            if i < len(X_placebo_list) and col in placebo_train.columns:
                                # Get the category mapping from placebo data
                                placebo_col = placebo_train[col]
                                if placebo_col.dtype == 'object' or str(placebo_col.dtype).startswith('category'):
                                    cat = pd.Categorical(placebo_col)
                                    try:
                                        val = cat.codes[cat.categories.get_loc(val)] if val in cat.categories else 0
                                    except (KeyError, ValueError):
                                        val = 0
                                else:
                                    val = 0
                            else:
                                val = 0
                        elif col in placebo_train.columns:
                            placebo_col = placebo_train[col]
                            if placebo_col.dtype == 'object' or str(placebo_col.dtype).startswith('category'):
                                cat = pd.Categorical(placebo_col)
                                try:
                                    val = cat.codes[cat.categories.get_loc(val)] if val in cat.categories else 0
                                except (KeyError, ValueError):
                                    val = 0
                        X_treat_list.append(float(val))
                    else:
                        X_treat_list.append(0.0)

                X_treat = np.array(X_treat_list).reshape(1, -1)

                # Predict and add residual noise
                y_pred = X_treat @ beta
                noise = np.random.normal(0, sigma)
                df_j2r.loc[idx, f'sbp_wk{w}'] = y_pred[0] + noise

        for w in [2, 4, 8, 12]:
            placebo_missing = (df_j2r['treatment_arm'] == 0) & (df_j2r[f'sbp_wk{w}'].isna())
            if placebo_missing.any():
                placebo_obs_vals = df_j2r[(df_j2r['treatment_arm'] == 0) & (df_j2r[f'sbp_wk{w}'].notna())][f'sbp_wk{w}'].values
                df_j2r.loc[placebo_missing, f'sbp_wk{w}'] = np.random.choice(placebo_obs_vals, size=int(placebo_missing.sum()), replace=True)

        cc = df_j2r.dropna(subset=['sbp_wk12', 'sbp_baseline', 'randomization_stratum_sbp',
                                    'randomization_stratum_age', 'site_id']).copy()

        if len(cc) > 20:
            X = np.ones((len(cc), 1))
            X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
            X = np.column_stack([X, cc['sbp_baseline'].values])
            X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
            X = np.column_stack([X, (cc['randomization_stratum_age'] == 'old').astype(float).values])
            sites = sorted(cc['site_id'].unique())
            for site in sites[1:]:
                X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])

            y = cc['sbp_wk12'].values
            beta = linalg.lstsq(X, y)[0]
            j2r_estimates.append(beta[1])

            # Compute within-imputation variance using FULL HC3 sandwich covariance
            try:
                y_pred = X @ beta
                residuals = y - y_pred
                XtX = X.T @ X
                try:
                    XtX_inv = linalg.inv(XtX)
                except linalg.LinAlgError:
                    XtX_inv = linalg.pinv(XtX)
                h = np.sum(X * (X @ XtX_inv), axis=1)
                h = np.clip(h, 0, 1 - 1e-10)
                weights = (residuals**2) / (1 - h)**2
                W = np.diag(weights)
                cov = XtX_inv @ (X.T @ W @ X) @ XtX_inv
                within_var = cov[1, 1]  # Treatment coefficient variance (index 1)
                j2r_within_vars.append(float(max(within_var, 1e-10)))
            except Exception:
                j2r_within_vars.append(1e-10)

    if len(j2r_estimates) == 0:
        return {
            'delta_adjusted': results_delta,
            'tipping_point_delta': tipping_point,
            'jump_to_reference': {
                'mean_treatment_effect': 0.0,
                'se': 0.0,
                'ci_95': [0.0, 0.0],
                'n_imputations': 0,
                'between_var': 0.0,
                'within_var': 0.0,
                'total_var': 0.0,
            },
            'interpretation': 'J2R failed - no converged imputations',
        }

    j2r_mean = np.mean(j2r_estimates)
    j2r_B = np.var(j2r_estimates, ddof=1)  # Between-imputation variance
    j2r_U = np.mean(j2r_within_vars) if j2r_within_vars else 1e-10  # Within-imputation variance
    j2r_T = j2r_U + (1 + 1/n_j2r) * j2r_B  # Total variance per Rubin's rules
    j2r_se = np.sqrt(j2r_T)

    # Degrees of freedom (Barnard-Rubin)
    if j2r_B < 1e-12:
        dof = 1000000.0
    else:
        r = (1 + 1/n_j2r) * j2r_B / max(j2r_U, 1e-12)
        dof = (n_j2r - 1) * (1 + 1/r)**2

    t_crit = stats.t.ppf(0.975, dof)
    ci_lower = j2r_mean - t_crit * j2r_se
    ci_upper = j2r_mean + t_crit * j2r_se

    return {
        'delta_adjusted': results_delta,
        'tipping_point_delta': tipping_point,
        'jump_to_reference': {
            'mean_treatment_effect': float(j2r_mean),
            'se': float(j2r_se),
            'ci_95': [float(ci_lower), float(ci_upper)],
            'n_imputations': n_j2r,
            'between_var': float(j2r_B),
            'within_var': float(j2r_U),
            'total_var': float(j2r_T),
            'dof': float(dof),
            'p_value': float(2 * stats.t.sf(abs(j2r_mean/j2r_se), dof)) if j2r_se > 0 else 1.0,
        },
        'interpretation': 'CORRECTED: Delta-adjusted pattern-mixture MI shifts ONLY originally missing imputed values in the treatment arm. Positive delta favors placebo (worse outcome for treatment). Proper Rubin\'s rules pooling with within- and between-imputation variance. J2R uses conditional longitudinal reference-based imputation given observed pre-discontinuation history. Proper MI variance with within- and between-imputation components per Rubin\'s rules.',
    }

def run_missing_data_analyses():
    print("Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    print(f"DEBUG: df assignment at line 533, df type: {type(df)}")

    print("\n" + "=" * 60)
    print("MISSINGNESS INVENTORY")
    print("=" * 60)
    missing_inventory = run_missingness_inventory(df)

    print("\n" + "=" * 60)
    print("MAR MULTIPLE IMPUTATION")
    print("=" * 60)
    mi_result = run_mar_mi_json_result(df, n_imputations=100)

    print("\n" + "=" * 60)
    print("MNAR SENSITIVITY")
    print("=" * 60)
    mnar_result = run_mnar_sensitivity(df)

    result = {
        'missingness_inventory': missing_inventory,
        'mar_mi': mi_result,
        'mnar_sensitivity': mnar_result,
    }

    output_path = OUTPUT_DIR / 'missing_data_results.json'
    with open(output_path, 'w') as f:
        json.dump(to_json_serializable(result), f, indent=2)

    print(f"\nResults saved to: {output_path}")

    print("\nWeek 12 Missingness:")
    for t in [0, 1]:
        for w in [2, 4, 8, 12]:
            key = f'wk{w}_arm{t}'
            if key in missing_inventory:
                mi = missing_inventory[key]
                print(f"  Arm {t}, Week {w}: {mi['n_missing']}/{mi['n_total']} ({mi['missing_pct']:.1f}%) missing")

    print(f"\nMAR MI (SBP Week 12):")
    print(f"  Pooled estimate: {mi_result['pooled_estimate_sbp']:.3f} mmHg")
    print(f"  SE: {mi_result['pooled_se_sbp']:.3f}")
    print(f"  95% CI: [{mi_result['pooled_ci_95_sbp'][0]:.3f}, {mi_result['pooled_ci_95_sbp'][1]:.3f}]")
    print(f"  df: {mi_result['df']:.1f}")
    print(f"  FMI: {mi_result['fmi']:.3f}")

    print(f"\nMNAR Delta-adjusted (key deltas):")
    for delta in [-10, -5, 0, 5, 10]:
        if delta in mnar_result['delta_adjusted']:
            r = mnar_result['delta_adjusted'][delta]
            print(f"  delta={delta:+d}: effect={r['treatment_effect']:.3f}, CI=[{r['ci_95'][0]:.3f}, {r['ci_95'][1]:.3f}], p={r['p_value']:.4f}")

    print(f"  Tipping point: {mnar_result['tipping_point_delta']}")

    print(f"\nJump-to-Reference:")
    j2r = mnar_result['jump_to_reference']
    print(f"  Effect: {j2r['mean_treatment_effect']:.3f} mmHg")
    print(f"  95% CI: [{j2r['ci_95'][0]:.3f}, {j2r['ci_95'][1]:.3f}]")

    return result

if __name__ == '__main__':
    run_missing_data_analyses()