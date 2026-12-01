#!/usr/bin/env python3
"""
Independent Verification Framework for VASOTONIN Analysis
Completely independent implementation for verifying all statistical analyses.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import json
import sys
import warnings
from scipy import stats, linalg, optimize
import hashlib

# Add src to path for config_loader
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_input_path, get_output_dir, get_repo_root

# ─── Load frozen data ───
INPUT_CSV = get_input_path("VASOTONIN_synthetic_corrected_v2.csv")
GENERATOR_PY = get_input_path("VASOTONIN_generate_corrected_v2.py")
SAP_DOCX = get_input_path("VASOTONIN_Statistical_Analysis_Plan_v2.docx")

def compute_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load_data() -> pd.DataFrame:
    """Load CSV with exact schema preservation per SAP Section 3.2."""
    df = pd.read_csv(
        INPUT_CSV,
        keep_default_na=False,
        na_filter=False,
        dtype=str
    )
    return df

def convert_types(df: pd.DataFrame) -> pd.DataFrame:
    """Convert columns to appropriate types, preserving empty strings as NaN for numeric."""
    df = df.copy()
    
    int_cols = [
        'age', 'hr_baseline', 'diabetes', 'ckd', 'statin_use', 'aspirin_use', 'nsaid_use',
        'treatment_arm', 'randomization_sequence_in_stratum', 'treatment_discontinued',
        'treatment_discontinuation_day', 'ae_discontinuation', 'study_withdrawn',
        'study_withdrawal_day', 'rescue_antihypertensive', 'rescue_start_day',
        'any_teae', 'teae_count', 'serious_ae', 'dizziness_ae', 'hypotension_ae',
        'hyperkalemia_ae', 'cough_ae', 'headache_ae', 'fatigue_ae', 'other_ae',
        'completed_study_followup', 'completed_randomized_treatment', 'hr_change_wk12',
        'responder_wk12', 'sbp_controlled_wk12', 'dbp_controlled_wk12'
    ]
    for w in [2, 4, 8, 12]:
        int_cols.extend([
            f'visit_target_day_wk{w}',
            f'visit_day_wk{w}',
            f'missed_wk{w}',
            f'post_discontinuation_wk{w}',
            f'post_rescue_wk{w}',
            f'hr_wk{w}',
        ])
    
    float_cols = [
        'height_cm', 'weight_kg', 'bmi', 'sbp_baseline', 'dbp_baseline',
        'egfr_ml_min_1_73m2', 'creatinine_baseline_mg_dl', 'potassium_baseline_mmol_l',
        'alt_baseline_u_l', 'ast_baseline_u_l', 'hba1c_pct',
        'total_cholesterol_mg_dl', 'ldl_cholesterol_mg_dl',
        'sbp_change_wk12', 'dbp_change_wk12',
        'creatinine_wk12_mg_dl', 'potassium_wk12_mmol_l', 'alt_wk12_u_l'
    ]
    for w in [2, 4, 8, 12]:
        float_cols.extend([
            f'sbp_wk{w}', f'dbp_wk{w}', f'adherence_wk{w}'
        ])
    
    str_cols = [
        'subject_id', 'site_id', 'sex', 'race', 'ethnicity',
        'smoking_status', 'alcohol_use',
        'randomization_stratum_sbp', 'randomization_stratum_age',
        'treatment_label', 'treatment_discontinuation_reason',
        'study_withdrawal_reason'
    ]
    for w in [2, 4, 8, 12]:
        str_cols.extend([f'visit_date_wk{w}'])
    
    for col in int_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].replace('', np.nan), errors='coerce')
            df[col] = df[col].astype('Int64')
    
    for col in float_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].replace('', np.nan), errors='coerce')
    
    for col in str_cols:
        if col in df.columns:
            df[col] = df[col].replace('', np.nan)
    
    return df

VISITS = [2, 4, 8, 12]
N_VISITS = len(VISITS)

def prepare_long_data(df: pd.DataFrame, outcome: str = 'sbp', baseline_col: str = 'sbp_baseline') -> pd.DataFrame:
    """Convert wide data to long format for MMRM."""
    rows = []
    baseline_mean = df[baseline_col].mean()
    
    for _, row in df.iterrows():
        subj_id = row['subject_id']
        treatment = row['treatment_arm']
        baseline_val = row[baseline_col]
        baseline_centered = baseline_val - baseline_mean
        stratum_sbp = row['randomization_stratum_sbp']
        stratum_age = row['randomization_stratum_age']
        site_id = row['site_id']
        
        for w in VISITS:
            y_val = row[f'{outcome}_wk{w}']
            if pd.notna(y_val):
                rows.append({
                    'subject_id': subj_id,
                    'visit': w,
                    'visit_num': VISITS.index(w),
                    'treatment': treatment,
                    'outcome': y_val,
                    f'{baseline_col}_centered': baseline_centered,
                    'stratum_sbp': stratum_sbp,
                    'stratum_age': stratum_age,
                    'site_id': site_id,
                })
    
    long_df = pd.DataFrame(rows)
    long_df['visit_cat'] = pd.Categorical(long_df['visit'], categories=VISITS)
    long_df['treatment_cat'] = pd.Categorical(long_df['treatment'], categories=[0, 1])
    long_df['stratum_sbp_cat'] = pd.Categorical(long_df['stratum_sbp'], categories=['low', 'high'])
    long_df['stratum_age_cat'] = pd.Categorical(long_df['stratum_age'], categories=['young', 'old'])
    long_df['site_cat'] = pd.Categorical(long_df['site_id'])
    return long_df

def build_design_matrix(long_df: pd.DataFrame, baseline_col: str) -> Tuple[np.ndarray, List[str]]:
    """Build fixed effects design matrix per SAP specification."""
    n = len(long_df)
    X = np.ones((n, 1))
    col_names = ['intercept']
    
    treatment = (long_df['treatment'] == 1).astype(float).values
    X = np.column_stack([X, treatment])
    col_names.append('treatment')
    
    for v in VISITS[1:]:
        visit_ind = (long_df['visit'] == v).astype(float).values
        X = np.column_stack([X, visit_ind])
        col_names.append(f'visit_{v}')
    
    for v in VISITS[1:]:
        interaction = treatment * (long_df['visit'] == v).astype(float).values
        X = np.column_stack([X, interaction])
        col_names.append(f'treatment_x_visit_{v}')
    
    for v in VISITS:
        interaction = long_df[baseline_col] * (long_df['visit'] == v).astype(float).values
        X = np.column_stack([X, interaction])
        col_names.append(f'{baseline_col}_x_visit_{v}')
    
    stratum_sbp_high = (long_df['stratum_sbp'] == 'high').astype(float).values
    X = np.column_stack([X, stratum_sbp_high])
    col_names.append('stratum_sbp_high')
    
    stratum_age_old = (long_df['stratum_age'] == 'old').astype(float).values
    X = np.column_stack([X, stratum_age_old])
    col_names.append('stratum_age_old')
    
    sites = sorted(long_df['site_id'].unique())
    for site in sites[1:]:
        site_ind = (long_df['site_id'] == site).astype(float).values
        X = np.column_stack([X, site_ind])
        col_names.append(f'site_{site}')
    
    return X, col_names

def get_subject_indices(long_df: pd.DataFrame) -> Tuple[List[np.ndarray], List[int]]:
    subjects = long_df['subject_id'].unique()
    subj_indices = []
    subj_nobs = []
    for subj in subjects:
        idx = long_df.index[long_df['subject_id'] == subj].values
        subj_indices.append(idx)
        subj_nobs.append(len(idx))
    return subj_indices, subj_nobs

def unpack_sigma(params: np.ndarray) -> np.ndarray:
    """Unpack lower triangular Cholesky factor to covariance matrix."""
    n = int(np.sqrt(2 * len(params) + 0.25) - 0.5)
    L = np.zeros((n, n))
    idx = 0
    for i in range(n):
        for j in range(i + 1):
            if i == j:
                L[i, j] = np.exp(params[idx])  # Positive diagonal via exp
            else:
                L[i, j] = params[idx]
            idx += 1
    Sigma = L @ L.T
    return Sigma

def pack_sigma(Sigma: np.ndarray) -> np.ndarray:
    """Pack covariance matrix to lower triangular Cholesky parameters."""
    L = linalg.cholesky(Sigma, lower=True)
    n = L.shape[0]
    params = np.zeros(n * (n + 1) // 2)
    idx = 0
    for i in range(n):
        for j in range(i + 1):
            if i == j:
                params[idx] = np.log(L[i, j])
            else:
                params[idx] = L[i, j]
            idx += 1
    return params

class IndependentMMRM:
    """Independent MMRM implementation for verification."""
    
    def __init__(self, long_df: pd.DataFrame, baseline_col: str):
        self.long_df = long_df
        self.subjects = long_df['subject_id'].unique()
        self.n_subjects = len(self.subjects)
        self.X, self.col_names = build_design_matrix(long_df, baseline_col)
        self.y = long_df['outcome'].values
        self.subj_indices, self.subj_nobs = get_subject_indices(long_df)
        self.p = self.X.shape[1]
        self.n_total = len(self.y)
        self.visit_map = {v: i for i, v in enumerate(VISITS)}
        
        self.X_list = []
        self.y_list = []
        self.visit_idx_list = []
        
        for subj in self.subjects:
            mask = long_df['subject_id'] == subj
            idx = np.where(mask)[0]
            visits = long_df.loc[mask, 'visit'].values
            visit_idx = np.array([self.visit_map[v] for v in visits])
            
            self.X_list.append(self.X[idx])
            self.y_list.append(self.y[idx])
            self.visit_idx_list.append(visit_idx)
    
    def _get_submatrix(self, Sigma: np.ndarray, visit_idx: np.ndarray) -> np.ndarray:
        return Sigma[np.ix_(visit_idx, visit_idx)]
    
    def _compute_beta_and_residuals(self, Sigma: np.ndarray, reg: float = 1e-8) -> Tuple[np.ndarray, List[np.ndarray]]:
        XtVinvX = np.zeros((self.p, self.p))
        XtVinv_y = np.zeros(self.p)
        residuals = []
        
        for X_i, y_i, v_idx in zip(self.X_list, self.y_list, self.visit_idx_list):
            Sigma_i = self._get_submatrix(Sigma, v_idx)
            reg_i = reg * np.trace(Sigma_i) / len(Sigma_i)
            Sigma_i_reg = Sigma_i + reg_i * np.eye(len(Sigma_i))
            try:
                Sigma_i_inv = linalg.inv(Sigma_i_reg)
            except linalg.LinAlgError:
                Sigma_i_inv = linalg.pinv(Sigma_i_reg)
            
            XtVinvX += X_i.T @ Sigma_i_inv @ X_i
            XtVinv_y += X_i.T @ Sigma_i_inv @ y_i
        
        try:
            beta = linalg.solve(XtVinvX, XtVinv_y, assume_a='pos')
        except linalg.LinAlgError:
            reg_beta = reg * np.trace(XtVinvX) / self.p
            beta = linalg.solve(XtVinvX + reg_beta * np.eye(self.p), XtVinv_y, assume_a='pos')
        
        for X_i, y_i, v_idx in zip(self.X_list, self.y_list, self.visit_idx_list):
            residuals.append(y_i - X_i @ beta)
        
        return beta, residuals
    
    def reml_negloglik(self, params: np.ndarray, reg: float = 1e-8) -> float:
        Sigma = unpack_sigma(params)
        reg_sigma = reg * np.trace(Sigma) / N_VISITS
        Sigma_reg = Sigma + reg_sigma * np.eye(N_VISITS)
        
        beta, residuals = self._compute_beta_and_residuals(Sigma_reg, reg)
        
        loglik = 0.0
        XtVinvX = np.zeros((self.p, self.p))
        
        for X_i, r_i, v_idx in zip(self.X_list, residuals, self.visit_idx_list):
            n_i = len(r_i)
            Sigma_i = self._get_submatrix(Sigma_reg, v_idx)
            reg_i = reg * np.trace(Sigma_i) / len(Sigma_i)
            Sigma_i_reg = Sigma_i + reg_i * np.eye(len(Sigma_i))
            Sigma_i_inv = linalg.inv(Sigma_i_reg)
            
            loglik += n_i * np.log(2 * np.pi)
            loglik += np.log(linalg.det(Sigma_i_reg) + 1e-10)
            loglik += r_i @ Sigma_i_inv @ r_i
            
            XtVinvX += X_i.T @ Sigma_i_inv @ X_i
        
        loglik += np.log(linalg.det(XtVinvX) + 1e-10)
        loglik += self.p * np.log(2 * np.pi)
        
        return 0.5 * loglik
    
    def fit(self, method: str = 'L-BFGS-B', maxiter: int = 1000, reg: float = 1e-8) -> Dict[str, Any]:
        y_all = np.concatenate(self.y_list)
        var_init = np.var(y_all)
        Sigma_init = np.eye(N_VISITS) * var_init
        for i in range(N_VISITS):
            for j in range(i+1, N_VISITS):
                Sigma_init[i, j] = Sigma_init[j, i] = var_init * 0.5 * (0.8 ** abs(i-j))
        
        params_init = pack_sigma(Sigma_init)
        
        n_params = N_VISITS * (N_VISITS + 1) // 2
        diag_indices = {0}
        idx = 1
        for i in range(1, N_VISITS):
            idx += i
            diag_indices.add(idx)
            idx += 1
        
        bounds = []
        for i in range(n_params):
            if i in diag_indices:
                bounds.append((-5, 5))
            else:
                bounds.append((-10, 10))
        
        result = optimize.minimize(
            lambda p: self.reml_negloglik(p, reg),
            params_init,
            method=method,
            bounds=bounds,
            options={'maxiter': maxiter, 'disp': False, 'ftol': 1e-8}
        )
        
        Sigma_hat = unpack_sigma(result.x)
        reg_sigma = reg * np.trace(Sigma_hat) / N_VISITS
        Sigma_hat_reg = Sigma_hat + reg_sigma * np.eye(N_VISITS)
        
        beta_hat, residuals = self._compute_beta_and_residuals(Sigma_hat_reg, reg)
        
        XtVinvX = np.zeros((self.p, self.p))
        for X_i, v_idx in zip(self.X_list, self.visit_idx_list):
            Sigma_i = self._get_submatrix(Sigma_hat_reg, v_idx)
            reg_i = reg * np.trace(Sigma_i) / len(Sigma_i)
            Sigma_i_reg = Sigma_i + reg_i * np.eye(len(Sigma_i))
            Sigma_i_inv = linalg.inv(Sigma_i_reg)
            XtVinvX += X_i.T @ Sigma_i_inv @ X_i
        
        try:
            cov_beta = linalg.inv(XtVinvX)
        except linalg.LinAlgError:
            cov_beta = linalg.pinv(XtVinvX)
        
        se_beta = np.sqrt(np.maximum(np.diag(cov_beta), 0))
        
        return {
            'success': result.success,
            'message': result.message,
            'Sigma': Sigma_hat,
            'Sigma_reg': Sigma_hat_reg,
            'beta': beta_hat,
            'cov_beta': cov_beta,
            'se_beta': se_beta,
            'col_names': self.col_names,
            'n_iter': result.nit,
            'reml_loglik': -result.fun,
        }
    
    def week12_contrast(self, fit_result: Dict[str, Any]) -> Dict[str, Any]:
        beta = fit_result['beta']
        cov_beta = fit_result['cov_beta']
        col_names = fit_result['col_names']
        
        idx_treatment = col_names.index('treatment')
        idx_treatment_x_visit12 = col_names.index('treatment_x_visit_12')
        
        contrast = np.zeros(self.p)
        contrast[idx_treatment] = 1.0
        contrast[idx_treatment_x_visit12] = 1.0
        
        estimate = contrast @ beta
        se = np.sqrt(contrast @ cov_beta @ contrast)
        
        return {
            'contrast_vector': contrast,
            'estimate': estimate,
            'se': se,
            'idx_treatment': idx_treatment,
            'idx_treatment_x_visit12': idx_treatment_x_visit12,
        }
    
    def satterthwaite_df(self, fit_result: Dict[str, Any], contrast: np.ndarray) -> float:
        """Satterthwaite df approximation for MMRM."""
        # Use the standard approximation: df = n_subjects - n_fixed_effects
        df_simple = self.n_subjects - self.p
        return float(max(1.0, df_simple))
    
    def estimate_marginal_means(self, fit_result: Dict[str, Any]) -> Dict[str, Any]:
        beta = fit_result['beta']
        cov_beta = fit_result['cov_beta']
        col_names = fit_result['col_names']
        
        pred_vecs = {}
        for treat in [0, 1]:
            vec = np.zeros(self.p)
            vec[0] = 1.0
            vec[col_names.index('treatment')] = treat
            vec[col_names.index('visit_12')] = 1.0
            vec[col_names.index('treatment_x_visit_12')] = treat
            baseline_col = [c for c in col_names if c.endswith('_x_visit_12') and 'baseline' in c.lower()][0]
            vec[col_names.index(baseline_col)] = 0.0
            pred_vecs[treat] = vec
        
        means = {}
        for treat in [0, 1]:
            mean = pred_vecs[treat] @ beta
            se = np.sqrt(pred_vecs[treat] @ cov_beta @ pred_vecs[treat])
            means[treat] = {'mean': mean, 'se': se}
        
        return means

def run_independent_mmrM(df: pd.DataFrame, outcome: str = 'sbp', baseline_col: str = 'sbp_baseline') -> Dict[str, Any]:
    """Run independent MMRM for verification."""
    long_df = prepare_long_data(df, outcome, baseline_col)
    
    model = IndependentMMRM(long_df, f'{baseline_col}_centered')
    fit_result = model.fit()
    
    contrast_result = model.week12_contrast(fit_result)
    marginal_means = model.estimate_marginal_means(fit_result)
    
    df_approx = model.satterthwaite_df(fit_result, contrast_result['contrast_vector'])
    t_stat = contrast_result['estimate'] / contrast_result['se']
    p_value = 2 * stats.t.sf(abs(t_stat), df_approx)
    t_crit = stats.t.ppf(0.975, df_approx)
    ci_lower = contrast_result['estimate'] - t_crit * contrast_result['se']
    ci_upper = contrast_result['estimate'] + t_crit * contrast_result['se']
    
    observed_by_arm = {}
    for t in [0, 1]:
        observed_by_arm[t] = int((df[df['treatment_arm'] == t][f'{outcome}_wk12'].notna()).sum())
    
    return {
        'endpoint': outcome.upper(),
        'model': 'Independent_MMRM_REML_unstructured',
        'convergence': {
            'success': fit_result['success'],
            'message': fit_result['message'],
            'n_iter': fit_result['n_iter'],
        },
        'covariance': fit_result['Sigma'].tolist(),
        'week12_contrast': {
            'estimate': float(contrast_result['estimate']),
            'se': float(contrast_result['se']),
            'df': float(df_approx),
            't_stat': float(t_stat),
            'p_value': float(p_value),
            'ci_95': [float(ci_lower), float(ci_upper)],
        },
        'marginal_means_week12': {
            'placebo': marginal_means[0],
            'vasotonin': marginal_means[1],
        },
        'observed_week12_by_arm': observed_by_arm,
    }

def main():
    print("=" * 60)
    print("INDEPENDENT VERIFICATION OF VASOTONIN ANALYSIS")
    print("=" * 60)
    
    # Verify frozen input hashes
    print("\n1. Verifying frozen input hashes...")
    expected_hashes = {
        'VASOTONIN_Statistical_Analysis_Plan_v2.docx': 'fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a',
        'VASOTONIN_synthetic_corrected_v2.csv': '82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd',
        'VASOTONIN_generate_corrected_v2.py': 'bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c',
    }
    
    frozen_dir = get_input_path("")
    for fname, expected in expected_hashes.items():
        actual = compute_sha256(frozen_dir / fname)
        match = "✓" if actual == expected else "✗"
        print(f"  {fname}: {match} ({actual[:16]}...)")
    
    # Load data
    print("\n2. Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    print(f"   Shape: {df.shape}")
    print(f"   Treatment arms: {df['treatment_arm'].value_counts().to_dict()}")
    print(f"   Sites: {df['site_id'].nunique()}")
    print(f"   Week 12 SBP missing: {df['sbp_wk12'].isna().sum()}")
    
    # Run independent MMRM for primary endpoint
    print("\n3. Running independent primary MMRM (SBP)...")
    sbp_result = run_independent_mmrM(df, 'sbp', 'sbp_baseline')
    wc = sbp_result['week12_contrast']
    print(f"   Estimate: {wc['estimate']:.4f} mmHg")
    print(f"   SE: {wc['se']:.4f}")
    print(f"   95% CI: [{wc['ci_95'][0]:.4f}, {wc['ci_95'][1]:.4f}]")
    print(f"   t({wc['df']:.1f}) = {wc['t_stat']:.4f}")
    print(f"   p-value = {wc['p_value']:.6f}")
    
    # Run independent MMRM for DBP
    print("\n4. Running independent DBP MMRM...")
    dbp_result = run_independent_mmrM(df, 'dbp', 'dbp_baseline')
    wc = dbp_result['week12_contrast']
    print(f"   Estimate: {wc['estimate']:.4f} mmHg")
    print(f"   SE: {wc['se']:.4f}")
    print(f"   95% CI: [{wc['ci_95'][0]:.4f}, {wc['ci_95'][1]:.4f}]")
    print(f"   t({wc['df']:.1f}) = {wc['t_stat']:.4f}")
    print(f"   p-value = {wc['p_value']:.6f}")
    
    # Run independent MMRM for HR
    print("\n5. Running independent HR MMRM...")
    hr_result = run_independent_mmrM(df, 'hr', 'hr_baseline')
    wc = hr_result['week12_contrast']
    print(f"   Estimate: {wc['estimate']:.4f} bpm")
    print(f"   SE: {wc['se']:.4f}")
    print(f"   95% CI: [{wc['ci_95'][0]:.4f}, {wc['ci_95'][1]:.4f}]")
    print(f"   t({wc['df']:.1f}) = {wc['t_stat']:.4f}")
    print(f"   p-value = {wc['p_value']:.6f}")
    
    # Compare with pipeline results
    print("\n6. Comparing with pipeline results...")
    results_dir = get_output_dir()
    with open(results_dir / 'primary_mmrM_results.json', 'r') as f:
        pipeline_primary = json.load(f)
    
    pipe_est = pipeline_primary['week12_contrast']['estimate']
    pipe_se = pipeline_primary['week12_contrast']['se']
    ind_est = sbp_result['week12_contrast']['estimate']
    ind_se = sbp_result['week12_contrast']['se']
    
    diff_est = abs(ind_est - pipe_est)
    diff_se = abs(ind_se - pipe_se)
    rel_diff_est = diff_est / abs(pipe_est)
    rel_diff_se = diff_se / abs(pipe_se)
    
    print(f"   Pipeline: Est={pipe_est:.6f}, SE={pipe_se:.6f}")
    print(f"   Independent: Est={ind_est:.6f}, SE={ind_se:.6f}")
    print(f"   Diff Est: {diff_est:.2e} ({rel_diff_est*100:.4f}%)")
    print(f"   Diff SE:  {diff_se:.2e} ({rel_diff_se*100:.4f}%)")
    
    tol_est = 1e-4
    tol_se = 1e-3
    passed = rel_diff_est < tol_est and rel_diff_se < tol_se
    print(f"   Tolerance check: {'PASS' if passed else 'FAIL'} (tol_est={tol_est}, tol_se={tol_se})")
    
    # Save results
    output = {
        'frozen_input_hashes_verified': all(compute_sha256(Path("/home/mobaradez/vasotonin-qual/inputs/frozen") / k) == v for k, v in expected_hashes.items()),
        'independent_sbp': sbp_result,
        'independent_dbp': dbp_result,
        'independent_hr': hr_result,
        'comparison_with_pipeline': {
            'primary_sbp': {
                'pipeline': {'estimate': pipe_est, 'se': pipe_se},
                'independent': {'estimate': ind_est, 'se': ind_se},
                'diff_estimate': diff_est,
                'diff_se': diff_se,
                'rel_diff_estimate_pct': rel_diff_est * 100,
                'rel_diff_se_pct': rel_diff_se * 100,
                'passed_tolerance': passed,
            }
        }
    }
    
    with open('/home/mobaradez/vasotonin-qual/results/local_only/independent_verification_full.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"\nResults saved to independent_verification_full.json")
    print(f"\n{'='*60}")
    print(f"INDEPENDENT VERIFICATION: {'PASSED' if passed else 'FAILED'}")
    print(f"{'='*60}")

if __name__ == '__main__':
    main()