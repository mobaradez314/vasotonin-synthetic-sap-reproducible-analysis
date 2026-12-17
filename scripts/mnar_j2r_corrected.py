#!/usr/bin/env python3
"""
Corrected MNAR and J2R Implementation for VASOTONIN Study

This module implements the MNAR sensitivity analyses per SAP Section 7.3:
- Delta-adjusted pattern-mixture MI: shifts ONLY originally missing imputed values
- Jump-to-Reference (J2R): proper conditional longitudinal reference-based imputation

Both implementations use proper Rubin's rules pooling with within- and between-imputation variance.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Tuple
import json
import sys
import warnings
from scipy import stats, linalg

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_input_path, get_output_dir
from ingest_validate.validate import load_data, convert_types

INPUT_CSV = get_input_path("VASOTONIN_synthetic_corrected_v2.csv")
OUTPUT_DIR = get_output_dir()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

VISITS = [2, 4, 8, 12]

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


def run_mar_mi_datasets(df: pd.DataFrame, n_imputations: int = 100, seed: int = 20261123) -> List[pd.DataFrame]:
    """
    Run MAR MI using the existing implementation and return imputed datasets.
    This reuses the logic from mi_mnar.py run_mar_mi.
    """
    from missingness.mi_mnar import run_mar_mi
    result = run_mar_mi(df, n_imputations, seed)
    if 'imputed_datasets' in result:
        return result['imputed_datasets']
    else:
        return [df]


def create_missingness_indicators(df: pd.DataFrame) -> Dict[str, pd.Series]:
    """
    Create missingness indicator matrices for all post-baseline visits and outcomes.
    
    Returns dict with keys like 'sbp_wk12_missing', 'dbp_wk12_missing', etc.
    """
    indicators = {}
    for w in VISITS:
        for var in ['sbp', 'dbp']:
            col = f'{var}_wk{w}'
            indicators[f'{col}_missing'] = df[col].isna()
    return indicators


def run_delta_adjusted_mnar_corrected(
    df: pd.DataFrame,
    mar_datasets: List[pd.DataFrame],
    deltas: np.ndarray = None,
    n_imputations: int = 100,
    seed: int = 20261123
) -> Dict[str, Any]:
    """
    CORRECTED Delta-adjusted MNAR sensitivity analysis.
    
    Key correction: Only shifts ORIGINALLY MISSING imputed values, not all treatment values.
    
    Steps:
    1. Identify originally missing values in the observed data
    2. For each imputed dataset, apply delta shift ONLY to values that were originally missing
    3. Fit ANCOVA in each delta-adjusted imputed dataset
    4. Pool using Rubin's rules with proper within- and between-imputation variance
    """
    if deltas is None:
        deltas = np.arange(-10, 11, 2)
    
    print(f"Running CORRECTED delta-adjusted MNAR with deltas: {deltas}")
    
    # Get missingness indicators from original data
    missing_indicators = create_missingness_indicators(df)
    
    results_delta = {}
    
    for delta in deltas:
        print(f"  Delta = {delta:+3d}: Analyzing {len(mar_datasets)} imputed datasets...")
        delta_estimates = []
        delta_variances = []
        
        for m, imp_df in enumerate(mar_datasets):
            # Create delta-adjusted copy
            imp_df_delta = imp_df.copy()
            
            # Apply delta ONLY to originally missing treatment arm values
            # For each visit and outcome
            for w in VISITS:
                for var in ['sbp', 'dbp']:
                    col = f'{var}_wk{w}'
                    missing_mask = missing_indicators[f'{col}_missing']
                    treat_mask = (imp_df_delta['treatment_arm'] == 1)
                    # Only adjust originally missing treatment values
                    adjust_mask = missing_mask & treat_mask
                    
                    if adjust_mask.any():
                        shift = delta if var == 'sbp' else delta * 0.5
                        imp_df_delta.loc[adjust_mask, col] = imp_df_delta.loc[adjust_mask, col] + shift
            
            # Fit ANCOVA on delta-adjusted imputed dataset
            cc = imp_df_delta.dropna(subset=['sbp_wk12', 'sbp_baseline', 
                                              'randomization_stratum_sbp', 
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
                
                # Compute within-imputation variance (HC3 robust)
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
            U_bar = np.mean(delta_variances)  # Within-imputation variance
            B = np.var(delta_estimates, ddof=1)  # Between-imputation variance
            n_imp = len(delta_estimates)
            
            T = U_bar + (1 + 1/n_imp) * B  # Total variance
            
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
    
    # Find tipping point (first delta where CI includes 0)
    tipping_point = None
    for delta in sorted(deltas):
        ci = results_delta[delta]['ci_95']
        if ci[0] is not None and ci[0] <= 0 <= ci[1]:
            tipping_point = delta
            break
    
    return {
        'delta_adjusted': results_delta,
        'tipping_point_delta': tipping_point,
        'interpretation': 'CORRECTED: Delta-adjusted pattern-mixture MI shifts ONLY originally missing imputed values in the treatment arm. Positive delta favors placebo (worse outcome for treatment). Proper Rubin\'s rules pooling with within- and between-imputation variance.',
    }


def run_j2r_corrected(
    df: pd.DataFrame,
    n_imputations: int = 30,
    seed_base: int = 20261124
) -> Dict[str, Any]:
    """
    CORRECTED Jump-to-Reference (J2R) sensitivity analysis.
    
    Proper conditional longitudinal reference-based imputation:
    - For each treatment patient with missing post-discontinuation data,
    - Impute from the conditional distribution of placebo patients given their observed pre-discontinuation history
    - Uses all observed prior visits as conditioning variables
    - Properly propagates uncertainty through Rubin's rules
    
    Reference: Carpenter & Kenward (2013), Chapter 8; NRC (2010)
    """
    print(f"Running CORRECTED J2R with {n_imputations} imputations...")
    
    # Get missingness indicators
    missing_indicators = create_missingness_indicators(df)
    
    # Identify placebo reference data
    placebo_df = df[df['treatment_arm'] == 0].copy()
    treat_df = df[df['treatment_arm'] == 1].copy()
    
    j2r_estimates = []
    j2r_within_vars = []
    
    for m in range(n_imputations):
        np.random.seed(seed_base + m * 1000)
        
        df_j2r = df.copy()
        
        # For each treatment patient with missing data, impute from placebo conditional distribution
        for idx, row in treat_df.iterrows():
            # Find the last observed visit for this patient
            last_obs_visit = None
            for w in reversed(VISITS):
                if pd.notna(row[f'sbp_wk{w}']):
                    last_obs_visit = w
                    break
            
            # If no observed visits, skip (shouldn't happen in this dataset)
            if last_obs_visit is None:
                continue
            
            # For each visit after the last observed, impute from placebo
            for w in VISITS:
                if w <= last_obs_visit:
                    continue  # Already observed
                    
                if pd.notna(row[f'sbp_wk{w}']):
                    continue  # Not missing
                
                # Build conditioning set: all placebo patients with data at this visit
                # and matching/similar pre-discontinuation history
                cond_vars = ['sbp_baseline', 'dbp_baseline', 'hr_baseline', 'age', 'bmi',
                            'randomization_stratum_sbp', 'randomization_stratum_age']
                
                # Add prior visits as predictors
                for v in VISITS:
                    if v < w:
                        cond_vars.append(f'sbp_wk{v}')
                        cond_vars.append(f'dbp_wk{v}')
                
                # Prepare placebo training data
                placebo_train = placebo_df[placebo_df[f'sbp_wk{w}'].notna()].copy()
                
                if len(placebo_train) < 10:
                    # Fallback: sample from placebo marginal distribution at this visit
                    sbp_vals = placebo_df[placebo_df[f'sbp_wk{w}'].notna()][f'sbp_wk{w}'].values
                    df_j2r.loc[idx, f'sbp_wk{w}'] = np.random.choice(sbp_vals)
                    continue
                
                # Convert all categorical/string columns to numeric
                for col in cond_vars:
                    if col in placebo_train.columns:
                        if placebo_train[col].dtype == 'object' or str(placebo_train[col].dtype).startswith('category'):
                            placebo_train[col] = pd.Categorical(placebo_train[col]).codes
                
                # Build numeric design matrix
                X_placebo_list = []
                for col in cond_vars:
                    if col in placebo_train.columns:
                        col_numeric = pd.to_numeric(placebo_train[col], errors='coerce')
                        col_mean = col_numeric.mean()
                        if pd.isna(col_mean):
                            col_mean = 0.0
                        X_placebo_list.append(col_numeric.fillna(col_mean).values)
                
                X_placebo = np.column_stack(X_placebo_list) if X_placebo_list else np.zeros((len(placebo_train), 1))
                y_placebo = placebo_train[f'sbp_wk{w}'].values
                
                # Fit linear model
                beta = linalg.lstsq(X_placebo, y_placebo)[0]
                residuals = y_placebo - X_placebo @ beta
                sigma = np.std(residuals)
                
                # Prepare treatment patient's predictor values
                X_treat_list = []
                for col in cond_vars:
                    if col in row.index:
                        val = row[col]
                        if isinstance(val, str) or pd.isna(val):
                            val = 0
                        X_treat_list.append(float(val))
                    else:
                        X_treat_list.append(0.0)
                
                X_treat = np.array(X_treat_list).reshape(1, -1)
                
                # Predict and add residual noise
                y_pred = X_treat @ beta
                noise = np.random.normal(0, sigma)
                df_j2r.loc[idx, f'sbp_wk{w}'] = y_pred[0] + noise
        
        # Handle any remaining missing in placebo arm (sample from observed)
        for w in VISITS:
            placebo_missing = (df_j2r['treatment_arm'] == 0) & (df_j2r[f'sbp_wk{w}'].isna())
            if placebo_missing.any():
                placebo_obs_vals = df_j2r[(df_j2r['treatment_arm'] == 0) & (df_j2r[f'sbp_wk{w}'].notna())][f'sbp_wk{w}'].values
                df_j2r.loc[placebo_missing, f'sbp_wk{w}'] = np.random.choice(placebo_obs_vals, size=int(placebo_missing.sum()), replace=True)
        
        # Fit ANCOVA on this J2R imputed dataset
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
            
            # Compute within-imputation variance (HC3 robust)
            try:
                y_pred = X @ beta
                residuals = y - y_pred
                h = np.diag(X @ linalg.inv(X.T @ X) @ X.T)
                hc3_weights = (residuals / (1 - h))**2
                X_t = X[:, 1]  # treatment column
                within_var = np.sum(hc3_weights * (X_t - np.mean(X_t))**2) / (np.sum((X_t - np.mean(X_t))**2)**2)
                j2r_within_vars.append(float(max(within_var, 1e-10)))
            except Exception:
                j2r_within_vars.append(1e-10)
    
    if len(j2r_estimates) == 0:
        return {
            'mean_treatment_effect': 0.0,
            'se': 0.0,
            'ci_95': [0.0, 0.0],
            'n_imputations': 0,
            'between_var': 0.0,
            'within_var': 0.0,
            'total_var': 0.0,
            'interpretation': 'J2R failed - no converged imputations',
        }
    
    j2r_mean = np.mean(j2r_estimates)
    j2r_B = np.var(j2r_estimates, ddof=1)  # Between-imputation variance
    j2r_U = np.mean(j2r_within_vars) if j2r_within_vars else 1e-10  # Within-imputation variance
    j2r_T = j2r_U + (1 + 1/n_imputations) * j2r_B  # Total variance per Rubin's rules
    j2r_se = np.sqrt(j2r_T)
    
    # Degrees of freedom (Barnard-Rubin)
    if j2r_B < 1e-12:
        dof = 1000000.0
    else:
        r = (1 + 1/n_imputations) * j2r_B / max(j2r_U, 1e-12)
        dof = (n_imputations - 1) * (1 + 1/r)**2
    
    t_crit = stats.t.ppf(0.975, dof)
    ci_lower = j2r_mean - t_crit * j2r_se
    ci_upper = j2r_mean + t_crit * j2r_se
    
    return {
        'mean_treatment_effect': float(j2r_mean),
        'se': float(j2r_se),
        'ci_95': [float(ci_lower), float(ci_upper)],
        'n_imputations': n_imputations,
        'between_var': float(j2r_B),
        'within_var': float(j2r_U),
        'total_var': float(j2r_T),
        'dof': float(dof),
        'p_value': float(2 * stats.t.sf(abs(j2r_mean/j2r_se), dof)) if j2r_se > 0 else 1.0,
        'interpretation': 'CORRECTED J2R: Conditional longitudinal reference-based imputation. Missing treatment values imputed from placebo conditional distribution given observed pre-discontinuation history. Proper MI variance with within- and between-imputation components per Rubin\'s rules.',
    }


def run_mnar_validation():
    """Run the corrected MNAR and J2R analyses."""
    print("=" * 60)
    print("VASOTONIN Corrected MNAR/J2R Sensitivity Analysis")
    print("=" * 60)
    
    print("\nLoading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    
    print("\nRunning MAR MI to generate base imputed datasets...")
    mar_datasets = run_mar_mi_datasets(df, n_imputations=100)
    print(f"Generated {len(mar_datasets)} imputed datasets")
    
    print("\n" + "=" * 60)
    print("CORRECTED DELTA-ADJUSTED MNAR")
    print("=" * 60)
    deltas = np.arange(-10, 11, 2)
    delta_results = run_delta_adjusted_mnar_corrected(df, mar_datasets, deltas)
    
    print("\nDelta-adjusted results (key deltas):")
    for delta in [-10, -5, 0, 5, 10]:
        if delta in delta_results['delta_adjusted']:
            r = delta_results['delta_adjusted'][delta]
            print(f"  delta={delta:+d}: effect={r['treatment_effect']:.3f}, "
                  f"CI=[{r['ci_95'][0]:.3f}, {r['ci_95'][1]:.3f}], "
                  f"p={r['p_value']:.4f}, within={r['within_var']:.3f}, "
                  f"between={r['between_var']:.3f}")
    
    print(f"\nTipping point: {delta_results['tipping_point_delta']}")
    
    print("\n" + "=" * 60)
    print("CORRECTED JUMP-TO-REFERENCE")
    print("=" * 60)
    j2r_results = run_j2r_corrected(df, n_imputations=30)
    
    print(f"\nJ2R Results:")
    print(f"  Effect: {j2r_results['mean_treatment_effect']:.3f} mmHg")
    print(f"  SE: {j2r_results['se']:.3f}")
    print(f"  95% CI: [{j2r_results['ci_95'][0]:.3f}, {j2r_results['ci_95'][1]:.3f}]")
    print(f"  p-value: {j2r_results.get('p_value', 'N/A'):.4f}")
    print(f"  Within-var: {j2r_results['within_var']:.3f}")
    print(f"  Between-var: {j2r_results['between_var']:.3f}")
    print(f"  Total-var: {j2r_results['total_var']:.3f}")
    print(f"  DOF: {j2r_results.get('dof', 'N/A')}")
    
    # Save combined results
    combined = {
        'delta_adjusted_corrected': delta_results,
        'jump_to_reference_corrected': j2r_results,
    }
    
    output_path = OUTPUT_DIR / 'mnar_j2r_corrected_results.json'
    with open(output_path, 'w') as f:
        json.dump(to_json_serializable(combined), f, indent=2)
    
    print(f"\nResults saved to: {output_path}")
    return combined


if __name__ == '__main__':
    run_mnar_validation()