#!/usr/bin/env python3
"""
Independent Verification for VASOTONIN Primary Analysis
Implements SAP Section 12.3: Independent calculation of primary contrast and SE
using a second model implementation.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any
import json
import sys
import warnings
from scipy import stats, linalg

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

def run_independent_verification():
    """Run independent verification of primary MMRM results.
    
    Uses a different implementation approach: GLS with estimated covariance
    from the primary model, but independently coded.
    """
    print("Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    
    # Load primary results for comparison
    with open(OUTPUT_DIR / 'primary_mmrM_results.json', 'r') as f:
        primary = json.load(f)
    
    primary_estimate = primary['week12_contrast']['estimate']
    primary_se = primary['week12_contrast']['se']
    primary_ci = primary['week12_contrast']['ci_95']
    
    print(f"Primary MMRM: Estimate = {primary_estimate:.4f}, SE = {primary_se:.4f}, CI = [{primary_ci[0]:.4f}, {primary_ci[1]:.4f}]")
    
    # Independent verification using GLS with known covariance
    # Use the covariance matrix from primary model as fixed
    
    # Prepare long data
    VISITS = [2, 4, 8, 12]
    rows = []
    for _, row in df.iterrows():
        sbp_baseline_centered = row['sbp_baseline'] - df['sbp_baseline'].mean()
        for w in VISITS:
            sbp = row[f'sbp_wk{w}']
            if pd.notna(sbp):
                rows.append({
                    'subject_id': row['subject_id'],
                    'visit': w,
                    'visit_idx': VISITS.index(w),
                    'treatment': row['treatment_arm'],
                    'sbp': sbp,
                    'sbp_baseline_centered': sbp_baseline_centered,
                    'stratum_sbp': row['randomization_stratum_sbp'],
                    'stratum_age': row['randomization_stratum_age'],
                    'site_id': row['site_id'],
                })
    long_df = pd.DataFrame(rows)
    
    # Build design matrix (same as primary)
    n = len(long_df)
    X = np.ones((n, 1))
    treatment = (long_df['treatment'] == 1).astype(float).values
    X = np.column_stack([X, treatment])
    
    for v in VISITS[1:]:
        X = np.column_stack([X, (long_df['visit'] == v).astype(float).values])
    
    for v in VISITS[1:]:
        X = np.column_stack([X, treatment * (long_df['visit'] == v).astype(float).values])
    
    for v in VISITS:
        X = np.column_stack([X, long_df['sbp_baseline_centered'] * (long_df['visit'] == v).astype(float).values])
    
    X = np.column_stack([X, (long_df['stratum_sbp'] == 'high').astype(float).values])
    X = np.column_stack([X, (long_df['stratum_age'] == 'old').astype(float).values])
    
    sites = sorted(long_df['site_id'].unique())
    for site in sites[1:]:
        X = np.column_stack([X, (long_df['site_id'] == site).astype(float).values])
    
    y = long_df['sbp'].values
    
    # Use primary model's covariance matrix
    Sigma = np.array(primary['covariance']['matrix'])
    
    # GLS estimation with fixed Sigma
    subjects = long_df['subject_id'].unique()
    visit_map = {v: i for i, v in enumerate(VISITS)}
    
    XtVinvX = np.zeros((X.shape[1], X.shape[1]))
    XtVinv_y = np.zeros(X.shape[1])
    
    for subj in subjects:
        mask = long_df['subject_id'] == subj
        idx = np.where(mask)[0]
        v_idx = np.array([visit_map[v] for v in long_df.loc[mask, 'visit']])
        
        Sigma_i = Sigma[np.ix_(v_idx, v_idx)]
        Sigma_i_inv = linalg.inv(Sigma_i)
        
        X_i = X[idx]
        y_i = y[idx]
        
        XtVinvX += X_i.T @ Sigma_i_inv @ X_i
        XtVinv_y += X_i.T @ Sigma_i_inv @ y_i
    
    beta_gls = linalg.solve(XtVinvX, XtVinv_y)
    cov_beta_gls = linalg.inv(XtVinvX)
    
    # Week 12 contrast
    col_names = ['intercept', 'treatment'] + \
                [f'visit_{v}' for v in VISITS[1:]] + \
                [f'treatment_x_visit_{v}' for v in VISITS[1:]] + \
                [f'sbp_bl_c_x_visit_{v}' for v in VISITS] + \
                ['stratum_sbp_high', 'stratum_age_old'] + \
                [f'site_{s}' for s in sites[1:]]
    
    idx_treat = col_names.index('treatment')
    idx_treat_x_visit12 = col_names.index('treatment_x_visit_12')
    
    contrast = np.zeros(len(col_names))
    contrast[idx_treat] = 1.0
    contrast[idx_treat_x_visit12] = 1.0
    
    ind_estimate = contrast @ beta_gls
    ind_se = np.sqrt(contrast @ cov_beta_gls @ contrast)
    
    # Degrees of freedom (using same approximation)
    df_approx = len(subjects) - X.shape[1]
    t_crit = stats.t.ppf(0.975, df_approx)
    ind_ci = [ind_estimate - t_crit * ind_se, ind_estimate + t_crit * ind_se]
    ind_t = ind_estimate / ind_se
    ind_p = 2 * stats.t.sf(abs(ind_t), df_approx)
    
    print(f"Independent GLS: Estimate = {ind_estimate:.4f}, SE = {ind_se:.4f}, CI = [{ind_ci[0]:.4f}, {ind_ci[1]:.4f}]")
    print(f"  t = {ind_t:.4f}, p = {ind_p:.6f}, df = {df_approx}")
    
    # Compare
    diff_estimate = ind_estimate - primary_estimate
    diff_se = ind_se - primary_se
    rel_diff_estimate = abs(diff_estimate) / abs(primary_estimate)
    rel_diff_se = abs(diff_se) / abs(primary_se)
    
    print(f"\nComparison:")
    print(f"  Difference in estimate: {diff_estimate:.6f} ({rel_diff_estimate*100:.4f}%)")
    print(f"  Difference in SE: {diff_se:.6f} ({rel_diff_se*100:.4f}%)")
    
    # Tolerance checks
    tol_estimate = 1e-4  # 0.01% relative tolerance
    tol_se = 1e-3  # 0.1% relative tolerance
    
    passed = (rel_diff_estimate < tol_estimate) and (rel_diff_se < tol_se)
    
    # Also test with different covariance (robustness)
    # Use identity covariance (OLS)
    print("\nRunning OLS (identity covariance) for comparison...")
    XtX = X.T @ X
    Xt_y = X.T @ y
    beta_ols = linalg.solve(XtX, Xt_y)
    cov_ols = linalg.inv(XtX)
    ols_estimate = contrast @ beta_ols
    ols_se = np.sqrt(contrast @ cov_ols @ contrast)
    print(f"  OLS: Estimate = {ols_estimate:.4f}, SE = {ols_se:.4f}")
    
    # Test with compound symmetry covariance
    cs_sigma = np.eye(4) * Sigma.diagonal().mean()
    for i in range(4):
        for j in range(i+1, 4):
            cs_sigma[i, j] = cs_sigma[j, i] = Sigma[i, j].mean()
    
    XtVinvX_cs = np.zeros((X.shape[1], X.shape[1]))
    XtVinv_y_cs = np.zeros(X.shape[1])
    
    for subj in subjects:
        mask = long_df['subject_id'] == subj
        idx = np.where(mask)[0]
        v_idx = np.array([visit_map[v] for v in long_df.loc[mask, 'visit']])
        
        Sigma_i = cs_sigma[np.ix_(v_idx, v_idx)]
        Sigma_i_inv = linalg.inv(Sigma_i)
        
        X_i = X[idx]
        y_i = y[idx]
        
        XtVinvX_cs += X_i.T @ Sigma_i_inv @ X_i
        XtVinv_y_cs += X_i.T @ Sigma_i_inv @ y_i
    
    beta_cs = linalg.solve(XtVinvX_cs, XtVinv_y_cs)
    cov_cs = linalg.inv(XtVinvX_cs)
    cs_estimate = contrast @ beta_cs
    cs_se = np.sqrt(contrast @ cov_cs @ contrast)
    print(f"  Compound Symmetry: Estimate = {cs_estimate:.4f}, SE = {cs_se:.4f}")
    
    results = {
        'primary_mmrM': {
            'estimate': float(primary_estimate),
            'se': float(primary_se),
            'ci_95': [float(primary_ci[0]), float(primary_ci[1])],
        },
        'independent_gls': {
            'estimate': float(ind_estimate),
            'se': float(ind_se),
            'ci_95': [float(ind_ci[0]), float(ind_ci[1])],
            'df': float(df_approx),
        },
        'comparison': {
            'diff_estimate': float(diff_estimate),
            'diff_se': float(diff_se),
            'rel_diff_estimate_pct': float(rel_diff_estimate * 100),
            'rel_diff_se_pct': float(rel_diff_se * 100),
            'passed_tolerance': bool(passed),
            'tol_estimate': tol_estimate,
            'tol_se': tol_se,
        },
        'alternative_covariance': {
            'ols': {'estimate': float(ols_estimate), 'se': float(ols_se)},
            'compound_symmetry': {'estimate': float(cs_estimate), 'se': float(cs_se)},
        },
        'note': 'Independent verification uses same covariance matrix but independently coded GLS estimator. Differences should be < numerical tolerance.',
    }
    
    output_path = OUTPUT_DIR / 'independent_verification.json'
    with open(output_path, 'w') as f:
        json.dump(to_json_serializable(results), f, indent=2)
    
    print(f"\nResults saved to: {output_path}")
    
    if passed:
        print("✓ INDEPENDENT VERIFICATION PASSED")
    else:
        print("✗ INDEPENDENT VERIFICATION FAILED - Differences exceed tolerance")
    
    return results

if __name__ == '__main__':
    run_independent_verification()