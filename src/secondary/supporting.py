#!/usr/bin/env python3
"""
Supporting Analyses for VASOTONIN Primary Endpoint
Implements SAP Section 6.4: 
- Complete-case Week 12 ANCOVA with HC3 robust SE
- Marginal stacked longitudinal OLS with subject-clustered covariance
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any
import json
import sys
from scipy import stats, linalg
import warnings

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_output_dir
from ingest_validate.validate import load_data, convert_types

INPUT_CSV = Path(__file__).parent.parent.parent / "inputs" / "frozen" / "VASOTONIN_synthetic_corrected_v2.csv"
OUTPUT_DIR = get_output_dir()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def run_complete_case_ancova(df: pd.DataFrame) -> Dict[str, Any]:
    """Complete-case Week 12 ANCOVA adjusted for baseline SBP, strata, site.
    
    Model: sbp_wk12 ~ treatment + sbp_baseline + stratum_sbp + stratum_age + site
    HC3 robust standard errors.
    """
    # Complete cases at Week 12
    cc = df.dropna(subset=['sbp_wk12', 'sbp_baseline', 'randomization_stratum_sbp', 
                            'randomization_stratum_age', 'site_id']).copy()
    
    n_cc = len(cc)
    n_placebo = (cc['treatment_arm'] == 0).sum()
    n_vasotonin = (cc['treatment_arm'] == 1).sum()
    
    # Build design matrix
    # Intercept
    X = np.ones((n_cc, 1))
    # Treatment
    X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
    # Baseline SBP (continuous)
    X = np.column_stack([X, cc['sbp_baseline'].values])
    # Stratum SBP (high vs low)
    X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
    # Stratum Age (old vs young)
    X = np.column_stack([X, (cc['randomization_stratum_age'] == 'old').astype(float).values])
    # Site (11 dummies, reference = first site)
    sites = sorted(cc['site_id'].unique())
    for site in sites[1:]:
        X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])
    
    y = cc['sbp_wk12'].values
    
    # OLS estimate
    beta = linalg.lstsq(X, y)[0]
    residuals = y - X @ beta
    
    # HC3 robust covariance
    # HC3: (X'X)^{-1} X' diag(r_i^2 / (1 - h_i)^2) X (X'X)^{-1}
    # where h_i = x_i (X'X)^{-1} x_i' are leverage values
    XtX_inv = linalg.inv(X.T @ X)
    h = np.sum(X * (X @ XtX_inv), axis=1)  # diagonal of hat matrix
    h = np.clip(h, 0, 1 - 1e-10)
    
    # HC3 weights
    weights = (residuals**2) / (1 - h)**2
    W = np.diag(weights)
    
    cov_hc3 = XtX_inv @ (X.T @ W @ X) @ XtX_inv
    se_hc3 = np.sqrt(np.diag(cov_hc3))
    
    # Treatment effect (coefficient 1)
    treat_idx = 1
    estimate = beta[treat_idx]
    se = se_hc3[treat_idx]
    
    # t-test with normal reference (large sample) or t with residual df
    df_resid = n_cc - X.shape[1]
    t_stat = estimate / se
    p_value = 2 * stats.t.sf(abs(t_stat), df_resid)
    t_crit = stats.t.ppf(0.975, df_resid)
    ci_lower = estimate - t_crit * se
    ci_upper = estimate + t_crit * se
    
    # Adjusted means at mean baseline
    mean_baseline = cc['sbp_baseline'].mean()
    # Placebo adjusted mean
    placebo_vec = np.zeros(X.shape[1])
    placebo_vec[0] = 1.0  # intercept
    placebo_vec[1] = 0.0  # treatment = 0
    placebo_vec[2] = mean_baseline
    # strata and site at reference (0)
    
    vasotonin_vec = placebo_vec.copy()
    vasotonin_vec[1] = 1.0  # treatment = 1
    
    placebo_mean = placebo_vec @ beta
    vasotonin_mean = vasotonin_vec @ beta
    
    placebo_se = np.sqrt(placebo_vec @ cov_hc3 @ placebo_vec)
    vasotonin_se = np.sqrt(vasotonin_vec @ cov_hc3 @ vasotonin_vec)
    
    return {
        'model': 'ANCOVA_complete_case_HC3',
        'n_complete_cases': int(n_cc),
        'n_placebo': int(n_placebo),
        'n_vasotonin': int(n_vasotonin),
        'treatment_effect': {
            'estimate': float(estimate),
            'se': float(se),
            'df': float(df_resid),
            't_stat': float(t_stat),
            'p_value': float(p_value),
            'ci_95': [float(ci_lower), float(ci_upper)],
        },
        'adjusted_means': {
            'placebo': {'mean': float(placebo_mean), 'se': float(placebo_se)},
            'vasotonin': {'mean': float(vasotonin_mean), 'se': float(vasotonin_se)},
        },
        'coefficients': dict(zip(['intercept', 'treatment', 'sbp_baseline', 
                                  'stratum_sbp_high', 'stratum_age_old'] + 
                                 [f'site_{s}' for s in sites[1:]], 
                                 beta.tolist())),
        'se': dict(zip(['intercept', 'treatment', 'sbp_baseline', 
                        'stratum_sbp_high', 'stratum_age_old'] + 
                       [f'site_{s}' for s in sites[1:]], 
                       se_hc3.tolist())),
        'inference_reference': 't-distribution with residual df',
    }

def run_marginal_ols_clustered(df: pd.DataFrame) -> Dict[str, Any]:
    """Marginal stacked longitudinal OLS with subject-clustered covariance.
    
    Uses all observed post-baseline visits (Weeks 2, 4, 8, 12).
    Model: sbp ~ treatment * visit + sbp_baseline * visit + stratum_sbp + stratum_age + site
    Cluster-robust covariance at subject level.
    """
    VISITS = [2, 4, 8, 12]
    
    # Convert to long format
    rows = []
    for _, row in df.iterrows():
        sbp_baseline = row['sbp_baseline']
        for w in VISITS:
            sbp = row[f'sbp_wk{w}']
            if pd.notna(sbp):
                rows.append({
                    'subject_id': row['subject_id'],
                    'visit': w,
                    'treatment': row['treatment_arm'],
                    'sbp': sbp,
                    'sbp_baseline': sbp_baseline,
                    'stratum_sbp': row['randomization_stratum_sbp'],
                    'stratum_age': row['randomization_stratum_age'],
                    'site_id': row['site_id'],
                })
    
    long_df = pd.DataFrame(rows)
    n_obs = len(long_df)
    n_subjects = long_df['subject_id'].nunique()
    
    # Build design matrix (same as MMRM but without random effects)
    # Intercept
    X = np.ones((n_obs, 1))
    # Treatment
    treatment = (long_df['treatment'] == 1).astype(float).values
    X = np.column_stack([X, treatment])
    # Visit main effects (3 df)
    for v in VISITS[1:]:
        X = np.column_stack([X, (long_df['visit'] == v).astype(float).values])
    # Treatment × Visit (3 df)
    for v in VISITS[1:]:
        X = np.column_stack([X, treatment * (long_df['visit'] == v).astype(float).values])
    # Baseline SBP × Visit (4 df)
    for v in VISITS:
        X = np.column_stack([X, long_df['sbp_baseline'] * (long_df['visit'] == v).astype(float).values])
    # Stratum SBP
    X = np.column_stack([X, (long_df['stratum_sbp'] == 'high').astype(float).values])
    # Stratum Age
    X = np.column_stack([X, (long_df['stratum_age'] == 'old').astype(float).values])
    # Site (11 dummies)
    sites = sorted(long_df['site_id'].unique())
    for site in sites[1:]:
        X = np.column_stack([X, (long_df['site_id'] == site).astype(float).values])
    
    y = long_df['sbp'].values
    
    # OLS
    beta = linalg.lstsq(X, y)[0]
    residuals = y - X @ beta
    
    # Cluster-robust covariance (CR2 or standard Liang-Zeger)
    # Group by subject
    subjects = long_df['subject_id'].unique()
    subject_indices = {subj: np.where(long_df['subject_id'] == subj)[0] for subj in subjects}
    
    XtX_inv = linalg.inv(X.T @ X)
    
    # Cluster-robust variance (CR2 - Bell & McCaffrey 2002)
    # V_CR2 = XtX_inv * (sum_g X_g' Omega_g X_g) * XtX_inv
    # where Omega_g = (I - H_g)^{-1/2} diag(r_g^2) (I - H_g)^{-1/2}
    # H_g = X_g XtX_inv X_g'
    
    meat = np.zeros((X.shape[1], X.shape[1]))
    for subj in subjects:
        idx = subject_indices[subj]
        X_g = X[idx]
        r_g = residuals[idx]
        
        H_g = X_g @ XtX_inv @ X_g.T
        # CR2 adjustment: (I - H_g)^{-1/2}
        eigvals, eigvecs = linalg.eigh(H_g)
        eigvals = np.clip(eigvals, 0, 1 - 1e-10)
        inv_sqrt = eigvecs @ np.diag(1 / np.sqrt(1 - eigvals)) @ eigvecs.T
        
        Omega_g = inv_sqrt @ np.diag(r_g**2) @ inv_sqrt
        meat += X_g.T @ Omega_g @ X_g
    
    cov_cr2 = XtX_inv @ meat @ XtX_inv
    se_cr2 = np.sqrt(np.diag(cov_cr2))
    
    # Also compute standard Liang-Zeger (CR0) for comparison
    meat_cr0 = np.zeros((X.shape[1], X.shape[1]))
    for subj in subjects:
        idx = subject_indices[subj]
        X_g = X[idx]
        r_g = residuals[idx]
        meat_cr0 += X_g.T @ np.diag(r_g**2) @ X_g
    cov_cr0 = XtX_inv @ meat_cr0 @ XtX_inv
    se_cr0 = np.sqrt(np.diag(cov_cr0))
    
    # Week 12 treatment contrast: treatment + treatment_x_visit_12
    col_names = ['intercept', 'treatment'] + \
                [f'visit_{v}' for v in VISITS[1:]] + \
                [f'treatment_x_visit_{v}' for v in VISITS[1:]] + \
                [f'sbp_baseline_x_visit_{v}' for v in VISITS] + \
                ['stratum_sbp_high', 'stratum_age_old'] + \
                [f'site_{s}' for s in sites[1:]]
    
    try:
        idx_treat = col_names.index('treatment')
        idx_treat_x_visit12 = col_names.index('treatment_x_visit_12')
    except ValueError:
        # Find the right indices
        idx_treat = 1
        idx_treat_x_visit12 = 2 + len(VISITS) - 1  # after visit main effects
    
    contrast = np.zeros(len(col_names))
    contrast[idx_treat] = 1.0
    contrast[idx_treat_x_visit12] = 1.0
    
    estimate_cr2 = contrast @ beta
    se_cr2_contrast = np.sqrt(contrast @ cov_cr2 @ contrast)
    
    estimate_cr0 = contrast @ beta
    se_cr0_contrast = np.sqrt(contrast @ cov_cr0 @ contrast)
    
    # Marginal means at Week 12 (baseline SBP at mean)
    mean_baseline = long_df['sbp_baseline'].mean()
    
    pred_placebo = np.zeros(len(col_names))
    pred_placebo[0] = 1.0
    pred_placebo[col_names.index('visit_12')] = 1.0
    pred_placebo[col_names.index('sbp_baseline_x_visit_12')] = mean_baseline
    
    pred_vasotonin = pred_placebo.copy()
    pred_vasotonin[col_names.index('treatment')] = 1.0
    pred_vasotonin[col_names.index('treatment_x_visit_12')] = 1.0
    
    mean_placebo = pred_placebo @ beta
    mean_vasotonin = pred_vasotonin @ beta
    
    se_placebo_cr2 = np.sqrt(pred_placebo @ cov_cr2 @ pred_placebo)
    se_vasotonin_cr2 = np.sqrt(pred_vasotonin @ cov_cr2 @ pred_vasotonin)
    
    return {
        'model': 'OLS_longitudinal_clustered_CR2',
        'n_observations': int(n_obs),
        'n_subjects': int(n_subjects),
        'observations_per_visit': long_df['visit'].value_counts().sort_index().to_dict(),
        'treatment_contrast_cr2': {
            'estimate': float(estimate_cr2),
            'se': float(se_cr2_contrast),
            't_stat': float(estimate_cr2 / se_cr2_contrast),
        },
        'treatment_contrast_cr0': {
            'estimate': float(estimate_cr0),
            'se': float(se_cr0_contrast),
            't_stat': float(estimate_cr0 / se_cr0_contrast),
        },
        'marginal_means_week12': {
            'placebo': {'mean': float(mean_placebo), 'se': float(se_placebo_cr2)},
            'vasotonin': {'mean': float(mean_vasotonin), 'se': float(se_vasotonin_cr2)},
        },
        'coefficients': dict(zip(col_names, beta.tolist())),
        'se_cr2': dict(zip(col_names, se_cr2.tolist())),
        'se_cr0': dict(zip(col_names, se_cr0.tolist())),
        'note': 'Not the primary likelihood-based MMRM; estimator-comparison sensitivity only. Cluster-robust SE with CR2 adjustment.',
    }

def run_supporting_analyses():
    """Run all supporting analyses."""
    print("Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    
    print("Running complete-case ANCOVA...")
    ancova_result = run_complete_case_ancova(df)
    
    print("Running marginal longitudinal OLS with clustered SE...")
    ols_result = run_marginal_ols_clustered(df)
    
    result = {
        'complete_case_ancova': ancova_result,
        'marginal_ols_clustered': ols_result,
    }
    
    output_path = OUTPUT_DIR / 'supporting_analyses_results.json'
    with open(output_path, 'w') as f:
        json.dump(result, f, indent=2, default=str)
    
    print(f"\nResults saved to: {output_path}")
    
    # Print summaries
    print("\n" + "=" * 60)
    print("COMPLETE-CASE ANCOVA (HC3)")
    print("=" * 60)
    te = ancova_result['treatment_effect']
    print(f"Treatment effect: {te['estimate']:.3f} mmHg (SE: {te['se']:.3f})")
    print(f"95% CI: [{te['ci_95'][0]:.3f}, {te['ci_95'][1]:.3f}]")
    print(f"t({te['df']:.0f}) = {te['t_stat']:.3f}, p = {te['p_value']:.6f}")
    print(f"Adjusted means: Placebo={ancova_result['adjusted_means']['placebo']['mean']:.2f}, Vasotonin={ancova_result['adjusted_means']['vasotonin']['mean']:.2f}")
    
    print("\n" + "=" * 60)
    print("MARGINAL LONGITUDINAL OLS (CLUSTERED CR2)")
    print("=" * 60)
    tc = ols_result['treatment_contrast_cr2']
    print(f"Treatment contrast: {tc['estimate']:.3f} mmHg (SE: {tc['se']:.3f})")
    print(f"t = {tc['t_stat']:.3f}")
    print(f"Marginal means: Placebo={ols_result['marginal_means_week12']['placebo']['mean']:.2f}, Vasotonin={ols_result['marginal_means_week12']['vasotonin']['mean']:.2f}")
    
    return result

if __name__ == '__main__':
    run_supporting_analyses()