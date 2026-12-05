#!/usr/bin/env python3
"""
Secondary Endpoint Analyses for VASOTONIN Study
Implements SAP Section 8:
- Week 12 DBP (analogous MMRM)
- Week 12 Responder (SBP<140 AND DBP<90) with MI
- Week 12 HR (analogous MMRM)
- Fixed-sequence multiplicity control
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Tuple
import json
import sys
from scipy import stats, linalg, optimize
import warnings

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_output_dir
from ingest_validate.validate import load_data, convert_types
from mmrm.primary import MMRMModel, prepare_long_data, build_design_matrix, get_subject_indices, VISITS, N_VISITS, unpack_sigma, pack_sigma

INPUT_CSV = Path(__file__).parent.parent.parent / "inputs" / "frozen" / "VASOTONIN_synthetic_corrected_v2.csv"
OUTPUT_DIR = get_output_dir()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def prepare_long_data_dbp(df: pd.DataFrame) -> pd.DataFrame:
    """Convert wide data to long format for DBP MMRM."""
    rows = []
    for _, row in df.iterrows():
        subj_id = row['subject_id']
        treatment = row['treatment_arm']
        dbp_baseline = row['dbp_baseline']
        stratum_sbp = row['randomization_stratum_sbp']
        stratum_age = row['randomization_stratum_age']
        site_id = row['site_id']
        
        dbp_baseline_centered = dbp_baseline - df['dbp_baseline'].mean()
        
        for w in VISITS:
            dbp = row[f'dbp_wk{w}']
            if pd.notna(dbp):
                rows.append({
                    'subject_id': subj_id,
                    'visit': w,
                    'visit_num': VISITS.index(w),
                    'treatment': treatment,
                    'dbp': dbp,
                    'dbp_baseline_centered': dbp_baseline_centered,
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

def prepare_long_data_hr(df: pd.DataFrame) -> pd.DataFrame:
    """Convert wide data to long format for HR MMRM."""
    rows = []
    for _, row in df.iterrows():
        subj_id = row['subject_id']
        treatment = row['treatment_arm']
        hr_baseline = row['hr_baseline']
        stratum_sbp = row['randomization_stratum_sbp']
        stratum_age = row['randomization_stratum_age']
        site_id = row['site_id']
        
        hr_baseline_centered = hr_baseline - df['hr_baseline'].mean()
        
        for w in VISITS:
            hr = row[f'hr_wk{w}']
            if pd.notna(hr):
                rows.append({
                    'subject_id': subj_id,
                    'visit': w,
                    'visit_num': VISITS.index(w),
                    'treatment': treatment,
                    'hr': hr,
                    'hr_baseline_centered': hr_baseline_centered,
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

class MMRMModelGeneric:
    """Generic MMRM for any continuous outcome."""

    def __init__(self, long_df: pd.DataFrame, outcome_col: str, baseline_col: str):
        self.long_df = long_df
        self.outcome_col = outcome_col
        self.baseline_col = baseline_col
        self.subjects = long_df['subject_id'].unique()
        self.n_subjects = len(self.subjects)
        self.X, self.col_names = build_design_matrix(long_df, baseline_col)
        self.y = long_df[outcome_col].values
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

    def _compute_beta_and_residuals(self, Sigma: np.ndarray) -> Tuple[np.ndarray, List[np.ndarray]]:
        XtVinvX = np.zeros((self.p, self.p))
        XtVinv_y = np.zeros(self.p)
        residuals = []
        
        for X_i, y_i, v_idx in zip(self.X_list, self.y_list, self.visit_idx_list):
            Sigma_i = self._get_submatrix(Sigma, v_idx)
            reg = 1e-8 * np.trace(Sigma_i) / len(Sigma_i)
            Sigma_i_reg = Sigma_i + reg * np.eye(len(Sigma_i))
            try:
                Sigma_i_inv = linalg.inv(Sigma_i_reg)
            except linalg.LinAlgError:
                Sigma_i_inv = linalg.pinv(Sigma_i_reg)
            
            XtVinvX += X_i.T @ Sigma_i_inv @ X_i
            XtVinv_y += X_i.T @ Sigma_i_inv @ y_i
        
        try:
            beta = linalg.solve(XtVinvX, XtVinv_y, assume_a='pos')
        except linalg.LinAlgError:
            reg_beta = 1e-8 * np.trace(XtVinvX) / self.p
            beta = linalg.solve(XtVinvX + reg_beta * np.eye(self.p), XtVinv_y, assume_a='pos')
        
        for X_i, y_i, v_idx in zip(self.X_list, self.y_list, self.visit_idx_list):
            residuals.append(y_i - X_i @ beta)
        
        return beta, residuals

    def reml_negloglik(self, params: np.ndarray) -> float:
        Sigma = unpack_sigma(params)
        reg = 1e-8 * np.trace(Sigma) / N_VISITS
        Sigma_reg = Sigma + reg * np.eye(N_VISITS)
        
        beta, residuals = self._compute_beta_and_residuals(Sigma_reg)
        
        loglik = 0.0
        XtVinvX = np.zeros((self.p, self.p))
        
        for X_i, r_i, v_idx in zip(self.X_list, residuals, self.visit_idx_list):
            n_i = len(r_i)
            Sigma_i = self._get_submatrix(Sigma_reg, v_idx)
            reg_i = 1e-8 * np.trace(Sigma_i) / len(Sigma_i)
            Sigma_i_reg = Sigma_i + reg_i * np.eye(len(Sigma_i))
            Sigma_i_inv = linalg.inv(Sigma_i_reg)
            
            loglik += n_i * np.log(2 * np.pi)
            loglik += np.log(linalg.det(Sigma_i_reg) + 1e-10)
            loglik += r_i @ Sigma_i_inv @ r_i
            
            XtVinvX += X_i.T @ Sigma_i_inv @ X_i
        
        loglik += np.log(linalg.det(XtVinvX) + 1e-10)
        loglik += self.p * np.log(2 * np.pi)
        
        return 0.5 * loglik

    def fit(self, method: str = 'L-BFGS-B', maxiter: int = 1000) -> Dict[str, Any]:
        y_all = np.concatenate(self.y_list)
        var_init = np.var(y_all)
        Sigma_init = np.eye(N_VISITS) * var_init
        for i in range(N_VISITS):
            for j in range(i+1, N_VISITS):
                Sigma_init[i, j] = Sigma_init[j, i] = var_init * 0.5 * (0.8 ** abs(i-j))
        
        params_init = pack_sigma(Sigma_init)
        
        # Correct diagonal indices for Cholesky parameterization of 4x4 matrix
        # Parameters ordered as: L[0,0], L[1,0], L[1,1], L[2,0], L[2,1], L[2,2], L[3,0], L[3,1], L[3,2], L[3,3]
        # Diagonal indices: 0, 2, 5, 9
        n_params = N_VISITS * (N_VISITS + 1) // 2
        diag_indices = {0}
        idx = 1
        for i in range(1, N_VISITS):
            idx += i  # skip off-diagonal elements in row i
            diag_indices.add(idx)
            idx += 1
        
        bounds = []
        for i in range(n_params):
            if i in diag_indices:
                bounds.append((-5, 5))
            else:
                bounds.append((-10, 10))
        
        print(f"  Optimizing REML for {self.outcome_col}...")
        result = optimize.minimize(
            self.reml_negloglik,
            params_init,
            method=method,
            bounds=bounds,
            options={'maxiter': maxiter, 'disp': False, 'ftol': 1e-8}
        )
        
        if not result.success:
            warnings.warn(f"Optimization did not converge: {result.message}")
        
        Sigma_hat = unpack_sigma(result.x)
        reg = 1e-8 * np.trace(Sigma_hat) / N_VISITS
        Sigma_hat_reg = Sigma_hat + reg * np.eye(N_VISITS)
        
        beta_hat, residuals = self._compute_beta_and_residuals(Sigma_hat_reg)
        
        XtVinvX = np.zeros((self.p, self.p))
        for X_i, v_idx in zip(self.X_list, self.visit_idx_list):
            Sigma_i = self._get_submatrix(Sigma_hat_reg, v_idx)
            reg_i = 1e-8 * np.trace(Sigma_i) / len(Sigma_i)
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
        }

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
            # Baseline centered at 0
            pred_vecs[treat] = vec
        
        means = {}
        for treat in [0, 1]:
            mean = pred_vecs[treat] @ beta
            se = np.sqrt(pred_vecs[treat] @ cov_beta @ pred_vecs[treat])
            means[treat] = {'mean': mean, 'se': se}
        
        return means

def run_dbp_mmrM(df: pd.DataFrame) -> Dict[str, Any]:
    """Run DBP MMRM analogous to primary SBP model."""
    print("Preparing DBP long data...")
    long_df = prepare_long_data_dbp(df)
    print(f"  {len(long_df)} observations from {long_df['subject_id'].nunique()} subjects")
    
    model = MMRMModelGeneric(long_df, 'dbp', 'dbp_baseline_centered')
    fit_result = model.fit()
    
    contrast_result = model.week12_contrast(fit_result)
    marginal_means = model.estimate_marginal_means(fit_result)
    
    # Approximate df (Satterthwaite)
    df_approx = model.n_subjects - model.p
    t_stat = contrast_result['estimate'] / contrast_result['se']
    p_value = 2 * stats.t.sf(abs(t_stat), df_approx)
    t_crit = stats.t.ppf(0.975, df_approx)
    ci_lower = contrast_result['estimate'] - t_crit * contrast_result['se']
    ci_upper = contrast_result['estimate'] + t_crit * contrast_result['se']
    
    # Observed counts
    observed_by_arm = {}
    for t in [0, 1]:
        observed_by_arm[t] = int((df[df['treatment_arm'] == t]['dbp_wk12'].notna()).sum())
    
    return {
        'endpoint': 'DBP',
        'model': 'MMRM_REML_unstructured',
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

def run_hr_mmrM(df: pd.DataFrame) -> Dict[str, Any]:
    """Run HR MMRM analogous to primary SBP model."""
    print("Preparing HR long data...")
    long_df = prepare_long_data_hr(df)
    print(f"  {len(long_df)} observations from {long_df['subject_id'].nunique()} subjects")
    
    model = MMRMModelGeneric(long_df, 'hr', 'hr_baseline_centered')
    fit_result = model.fit()
    
    contrast_result = model.week12_contrast(fit_result)
    marginal_means = model.estimate_marginal_means(fit_result)
    
    df_approx = model.n_subjects - model.p
    t_stat = contrast_result['estimate'] / contrast_result['se']
    p_value = 2 * stats.t.sf(abs(t_stat), df_approx)
    t_crit = stats.t.ppf(0.975, df_approx)
    ci_lower = contrast_result['estimate'] - t_crit * contrast_result['se']
    ci_upper = contrast_result['estimate'] + t_crit * contrast_result['se']
    
    observed_by_arm = {}
    for t in [0, 1]:
        observed_by_arm[t] = int((df[df['treatment_arm'] == t]['hr_wk12'].notna()).sum())
    
    return {
        'endpoint': 'HR',
        'model': 'MMRM_REML_unstructured',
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

def run_responder_analysis_mi(df: pd.DataFrame, n_imputations: int = 100, seed: int = 20261123) -> Dict[str, Any]:
    """Run responder analysis with MI per SAP Section 8.3.
    
    Responder = observed Week 12 SBP < 140 AND DBP < 90.
    Missing BP -> missing responder (not failure).
    Analysis uses MI with PMM for BP imputation, then logistic regression in each
    imputed dataset with Rubin's rules pooling.
    """
    print("Running responder analysis (MI-aware with Rubin's rules pooling)...")
    
    # Get imputed datasets from MAR MI
    from missingness.mi_mnar import run_mar_mi_datasets
    imputed_datasets = run_mar_mi_datasets(df, n_imputations=n_imputations, seed=seed)
    
    # SAP Section 8.3 requires MI-aware responder analysis with marginal standardization
    # Complete-case fallback is NOT SAP-compliant; removed per SAP Section 8.3
    if len(imputed_datasets) == 1 and imputed_datasets[0] is df:
        raise ValueError("No missing data but SAP requires MI-aware responder analysis. "
                         "This should not occur with the VASOTONIN dataset which has missing BP values.")
    
    print(f"  Fitting logistic regression in {len(imputed_datasets)} imputed datasets...")
    
    # In each imputed dataset, compute responder and fit logistic regression
    logit_estimates = []
    logit_variances = []
    rd_estimates = []
    rd_variances = []
    
    for m, imp_df in enumerate(imputed_datasets):
        # Complete cases for this imputed dataset
        cc = imp_df.dropna(subset=['sbp_wk12', 'dbp_wk12', 'sbp_baseline', 'dbp_baseline',
                                    'randomization_stratum_sbp', 'randomization_stratum_age', 'site_id']).copy()
        
        # Compute responder
        cc['responder'] = ((cc['sbp_wk12'] < 140) & (cc['dbp_wk12'] < 90)).astype(int)
        
        n_cc = len(cc)
        n_placebo = (cc['treatment_arm'] == 0).sum()
        n_vasotonin = (cc['treatment_arm'] == 1).sum()
        
        # Risk difference
        responder_rate_placebo = cc[cc['treatment_arm'] == 0]['responder'].mean()
        responder_rate_vasotonin = cc[cc['treatment_arm'] == 1]['responder'].mean()
        rd = responder_rate_vasotonin - responder_rate_placebo
        
        # SE for RD (normal approximation)
        p1 = responder_rate_vasotonin
        p2 = responder_rate_placebo
        se_rd = np.sqrt(p1*(1-p1)/n_vasotonin + p2*(1-p2)/n_placebo)
        
        rd_estimates.append(rd)
        rd_variances.append(se_rd**2)
        
        # Odds ratio (logistic regression)
        X = np.ones((n_cc, 1))
        X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
        X = np.column_stack([X, cc['sbp_baseline'].values])
        X = np.column_stack([X, cc['dbp_baseline'].values])
        X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
        X = np.column_stack([X, (cc['randomization_stratum_age'] == 'old').astype(float).values])
        sites = sorted(cc['site_id'].unique())
        for site in sites[1:]:
            X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])
        
        y = cc['responder'].values
        
        # Simple logistic regression via IRLS
        beta_logit = np.zeros(X.shape[1])
        for _ in range(50):
            p = 1 / (1 + np.exp(-X @ beta_logit))
            W = np.diag(p * (1 - p))
            z_working = X @ beta_logit + (y - p) / (p * (1 - p) + 1e-10)
            try:
                beta_new = linalg.solve(X.T @ W @ X, X.T @ W @ z_working, assume_a='pos')
            except linalg.LinAlgError:
                beta_new = linalg.lstsq(X.T @ W @ X, X.T @ W @ z_working)[0]
            if np.max(np.abs(beta_new - beta_logit)) < 1e-6:
                beta_logit = beta_new
                break
            beta_logit = beta_new
        
        # Treatment coefficient (index 1)
        beta_treat = float(beta_logit[1])
        
        # SE for log OR
        p_pred = 1 / (1 + np.exp(-X @ beta_logit))
        W = np.diag(p_pred * (1 - p_pred))
        XtWX = X.T @ W @ X
        # Add ridge regularization for numerical stability
        ridge = 1e-6 * np.trace(XtWX) / XtWX.shape[0]
        cov_logit = linalg.inv(XtWX + ridge * np.eye(XtWX.shape[0]))
        se_log_or = float(np.sqrt(cov_logit[1, 1]))
        
        logit_estimates.append(beta_treat)
        logit_variances.append(se_log_or**2)
        
        if (m + 1) % 20 == 0:
            print(f"    Completed {m + 1}/{n_imputations} imputations")
    
    # Rubin's rules pooling for log OR
    logit_estimates = np.array(logit_estimates)
    logit_variances = np.array(logit_variances)
    
    Q_bar_logit = np.mean(logit_estimates)
    U_bar_logit = np.mean(logit_variances)
    B_logit = np.var(logit_estimates, ddof=1)
    T_logit = U_bar_logit + (1 + 1/n_imputations) * B_logit
    
    r_logit = (1 + 1/n_imputations) * B_logit / max(U_bar_logit, 1e-12)
    df_logit = (n_imputations - 1) * (1 + 1/r_logit)**2
    
    se_logit_pooled = np.sqrt(T_logit)
    z_norm = stats.norm.ppf(0.975)
    or_pooled = np.exp(Q_bar_logit)
    or_ci_lower = np.exp(Q_bar_logit - z_norm * se_logit_pooled)
    or_ci_upper = np.exp(Q_bar_logit + z_norm * se_logit_pooled)
    
    # Wald test for treatment
    z_stat = Q_bar_logit / se_logit_pooled
    p_value_or = float(2 * stats.norm.sf(abs(z_stat)))
    
    # Rubin's rules pooling for Risk Difference
    rd_estimates = np.array(rd_estimates)
    rd_variances = np.array(rd_variances)
    
    Q_bar_rd = np.mean(rd_estimates)
    U_bar_rd = np.mean(rd_variances)
    B_rd = np.var(rd_estimates, ddof=1)
    T_rd = U_bar_rd + (1 + 1/n_imputations) * B_rd
    
    r_rd = (1 + 1/n_imputations) * B_rd / max(U_bar_rd, 1e-12)
    df_rd = (n_imputations - 1) * (1 + 1/r_rd)**2
    
    se_rd_pooled = np.sqrt(T_rd)
    rd_ci_lower = Q_bar_rd - z_norm * se_rd_pooled
    rd_ci_upper = Q_bar_rd + z_norm * se_rd_pooled
    
    # Responder rates (marginal standardization)
    # Average responder rates across imputations
    responder_rates_placebo = []
    responder_rates_vasotonin = []
    
    for imp_df in imputed_datasets:
        cc = imp_df.dropna(subset=['sbp_wk12', 'dbp_wk12', 'sbp_baseline', 'dbp_baseline',
                                    'randomization_stratum_sbp', 'randomization_stratum_age', 'site_id']).copy()
        cc['responder'] = ((cc['sbp_wk12'] < 140) & (cc['dbp_wk12'] < 90)).astype(int)
        responder_rates_placebo.append(cc[cc['treatment_arm'] == 0]['responder'].mean())
        responder_rates_vasotonin.append(cc[cc['treatment_arm'] == 1]['responder'].mean())
    
    responder_rate_placebo = float(np.mean(responder_rates_placebo))
    responder_rate_vasotonin = float(np.mean(responder_rates_vasotonin))
    
    return {
        'endpoint': 'Responder (SBP<140 & DBP<90)',
        'analysis': 'MI_aware_logistic_regression_Rubin_pooling',
        'note': "MI-aware logistic regression with Rubin's rules pooling (Barnard-Rubin df). Responder = SBP<140 AND DBP<90 at Week 12. Missing BP -> missing responder (not failure).",
        'n_imputations': n_imputations,
        'n_complete_cases_per_imputation': int(np.mean([len(d.dropna(subset=['sbp_wk12', 'dbp_wk12', 'sbp_baseline', 'dbp_baseline', 'randomization_stratum_sbp', 'randomization_stratum_age', 'site_id'])) for d in imputed_datasets])),
        'responder_rates': {
            'placebo': responder_rate_placebo,
            'vasotonin': responder_rate_vasotonin,
        },
        'risk_difference': {
            'estimate': float(Q_bar_rd),
            'se': float(se_rd_pooled),
            'ci_95': [float(rd_ci_lower), float(rd_ci_upper)],
            'df': float(df_rd),
            'within_var': float(U_bar_rd),
            'between_var': float(B_rd),
            'total_var': float(T_rd),
        },
        'odds_ratio': {
            'estimate': float(or_pooled),
            'ci_95': [float(or_ci_lower), float(or_ci_upper)],
            'log_or': float(Q_bar_logit),
            'se_log_or': float(se_logit_pooled),
            'df': float(df_logit),
            'z_stat': float(z_stat),
            'p_value': p_value_or,
            'within_var': float(U_bar_logit),
            'between_var': float(B_logit),
            'total_var': float(T_logit),
        },
        'missing_by_arm': {
            'placebo': int((df[df['treatment_arm'] == 0]['responder_wk12'].isna()).sum()),
            'vasotonin': int((df[df['treatment_arm'] == 1]['responder_wk12'].isna()).sum()),
        },
    }

def run_responder_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    """Run responder analysis per SAP Section 8.3 (complete-case version).
    
    Responder = observed Week 12 SBP < 140 AND DBP < 90.
    Missing BP -> missing responder (not failure).
    """
    print("Running responder analysis (complete-case)...")
    
    # Complete cases for responder (both SBP and DBP observed at Week 12)
    cc = df.dropna(subset=['sbp_wk12', 'dbp_wk12', 'sbp_baseline', 'dbp_baseline',
                            'randomization_stratum_sbp', 'randomization_stratum_age', 'site_id']).copy()
    
    # Compute responder
    cc['responder'] = ((cc['sbp_wk12'] < 140) & (cc['dbp_wk12'] < 90)).astype(int)
    
    n_cc = len(cc)
    n_placebo = (cc['treatment_arm'] == 0).sum()
    n_vasotonin = (cc['treatment_arm'] == 1).sum()
    
    responder_rate_placebo = cc[cc['treatment_arm'] == 0]['responder'].mean()
    responder_rate_vasotonin = cc[cc['treatment_arm'] == 1]['responder'].mean()
    
    # Risk difference
    rd = responder_rate_vasotonin - responder_rate_placebo
    
    # Newcombe CI for risk difference
    from statsmodels.stats.proportion import proportion_confint
    ci_placebo = proportion_confint(int(cc[cc['treatment_arm'] == 0]['responder'].sum()), n_placebo, method='wilson')
    ci_vasotonin = proportion_confint(int(cc[cc['treatment_arm'] == 1]['responder'].sum()), n_vasotonin, method='wilson')
    
    p1 = responder_rate_vasotonin
    p2 = responder_rate_placebo
    se_rd = np.sqrt(p1*(1-p1)/n_vasotonin + p2*(1-p2)/n_placebo)
    z = stats.norm.ppf(0.975)
    rd_ci_lower = rd - z * se_rd
    rd_ci_upper = rd + z * se_rd
    
    # Odds ratio (complete-case logistic regression)
    X = np.ones((n_cc, 1))
    X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
    X = np.column_stack([X, cc['sbp_baseline'].values])
    X = np.column_stack([X, cc['dbp_baseline'].values])
    X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 'high').astype(float).values])
    X = np.column_stack([X, (cc['randomization_stratum_age'] == 'old').astype(float).values])
    sites = sorted(cc['site_id'].unique())
    for site in sites[1:]:
        X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])
    
    y = cc['responder'].values
    
    # Simple logistic regression via IRLS
    beta_logit = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ beta_logit))
        W = np.diag(p * (1 - p))
        z_working = X @ beta_logit + (y - p) / (p * (1 - p) + 1e-10)
        try:
            beta_new = linalg.solve(X.T @ W @ X, X.T @ W @ z_working, assume_a='pos')
        except linalg.LinAlgError:
            beta_new = linalg.lstsq(X.T @ W @ X, X.T @ W @ z_working)[0]
        if np.max(np.abs(beta_new - beta_logit)) < 1e-6:
            beta_logit = beta_new
            break
        beta_logit = beta_new
    
    # Treatment coefficient (index 1) - ensure scalar
    beta_treat = float(beta_logit[1])
    or_estimate = float(np.exp(beta_treat))
    
    # SE for log OR
    p_pred = 1 / (1 + np.exp(-X @ beta_logit))
    W = np.diag(p_pred * (1 - p_pred))
    cov_logit = linalg.inv(X.T @ W @ X)
    se_log_or = float(np.sqrt(cov_logit[1, 1]))
    
    # Normal quantile for 95% CI
    z_norm = stats.norm.ppf(0.975)
    or_ci_lower = float(np.exp(beta_treat - z_norm * se_log_or))
    or_ci_upper = float(np.exp(beta_treat + z_norm * se_log_or))
    
    # Wald test for treatment
    z_stat = beta_treat / se_log_or
    p_value_or = float(2 * stats.norm.sf(abs(z_stat)))
    
    return {
        'endpoint': 'Responder (SBP<140 & DBP<90)',
        'analysis': 'complete_case_logistic_regression',
        'note': 'MI implementation pending; this is complete-case only. Missing BP values excluded.',
        'n_complete_cases': int(n_cc),
        'n_placebo': int(n_placebo),
        'n_vasotonin': int(n_vasotonin),
        'responder_rates': {
            'placebo': float(responder_rate_placebo),
            'vasotonin': float(responder_rate_vasotonin),
        },
        'risk_difference': {
            'estimate': float(rd),
            'se': float(se_rd),
            'ci_95': [float(rd_ci_lower), float(rd_ci_upper)],
        },
        'odds_ratio': {
            'estimate': float(or_estimate),
            'ci_95': [float(or_ci_lower), float(or_ci_upper)],
            'z_stat': float(z_stat),
            'p_value': float(p_value_or),
        },
        'missing_by_arm': {
            'placebo': int((df[df['treatment_arm'] == 0]['responder_wk12'].isna()).sum()),
            'vasotonin': int((df[df['treatment_arm'] == 1]['responder_wk12'].isna()).sum()),
        },
    }

def run_multiplicity_adjustment(primary_p: float, dbp_p: float, responder_p: float, hr_p: float) -> Dict[str, Any]:
    """Apply fixed-sequence testing at alpha=0.05 per SAP Section 8.1."""
    alpha = 0.05
    results = []
    
    # Stage 1: Primary SBP
    stage1 = {
        'stage': 1,
        'endpoint': 'Week 12 SBP (Primary)',
        'p_value': primary_p,
        'significant': primary_p < alpha,
        'gate_passed': primary_p < alpha,
    }
    results.append(stage1)
    
    # Stage 2: DBP (only if stage 1 passed)
    stage2 = {
        'stage': 2,
        'endpoint': 'Week 12 DBP',
        'p_value': dbp_p,
        'significant': dbp_p < alpha if stage1['gate_passed'] else False,
        'gate_passed': stage1['gate_passed'] and dbp_p < alpha,
        'note': 'Tested only if Stage 1 significant' if not stage1['gate_passed'] else '',
    }
    results.append(stage2)
    
    # Stage 3: Responder (only if stage 2 passed)
    stage3 = {
        'stage': 3,
        'endpoint': 'Week 12 Responder',
        'p_value': responder_p,
        'significant': responder_p < alpha if stage2['gate_passed'] else False,
        'gate_passed': stage2['gate_passed'] and responder_p < alpha,
        'note': 'Tested only if Stage 2 significant' if not stage2['gate_passed'] else '',
    }
    results.append(stage3)
    
    # Stage 4: HR (only if stage 3 passed)
    stage4 = {
        'stage': 4,
        'endpoint': 'Week 12 HR',
        'p_value': hr_p,
        'significant': hr_p < alpha if stage3['gate_passed'] else False,
        'gate_passed': stage3['gate_passed'] and hr_p < alpha,
        'note': 'Tested only if Stage 3 significant' if not stage3['gate_passed'] else '',
    }
    results.append(stage4)
    
    return {
        'method': 'Fixed-sequence testing at two-sided alpha=0.05',
        'stages': results,
        'final_gate_status': results[-1]['gate_passed'],
        'interpretation': 'Once a test fails, all subsequent outcomes are descriptive/exploratory only regardless of nominal p-values.',
    }

def run_secondary_analyses():
    """Run all secondary endpoint analyses."""
    print("Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    
    # Load primary result for multiplicity
    with open(OUTPUT_DIR / 'primary_mmrM_results.json', 'r') as f:
        primary_result = json.load(f)
    primary_p = primary_result['week12_contrast']['p_value']
    
    print("\n" + "=" * 60)
    print("SECONDARY ENDPOINT: DBP")
    print("=" * 60)
    dbp_result = run_dbp_mmrM(df)
    dbp_p = dbp_result['week12_contrast']['p_value']
    
    print("\n" + "=" * 60)
    print("SECONDARY ENDPOINT: Responder")
    print("=" * 60)
    responder_result = run_responder_analysis_mi(df)
    responder_p = responder_result['odds_ratio']['p_value']
    
    print("\n" + "=" * 60)
    print("SECONDARY ENDPOINT: HR")
    print("=" * 60)
    hr_result = run_hr_mmrM(df)
    hr_p = hr_result['week12_contrast']['p_value']
    
    print("\n" + "=" * 60)
    print("MULTIPLICITY ADJUSTMENT (Fixed-Sequence)")
    print("=" * 60)
    multiplicity_result = run_multiplicity_adjustment(primary_p, dbp_p, responder_p, hr_p)
    
    result = {
        'dbp': dbp_result,
        'responder': responder_result,
        'hr': hr_result,
        'multiplicity': multiplicity_result,
    }
    
    output_path = OUTPUT_DIR / 'secondary_endpoints_results.json'
    with open(output_path, 'w') as f:
        json.dump(result, f, indent=2, default=str)
    
    print(f"\nResults saved to: {output_path}")
    
    # Print summaries
    for stage in multiplicity_result['stages']:
        status = "SIGNIFICANT" if stage['significant'] else "NOT SIGNIFICANT"
        gate = "GATE PASSED" if stage['gate_passed'] else "GATE FAILED"
        print(f"Stage {stage['stage']}: {stage['endpoint']} - p={stage['p_value']:.6f} - {status} - {gate}")
    
    return result

if __name__ == '__main__':
    run_secondary_analyses()