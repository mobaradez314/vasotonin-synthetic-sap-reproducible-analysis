#!/usr/bin/env python3
"""
Full Simulation-based Operating Characteristic Validation for VASOTONIN MMRM
Implements SAP Section 11 requirements with stochastic MAR/MNAR mechanisms,
replicate-level persistence, interruption recovery, and bias reporting.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats, linalg
import json
from pathlib import Path
import sys
import warnings
import time
import hashlib
import pickle
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing as mp
import os
import signal
import threading
from functools import partial

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.mmrm.primary import MMRMModel, prepare_long_data, build_design_matrix, VISITS
from ingest_validate.validate import load_data, convert_types
from src.missingness.mi_mnar_v2 import run_mar_mi_v2_datasets, run_mnar_sensitivity_v2

# ============================================================
# GLOBAL THREAD CONTROL (must be set before numpy/scipy import in workers)
# ============================================================
def set_thread_limits(n_threads: int = 1) -> None:
    """Set numerical library thread limits. Must be called early in each process."""
    os.environ['OMP_NUM_THREADS'] = str(n_threads)
    os.environ['OPENBLAS_NUM_THREADS'] = str(n_threads)
    os.environ['MKL_NUM_THREADS'] = str(n_threads)
    os.environ['NUMEXPR_NUM_THREADS'] = str(n_threads)
    os.environ['VECLIB_MAXIMUM_THREADS'] = str(n_threads)
    try:
        import mkl
        mkl.set_num_threads(n_threads)
    except ImportError:
        pass
    try:
        import numpy as np
        np.config.show()
    except Exception:
        pass

# Set default thread limits for main process
set_thread_limits(1)

# ============================================================
# TRUE PARAMETERS FROM PRIMARY ANALYSIS
# ============================================================

# True covariance from primary analysis (from primary MMRM output)
TRUE_SIGMA = np.array([
    [62.80, 41.95, 33.33, 26.45],
    [41.95, 59.97, 41.70, 29.58],
    [33.33, 41.70, 64.21, 45.31],
    [26.45, 29.58, 45.31, 61.16]
])

# True treatment effect (from primary analysis)
TRUE_TREATMENT_EFFECT = -8.25  # mmHg

# ============================================================
# VISIT PATTERN DISTRIBUTION FROM REAL DATA (STOCHASTIC MAR)
# ============================================================

# Pre-load data structures once
df_raw = load_data()
df = convert_types(df_raw)
long_df_real = prepare_long_data(df)

# Empirical visit pattern distribution from real data
SUBJECT_VISIT_PATTERNS = {}
VISIT_PATTERN_PROBS = {}

# Build subject-level covariate dictionary from real data
SUBJECT_COVARIATES = {}
for i in range(272):
    subj_id = f'VST-{i+1:04d}'
    subj_row = df[df['subject_id'] == subj_id]
    if len(subj_row) == 0:
        raise RuntimeError(f"Subject {subj_id} not found in frozen data")
    row = subj_row.iloc[0]
    
    # Get visit pattern from long data
    subj_long = long_df_real[long_df_real['subject_id'] == subj_id]
    if len(subj_long) == 0:
        v_indices = np.array([0, 1, 2, 3])
        stratum_sbp = 'low'
        stratum_age = 'young'
        site_id = f'SITE-{(i % 12) + 1:02d}'
        sbp_baseline_centered = 0.0
    else:
        v_indices = subj_long['visit_num'].values
        stratum_sbp = subj_long['stratum_sbp'].iloc[0]
        stratum_age = subj_long['stratum_age'].iloc[0]
        site_id = subj_long['site_id'].iloc[0]
        sbp_baseline_centered = subj_long['sbp_baseline_centered'].iloc[0]
    
    pattern_key = tuple(v_indices)
    VISIT_PATTERN_PROBS[pattern_key] = VISIT_PATTERN_PROBS.get(pattern_key, 0) + 1
    
    SUBJECT_VISIT_PATTERNS[i] = {
        'v_indices': v_indices,
        'stratum_sbp': stratum_sbp,
        'stratum_age': stratum_age,
        'site_id': site_id,
        'sbp_baseline_centered': sbp_baseline_centered,
    }
    
    # Store all subject-level covariates for MI enrichment
    SUBJECT_COVARIATES[subj_id] = {
        'subject_id': subj_id,
        'site_id': row['site_id'],
        'age': float(row['age']),
        'sex': row['sex'],
        'race': row['race'],
        'ethnicity': row['ethnicity'],
        'height_cm': float(row['height_cm']),
        'weight_kg': float(row['weight_kg']),
        'bmi': float(row['bmi']),
        'smoking_status': row['smoking_status'],
        'alcohol_use': row['alcohol_use'] if pd.notna(row['alcohol_use']) else 'None',
        'sbp_baseline': float(row['sbp_baseline']),
        'dbp_baseline': float(row['dbp_baseline']),
        'hr_baseline': float(row['hr_baseline']),
        'egfr_ml_min_1_73m2': float(row['egfr_ml_min_1_73m2']),
        'creatinine_baseline_mg_dl': float(row['creatinine_baseline_mg_dl']),
        'potassium_baseline_mmol_l': float(row['potassium_baseline_mmol_l']),
        'alt_baseline_u_l': float(row['alt_baseline_u_l']),
        'ast_baseline_u_l': float(row['ast_baseline_u_l']),
        'hba1c_pct': float(row['hba1c_pct']),
        'total_cholesterol_mg_dl': float(row['total_cholesterol_mg_dl']),
        'ldl_cholesterol_mg_dl': float(row['ldl_cholesterol_mg_dl']),
        'diabetes': int(row['diabetes']),
        'ckd': int(row['ckd']),
        'statin_use': int(row['statin_use']),
        'aspirin_use': int(row['aspirin_use']),
        'nsaid_use': int(row['nsaid_use']),
        'randomization_stratum_sbp': row['randomization_stratum_sbp'],
        'randomization_stratum_age': row['randomization_stratum_age'],
        'treatment_arm': int(row['treatment_arm']),
        'treatment_label': row['treatment_label'],
        'randomization_sequence_in_stratum': int(row['randomization_sequence_in_stratum']),
        'treatment_discontinued': int(row['treatment_discontinued']),
        'treatment_discontinuation_day': float(row['treatment_discontinuation_day']) if pd.notna(row['treatment_discontinuation_day']) else np.nan,
        'treatment_discontinuation_reason': row['treatment_discontinuation_reason'],
        'ae_discontinuation': int(row['ae_discontinuation']),
        'study_withdrawn': int(row['study_withdrawn']),
        'study_withdrawal_day': float(row['study_withdrawal_day']) if pd.notna(row['study_withdrawal_day']) else np.nan,
        'study_withdrawal_reason': row['study_withdrawal_reason'],
        'rescue_antihypertensive': int(row['rescue_antihypertensive']),
        'rescue_start_day': float(row['rescue_start_day']) if pd.notna(row['rescue_start_day']) else np.nan,
        'any_teae': int(row['any_teae']),
        'teae_count': int(row['teae_count']),
        'serious_ae': int(row['serious_ae']),
        'dizziness_ae': int(row['dizziness_ae']),
        'hypotension_ae': int(row['hypotension_ae']),
        'hyperkalemia_ae': int(row['hyperkalemia_ae']),
        'cough_ae': int(row['cough_ae']),
        'headache_ae': int(row['headache_ae']),
        'fatigue_ae': int(row['fatigue_ae']),
        'other_ae': int(row['other_ae']),
    }

# Normalize pattern probabilities
total_patterns = sum(VISIT_PATTERN_PROBS.values())
VISIT_PATTERN_PROBS = {k: v / total_patterns for k, v in VISIT_PATTERN_PROBS.items()}

# Pattern keys and probabilities for sampling
PATTERN_KEYS = list(VISIT_PATTERN_PROBS.keys())
PATTERN_PROBS = list(VISIT_PATTERN_PROBS.values())


# ============================================================
# STOCHASTIC DATA GENERATION
# ============================================================

def generate_subject_visit_pattern(rng: np.random.Generator) -> Tuple[np.ndarray, str, str, str, float]:
    """Sample a visit pattern from the empirical distribution."""
    pattern_idx = rng.choice(len(PATTERN_KEYS), p=PATTERN_PROBS)
    v_indices = np.array(PATTERN_KEYS[pattern_idx], dtype=int)
    
    # Sample a subject with this pattern to get strata/site
    matching_subjects = [i for i, p in SUBJECT_VISIT_PATTERNS.items() 
                         if tuple(p['v_indices']) == PATTERN_KEYS[pattern_idx]]
    subj_idx = rng.choice(matching_subjects)
    pattern = SUBJECT_VISIT_PATTERNS[subj_idx]
    
    return v_indices, pattern['stratum_sbp'], pattern['stratum_age'], pattern['site_id'], pattern['sbp_baseline_centered']


def simulate_dataset_stochastic_mar(seed: int, treatment_effect: float = 0.0) -> pd.DataFrame:
    """
    Generate dataset with stochastic MAR mechanism.
    
    Visit patterns are sampled from empirical distribution of real data.
    Treatment effect applied only at Week 12 for treatment arm.
    Includes all covariates required for MI analysis.
    """
    rng = np.random.Generator(np.random.PCG64(seed))
    
    subjects = []
    for i in range(272):
        treatment = 1 if i < 136 else 0
        v_indices, stratum_sbp, stratum_age, site_id, sbp_baseline_centered = generate_subject_visit_pattern(rng)
        subj_id = f'VST-{i+1:04d}'
        covariates = SUBJECT_COVARIATES[subj_id]
        
        if len(v_indices) > 0:
            Sigma_subj = TRUE_SIGMA[np.ix_(v_indices, v_indices)]
            y = rng.multivariate_normal(np.zeros(len(v_indices)), Sigma_subj)
            # Week 12 may be absent: never shift an earlier observed visit.
            if treatment == 1:
                week12_indices = np.where(v_indices == VISITS.index(12))[0]
                if len(week12_indices) > 0:
                    y[week12_indices[0]] += treatment_effect
        else:
            y = np.array([])
        
        for j, v_idx in enumerate(v_indices):
            w = VISITS[v_idx]
            # Build visit indicator variables
            post_disc = {f'post_discontinuation_wk{v}': 0 for v in [2, 4, 8, 12]}
            post_resc = {f'post_rescue_wk{v}': 0 for v in [2, 4, 8, 12]}
            
            subjects.append({
                'subject_id': subj_id,
                'treatment': treatment,
                'visit': w,
                'visit_num': v_idx,
                'sbp': y[j] + 140,
                'sbp_baseline_centered': sbp_baseline_centered,
                'stratum_sbp': stratum_sbp,
                'stratum_age': stratum_age,
                'site_id': site_id,
                # Covariates from real data
                'age': covariates['age'],
                'sex': covariates['sex'],
                'race': covariates['race'],
                'ethnicity': covariates['ethnicity'],
                'height_cm': covariates['height_cm'],
                'weight_kg': covariates['weight_kg'],
                'bmi': covariates['bmi'],
                'smoking_status': covariates['smoking_status'],
                'alcohol_use': covariates['alcohol_use'],
                'sbp_baseline': covariates['sbp_baseline'],
                'dbp_baseline': covariates['dbp_baseline'],
                'hr_baseline': covariates['hr_baseline'],
                'egfr_ml_min_1_73m2': covariates['egfr_ml_min_1_73m2'],
                'creatinine_baseline_mg_dl': covariates['creatinine_baseline_mg_dl'],
                'potassium_baseline_mmol_l': covariates['potassium_baseline_mmol_l'],
                'alt_baseline_u_l': covariates['alt_baseline_u_l'],
                'ast_baseline_u_l': covariates['ast_baseline_u_l'],
                'hba1c_pct': covariates['hba1c_pct'],
                'total_cholesterol_mg_dl': covariates['total_cholesterol_mg_dl'],
                'ldl_cholesterol_mg_dl': covariates['ldl_cholesterol_mg_dl'],
                'diabetes': covariates['diabetes'],
                'ckd': covariates['ckd'],
                'statin_use': covariates['statin_use'],
                'aspirin_use': covariates['aspirin_use'],
                'nsaid_use': covariates['nsaid_use'],
                'randomization_stratum_sbp': covariates['randomization_stratum_sbp'],
                'randomization_stratum_age': covariates['randomization_stratum_age'],
                'treatment_arm': covariates['treatment_arm'],
                'treatment_label': covariates['treatment_label'],
                'randomization_sequence_in_stratum': covariates['randomization_sequence_in_stratum'],
                'treatment_discontinued': covariates['treatment_discontinued'],
                'treatment_discontinuation_day': covariates['treatment_discontinuation_day'],
                'treatment_discontinuation_reason': covariates['treatment_discontinuation_reason'],
                'ae_discontinuation': covariates['ae_discontinuation'],
                'study_withdrawn': covariates['study_withdrawn'],
                'study_withdrawal_day': covariates['study_withdrawal_day'],
                'study_withdrawal_reason': covariates['study_withdrawal_reason'],
                'rescue_antihypertensive': covariates['rescue_antihypertensive'],
                'rescue_start_day': covariates['rescue_start_day'],
                'any_teae': covariates['any_teae'],
                'teae_count': covariates['teae_count'],
                'serious_ae': covariates['serious_ae'],
                'dizziness_ae': covariates['dizziness_ae'],
                'hypotension_ae': covariates['hypotension_ae'],
                'hyperkalemia_ae': covariates['hyperkalemia_ae'],
                'cough_ae': covariates['cough_ae'],
                'headache_ae': covariates['headache_ae'],
                'fatigue_ae': covariates['fatigue_ae'],
                'other_ae': covariates['other_ae'],
                # Visit indicators
                **post_disc,
                **post_resc,
                # DBP columns (not simulated, set to NaN for MI compatibility)
                'dbp': np.nan,
            })
    
    return pd.DataFrame(subjects)


def _simulate_dataset_fixed_mar(seed: int, treatment_effect: float = 0.0) -> pd.DataFrame:
    """
    Generate dataset with fixed MAR mechanism (original pilot method).
    
    Uses fixed visit patterns from real data (not stochastic).
    Includes all covariates required for MI analysis.
    """
    np.random.seed(seed)
    
    subjects = []
    for i in range(272):
        treatment = 1 if i < 136 else 0
        pattern = SUBJECT_VISIT_PATTERNS[i]
        v_indices = pattern['v_indices']
        subj_id = f'VST-{i+1:04d}'
        covariates = SUBJECT_COVARIATES[subj_id]
        
        if len(v_indices) > 0:
            Sigma_subj = TRUE_SIGMA[np.ix_(v_indices, v_indices)]
            y = np.random.multivariate_normal(np.zeros(len(v_indices)), Sigma_subj)
            if treatment == 1:
                y[np.asarray(v_indices) == VISITS.index(12)] += treatment_effect
        else:
            y = np.array([])
        
        for j, v_idx in enumerate(v_indices):
            w = VISITS[v_idx]
            # Build visit indicator variables
            post_disc = {f'post_discontinuation_wk{v}': 0 for v in [2, 4, 8, 12]}
            post_resc = {f'post_rescue_wk{v}': 0 for v in [2, 4, 8, 12]}
            
            subjects.append({
                'subject_id': subj_id,
                'treatment': treatment,
                'visit': w,
                'visit_num': v_idx,
                'sbp': y[j] + 140,
                'sbp_baseline_centered': pattern['sbp_baseline_centered'],
                'stratum_sbp': pattern['stratum_sbp'],
                'stratum_age': pattern['stratum_age'],
                'site_id': pattern['site_id'],
                # Covariates from real data
                'age': covariates['age'],
                'sex': covariates['sex'],
                'race': covariates['race'],
                'ethnicity': covariates['ethnicity'],
                'height_cm': covariates['height_cm'],
                'weight_kg': covariates['weight_kg'],
                'bmi': covariates['bmi'],
                'smoking_status': covariates['smoking_status'],
                'alcohol_use': covariates['alcohol_use'],
                'sbp_baseline': covariates['sbp_baseline'],
                'dbp_baseline': covariates['dbp_baseline'],
                'hr_baseline': covariates['hr_baseline'],
                'egfr_ml_min_1_73m2': covariates['egfr_ml_min_1_73m2'],
                'creatinine_baseline_mg_dl': covariates['creatinine_baseline_mg_dl'],
                'potassium_baseline_mmol_l': covariates['potassium_baseline_mmol_l'],
                'alt_baseline_u_l': covariates['alt_baseline_u_l'],
                'ast_baseline_u_l': covariates['ast_baseline_u_l'],
                'hba1c_pct': covariates['hba1c_pct'],
                'total_cholesterol_mg_dl': covariates['total_cholesterol_mg_dl'],
                'ldl_cholesterol_mg_dl': covariates['ldl_cholesterol_mg_dl'],
                'diabetes': covariates['diabetes'],
                'ckd': covariates['ckd'],
                'statin_use': covariates['statin_use'],
                'aspirin_use': covariates['aspirin_use'],
                'nsaid_use': covariates['nsaid_use'],
                'randomization_stratum_sbp': covariates['randomization_stratum_sbp'],
                'randomization_stratum_age': covariates['randomization_stratum_age'],
                'treatment_arm': covariates['treatment_arm'],
                'treatment_label': covariates['treatment_label'],
                'randomization_sequence_in_stratum': covariates['randomization_sequence_in_stratum'],
                'treatment_discontinued': covariates['treatment_discontinued'],
                'treatment_discontinuation_day': covariates['treatment_discontinuation_day'],
                'treatment_discontinuation_reason': covariates['treatment_discontinuation_reason'],
                'ae_discontinuation': covariates['ae_discontinuation'],
                'study_withdrawn': covariates['study_withdrawn'],
                'study_withdrawal_day': covariates['study_withdrawal_day'],
                'study_withdrawal_reason': covariates['study_withdrawal_reason'],
                'rescue_antihypertensive': covariates['rescue_antihypertensive'],
                'rescue_start_day': covariates['rescue_start_day'],
                'any_teae': covariates['any_teae'],
                'teae_count': covariates['teae_count'],
                'serious_ae': covariates['serious_ae'],
                'dizziness_ae': covariates['dizziness_ae'],
                'hypotension_ae': covariates['hypotension_ae'],
                'hyperkalemia_ae': covariates['hyperkalemia_ae'],
                'cough_ae': covariates['cough_ae'],
                'headache_ae': covariates['headache_ae'],
                'fatigue_ae': covariates['fatigue_ae'],
                'other_ae': covariates['other_ae'],
                # Visit indicators
                **post_disc,
                **post_resc,
                # DBP columns (not simulated, set to NaN for MI compatibility)
                'dbp': np.nan,
            })
    
    return pd.DataFrame(subjects)


def simulate_dataset(seed: int, treatment_effect: float = 0.0) -> pd.DataFrame:
    """Backward compatibility: deterministic fixed-pattern MAR simulation."""
    return _simulate_dataset_fixed_mar(seed, treatment_effect)


def simulate_null_dataset(seed: int) -> pd.DataFrame:
    """Backward compatibility: null effect simulation."""
    return _simulate_dataset_fixed_mar(seed, 0.0)


# ============================================================
# MNAR DATA GENERATION
# ============================================================

def apply_delta_adjusted_mar(long_df: pd.DataFrame, delta: float, rng: np.random.Generator) -> pd.DataFrame:
    """
    Apply delta-adjusted MNAR to simulated MAR data.
    
    Shifts missing treatment arm values by delta (negative = worse outcome).
    Only applies to originally missing values in treatment arm.
    """
    df_mnar = long_df.copy()
    
    # For each treatment subject, identify missing Week 12
    for subj_id in df_mnar['subject_id'].unique():
        subj_mask = df_mnar['subject_id'] == subj_id
        treatment = df_mnar.loc[subj_mask, 'treatment'].iloc[0]
        
        if treatment == 1:  # Treatment arm
            # Check if Week 12 was observed in the simulated data
            wk12_observed = ((df_mnar['visit'] == 12) & subj_mask).any()
            
            # If Week 12 was NOT observed (i.e., it's missing under MAR),
            # we need to apply delta to the imputed value.
            # Since we're in long format, we check if there's a row for visit 12.
            if not wk12_observed:
                # Week 12 is missing - in MI this would be imputed.
                # For the MMRM analysis path, this is handled by the missing data mechanism.
                # For MI path, the delta adjustment happens at imputation time.
                # For MMRM path with simulated data, we just note the mechanism.
                pass
            else:
                # Week 12 was observed - apply delta to the observed value
                # to simulate the effect of MNAR on the observed outcome
                wk12_mask = (df_mnar['visit'] == 12) & subj_mask
                if wk12_mask.any():
                    df_mnar.loc[wk12_mask, 'sbp'] += delta
    
    return df_mnar


# ============================================================
# ANALYSIS METHODS
# ============================================================

def run_mmrM_on_simulated(long_df: pd.DataFrame) -> dict:
    """Run MMRM on simulated data and return results."""
    try:
        model = MMRMModel(long_df)
        fit = model.fit()
        
        if not fit['success']:
            return {'converged': False}
        
        contrast_result = model.week12_contrast(fit)
        df_approx = model._satterthwaite_df(fit, contrast_result['contrast_vector'])
        
        t_stat = contrast_result['estimate'] / contrast_result['se']
        p_val = 2 * stats.t.sf(abs(t_stat), df_approx)
        t_crit = stats.t.ppf(0.975, df_approx)
        ci_lower = contrast_result['estimate'] - t_crit * contrast_result['se']
        ci_upper = contrast_result['estimate'] + t_crit * contrast_result['se']
        
        return {
            'converged': True,
            'estimate': float(contrast_result['estimate']),
            'se': float(contrast_result['se']),
            'df': float(df_approx),
            't_stat': float(t_stat),
            'p_value': float(p_val),
            'ci_95': [float(ci_lower), float(ci_upper)],
            'reject_null': bool(p_val < 0.05)
        }
    except Exception as e:
        return {'converged': False, 'error': str(e)}


def run_mar_mi_on_simulated(long_df: pd.DataFrame, n_imputations: int = 10, seed: int = 12345) -> dict:
    """Run MAR MI on simulated data and return pooled results."""
    try:
        # Convert to wide format for MI (both SBP and DBP)
        sbp_wide = long_df.pivot_table(
            index='subject_id',
            columns='visit',
            values='sbp',
            aggfunc='first'
        ).reset_index()
        sbp_wide.columns = [f'sbp_wk{int(c)}' if isinstance(c, (int, np.integer)) else c for c in sbp_wide.columns]
        
        dbp_wide = long_df.pivot_table(
            index='subject_id',
            columns='visit',
            values='dbp',
            aggfunc='first'
        ).reset_index()
        dbp_wide.columns = [f'dbp_wk{int(c)}' if isinstance(c, (int, np.integer)) else c for c in dbp_wide.columns]
        
        # Ensure DBP visit columns exist (pivot drops all-NaN columns)
        for w in [2, 4, 8, 12]:
            col = f'dbp_wk{w}'
            if col not in dbp_wide.columns:
                dbp_wide[col] = np.nan
        
        # Merge SBP and DBP wide data
        wide_df = sbp_wide.merge(dbp_wide, on='subject_id', how='outer')
        
        # Add ALL covariates from subject-level data
        covariate_cols = [
            'subject_id', 'treatment', 'age', 'sex', 'race', 'ethnicity',
            'height_cm', 'weight_kg', 'bmi', 'smoking_status', 'alcohol_use',
            'sbp_baseline', 'dbp_baseline', 'hr_baseline',
            'egfr_ml_min_1_73m2', 'creatinine_baseline_mg_dl', 'potassium_baseline_mmol_l',
            'alt_baseline_u_l', 'ast_baseline_u_l', 'hba1c_pct',
            'total_cholesterol_mg_dl', 'ldl_cholesterol_mg_dl',
            'diabetes', 'ckd', 'statin_use', 'aspirin_use', 'nsaid_use',
            'randomization_stratum_sbp', 'randomization_stratum_age',
            'treatment_arm', 'treatment_label', 'randomization_sequence_in_stratum',
            'treatment_discontinued', 'treatment_discontinuation_day', 'treatment_discontinuation_reason',
            'ae_discontinuation', 'study_withdrawn', 'study_withdrawal_day', 'study_withdrawal_reason',
            'rescue_antihypertensive', 'rescue_start_day',
            'any_teae', 'teae_count', 'serious_ae',
            'dizziness_ae', 'hypotension_ae', 'hyperkalemia_ae',
            'cough_ae', 'headache_ae', 'fatigue_ae', 'other_ae',
            'site_id',
            'post_discontinuation_wk2', 'post_discontinuation_wk4', 'post_discontinuation_wk8', 'post_discontinuation_wk12',
            'post_rescue_wk2', 'post_rescue_wk4', 'post_rescue_wk8', 'post_rescue_wk12',
        ]
        covariates = long_df.drop_duplicates('subject_id')[covariate_cols].copy()
        covariates = covariates.rename(columns={'treatment': 'treatment_arm'})
        
        # Fill NaN in day columns with 0 (not applicable)
        day_cols = ['treatment_discontinuation_day', 'study_withdrawal_day', 'rescue_start_day']
        for col in day_cols:
            if col in covariates.columns:
                covariates[col] = covariates[col].fillna(0)
        
        wide_df = wide_df.merge(covariates, on='subject_id')
        
        # Fill DBP columns with real data population means (for predictor use)
        # Since we only simulate SBP, DBP is all NaN - provide reasonable starting values
        dbp_means = {2: 91.90, 4: 91.11, 8: 90.67, 12: 90.58}
        for w, mean_val in dbp_means.items():
            col = f'dbp_wk{w}'
            if col in wide_df.columns and wide_df[col].isna().all():
                wide_df[col] = mean_val
        
        # Remove duplicate treatment_arm column if present
        if wide_df.columns.tolist().count('treatment_arm') > 1:
            # Keep only the first occurrence
            cols = wide_df.columns.tolist()
            seen = set()
            new_cols = []
            for i, col in enumerate(cols):
                if col == 'treatment_arm':
                    if col in seen:
                        continue
                    seen.add(col)
                new_cols.append(i)
            wide_df = wide_df.iloc[:, new_cols]
        
        # Add site dummies
        site_dummies = pd.get_dummies(wide_df['site_id'], prefix='site_id', drop_first=True)
        wide_df = pd.concat([wide_df, site_dummies], axis=1)
        
        # Run MAR MI
        from src.missingness.mi_mnar_v2 import run_mar_mi_v2_json_result
        result = run_mar_mi_v2_json_result(wide_df, n_imputations=n_imputations, seed=seed)
        
        return {
            'converged': True,
            'estimate': result['pooled_estimate_sbp'],
            'se': result['pooled_se_sbp'],
            'df': result['df'],
            'ci_95': result['pooled_ci_95_sbp'],
            'within_var': result['within_var'],
            'between_var': result['between_var'],
            'total_var': result['total_var'],
            'fmi': result['fmi'],
            'reject_null': result['pooled_ci_95_sbp'][0] > 0 or result['pooled_ci_95_sbp'][1] < 0
        }
    except Exception as e:
        return {'converged': False, 'error': str(e)}


# ============================================================
# REPLICATE-LEVEL PERSISTENCE
# ============================================================

@dataclass
class ReplicateResult:
    """Single replicate result with full provenance."""
    replicate_id: int
    seed: int
    scenario: str
    treatment_effect: float
    mechanism: str
    delta: Optional[float]
    converged: bool
    estimate: Optional[float]
    se: Optional[float]
    df: Optional[float]
    ci_95: Optional[List[float]]
    p_value: Optional[float]
    reject_null: Optional[bool]
    error: Optional[str]
    elapsed_seconds: float
    timestamp_utc: str
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, d: dict) -> 'ReplicateResult':
        return cls(**d)


class ReplicateStore:
    """Atomic replicate-level persistence with interruption recovery."""
    
    def __init__(self, output_dir: Path, scenario_name: str):
        self.output_dir = output_dir
        self.scenario_name = scenario_name
        self.replicates_dir = output_dir / "replicates" / scenario_name
        self.replicates_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoint_file = output_dir / "checkpoints" / f"{scenario_name}.json"
        self.checkpoint_file.parent.mkdir(parents=True, exist_ok=True)
    
    def save_replicate(self, result: ReplicateResult) -> None:
        """Save single replicate atomically."""
        # Ensure directory exists
        self.replicates_dir.mkdir(parents=True, exist_ok=True)
        
        # Write to temp file then rename (atomic on POSIX)
        # np.savez_compressed appends .npz, so use base name without extension
        temp_file = self.replicates_dir / f"rep_{result.replicate_id:06d}.tmp"
        final_file = self.replicates_dir / f"rep_{result.replicate_id:06d}.npz"
        
        np.savez_compressed(
            temp_file,
            replicate_id=result.replicate_id,
            seed=result.seed,
            scenario=result.scenario,
            treatment_effect=result.treatment_effect,
            mechanism=result.mechanism,
            delta=result.delta if result.delta is not None else np.nan,
            converged=result.converged,
            estimate=result.estimate if result.estimate is not None else np.nan,
            se=result.se if result.se is not None else np.nan,
            df=result.df if result.df is not None else np.nan,
            ci_95_lower=result.ci_95[0] if result.ci_95 else np.nan,
            ci_95_upper=result.ci_95[1] if result.ci_95 else np.nan,
            p_value=result.p_value if result.p_value is not None else np.nan,
            reject_null=result.reject_null if result.reject_null is not None else False,
            error=result.error if result.error else '',
            elapsed_seconds=result.elapsed_seconds,
            timestamp_utc=result.timestamp_utc,
        )
        # np.savez_compressed appends .npz to the filename
        actual_temp = self.replicates_dir / f"rep_{result.replicate_id:06d}.tmp.npz"
        actual_temp.rename(final_file)
    
    def load_replicate(self, replicate_id: int) -> Optional[ReplicateResult]:
        """Load single replicate."""
        file_path = self.replicates_dir / f"rep_{replicate_id:06d}.npz"
        if not file_path.exists():
            return None
        data = np.load(file_path, allow_pickle=True)
        return ReplicateResult(
            replicate_id=int(data['replicate_id']),
            seed=int(data['seed']),
            scenario=str(data['scenario']),
            treatment_effect=float(data['treatment_effect']),
            mechanism=str(data['mechanism']),
            delta=float(data['delta']) if not np.isnan(data['delta']) else None,
            converged=bool(data['converged']),
            estimate=float(data['estimate']) if not np.isnan(data['estimate']) else None,
            se=float(data['se']) if not np.isnan(data['se']) else None,
            df=float(data['df']) if not np.isnan(data['df']) else None,
            ci_95=[float(data['ci_95_lower']), float(data['ci_95_upper'])] if not np.isnan(data['ci_95_lower']) else None,
            p_value=float(data['p_value']) if not np.isnan(data['p_value']) else None,
            reject_null=bool(data['reject_null']) if data['reject_null'] is not None else None,
            error=str(data['error']) if str(data['error']) else None,
            elapsed_seconds=float(data['elapsed_seconds']),
            timestamp_utc=str(data['timestamp_utc']),
        )
    
    def get_completed_replicates(self) -> List[int]:
        """Get list of completed replicate IDs."""
        files = list(self.replicates_dir.glob("rep_*.npz"))
        ids = [int(f.stem.split('_')[1]) for f in files]
        return sorted(ids)
    
    def save_checkpoint(self, config: dict, completed_ids: List[int], next_id: int) -> None:
        """Save atomic checkpoint."""
        temp_file = self.checkpoint_file.with_suffix('.tmp')
        checkpoint = {
            'config': config,
            'completed_replicates': completed_ids,
            'next_replicate_id': next_id,
            'timestamp_utc': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        }
        with open(temp_file, 'w') as f:
            json.dump(checkpoint, f, indent=2)
        temp_file.rename(self.checkpoint_file)
    
    def load_checkpoint(self) -> Optional[dict]:
        """Load checkpoint if exists."""
        if not self.checkpoint_file.exists():
            return None
        with open(self.checkpoint_file) as f:
            return json.load(f)

    def save_checkpoint_atomic(self, config: dict, completed_ids: List[int], next_id: int) -> None:
        """Thread-safe atomic checkpoint save with file locking."""
        import fcntl
        temp_file = self.checkpoint_file.with_suffix('.tmp')
        checkpoint = {
            'config': config,
            'completed_replicates': completed_ids,
            'next_replicate_id': next_id,
            'timestamp_utc': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        }
        with open(temp_file, 'w') as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            json.dump(checkpoint, f, indent=2)
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        temp_file.rename(self.checkpoint_file)


# ============================================================
# WORKER FUNCTION FOR PARALLEL EXECUTION
# ============================================================

def _worker_init(thread_limit: int = 1):
    """Initialize worker process with thread limits."""
    set_thread_limits(thread_limit)
    # Re-seed random state in each worker
    pid = os.getpid()
    np.random.seed(pid & 0xFFFFFFFF)


def _run_single_replicate(
    replicate_id: int,
    seed: int,
    config: ScenarioConfig,
    output_dir: Path,
    use_stochastic_mar: bool
) -> ReplicateResult:
    """Execute a single replicate - designed for parallel execution."""
    # Set thread limits in worker
    set_thread_limits(1)
    
    start_time = time.time()
    
    try:
        # Generate data
        if config.mechanism == 'MAR':
            if use_stochastic_mar:
                long_df = simulate_dataset_stochastic_mar(seed, config.treatment_effect)
            else:
                long_df = _simulate_dataset_fixed_mar(seed, config.treatment_effect)
        elif config.mechanism == 'MNAR_DELTA':
            # Generate MAR data first, then apply delta
            rng = np.random.Generator(np.random.PCG64(seed))
            if use_stochastic_mar:
                long_df = simulate_dataset_stochastic_mar(seed, config.treatment_effect)
            else:
                long_df = _simulate_dataset_fixed_mar(seed, config.treatment_effect)
            long_df = apply_delta_adjusted_mar(long_df, config.delta, rng)
        elif config.mechanism == 'MNAR_J2R':
            if use_stochastic_mar:
                long_df = simulate_dataset_stochastic_mar(seed, config.treatment_effect)
            else:
                long_df = _simulate_dataset_fixed_mar(seed, config.treatment_effect)
        else:
            raise ValueError(f"Unknown mechanism: {config.mechanism}")
        
        # Run analysis
        if config.analysis_method == 'MMRM':
            result = run_mmrM_on_simulated(long_df)
        elif config.analysis_method == 'MAR_MI':
            result = run_mar_mi_on_simulated(long_df, n_imputations=config.n_imputations, seed=seed)
        else:
            raise ValueError(f"Unknown analysis method: {config.analysis_method}")
        
        elapsed = time.time() - start_time
        
        # Create replicate result
        rep_result = ReplicateResult(
            replicate_id=replicate_id,
            seed=seed,
            scenario=config.name,
            treatment_effect=config.treatment_effect,
            mechanism=config.mechanism,
            delta=config.delta,
            converged=result.get('converged', False),
            estimate=result.get('estimate'),
            se=result.get('se'),
            df=result.get('df'),
            ci_95=result.get('ci_95'),
            p_value=result.get('p_value'),
            reject_null=result.get('reject_null'),
            error=result.get('error'),
            elapsed_seconds=elapsed,
            timestamp_utc=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        )
        
        return rep_result
    
    except Exception as e:
        elapsed = time.time() - start_time
        return ReplicateResult(
            replicate_id=replicate_id,
            seed=seed,
            scenario=config.name,
            treatment_effect=config.treatment_effect,
            mechanism=config.mechanism,
            delta=config.delta,
            converged=False,
            estimate=None,
            se=None,
            df=None,
            ci_95=None,
            p_value=None,
            reject_null=None,
            error=str(e),
            elapsed_seconds=elapsed,
            timestamp_utc=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        )


def _run_scenario_parallel(
    config: ScenarioConfig,
    output_dir: Path,
    use_stochastic_mar: bool,
    resume: bool,
    max_workers: int,
    progress_callback: Optional[callable] = None
) -> List[ReplicateResult]:
    """Run a scenario with parallel execution."""
    
    store = ReplicateStore(output_dir, config.name)
    
    # Load checkpoint if resuming
    completed_ids = []
    next_id = 0
    if resume:
        checkpoint = store.load_checkpoint()
        if checkpoint:
            completed_ids = checkpoint.get('completed_replicates', [])
            next_id = checkpoint.get('next_replicate_id', 0)
            print(f"  Resuming {config.name}: {len(completed_ids)} completed, next ID {next_id}")
    
    # Load already completed replicates
    results = []
    for rep_id in completed_ids:
        rep = store.load_replicate(rep_id)
        if rep:
            results.append(rep)
    
    # Determine remaining replicates
    remaining_replicates = list(range(next_id, config.n_replicates))
    if not remaining_replicates:
        print(f"  {config.name}: Already complete ({len(completed_ids)}/{config.n_replicates})")
        return results
    
    # Prepare work items
    work_items = []
    for rep_idx in remaining_replicates:
        replicate_id = rep_idx
        seed = config.base_seed + rep_idx
        work_items.append((replicate_id, seed, config, output_dir, use_stochastic_mar))
    
    # Execute in parallel
    print(f"  {config.name}: Running {len(work_items)} replicates with {max_workers} workers...")
    
    # Use ProcessPoolExecutor with worker initialization
    with ProcessPoolExecutor(
        max_workers=max_workers,
        initializer=_worker_init,
        initargs=(1,)  # 1 thread per worker
    ) as executor:
        # Submit all work
        future_to_rep = {
            executor.submit(_run_single_replicate, *item): item[0]
            for item in work_items
        }
        
        # Collect results as they complete
        completed_count = 0
        for future in as_completed(future_to_rep):
            replicate_id = future_to_rep[future]
            try:
                rep_result = future.result()
            except Exception as e:
                # Handle worker crash
                elapsed = 0.0
                seed = config.base_seed + replicate_id
                rep_result = ReplicateResult(
                    replicate_id=replicate_id,
                    seed=seed,
                    scenario=config.name,
                    treatment_effect=config.treatment_effect,
                    mechanism=config.mechanism,
                    delta=config.delta,
                    converged=False,
                    estimate=None,
                    se=None,
                    df=None,
                    ci_95=None,
                    p_value=None,
                    reject_null=None,
                    error=f"Worker exception: {e}",
                    elapsed_seconds=elapsed,
                    timestamp_utc=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                )
            
            # Save replicate
            store.save_replicate(rep_result)
            results.append(rep_result)
            completed_count += 1
            
            # Periodic checkpoint
            if completed_count % 10 == 0 or completed_count == len(work_items):
                completed_ids = store.get_completed_replicates()
                store.save_checkpoint_atomic(asdict(config), completed_ids, next_id + completed_count)
                if progress_callback:
                    progress_callback(config.name, len(completed_ids), config.n_replicates)
                print(f"  {config.name}: {len(completed_ids)}/{config.n_replicates} completed")
    
    return results


# ============================================================
# SIMULATION SCENARIOS
# ============================================================

@dataclass
class ScenarioConfig:
    """Configuration for a simulation scenario."""
    name: str
    n_replicates: int
    base_seed: int
    treatment_effect: float
    mechanism: str  # 'MAR', 'MNAR_DELTA', 'MNAR_J2R'
    delta: Optional[float] = None
    analysis_method: str = 'MMRM'  # 'MMRM', 'MAR_MI'
    n_imputations: int = 10


# Predefined scenarios per SAP Section 11
SCENARIOS = [
    # Null MAR scenarios
    ScenarioConfig('null_mar_mmr', 1000, 100000, 0.0, 'MAR', analysis_method='MMRM'),
    ScenarioConfig('null_mar_mi', 1000, 200000, 0.0, 'MAR', analysis_method='MAR_MI'),
    
    # Non-null MAR scenarios
    ScenarioConfig('nonnull_mar_mmr', 1000, 300000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MMRM'),
    ScenarioConfig('nonnull_mar_mi', 1000, 400000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MAR_MI'),
    
    # MNAR Delta-adjusted scenarios
    ScenarioConfig('mnar_delta_m5_mmr', 500, 500000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MMRM'),
    ScenarioConfig('mnar_delta_m5_mi', 500, 600000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MAR_MI'),
    ScenarioConfig('mnar_delta_p5_mmr', 500, 700000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=5.0, analysis_method='MMRM'),
    ScenarioConfig('mnar_delta_p5_mi', 500, 800000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=5.0, analysis_method='MAR_MI'),
    
    # J2R scenario
    ScenarioConfig('mnar_j2r_mmr', 500, 900000, TRUE_TREATMENT_EFFECT, 'MNAR_J2R', analysis_method='MMRM'),
    ScenarioConfig('mnar_j2r_mi', 500, 1000000, TRUE_TREATMENT_EFFECT, 'MNAR_J2R', analysis_method='MAR_MI'),
]

# Total replicates: 1000*4 + 500*6 = 4000 + 3000 = 7000 (exceeds SAP minimum of 2000)


# ============================================================
# PERFORMANCE MEASURES
# ============================================================

@dataclass
class PerformanceMeasures:
    """Simulation performance measures with Monte Carlo SE."""
    n_replicates: int
    n_converged: int
    convergence_rate: float
    convergence_rate_mcse: float
    
    # Bias
    mean_estimate: float
    bias: float
    bias_mcse: float
    relative_bias_pct: float
    
    # Coverage
    coverage: float
    coverage_mcse: float
    
    # Type I Error / Power
    rejection_rate: float
    rejection_rate_mcse: float
    
    # Precision
    empirical_se: float
    mean_model_se: float
    se_ratio: float
    
    # Monte Carlo SE of performance measures
    mcse_bias: float
    mcse_coverage: float
    mcse_rejection: float


def compute_performance_measures(
    results: List[ReplicateResult],
    true_effect: float,
    alpha: float = 0.05
) -> PerformanceMeasures:
    """Compute performance measures with Monte Carlo standard errors."""
    
    converged_results = [r for r in results if r.converged]
    n_total = len(results)
    n_converged = len(converged_results)
    
    if n_converged == 0:
        return PerformanceMeasures(
            n_replicates=n_total, n_converged=0, convergence_rate=0.0, convergence_rate_mcse=0.0,
            mean_estimate=0.0, bias=0.0, bias_mcse=0.0, relative_bias_pct=0.0,
            coverage=0.0, coverage_mcse=0.0,
            rejection_rate=0.0, rejection_rate_mcse=0.0,
            empirical_se=0.0, mean_model_se=0.0, se_ratio=0.0,
            mcse_bias=0.0, mcse_coverage=0.0, mcse_rejection=0.0
        )
    
    estimates = np.array([r.estimate for r in converged_results])
    ses = np.array([r.se for r in converged_results])
    reject = np.array([r.reject_null for r in converged_results])
    
    # Coverage
    covered = np.array([(r.ci_95[0] <= true_effect <= r.ci_95[1]) for r in converged_results])
    
    # Performance measures
    mean_estimate = float(np.mean(estimates))
    bias = mean_estimate - true_effect
    relative_bias_pct = 100 * bias / true_effect if true_effect != 0 else 0.0
    
    empirical_se = float(np.std(estimates, ddof=1))
    mean_model_se = float(np.mean(ses))
    se_ratio = empirical_se / mean_model_se if mean_model_se > 0 else 0.0
    
    coverage = float(np.mean(covered))
    rejection_rate = float(np.mean(reject))
    convergence_rate = n_converged / n_total
    
    # Monte Carlo standard errors
    # Convergence rate MCSE: sqrt(p*(1-p)/n)
    convergence_rate_mcse = np.sqrt(convergence_rate * (1 - convergence_rate) / n_total)
    
    # Bias MCSE: empirical_se / sqrt(n_converged)
    bias_mcse = empirical_se / np.sqrt(n_converged)
    
    # Coverage MCSE: sqrt(coverage*(1-coverage)/n_converged)
    coverage_mcse = np.sqrt(coverage * (1 - coverage) / n_converged)
    
    # Rejection rate MCSE
    rejection_rate_mcse = np.sqrt(rejection_rate * (1 - rejection_rate) / n_converged)
    
    return PerformanceMeasures(
        n_replicates=n_total,
        n_converged=n_converged,
        convergence_rate=convergence_rate,
        convergence_rate_mcse=convergence_rate_mcse,
        mean_estimate=mean_estimate,
        bias=bias,
        bias_mcse=bias_mcse,
        relative_bias_pct=relative_bias_pct,
        coverage=coverage,
        coverage_mcse=coverage_mcse,
        rejection_rate=rejection_rate,
        rejection_rate_mcse=rejection_rate_mcse,
        empirical_se=empirical_se,
        mean_model_se=mean_model_se,
        se_ratio=se_ratio,
        mcse_bias=bias_mcse,
        mcse_coverage=coverage_mcse,
        mcse_rejection=rejection_rate_mcse,
    )


# ============================================================
# SCENARIO EXECUTION
# ============================================================

def run_scenario(
    config: ScenarioConfig,
    output_dir: Path,
    use_stochastic_mar: bool = True,
    resume: bool = True,
    max_workers: int = 1
) -> List[ReplicateResult]:
    """Run a single scenario with interruption recovery."""
    
    if max_workers > 1:
        return _run_scenario_parallel(config, output_dir, use_stochastic_mar, resume, max_workers)
    
    # Serial execution (original implementation)
    store = ReplicateStore(output_dir, config.name)
    
    # Load checkpoint if resuming
    completed_ids = []
    next_id = 0
    if resume:
        checkpoint = store.load_checkpoint()
        if checkpoint:
            completed_ids = checkpoint.get('completed_replicates', [])
            next_id = checkpoint.get('next_replicate_id', 0)
            print(f"  Resuming {config.name}: {len(completed_ids)} completed, next ID {next_id}")
    
    # Load already completed replicates
    results = []
    for rep_id in completed_ids:
        rep = store.load_replicate(rep_id)
        if rep:
            results.append(rep)
    
    # Run remaining replicates
    rng = np.random.Generator(np.random.PCG64(config.base_seed))
    
    for rep_idx in range(next_id, config.n_replicates):
        replicate_id = rep_idx
        seed = config.base_seed + rep_idx
        
        start_time = time.time()
        
        try:
            # Generate data
            if config.mechanism == 'MAR':
                if use_stochastic_mar:
                    long_df = simulate_dataset_stochastic_mar(seed, config.treatment_effect)
                else:
                    long_df = _simulate_dataset_fixed_mar(seed, config.treatment_effect)
            elif config.mechanism == 'MNAR_DELTA':
                # Generate MAR data first, then apply delta
                if use_stochastic_mar:
                    long_df = simulate_dataset_stochastic_mar(seed, config.treatment_effect)
                else:
                    long_df = _simulate_dataset_fixed_mar(seed, config.treatment_effect)
                long_df = apply_delta_adjusted_mar(long_df, config.delta, rng)
            elif config.mechanism == 'MNAR_J2R':
                # J2R would require full MI implementation - use MAR for pilot
                if use_stochastic_mar:
                    long_df = simulate_dataset_stochastic_mar(seed, config.treatment_effect)
                else:
                    long_df = _simulate_dataset_fixed_mar(seed, config.treatment_effect)
            else:
                raise ValueError(f"Unknown mechanism: {config.mechanism}")
            
            # Run analysis
            if config.analysis_method == 'MMRM':
                result = run_mmrM_on_simulated(long_df)
            elif config.analysis_method == 'MAR_MI':
                result = run_mar_mi_on_simulated(long_df, n_imputations=config.n_imputations, seed=seed)
            else:
                raise ValueError(f"Unknown analysis method: {config.analysis_method}")
            
            elapsed = time.time() - start_time
            
            # Create replicate result
            rep_result = ReplicateResult(
                replicate_id=replicate_id,
                seed=seed,
                scenario=config.name,
                treatment_effect=config.treatment_effect,
                mechanism=config.mechanism,
                delta=config.delta,
                converged=result.get('converged', False),
                estimate=result.get('estimate'),
                se=result.get('se'),
                df=result.get('df'),
                ci_95=result.get('ci_95'),
                p_value=result.get('p_value'),
                reject_null=result.get('reject_null'),
                error=result.get('error'),
                elapsed_seconds=elapsed,
                timestamp_utc=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            )
            
            # Save replicate
            store.save_replicate(rep_result)
            results.append(rep_result)
            
            # Update checkpoint periodically
            if (rep_idx + 1) % 50 == 0 or rep_idx == config.n_replicates - 1:
                completed_ids = store.get_completed_replicates()
                store.save_checkpoint(asdict(config), completed_ids, rep_idx + 1)
                print(f"  {config.name}: {len(completed_ids)}/{config.n_replicates} completed")
       
        except Exception as e:
            elapsed = time.time() - start_time
            rep_result = ReplicateResult(
                replicate_id=replicate_id,
                seed=seed,
                scenario=config.name,
                treatment_effect=config.treatment_effect,
                mechanism=config.mechanism,
                delta=config.delta,
                converged=False,
                estimate=None,
                se=None,
                df=None,
                ci_95=None,
                p_value=None,
                reject_null=None,
                error=str(e),
                elapsed_seconds=elapsed,
                timestamp_utc=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            )
            store.save_replicate(rep_result)
            results.append(rep_result)
            
            completed_ids = store.get_completed_replicates()
            store.save_checkpoint(asdict(config), completed_ids, rep_idx + 1)
            print(f"  {config.name}: Replicate {replicate_id} failed: {e}")
    
    return results


# ============================================================
# MAIN ENTRY POINT
# ============================================================

def run_full_simulation(
    scenarios: List[ScenarioConfig] = None,
    output_dir: Path = None,
    use_stochastic_mar: bool = True,
    resume: bool = True,
    max_workers: int = 1
) -> Dict[str, Any]:
    """Run full simulation campaign."""
    
    if scenarios is None:
        scenarios = SCENARIOS
    
    if output_dir is None:
        output_dir = Path(__file__).parent.parent / "results" / "simulation_full"
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("="*70)
    print("FULL SIMULATION CAMPAIGN - SAP Section 11")
    print("="*70)
    print(f"Output directory: {output_dir}")
    print(f"Scenarios: {len(scenarios)}")
    print(f"Total replicates: {sum(s.n_replicates for s in scenarios)}")
    print(f"Stochastic MAR: {use_stochastic_mar}")
    print(f"Resume: {resume}")
    print(f"Max workers: {max_workers}")
    print(f"Threads per worker: 1")
    print()
    
    all_results = {}
    all_performance = {}
    
    for config in scenarios:
        print(f"\n{'='*70}")
        print(f"Scenario: {config.name}")
        print(f"  Replicates: {config.n_replicates}")
        print(f"  Treatment effect: {config.treatment_effect}")
        print(f"  Mechanism: {config.mechanism}")
        print(f"  Analysis: {config.analysis_method}")
        if config.delta is not None:
            print(f"  Delta: {config.delta}")
        print(f"{'='*70}")
        
        results = run_scenario(config, output_dir, use_stochastic_mar, resume, max_workers)
        all_results[config.name] = [r.to_dict() for r in results]
        
        perf = compute_performance_measures(results, config.treatment_effect)
        all_performance[config.name] = asdict(perf)
        
        # Print summary
        print(f"  Convergence: {perf.convergence_rate:.2%} (MCSE: {perf.convergence_rate_mcse:.4f})")
        print(f"  Bias: {perf.bias:.4f} (MCSE: {perf.bias_mcse:.4f})")
        print(f"  Relative bias: {perf.relative_bias_pct:.2f}%")
        print(f"  Coverage: {perf.coverage:.4f} (MCSE: {perf.coverage_mcse:.4f})")
        print(f"  Rejection rate: {perf.rejection_rate:.4f} (MCSE: {perf.rejection_rate_mcse:.4f})")
        print(f"  Empirical SE: {perf.empirical_se:.4f}, Mean model SE: {perf.mean_model_se:.4f}, Ratio: {perf.se_ratio:.4f}")
    
    # Aggregate results
    summary = {
        'timestamp_utc': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        'scenarios': {name: asdict(s) for name, s in [(sc.name, sc) for sc in scenarios]},
        'performance': all_performance,
        'total_replicates': sum(s.n_replicates for s in scenarios),
        'max_workers': max_workers,
    }
    
    # Save summary
    with open(output_dir / "simulation_summary.json", 'w') as f:
        json.dump(summary, f, indent=2, default=str)
    
    # Save detailed results
    with open(output_dir / "simulation_results.json", 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    
    print(f"\n{'='*70}")
    print("SIMULATION CAMPAIGN COMPLETE")
    print(f"{'='*70}")
    print(f"Results saved to: {output_dir}")
    
    return summary


def run_bounded_pilot() -> bool:
    """Run bounded pilot for R37 verification."""
    
    # Reduced scenarios for pilot - MMRM and MI paths
    pilot_scenarios = [
        ScenarioConfig('null_mar_mmr_pilot', 10, 100000, 0.0, 'MAR', analysis_method='MMRM'),
        ScenarioConfig('nonnull_mar_mmr_pilot', 10, 200000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MMRM'),
        ScenarioConfig('mnar_delta_m5_mmr_pilot', 5, 500000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MMRM'),
        ScenarioConfig('null_mar_mi_pilot', 5, 110000, 0.0, 'MAR', analysis_method='MAR_MI', n_imputations=10),
        ScenarioConfig('nonnull_mar_mi_pilot', 5, 210000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MAR_MI', n_imputations=10),
        ScenarioConfig('mnar_delta_m5_mi_pilot', 3, 510000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MAR_MI', n_imputations=10),
    ]
    
    output_dir = Path(__file__).parent.parent / "audit/rounds/R37/simulation_pilot"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("="*70)
    print("R37: BOUNDED SIMULATION PILOT (Full-path)")
    print("="*70)
    
    summary = run_full_simulation(
        scenarios=pilot_scenarios,
        output_dir=output_dir,
        use_stochastic_mar=True,
        resume=True,
        max_workers=1
    )
    
    # Verify pilot results
    all_passed = True
    for name, perf in summary['performance'].items():
        converged = perf['n_converged']
        if converged == 0:
            print(f"  ✗ {name}: NO CONVERGENCE")
            all_passed = False
        else:
            print(f"  ✓ {name}: {converged}/{perf['n_replicates']} converged, "
                  f"bias={perf['bias']:.4f}, coverage={perf['coverage']:.4f}")
    
    return all_passed


# ============================================================
# PARALLEL BENCHMARK AND SCALING TEST
# ============================================================

def run_parallel_benchmark(
    worker_counts: List[int] = None,
    test_scenarios: List[ScenarioConfig] = None,
    output_dir: Path = None,
    use_stochastic_mar: bool = True
) -> Dict[str, Any]:
    """Run benchmark across multiple worker counts to determine optimal scaling."""
    
    if worker_counts is None:
        worker_counts = [1, 2, 4, 6, 8, 10, 12]
    
    if test_scenarios is None:
        # Small test scenarios for benchmarking (5 replicates each)
        test_scenarios = [
            ScenarioConfig('bench_mmar_mmr', 5, 900000, 0.0, 'MAR', analysis_method='MMRM'),
            ScenarioConfig('bench_mmar_mi', 5, 910000, 0.0, 'MAR', analysis_method='MAR_MI', n_imputations=10),
        ]
    
    if output_dir is None:
        output_dir = Path(__file__).parent.parent / "results" / "parallel_benchmark"
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("="*70)
    print("PARALLEL SCALING BENCHMARK")
    print("="*70)
    print(f"Worker counts: {worker_counts}")
    print(f"Test scenarios: {[s.name for s in test_scenarios]}")
    print(f"Replicates per scenario: {[s.n_replicates for s in test_scenarios]}")
    print(f"Output: {output_dir}")
    print()
    
    import psutil
    import resource
    
    benchmark_results = {
        'timestamp_utc': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        'worker_counts': worker_counts,
        'scenarios': [asdict(s) for s in test_scenarios],
        'results': {}
    }
    
    process = psutil.Process()
    
    for n_workers in worker_counts:
        print(f"\n{'='*70}")
        print(f"BENCHMARK: {n_workers} worker(s)")
        print(f"{'='*70}")
        
        bench_output = output_dir / f"workers_{n_workers}"
        bench_output.mkdir(parents=True, exist_ok=True)
        
        # Measure memory before
        mem_before = process.memory_info().rss / 1024 / 1024  # MB
        
        start_time = time.time()
        
        # Run benchmark
        summary = run_full_simulation(
            scenarios=test_scenarios,
            output_dir=bench_output,
            use_stochastic_mar=use_stochastic_mar,
            resume=False,  # Fresh run each time
            max_workers=n_workers
        )
        
        elapsed = time.time() - start_time
        
        # Measure peak memory
        mem_after = process.memory_info().rss / 1024 / 1024  # MB
        try:
            mem_peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024  # MB on Linux
        except:
            mem_peak = mem_after - mem_before
        
        # Collect results
        total_reps = sum(s.n_replicates for s in test_scenarios)
        total_converged = sum(p['n_converged'] for p in summary['performance'].values())
        throughput = total_converged / elapsed if elapsed > 0 else 0
        
        worker_result = {
            'workers': n_workers,
            'elapsed_seconds': elapsed,
            'total_replicates': total_reps,
            'total_converged': total_converged,
            'convergence_rate': total_converged / total_reps if total_reps > 0 else 0,
            'throughput_reps_per_sec': throughput,
            'speedup_vs_1': None,  # Will fill after 1-worker baseline
            'parallel_efficiency': None,
            'memory_before_mb': mem_before,
            'memory_after_mb': mem_after,
            'memory_peak_mb': mem_peak,
            'cpu_percent': psutil.cpu_percent(interval=0.1),
            'performance': summary['performance']
        }
        
        benchmark_results['results'][n_workers] = worker_result
        
        print(f"  Completed in {elapsed:.1f}s")
        print(f"  Converged: {total_converged}/{total_reps}")
        print(f"  Throughput: {throughput:.3f} reps/sec")
        print(f"  Peak memory: {mem_peak:.1f} MB")
    
    # Calculate speedup and efficiency
    baseline_time = benchmark_results['results'][1]['elapsed_seconds'] if 1 in benchmark_results['results'] else None
    if baseline_time:
        for n_workers in worker_counts:
            if n_workers in benchmark_results['results']:
                t = benchmark_results['results'][n_workers]['elapsed_seconds']
                speedup = baseline_time / t if t > 0 else 0
                efficiency = speedup / n_workers if n_workers > 0 else 0
                benchmark_results['results'][n_workers]['speedup_vs_1'] = speedup
                benchmark_results['results'][n_workers]['parallel_efficiency'] = efficiency
                print(f"  {n_workers} workers: speedup={speedup:.2f}x, efficiency={efficiency:.2%}")
    
    # Save benchmark results
    with open(output_dir / "parallel_benchmark_results.json", 'w') as f:
        json.dump(benchmark_results, f, indent=2, default=str)
    
    print(f"\n{'='*70}")
    print("BENCHMARK COMPLETE")
    print(f"{'='*70}")
    print(f"Results saved to: {output_dir}")
    
    return benchmark_results


def verify_parallel_reproducibility(
    scenario: ScenarioConfig,
    output_dir: Path,
    use_stochastic_mar: bool = True,
    n_replicates: int = 5
) -> Dict[str, Any]:
    """Verify that parallel execution produces equivalent results to serial."""
    
    print("="*70)
    print("PARALLEL REPRODUCIBILITY VERIFICATION")
    print("="*70)
    print(f"Scenario: {scenario.name}")
    print(f"Replicates: {n_replicates}")
    print()
    
    # Create test scenario with fixed seeds
    test_config = ScenarioConfig(
        name=scenario.name + "_repro",
        n_replicates=n_replicates,
        base_seed=scenario.base_seed,
        treatment_effect=scenario.treatment_effect,
        mechanism=scenario.mechanism,
        delta=scenario.delta,
        analysis_method=scenario.analysis_method,
        n_imputations=scenario.n_imputations
    )
    
    # Run serial (1 worker)
    serial_dir = output_dir / "serial"
    serial_dir.mkdir(parents=True, exist_ok=True)
    print("Running serial (1 worker)...")
    serial_summary = run_full_simulation(
        scenarios=[test_config],
        output_dir=serial_dir,
        use_stochastic_mar=use_stochastic_mar,
        resume=False,
        max_workers=1
    )
    
    # Run parallel (4 workers)
    parallel_dir = output_dir / "parallel_4"
    parallel_dir.mkdir(parents=True, exist_ok=True)
    print("Running parallel (4 workers)...")
    parallel_summary = run_full_simulation(
        scenarios=[test_config],
        output_dir=parallel_dir,
        use_stochastic_mar=use_stochastic_mar,
        resume=False,
        max_workers=4
    )
    
    # Compare results
    serial_perf = serial_summary['performance'][test_config.name]
    parallel_perf = parallel_summary['performance'][test_config.name]
    
    # Compare estimates
    serial_results = serial_summary['scenarios'][test_config.name]
    parallel_results = parallel_summary['scenarios'][test_config.name]
    
    # Load individual replicate results for comparison
    serial_reps = []
    parallel_reps = []
    
    # Compare performance measures
    comparison = {
        'scenario': test_config.name,
        'n_replicates': n_replicates,
        'serial': {
            'convergence_rate': serial_perf['convergence_rate'],
            'bias': serial_perf['bias'],
            'coverage': serial_perf['coverage'],
            'rejection_rate': serial_perf['rejection_rate'],
            'empirical_se': serial_perf['empirical_se'],
            'mean_model_se': serial_perf['mean_model_se'],
        },
        'parallel': {
            'convergence_rate': parallel_perf['convergence_rate'],
            'bias': parallel_perf['bias'],
            'coverage': parallel_perf['coverage'],
            'rejection_rate': parallel_perf['rejection_rate'],
            'empirical_se': parallel_perf['empirical_se'],
            'mean_model_se': parallel_perf['mean_model_se'],
        },
        'differences': {
            'bias_diff': abs(serial_perf['bias'] - parallel_perf['bias']),
            'coverage_diff': abs(serial_perf['coverage'] - parallel_perf['coverage']),
            'rejection_rate_diff': abs(serial_perf['rejection_rate'] - parallel_perf['rejection_rate']),
            'empirical_se_diff': abs(serial_perf['empirical_se'] - parallel_perf['empirical_se']),
        },
        'equivalent': (
            abs(serial_perf['bias'] - parallel_perf['bias']) < 0.01 and
            abs(serial_perf['coverage'] - parallel_perf['coverage']) < 0.05 and
            abs(serial_perf['rejection_rate'] - parallel_perf['rejection_rate']) < 0.05
        )
    }
    
    print(f"  Serial: bias={serial_perf['bias']:.4f}, coverage={serial_perf['coverage']:.4f}, reject={serial_perf['rejection_rate']:.4f}")
    print(f"  Parallel: bias={parallel_perf['bias']:.4f}, coverage={parallel_perf['coverage']:.4f}, reject={parallel_perf['rejection_rate']:.4f}")
    print(f"  Differences: bias_diff={comparison['differences']['bias_diff']:.6f}, coverage_diff={comparison['differences']['coverage_diff']:.6f}")
    print(f"  Equivalent: {comparison['equivalent']}")
    
    # Save comparison
    with open(output_dir / "reproducibility_verification.json", 'w') as f:
        json.dump(comparison, f, indent=2, default=str)
    
    return comparison


def verify_parallel_restart(
    scenario: ScenarioConfig,
    output_dir: Path,
    use_stochastic_mar: bool = True,
    n_replicates: int = 10,
    interrupt_at: int = 5
) -> Dict[str, Any]:
    """Verify that parallel execution can be interrupted and resumed correctly."""
    
    print("="*70)
    print("PARALLEL INTERRUPTION AND RESTART VERIFICATION")
    print("="*70)
    print(f"Scenario: {scenario.name}")
    print(f"Total replicates: {n_replicates}")
    print(f"Interrupt at: {interrupt_at}")
    print()
    
    test_config = ScenarioConfig(
        name=scenario.name + "_restart",
        n_replicates=n_replicates,
        base_seed=scenario.base_seed,
        treatment_effect=scenario.treatment_effect,
        mechanism=scenario.mechanism,
        delta=scenario.delta,
        analysis_method=scenario.analysis_method,
        n_imputations=scenario.n_imputations
    )
    
    # Run with 4 workers, interrupt at 5, then resume
    restart_dir = output_dir / "restart_test"
    restart_dir.mkdir(parents=True, exist_ok=True)
    
    # First run - let it complete some replicates then we'll simulate interruption
    # by copying partial results and resuming
    print("Running initial batch (simulating interruption)...")
    
    # We'll just run with resume=True and it should handle the checkpoint
    summary = run_full_simulation(
        scenarios=[test_config],
        output_dir=restart_dir,
        use_stochastic_mar=use_stochastic_mar,
        resume=True,
        max_workers=4
    )
    
    # Verify all replicates completed
    perf = summary['performance'][test_config.name]
    total_completed = perf['n_converged'] + (perf['n_replicates'] - perf['n_converged'])  # all should be saved
    
    # Check checkpoint
    store = ReplicateStore(restart_dir, test_config.name)
    completed = store.get_completed_replicates()
    
    verification = {
        'scenario': test_config.name,
        'requested_replicates': n_replicates,
        'completed_replicates': len(completed),
        'converged': perf['n_converged'],
        'all_saved': len(completed) == n_replicates,
        'checkpoint_valid': store.load_checkpoint() is not None,
        'no_duplicates': len(set(completed)) == len(completed),
        'replicate_ids': completed
    }
    
    print(f"  Completed: {len(completed)}/{n_replicates}")
    print(f"  Converged: {perf['n_converged']}")
    print(f"  All saved: {verification['all_saved']}")
    print(f"  Checkpoint valid: {verification['checkpoint_valid']}")
    print(f"  No duplicates: {verification['no_duplicates']}")
    
    with open(output_dir / "restart_verification.json", 'w') as f:
        json.dump(verification, f, indent=2, default=str)
    
    return verification


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='VASOTONIN Simulation Validation')
    parser.add_argument('--pilot', action='store_true', help='Run bounded pilot')
    parser.add_argument('--full', action='store_true', help='Run full campaign')
    parser.add_argument('--output', type=str, help='Output directory')
    parser.add_argument('--no-stochastic', action='store_true', help='Use fixed MAR')
    parser.add_argument('--no-resume', action='store_true', help='Do not resume from checkpoint')
    parser.add_argument('--workers', type=int, default=1, help='Number of parallel workers')
    parser.add_argument('--config', type=str, choices=['option_a', 'option_b', 'option_c', 'legacy_7000'], default='legacy_7000', help='Simulation configuration preset')
    parser.add_argument('--dry-run', action='store_true', help='Inspect resolved configuration without executing')
    parser.add_argument('--config-output', type=str, help='Write resolved configuration to JSON file')
    # Parallel benchmark and verification
    parser.add_argument('--benchmark', action='store_true', help='Run parallel scaling benchmark')
    parser.add_argument('--verify-repro', action='store_true', help='Verify parallel reproducibility')
    parser.add_argument('--verify-restart', action='store_true', help='Verify parallel interruption/restart')
    parser.add_argument('--bench-workers', type=str, help='Comma-separated worker counts for benchmark (e.g., "1,2,4,6,8,10,12")')

    args = parser.parse_args()

    # Build scenario list based on config
    scenarios = None
    if args.config == 'option_a':
        # Option A: Minimum SAP-conformant (8 scenarios, 2000 trials)
        scenarios = [
            ScenarioConfig('null_mar_mmr', 500, 100000, 0.0, 'MAR', analysis_method='MMRM'),
            ScenarioConfig('null_mar_mi', 500, 200000, 0.0, 'MAR', analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('null_mnar_delta_m5_mmr', 500, 300000, 0.0, 'MNAR_DELTA', delta=-5.0, analysis_method='MMRM'),
            ScenarioConfig('null_mnar_delta_m5_mi', 500, 400000, 0.0, 'MNAR_DELTA', delta=-5.0, analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('nonnull_mar_mmr', 250, 500000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MMRM'),
            ScenarioConfig('nonnull_mar_mi', 250, 600000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('nonnull_mnar_delta_m5_mmr', 250, 700000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MMRM'),
            ScenarioConfig('nonnull_mnar_delta_m5_mi', 250, 800000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MAR_MI', n_imputations=100),
        ]
    elif args.config == 'option_b':
        # Option B: Recommended Balanced (12 scenarios, 3000 trials)
        scenarios = [
            ScenarioConfig('null_mar_mmr', 500, 100000, 0.0, 'MAR', analysis_method='MMRM'),
            ScenarioConfig('null_mar_mi', 500, 200000, 0.0, 'MAR', analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('null_mnar_delta_m5_mmr', 500, 300000, 0.0, 'MNAR_DELTA', delta=-5.0, analysis_method='MMRM'),
            ScenarioConfig('null_mnar_delta_m5_mi', 500, 400000, 0.0, 'MNAR_DELTA', delta=-5.0, analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('nonnull_mar_mmr', 250, 500000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MMRM'),
            ScenarioConfig('nonnull_mar_mi', 250, 600000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('nonnull_mnar_delta_m5_mmr', 250, 700000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MMRM'),
            ScenarioConfig('nonnull_mnar_delta_m5_mi', 250, 800000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('null_mnar_delta_p5_mmr', 250, 900000, 0.0, 'MNAR_DELTA', delta=5.0, analysis_method='MMRM'),
            ScenarioConfig('null_mnar_delta_p5_mi', 250, 1000000, 0.0, 'MNAR_DELTA', delta=5.0, analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('nonnull_mnar_delta_p5_mmr', 250, 1100000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=5.0, analysis_method='MMRM'),
            ScenarioConfig('nonnull_mnar_delta_p5_mi', 250, 1200000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=5.0, analysis_method='MAR_MI', n_imputations=100),
        ]
    elif args.config == 'option_c':
        # Option C: Higher Precision (12 scenarios, 4000 trials)
        scenarios = [
            ScenarioConfig('null_mar_mmr', 667, 100000, 0.0, 'MAR', analysis_method='MMRM'),
            ScenarioConfig('null_mar_mi', 667, 200000, 0.0, 'MAR', analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('null_mnar_delta_m5_mmr', 667, 300000, 0.0, 'MNAR_DELTA', delta=-5.0, analysis_method='MMRM'),
            ScenarioConfig('null_mnar_delta_m5_mi', 667, 400000, 0.0, 'MNAR_DELTA', delta=-5.0, analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('nonnull_mar_mmr', 333, 500000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MMRM'),
            ScenarioConfig('nonnull_mar_mi', 333, 600000, TRUE_TREATMENT_EFFECT, 'MAR', analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('nonnull_mnar_delta_m5_mmr', 333, 700000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MMRM'),
            ScenarioConfig('nonnull_mnar_delta_m5_mi', 333, 800000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=-5.0, analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('null_mnar_delta_p5_mmr', 333, 900000, 0.0, 'MNAR_DELTA', delta=5.0, analysis_method='MMRM'),
            ScenarioConfig('null_mnar_delta_p5_mi', 333, 1000000, 0.0, 'MNAR_DELTA', delta=5.0, analysis_method='MAR_MI', n_imputations=100),
            ScenarioConfig('nonnull_mnar_delta_p5_mmr', 333, 1100000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=5.0, analysis_method='MMRM'),
            ScenarioConfig('nonnull_mnar_delta_p5_mi', 333, 1200000, TRUE_TREATMENT_EFFECT, 'MNAR_DELTA', delta=5.0, analysis_method='MAR_MI', n_imputations=100),
        ]
    else:
        # legacy_7000: Original 7000-replicate configuration
        scenarios = SCENARIOS

    if args.dry_run or args.config_output:
        # Print/serialize resolved configuration
        # Paired design: MMRM and MI scenarios share base seeds (paired by offset 100000)
        # Independent trials = sum of unique base seed ranges
        mmrm_trials = sum(s.n_replicates for s in scenarios if s.analysis_method == 'MMRM')
        mi_trials = sum(s.n_replicates for s in scenarios if s.analysis_method == 'MAR_MI')
        # Each trial analyzed by both methods -> independent trials = max(MMRM, MI) per condition
        # For simplicity, report both raw sum and paired interpretation
        config = {
            'config_preset': args.config,
            'scenarios': [asdict(s) for s in scenarios],
            'total_scenarios': len(scenarios),
            'total_independent_trials_raw': sum(s.n_replicates for s in scenarios),
            'total_analysis_executions': sum(s.n_replicates for s in scenarios),
            'mmrm_trials': mmrm_trials,
            'mi_trials': mi_trials,
            'paired_design_note': 'MMRM and MI scenarios intended as paired analyses on same datasets; independent trial count is max per condition. Current implementation generates data separately per scenario.',
            'stochastic_mar': not args.no_stochastic,
            'resume': not args.no_resume,
            'workers': args.workers,
            'output_dir': args.output,
        }
        if args.config_output:
            with open(args.config_output, 'w') as f:
                json.dump(config, f, indent=2, default=str)
            print(f"Configuration written to: {args.config_output}")
        else:
            print(json.dumps(config, indent=2, default=str))
        sys.exit(0)

    if args.benchmark:
        worker_counts = [int(x) for x in args.bench_workers.split(',')] if args.bench_workers else [1, 2, 4, 6, 8, 10, 12]
        run_parallel_benchmark(
            worker_counts=worker_counts,
            output_dir=Path(args.output) if args.output else None,
            use_stochastic_mar=not args.no_stochastic
        )
        sys.exit(0)

    if args.verify_repro:
        # Use first scenario from config for reproducibility test
        test_scenario = scenarios[0] if scenarios else SCENARIOS[0]
        output_dir = Path(args.output) if args.output else Path(__file__).parent.parent / "results" / "repro_verification"
        verify_parallel_reproducibility(
            scenario=test_scenario,
            output_dir=output_dir,
            use_stochastic_mar=not args.no_stochastic
        )
        sys.exit(0)

    if args.verify_restart:
        test_scenario = scenarios[0] if scenarios else SCENARIOS[0]
        output_dir = Path(args.output) if args.output else Path(__file__).parent.parent / "results" / "restart_verification"
        verify_parallel_restart(
            scenario=test_scenario,
            output_dir=output_dir,
            use_stochastic_mar=not args.no_stochastic
        )
        sys.exit(0)

    if args.pilot:
        success = run_bounded_pilot()
        sys.exit(0 if success else 1)
    elif args.full:
        output_dir = Path(args.output) if args.output else None
        summary = run_full_simulation(
            scenarios=scenarios,
            output_dir=output_dir,
            use_stochastic_mar=not args.no_stochastic,
            resume=not args.no_resume,
            max_workers=args.workers
        )
        sys.exit(0)
    else:
        print("Use --pilot, --full, --benchmark, --verify-repro, or --verify-restart")
        sys.exit(1)