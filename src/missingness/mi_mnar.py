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

sys.path.insert(0, str(Path(__file__).parent.parent))
from ingest_validate.validate import load_data, convert_types

INPUT_CSV = Path("/home/mobaradez/vasotonin-analysis/inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv")
OUTPUT_DIR = Path("/home/mobaradez/vasotonin-analysis/results/local_only")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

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

def run_mar_mi(df: pd.DataFrame, n_imputations: int = 100) -> Dict[str, Any]:
    """MAR Multiple Imputation for SBP and DBP (SAP Section 7.2)."""
    print(f"Running MAR MI with {n_imputations} imputations...")
    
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
    
    for col in imp_df.columns:
        if col == 'subject_id':
            continue
        if imp_df[col].dtype == 'object' or str(imp_df[col].dtype).startswith('category'):
            imp_df[col] = pd.Categorical(imp_df[col]).codes
        elif str(imp_df[col].dtype).startswith('Int'):
            imp_df[col] = imp_df[col].astype('float64')
        else:
            imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')
    
    for col in imp_df.columns:
        if col not in ['subject_id', 'sbp_wk12', 'dbp_wk12'] and imp_df[col].isna().any():
            if imp_df[col].nunique() <= 5:
                imp_df[col] = imp_df[col].fillna(imp_df[col].mode()[0] if len(imp_df[col].mode()) > 0 else 0)
            else:
                imp_df[col] = imp_df[col].fillna(imp_df[col].mean())
    
    missing_sbp12 = imp_df['sbp_wk12'].isna()
    missing_dbp12 = imp_df['dbp_wk12'].isna()
    
    n_miss_sbp = int(missing_sbp12.sum())
    n_miss_dbp = int(missing_dbp12.sum())
    
    if n_miss_sbp == 0 and n_miss_dbp == 0:
        return {'note': 'No missing data at Week 12 for SBP/DBP'}
    
    np.random.seed(20261123)
    
    imputed_datasets = []
    
    for m in range(n_imputations):
        imp_df_m = imp_df.copy()
        
        if n_miss_sbp > 0:
            obs = imp_df_m[~missing_sbp12]
            X_obs = obs.drop(['subject_id', 'sbp_wk12'], axis=1).values
            y_obs = obs['sbp_wk12'].values
            
            miss_idx = imp_df_m.index[missing_sbp12]
            X_miss = imp_df_m.loc[miss_idx].drop(['subject_id', 'sbp_wk12'], axis=1).values
            
            beta = linalg.lstsq(X_obs, y_obs)[0]
            y_pred = X_miss @ beta
            
            residuals = y_obs - X_obs @ beta
            for i, pred in enumerate(y_pred):
                donor_idx = np.argmin(np.abs((X_obs @ beta) - pred))
                imp_df_m.loc[miss_idx[i], 'sbp_wk12'] = pred + residuals[donor_idx]
        
        if n_miss_dbp > 0:
            obs = imp_df_m[~missing_dbp12]
            X_obs = obs.drop(['subject_id', 'dbp_wk12'], axis=1).values
            y_obs = obs['dbp_wk12'].values
            
            miss_idx = imp_df_m.index[missing_dbp12]
            X_miss = imp_df_m.loc[miss_idx].drop(['subject_id', 'dbp_wk12'], axis=1).values
            
            beta = linalg.lstsq(X_obs, y_obs)[0]
            y_pred = X_miss @ beta
            
            residuals = y_obs - X_obs @ beta
            for i, pred in enumerate(y_pred):
                donor_idx = np.argmin(np.abs((X_obs @ beta) - pred))
                imp_df_m.loc[miss_idx[i], 'dbp_wk12'] = pred + residuals[donor_idx]
        
        imputed_datasets.append(imp_df_m)
    
    print("  Fitting ANCOVA in each imputed dataset...")
    
    estimates = []
    variances = []
    
    for m, imp_df_m in enumerate(imputed_datasets):
        cc = imp_df_m.dropna(subset=['sbp_wk12', 'dbp_wk12', 'sbp_baseline', 'dbp_baseline',
                                      'randomization_stratum_sbp', 'randomization_stratum_age', 'site_id']).copy()
        
        X = np.ones((len(cc), 1))
        X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
        X = np.column_stack([X, cc['sbp_baseline'].values])
        X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 1).astype(float).values])
        X = np.column_stack([X, (cc['randomization_stratum_age'] == 1).astype(float).values])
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
    
    r = (1 + 1/n_imputations) * B / U_bar
    df = (n_imputations - 1) * (1 + 1/r)**2
    
    t_crit = stats.t.ppf(0.975, df)
    ci_lower = Q_bar - t_crit * np.sqrt(T)
    ci_upper = Q_bar + t_crit * np.sqrt(T)
    
    fmi = r / (1 + r)
    
    return {
        'method': 'MAR_MI_PMM_chained_equations',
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
        'note': 'Simplified MICE implementation; full chained equations with all visits pending.',
    }

def run_mnar_sensitivity(df: pd.DataFrame) -> Dict[str, Any]:
    """MNAR Sensitivity analyses (SAP Section 7.3)."""
    print("Running MNAR sensitivity analyses...")
    
    deltas = np.arange(-10, 11, 2)
    results_delta = {}
    
    for delta in deltas:
        placebo_obs = df[(df['treatment_arm'] == 0) & (df['sbp_wk12'].notna())]['sbp_wk12'].mean()
        treat_obs = df[(df['treatment_arm'] == 1) & (df['sbp_wk12'].notna())]['sbp_wk12'].mean()
        
        miss_treat = (df['treatment_arm'] == 1) & (df['sbp_wk12'].isna())
        miss_placebo = (df['treatment_arm'] == 0) & (df['sbp_wk12'].isna())
        
        n_miss_treat = int(miss_treat.sum())
        n_miss_placebo = int(miss_placebo.sum())
        
        imp_sbp = df['sbp_wk12'].copy()
        imp_sbp.loc[miss_placebo] = placebo_obs
        imp_sbp.loc[miss_treat] = treat_obs + delta
        
        cc = df.copy()
        cc['sbp_wk12_imp'] = imp_sbp
        cc = cc.dropna(subset=['sbp_wk12_imp', 'sbp_baseline', 'randomization_stratum_sbp', 
                                'randomization_stratum_age', 'site_id'])
        
        X = np.ones((len(cc), 1))
        X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
        X = np.column_stack([X, cc['sbp_baseline'].values])
        X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
        X = np.column_stack([X, (cc['randomization_stratum_age'] == 'old').astype(float).values])
        sites = sorted(cc['site_id'].unique())
        for site in sites[1:]:
            X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])
        
        y = cc['sbp_wk12_imp'].values
        beta = linalg.lstsq(X, y)[0]
        
        residuals = y - X @ beta
        h = np.sum(X * (X @ linalg.inv(X.T @ X)), axis=1)
        h = np.clip(h, 0, 1 - 1e-10)
        weights = (residuals**2) / (1 - h)**2
        W = np.diag(weights)
        XtX_inv = linalg.inv(X.T @ X)
        cov = XtX_inv @ (X.T @ W @ X) @ XtX_inv
        se = np.sqrt(cov[1, 1])
        
        results_delta[delta] = {
            'treatment_effect': float(beta[1]),
            'se': float(se),
            'ci_95': [float(beta[1] - 1.96*se), float(beta[1] + 1.96*se)],
            'p_value': float(2 * stats.norm.sf(abs(beta[1]/se))),
            'n_miss_treat': n_miss_treat,
            'n_miss_placebo': n_miss_placebo,
        }
    
    tipping_point = None
    for delta in sorted(deltas):
        ci = results_delta[delta]['ci_95']
        if ci[0] <= 0 <= ci[1]:
            tipping_point = delta
            break
    
    print("  Running jump-to-reference...")
    
    n_j2r = 50
    j2r_estimates = []
    
    for m in range(n_j2r):
        imp_sbp = df['sbp_wk12'].copy()
        
        placebo_obs_vals = df[(df['treatment_arm'] == 0) & (df['sbp_wk12'].notna())]['sbp_wk12'].values
        treat_obs_vals = df[(df['treatment_arm'] == 1) & (df['sbp_wk12'].notna())]['sbp_wk12'].values
        
        miss_placebo = (df['treatment_arm'] == 0) & (df['sbp_wk12'].isna())
        imp_sbp.loc[miss_placebo] = np.random.choice(placebo_obs_vals, size=int(miss_placebo.sum()), replace=True)
        
        miss_treat = (df['treatment_arm'] == 1) & (df['sbp_wk12'].isna())
        imp_sbp.loc[miss_treat] = np.random.choice(placebo_obs_vals, size=int(miss_treat.sum()), replace=True)
        
        cc = df.copy()
        cc['sbp_wk12_imp'] = imp_sbp
        cc = cc.dropna(subset=['sbp_wk12_imp', 'sbp_baseline', 'randomization_stratum_sbp', 
                                'randomization_stratum_age', 'site_id'])
        
        X = np.ones((len(cc), 1))
        X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
        X = np.column_stack([X, cc['sbp_baseline'].values])
        X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
        X = np.column_stack([X, (cc['randomization_stratum_age'] == 'old').astype(float).values])
        sites = sorted(cc['site_id'].unique())
        for site in sites[1:]:
            X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])
        
        y = cc['sbp_wk12_imp'].values
        beta = linalg.lstsq(X, y)[0]
        j2r_estimates.append(beta[1])
    
    j2r_mean = np.mean(j2r_estimates)
    j2r_se = np.std(j2r_estimates, ddof=1) / np.sqrt(n_j2r)
    
    return {
        'delta_adjusted': results_delta,
        'tipping_point_delta': tipping_point,
        'jump_to_reference': {
            'mean_treatment_effect': float(j2r_mean),
            'se': float(j2r_se),
            'ci_95': [float(j2r_mean - 1.96*j2r_se), float(j2r_mean + 1.96*j2r_se)],
            'n_imputations': n_j2r,
        },
        'interpretation': 'Delta-adjusted: positive delta favors placebo (worse outcome for treatment). J2R assumes missing treatment patients follow placebo trajectory.',
    }

def run_missing_data_analyses():
    print("Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    
    print("\n" + "=" * 60)
    print("MISSINGNESS INVENTORY")
    print("=" * 60)
    missing_inventory = run_missingness_inventory(df)
    
    print("\n" + "=" * 60)
    print("MAR MULTIPLE IMPUTATION")
    print("=" * 60)
    mi_result = run_mar_mi(df, n_imputations=100)
    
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