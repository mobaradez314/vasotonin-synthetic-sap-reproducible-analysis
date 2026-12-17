#!/usr/bin/env python3
"""
Subgroup Analyses for VASOTONIN Study
Implements SAP Section 10:
- Preplanned exploratory subgroups: baseline SBP stratum, age stratum, sex, race
- Treatment × subgroup interactions in adjusted Week 12 ANCOVA
- Joint HC3 Wald test per factor
- Site exploratory analysis: fixed site × treatment joint test
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Tuple
import json
import sys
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

def run_subgroup_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    """Run preplanned exploratory subgroup analyses."""
    print("Running subgroup analyses...")
    
    # Complete cases at Week 12
    cc = df.dropna(subset=['sbp_wk12', 'sbp_baseline', 'randomization_stratum_sbp', 
                            'randomization_stratum_age', 'site_id', 'sex', 'race']).copy()
    
    n_cc = len(cc)
    print(f"  Complete cases for subgroup analysis: {n_cc}")
    
    results = {}
    
    # Define subgroups
    subgroups = {
        'stratum_sbp': {'var': 'randomization_stratum_sbp', 'levels': ['low', 'high']},
        'stratum_age': {'var': 'randomization_stratum_age', 'levels': ['young', 'old']},
        'sex': {'var': 'sex', 'levels': ['Female', 'Male']},
        'race': {'var': 'race', 'levels': sorted(cc['race'].unique())},
    }
    
    for subgroup_name, info in subgroups.items():
        print(f"\n  Subgroup: {subgroup_name}")
        var = info['var']
        levels = info['levels']
        
        subgroup_results = {}
        
        # Build model with interaction
        # Model: sbp_wk12 ~ treatment + sbp_baseline + stratum_sbp + stratum_age + site + treatment*subgroup
        
        # Main effects design matrix (without interaction)
        X_main = np.ones((n_cc, 1))
        X_main = np.column_stack([X_main, (cc['treatment_arm'] == 1).astype(float).values])
        X_main = np.column_stack([X_main, cc['sbp_baseline'].values])
        X_main = np.column_stack([X_main, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
        X_main = np.column_stack([X_main, (cc['randomization_stratum_age'] == 'old').astype(float).values])
        sites = sorted(cc['site_id'].unique())
        for site in sites[1:]:
            X_main = np.column_stack([X_main, (cc['site_id'] == site).astype(float).values])
        
        # Add subgroup main effect (only if not already in main effects)
        if len(levels) == 2:
            # Binary subgroup
            # Check if this subgroup is already in the main effects
            if subgroup_name == 'stratum_age':
                # stratum_age_old is already in main effects (line 85)
                subgroup_main = (cc[var] == levels[1]).astype(float).values
                # Don't add duplicate - already present
            elif subgroup_name == 'stratum_sbp':
                # stratum_sbp_high is already in main effects (line 84)
                subgroup_main = (cc[var] == levels[1]).astype(float).values
                # Don't add duplicate - already present
            else:
                subgroup_main = (cc[var] == levels[1]).astype(float).values
                X_main = np.column_stack([X_main, subgroup_main])
            
            # Interaction term
            treatment = (cc['treatment_arm'] == 1).astype(float).values
            interaction = treatment * subgroup_main
            X_main = np.column_stack([X_main, interaction])
            
            col_names = ['intercept', 'treatment', 'sbp_baseline', 'stratum_sbp_high', 'stratum_age_old'] + \
                       [f'site_{s}' for s in sites[1:]]
            
            # Only add subgroup main effect column name if it was actually added
            if subgroup_name not in ['stratum_age', 'stratum_sbp']:
                col_names.append(f'{subgroup_name}_{levels[1]}')
            col_names.append(f'treatment_x_{subgroup_name}_{levels[1]}')
            
        else:
            # Multi-level subgroup (race)
            # Add dummy variables for subgroup (reference = first level)
            for level in levels[1:]:
                subgroup_dummy = (cc[var] == level).astype(float).values
                X_main = np.column_stack([X_main, subgroup_dummy])
            
            # Interaction terms
            treatment = (cc['treatment_arm'] == 1).astype(float).values
            for level in levels[1:]:
                subgroup_dummy = (cc[var] == level).astype(float).values
                interaction = treatment * subgroup_dummy
                X_main = np.column_stack([X_main, interaction])
            
            col_names = ['intercept', 'treatment', 'sbp_baseline', 'stratum_sbp_high', 'stratum_age_old'] + \
                       [f'site_{s}' for s in sites[1:]] + \
                       [f'{subgroup_name}_{l}' for l in levels[1:]] + \
                       [f'treatment_x_{subgroup_name}_{l}' for l in levels[1:]]
        
        y = cc['sbp_wk12'].values
        
        # Fit model
        beta = linalg.lstsq(X_main, y)[0]
        residuals = y - X_main @ beta
        
        # HC3 covariance
        XtX = X_main.T @ X_main
        try:
            XtX_inv = linalg.inv(XtX)
        except linalg.LinAlgError:
            XtX_inv = linalg.pinv(XtX)
        
        h = np.sum(X_main * (X_main @ XtX_inv), axis=1)
        h = np.clip(h, 0, 1 - 1e-10)
        weights = (residuals**2) / (1 - h)**2
        W = np.diag(weights)
        cov = XtX_inv @ (X_main.T @ W @ X_main) @ XtX_inv
        
        # Subgroup-specific treatment effects
        treatment_effects = {}
        treatment_ses = {}
        
        for level in levels:
            # Build contrast vector for treatment effect in this subgroup
            contrast = np.zeros(len(col_names))
            contrast[col_names.index('treatment')] = 1.0
            
            if len(levels) == 2:
                if level == levels[1]:
                    contrast[col_names.index(f'treatment_x_{subgroup_name}_{levels[1]}')] = 1.0
            else:
                if level != levels[0]:
                    contrast[col_names.index(f'treatment_x_{subgroup_name}_{level}')] = 1.0
            
            effect = contrast @ beta
            se = np.sqrt(contrast @ cov @ contrast)
            
            treatment_effects[level] = float(effect)
            treatment_ses[level] = float(se)
            
            print(f"    {subgroup_name}={level}: Treatment effect = {effect:.3f} (SE: {se:.3f}) mmHg")
        
        # Joint Wald test for interaction (treatment × subgroup)
        if len(levels) == 2:
            # 1 df test
            idx = col_names.index(f'treatment_x_{subgroup_name}_{levels[1]}')
            wald_stat = (beta[idx] / np.sqrt(cov[idx, idx]))**2
            p_value = 1 - stats.chi2.cdf(wald_stat, df=1)
        else:
            # Multi-df test
            idx_list = [col_names.index(f'treatment_x_{subgroup_name}_{l}') for l in levels[1:]]
            contrast_matrix = np.zeros((len(idx_list), len(col_names)))
            for i, idx in enumerate(idx_list):
                contrast_matrix[i, idx] = 1.0
            
            beta_sub = beta[idx_list]
            cov_sub = cov[np.ix_(idx_list, idx_list)]
            
            try:
                wald_stat = beta_sub @ linalg.inv(cov_sub) @ beta_sub
            except linalg.LinAlgError:
                wald_stat = beta_sub @ linalg.pinv(cov_sub) @ beta_sub
            
            p_value = 1 - stats.chi2.cdf(wald_stat, df=len(idx_list))
        
        subgroup_results = {
            'levels': levels,
            'treatment_effects': treatment_effects,
            'treatment_ses': treatment_ses,
            'joint_interaction_test': {
                'wald_stat': float(wald_stat),
                'df': len(levels) - 1,
                'p_value': float(p_value),
            },
            'note': 'Exploratory only; not powered for formal inference.',
        }
        
        results[subgroup_name] = subgroup_results
        print(f"    Joint interaction test: Wald χ²({len(levels)-1}) = {wald_stat:.3f}, p = {p_value:.4f}")
    
    return results

def run_site_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    """Run site exploratory analysis."""
    print("\nRunning site exploratory analysis...")
    
    cc = df.dropna(subset=['sbp_wk12', 'sbp_baseline', 'randomization_stratum_sbp', 
                            'randomization_stratum_age', 'site_id']).copy()
    
    n_cc = len(cc)
    sites = sorted(cc['site_id'].unique())
    
    # Fixed site × treatment interaction test
    X = np.ones((n_cc, 1))
    X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
    X = np.column_stack([X, cc['sbp_baseline'].values])
    X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
    X = np.column_stack([X, (cc['randomization_stratum_age'] == 'old').astype(float).values])
    
    # Site main effects
    for site in sites[1:]:
        X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])
    
    # Site × treatment interactions
    treatment = (cc['treatment_arm'] == 1).astype(float).values
    for site in sites[1:]:
        X = np.column_stack([X, treatment * (cc['site_id'] == site).astype(float).values])
    
    col_names = ['intercept', 'treatment', 'sbp_baseline', 'stratum_sbp_high', 'stratum_age_old'] + \
               [f'site_{s}' for s in sites[1:]] + \
               [f'treatment_x_site_{s}' for s in sites[1:]]
    
    y = cc['sbp_wk12'].values
    beta = linalg.lstsq(X, y)[0]
    residuals = y - X @ beta
    
    # HC3 covariance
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
    
    # Joint test for site × treatment interaction
    idx_list = [col_names.index(f'treatment_x_site_{s}') for s in sites[1:]]
    contrast_matrix = np.zeros((len(idx_list), len(col_names)))
    for i, idx in enumerate(idx_list):
        contrast_matrix[i, idx] = 1.0
    
    beta_sub = beta[idx_list]
    cov_sub = cov[np.ix_(idx_list, idx_list)]
    
    try:
        wald_stat = beta_sub @ linalg.inv(cov_sub) @ beta_sub
    except linalg.LinAlgError:
        wald_stat = beta_sub @ linalg.pinv(cov_sub) @ beta_sub
    
    p_value = 1 - stats.chi2.cdf(wald_stat, df=len(idx_list))
    
    # Site-specific treatment effects
    site_effects = {}
    for site in sites:
        contrast = np.zeros(len(col_names))
        contrast[col_names.index('treatment')] = 1.0
        if site != sites[0]:
            contrast[col_names.index(f'treatment_x_site_{site}')] = 1.0
        
        effect = contrast @ beta
        se = np.sqrt(contrast @ cov @ contrast)
        site_effects[site] = {'effect': float(effect), 'se': float(se)}
    
    # Random site intercept sensitivity (if identifiable)
    # This would require mixed model; using fixed effects as approximation
    
    results = {
        'fixed_site_treatment_interaction': {
            'wald_stat': float(wald_stat),
            'df': len(sites) - 1,
            'p_value': float(p_value),
            'note': 'Exploratory; zero boundary estimate does not prove absence of site effects.',
        },
        'site_specific_effects': site_effects,
        'site_variance_estimate': float(np.var([site_effects[s]['effect'] for s in sites])),
    }
    
    print(f"  Site × Treatment interaction: Wald χ²({len(sites)-1}) = {wald_stat:.3f}, p = {p_value:.4f}")
    print(f"  Site variance estimate: {results['site_variance_estimate']:.3f}")
    for site in sites:
        se = site_effects[site]['se']
        eff = site_effects[site]['effect']
        print(f"    {site}: Effect = {eff:.3f} (SE: {se:.3f}) mmHg")
    
    return results

def run_subgroup_analyses():
    """Run all subgroup analyses."""
    print("Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    
    print("\n" + "=" * 60)
    print("SUBGROUP ANALYSES (Exploratory)")
    print("=" * 60)
    
    subgroup_results = run_subgroup_analysis(df)
    site_results = run_site_analysis(df)
    
    results = {
        'subgroups': subgroup_results,
        'site_analysis': site_results,
    }
    
    output_path = OUTPUT_DIR / 'subgroup_results.json'
    with open(output_path, 'w') as f:
        json.dump(to_json_serializable(results), f, indent=2)
    
    print(f"\nResults saved to: {output_path}")
    
    return results

if __name__ == '__main__':
    run_subgroup_analyses()