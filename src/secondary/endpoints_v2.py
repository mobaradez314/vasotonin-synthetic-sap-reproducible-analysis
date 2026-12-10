#!/usr/bin/env python3
"""
V2 Secondary Endpoint Analyses for VASOTONIN Study
Uses V2 PMM/MICE imputed datasets for MI-aware responder analysis
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Tuple
import json
import sys
from scipy import stats, linalg, optimize
from scipy.special import expit
import warnings

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_output_dir
from ingest_validate.validate import load_data, convert_types
from mmrm.primary import MMRMModel, prepare_long_data, build_design_matrix, get_subject_indices, VISITS, N_VISITS, unpack_sigma, pack_sigma
from missingness.mi_mnar_v2 import run_mar_mi_v2_datasets
from missingness.pooling import pool_scalar

INPUT_CSV = Path(__file__).parent.parent.parent / "inputs" / "frozen" / "VASOTONIN_synthetic_corrected_v2.csv"
OUTPUT_DIR = get_output_dir()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# V2 output directory
V2_OUTPUT_DIR = Path(__file__).parent.parent.parent / "results" / "local_only_v2"
V2_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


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
    
    df_approx = model.n_subjects - model.p
    t_stat = contrast_result['estimate'] / contrast_result['se']
    p_value = 2 * stats.t.sf(abs(t_stat), df_approx)
    t_crit = stats.t.ppf(0.975, df_approx)
    ci_lower = contrast_result['estimate'] - t_crit * contrast_result['se']
    ci_upper = contrast_result['estimate'] + t_crit * contrast_result['se']
    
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


def run_responder_analysis_mi_v2(df: pd.DataFrame, n_imputations: int = 100, n_iterations: int = 10, seed: int = 20261123) -> Dict[str, Any]:
    """Run V2 responder analysis with V2 PMM/MICE imputed datasets using marginal standardization."""
    print("Running V2 responder analysis (MI-aware with marginal standardization and Barnard-Rubin pooling)...")

    if not isinstance(n_imputations, int) or isinstance(n_imputations, bool) or n_imputations < 2:
        raise ValueError('At least two completed imputations required')
    if df.columns.duplicated().any() or 'subject_id' not in df:
        raise ValueError('Unique columns and subject_id required')
    if df['subject_id'].isna().any() or df['subject_id'].duplicated().any():
        raise ValueError('Unique nonmissing subject IDs required')
    original = df.set_index('subject_id')
    if set(df['treatment_arm']) != {0, 1}:
        raise ValueError('Both treatment arms must be encoded 0/1')

    # Get V2 imputed datasets
    imputed_datasets = run_mar_mi_v2_datasets(df, n_imputations=n_imputations, n_iterations=n_iterations, seed=seed)

    if len(imputed_datasets) != n_imputations:
        raise ValueError('Completed imputation count does not match requested count')

    print(f"  Fitting logistic regression and computing marginal estimands in {len(imputed_datasets)} V2 imputed datasets...")

    # Per-imputation storage for pooling
    rd_estimates = []
    rd_variances = []
    log_or_estimates = []
    log_or_variances = []

    # Per-imputation detail for auditability
    per_imputation_details = []

    # Conditional inference for the fixed empirical randomized cohort, not a
    # resampled superpopulation. See audit/rounds/R31/method_and_acceptance.md.
    site_columns = None
    df_complete = None

    for m, imp_df in enumerate(imputed_datasets):
        required = ['subject_id', 'treatment_arm', 'sbp_wk12', 'dbp_wk12',
                    'sbp_baseline', 'dbp_baseline', 'randomization_stratum_sbp',
                    'randomization_stratum_age']
        if imp_df.columns.duplicated().any() or not set(required).issubset(imp_df.columns):
            raise ValueError(f'Imputation {m}: invalid completed-data schema')
        if (imp_df['subject_id'].isna().any() or imp_df['subject_id'].duplicated().any()
                or set(imp_df['subject_id']) != set(original.index)):
            raise ValueError(f'Imputation {m}: randomized cohort changed')
        cc = imp_df.set_index('subject_id').loc[original.index].copy()
        site_cols_sorted = sorted(c for c in cc if c.startswith('site_id_'))
        if site_columns is None:
            site_columns = site_cols_sorted
        elif site_cols_sorted != site_columns:
            raise ValueError(f'Imputation {m}: site columns changed')
        numeric = required[1:] + site_cols_sorted
        try:
            values = cc[numeric].to_numpy(dtype=float)
        except (TypeError, ValueError) as exc:
            raise ValueError(f'Imputation {m}: completed values must be numeric') from exc
        if not np.isfinite(values).all():
            raise ValueError(f'Imputation {m}: incomplete or non-finite completed data')
        for col in ['treatment_arm', 'randomization_stratum_sbp', 'randomization_stratum_age'] + site_cols_sorted:
            if not cc[col].isin([0, 1]).all():
                raise ValueError(f'Imputation {m}: {col} must be binary 0/1')
        if site_cols_sorted and (cc[site_cols_sorted].sum(axis=1) > 1).any():
            raise ValueError(f'Imputation {m}: invalid site dummy encoding')
        for column, mapping in [('randomization_stratum_sbp', {'low': 0, 'high': 1}),
                                ('randomization_stratum_age', {'young': 0, 'old': 1})]:
            expected = original[column]
            if not expected.isin([0, 1]).all():
                expected = expected.map(mapping)
            if expected.isna().any() or not np.array_equal(cc[column].to_numpy(), expected.to_numpy()):
                raise ValueError(f'Imputation {m}: observed {column} changed')
        if 'site_id' in original:
            expected_sites = pd.get_dummies(original['site_id'], prefix='site_id', drop_first=True, dtype=float)
        else:
            expected_sites = original[[c for c in original if c.startswith('site_id_')]]
        if (sorted(expected_sites.columns) != site_cols_sorted
                or not np.array_equal(cc[site_cols_sorted].to_numpy(), expected_sites[site_cols_sorted].to_numpy())):
            raise ValueError(f'Imputation {m}: observed site encoding changed')
        for col in ['treatment_arm', 'sbp_baseline', 'dbp_baseline', 'sbp_wk12', 'dbp_wk12']:
            observed = original[col].notna()
            if not np.array_equal(cc.loc[observed, col].to_numpy(), original.loc[observed, col].to_numpy()):
                raise ValueError(f'Imputation {m}: observed {col} changed')

        # Responder flag
        cc['responder'] = ((cc['sbp_wk12'] < 140) & (cc['dbp_wk12'] < 90)).astype(int)

        # Build design matrix for logistic regression
        n_cc = len(cc)
        X = np.ones((n_cc, 1))
        X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
        X = np.column_stack([X, cc['sbp_baseline'].values])
        X = np.column_stack([X, cc['dbp_baseline'].values])
        X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 1).astype(float).values])  # high=1
        X = np.column_stack([X, (cc['randomization_stratum_age'] == 1).astype(float).values])  # old=1

        # Site dummies (drop first category) - find site_id_* columns
        for site_col in site_cols_sorted:
            X = np.column_stack([X, cc[site_col].values])

        X = X.astype(float)
        # Reparameterize continuous baseline columns only; this leaves MLE and
        # standardization unchanged and avoids unnecessary raw-BP conditioning.
        scales = X[:, 2:4].std(axis=0)
        if (scales <= 0).any():
            raise RuntimeError(f'Imputation {m}: singular design matrix')
        X[:, 2:4] = (X[:, 2:4] - X[:, 2:4].mean(axis=0)) / scales
        rank = int(np.linalg.matrix_rank(X))
        if rank != X.shape[1] or n_cc <= rank:
            raise RuntimeError(f'Imputation {m}: singular design or no residual degrees of freedom')
        current_df = n_cc - rank
        if df_complete is not None and current_df != df_complete:
            raise ValueError(f'Imputation {m}: complete-data df changed')
        df_complete = current_df

        y = cc['responder'].values

        # A positive signed-margin direction implies no finite unpenalized MLE.
        signed = (2 * y - 1)[:, None] * X
        separation = optimize.linprog(-signed.sum(axis=0), A_ub=-signed,
                                      b_ub=np.zeros(n_cc), bounds=[(-1, 1)] * rank,
                                      method='highs')
        if not separation.success:
            raise RuntimeError(f'Imputation {m}: separation diagnostic failed')
        if -separation.fun > 1e-7:
            raise RuntimeError(f'Imputation {m}: complete or quasi separation; no finite MLE')

        # Unpenalized Newton/IRLS; never regularize or silently drop predictors.
        beta_logit = np.zeros(X.shape[1])
        converged = False
        for iteration in range(100):
            p = expit(X @ beta_logit)
            # Check for numerical issues
            if not np.all(np.isfinite(p)) or np.any((p <= 0) | (p >= 1)):
                raise RuntimeError(f"Imputation {m}: non-finite or degenerate predicted probabilities in IRLS")
            XtWX = X.T @ ((p * (1 - p))[:, None] * X)
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter('error', linalg.LinAlgWarning)
                    beta_new = beta_logit + linalg.solve(XtWX, X.T @ (y - p), assume_a='pos')
            except (linalg.LinAlgError, linalg.LinAlgWarning) as e:
                raise RuntimeError(f"Imputation {m}: IRLS linear solve failed: {e}")
            if not np.isfinite(beta_new).all():
                raise RuntimeError(f'Imputation {m}: non-finite coefficients')
            if np.max(np.abs(beta_new - beta_logit)) < 1e-9:
                beta_logit = beta_new
                converged = True
                break
            beta_logit = beta_new

        if not converged:
            raise RuntimeError(f"Imputation {m}: IRLS did not converge within 100 iterations")

        # Inverse observed information; valid under the stated logistic model.
        p_pred = expit(X @ beta_logit)
        if not np.all(np.isfinite(p_pred)) or np.any((p_pred <= 0) | (p_pred >= 1)):
            raise RuntimeError(f"Imputation {m}: non-finite or degenerate fitted probabilities")
        XtWX = X.T @ ((p_pred * (1 - p_pred))[:, None] * X)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error', linalg.LinAlgWarning)
                cov_beta = linalg.solve(XtWX, np.eye(rank), assume_a='pos')
            if not np.isfinite(cov_beta).all() or np.linalg.eigvalsh(cov_beta).min() <= 0:
                raise linalg.LinAlgError('non-positive definite covariance')
        except (linalg.LinAlgError, linalg.LinAlgWarning) as e:
            raise RuntimeError(f"Imputation {m}: covariance matrix inversion failed: {e}")

        # Conditional log-OR (for reference)
        cond_log_or = float(beta_logit[1])
        cond_se_log_or = float(np.sqrt(cov_beta[1, 1]))

        # Marginal standardization: predict for all subjects under both treatment arms
        X_treat1 = X.copy()
        X_treat1[:, 1] = 1.0
        X_treat0 = X.copy()
        X_treat0[:, 1] = 0.0

        p1 = expit(X_treat1 @ beta_logit)
        p0 = expit(X_treat0 @ beta_logit)

        if (not np.all(np.isfinite(p1)) or not np.all(np.isfinite(p0))
                or np.any((p1 <= 0) | (p1 >= 1)) or np.any((p0 <= 0) | (p0 >= 1))):
            raise RuntimeError(f"Imputation {m}: invalid marginal predicted probabilities")

        p1_bar = float(p1.mean())
        p0_bar = float(p0.mean())

        # Marginal risk difference
        rd = p1_bar - p0_bar

        # Marginal odds ratio
        if p1_bar <= 0 or p1_bar >= 1 or p0_bar <= 0 or p0_bar >= 1:
            raise RuntimeError(f"Imputation {m}: marginal probability at boundary (p1_bar={p1_bar}, p0_bar={p0_bar})")
        log_or = np.log(p1_bar / (1 - p1_bar)) - np.log(p0_bar / (1 - p0_bar))
        or_val = float(np.exp(log_or))

        # Delta method variances for marginal estimands
        # Gradient of marginal probabilities wrt beta
        dp1_dbeta = np.mean([p1[i] * (1 - p1[i]) * X_treat1[i] for i in range(n_cc)], axis=0)
        dp0_dbeta = np.mean([p0[i] * (1 - p0[i]) * X_treat0[i] for i in range(n_cc)], axis=0)

        var_p1_bar = float(dp1_dbeta @ cov_beta @ dp1_dbeta)
        var_p0_bar = float(dp0_dbeta @ cov_beta @ dp0_dbeta)
        cov_p1_p0_bar = float(dp1_dbeta @ cov_beta @ dp0_dbeta)

        # Variance of marginal RD
        var_rd = var_p1_bar + var_p0_bar - 2 * cov_p1_p0_bar
        if var_rd <= 0 or not np.isfinite(var_rd):
            raise RuntimeError(f"Imputation {m}: non-positive or non-finite RD variance ({var_rd})")

        # Variance of marginal log-OR
        dlogit_dp1 = 1.0 / (p1_bar * (1 - p1_bar))
        dlogit_dp0 = 1.0 / (p0_bar * (1 - p0_bar))
        var_log_or = (dlogit_dp1**2) * var_p1_bar + (dlogit_dp0**2) * var_p0_bar - 2 * dlogit_dp1 * dlogit_dp0 * cov_p1_p0_bar
        if var_log_or <= 0 or not np.isfinite(var_log_or):
            raise RuntimeError(f"Imputation {m}: non-positive or non-finite log-OR variance ({var_log_or})")

        # Store for pooling
        rd_estimates.append(rd)
        rd_variances.append(var_rd)
        log_or_estimates.append(log_or)
        log_or_variances.append(var_log_or)

        # Per-imputation detail
        per_imputation_details.append({
            'imputation': m,
            'n_complete': n_cc,
            'rank': rank,
            'df_complete': df_complete,
            'iterations': iteration + 1,
            'max_abs_score': float(np.max(np.abs(X.T @ (y - p_pred)))),
            'information_condition': float(np.linalg.cond(XtWX)),
            'events_by_arm': {str(a): int(y[cc['treatment_arm'].to_numpy() == a].sum()) for a in [0, 1]},
            'nonevents_by_arm': {str(a): int((1 - y[cc['treatment_arm'].to_numpy() == a]).sum()) for a in [0, 1]},
            'responder_rate_placebo': float(cc[cc['treatment_arm'] == 0]['responder'].mean()),
            'responder_rate_vasotonin': float(cc[cc['treatment_arm'] == 1]['responder'].mean()),
            'conditional_log_or': cond_log_or,
            'conditional_se_log_or': cond_se_log_or,
            'marginal_p1_bar': p1_bar,
            'marginal_p0_bar': p0_bar,
            'marginal_rd': rd,
            'marginal_rd_var': var_rd,
            'marginal_log_or': float(log_or),
            'marginal_log_or_var': var_log_or,
            'marginal_or': or_val,
        })

        if (m + 1) % 20 == 0:
            print(f"    Completed {m + 1}/{n_imputations} imputations")

    # Pool using Barnard-Rubin finite-sample correction
    print("  Pooling with Barnard-Rubin finite-sample degrees of freedom...")
    n_imp = len(imputed_datasets)

    # Pool marginal RD
    rd_pooled = pool_scalar(rd_estimates, rd_variances, df_complete)

    # Pool marginal log-OR
    log_or_pooled = pool_scalar(log_or_estimates, log_or_variances, df_complete)

    # Observed completed-data arm rates are descriptive, NOT standardized risks.
    responder_rates_placebo = []
    responder_rates_vasotonin = []
    for imp_df in imputed_datasets:
        cc = imp_df.dropna(subset=['sbp_wk12', 'dbp_wk12', 'sbp_baseline', 'dbp_baseline',
                                    'randomization_stratum_sbp', 'randomization_stratum_age']).copy()
        cc['responder'] = ((cc['sbp_wk12'] < 140) & (cc['dbp_wk12'] < 90)).astype(int)
        responder_rates_placebo.append(cc[cc['treatment_arm'] == 0]['responder'].mean())
        responder_rates_vasotonin.append(cc[cc['treatment_arm'] == 1]['responder'].mean())

    responder_rate_placebo = float(np.mean(responder_rates_placebo))
    responder_rate_vasotonin = float(np.mean(responder_rates_vasotonin))

    with np.errstate(over='raise', invalid='raise'):
        try:
            pooled_or = float(np.exp(log_or_pooled['estimate']))
            pooled_or_ci = [float(np.exp(x)) for x in log_or_pooled['ci_95']]
        except FloatingPointError as exc:
            raise RuntimeError('Non-finite pooled odds-ratio inference') from exc
    if not np.isfinite([pooled_or, *pooled_or_ci]).all() or min(pooled_or_ci) <= 0:
        raise RuntimeError('Non-finite or degenerate pooled odds-ratio inference')

    return {
        'endpoint': 'Responder (SBP<140 & DBP<90)',
        'analysis': 'MI_aware_logistic_marginal_standardization_Barnard_Rubin_pooling_V2',
        'note': "V2: MI-aware logistic regression with marginal standardization (SAP §8.3). "
                "Barnard-Rubin finite-sample pooling (src.missingness.pooling.pool_scalar). "
                "Responder = SBP<140 AND DBP<90 at Week 12. Missing BP -> missing responder (not failure). "
                "Marginal RD = mean(predicted prob under treatment=1) - mean(predicted prob under treatment=0). "
                "Marginal OR = odds(mean predicted prob under treatment=1) / odds(mean predicted prob under treatment=0). "
                "Variances via delta method. Conditional estimates included for reference only.",
        'n_imputations': n_imp,
        'n_iterations': n_iterations,
        'n_complete_cases_per_imputation': len(df),
        'df_complete': df_complete,
        'inference_convention': 'fixed_empirical_covariates_model_based_delta_n_minus_rank_Barnard_Rubin',
        'inference_limitations': 'Conditional on empirical covariates and correctly specified logistic model; nonlinear finite-df approximation, not unconditional or misspecification-robust inference.',
        'primary_clinical_effect': 'risk_difference',
        'multiplicity_test_scale': 'marginal_log_odds_ratio_legacy_convention_not_explicit_in_SAP',
        'standardized_responder_rates': {
            'placebo': float(np.mean([d['marginal_p0_bar'] for d in per_imputation_details])),
            'vasotonin': float(np.mean([d['marginal_p1_bar'] for d in per_imputation_details])),
        },
        'responder_rates_note': 'Descriptive within-arm completed-data rates; standardized risks reported separately.',
        'responder_rates': {
            'placebo': responder_rate_placebo,
            'vasotonin': responder_rate_vasotonin,
        },
        'risk_difference': {
            'estimate': rd_pooled['estimate'],
            'se': rd_pooled['se'],
            'ci_95': rd_pooled['ci_95'],
            'df': rd_pooled['df'],
            'p_value': rd_pooled['p_value'],
            'within_var': rd_pooled['within_var'],
            'between_var': rd_pooled['between_var'],
            'total_var': rd_pooled['total_var'],
            'fmi': rd_pooled['fmi'],
        },
        'odds_ratio': {
            'estimate': pooled_or,
            'ci_95': pooled_or_ci,
            'log_or': log_or_pooled['estimate'],
            'se_log_or': log_or_pooled['se'],
            'df': log_or_pooled['df'],
            't_stat': log_or_pooled['estimate'] / log_or_pooled['se'],
            'p_value': log_or_pooled['p_value'],
            'within_var': log_or_pooled['within_var'],
            'between_var': log_or_pooled['between_var'],
            'total_var': log_or_pooled['total_var'],
            'fmi': log_or_pooled['fmi'],
        },
        'conditional_reference': {
            'note': 'Conditional (model-adjusted) estimates for reference only; not the SAP primary estimands.',
            'mean_conditional_log_or': float(np.mean([d['conditional_log_or'] for d in per_imputation_details])),
            'mean_conditional_or': float(np.exp(np.mean([d['conditional_log_or'] for d in per_imputation_details]))),
        },
        'per_imputation': per_imputation_details,
        'missing_by_arm': {
            'placebo': int(df.loc[df['treatment_arm'] == 0, ['sbp_wk12', 'dbp_wk12']].isna().any(axis=1).sum()),
            'vasotonin': int(df.loc[df['treatment_arm'] == 1, ['sbp_wk12', 'dbp_wk12']].isna().any(axis=1).sum()),
        },
    }


def run_multiplicity_adjustment(primary_p: float, dbp_p: float, responder_p: float, hr_p: float) -> Dict[str, Any]:
    """Apply fixed-sequence testing at alpha=0.05 per SAP Section 8.1."""
    for value in [primary_p, dbp_p, responder_p, hr_p]:
        if not np.isscalar(value) or not np.isfinite(value) or not 0 <= value <= 1:
            raise ValueError('Multiplicity inputs must be finite p-values in [0, 1]')
    alpha = 0.05
    results = []
    
    stage1 = {
        'stage': 1,
        'endpoint': 'Week 12 SBP (Primary)',
        'p_value': primary_p,
        'significant': primary_p < alpha,
        'gate_passed': primary_p < alpha,
    }
    results.append(stage1)
    
    stage2 = {
        'stage': 2,
        'endpoint': 'Week 12 DBP',
        'p_value': dbp_p,
        'significant': dbp_p < alpha if stage1['gate_passed'] else False,
        'gate_passed': stage1['gate_passed'] and dbp_p < alpha,
        'note': 'Tested only if Stage 1 significant' if not stage1['gate_passed'] else '',
    }
    results.append(stage2)
    
    stage3 = {
        'stage': 3,
        'endpoint': 'Week 12 Responder',
        'p_value': responder_p,
        'significant': responder_p < alpha if stage2['gate_passed'] else False,
        'gate_passed': stage2['gate_passed'] and responder_p < alpha,
        'note': 'Tested only if Stage 2 significant' if not stage2['gate_passed'] else '',
    }
    results.append(stage3)
    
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


def run_secondary_analyses_v2():
    """Run all V2 secondary endpoint analyses."""
    print("Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    
    # Load primary result for multiplicity
    with open(OUTPUT_DIR / 'primary_mmrM_results.json', 'r') as f:
        primary_result = json.load(f)
    primary_p = primary_result['week12_contrast']['p_value']
    
    print("\n" + "=" * 60)
    print("V2 SECONDARY ENDPOINT: DBP")
    print("=" * 60)
    dbp_result = run_dbp_mmrM(df)
    dbp_p = dbp_result['week12_contrast']['p_value']
    
    print("\n" + "=" * 60)
    print("V2 SECONDARY ENDPOINT: Responder (V2 PMM/MICE)")
    print("=" * 60)
    responder_result = run_responder_analysis_mi_v2(df, n_imputations=100, n_iterations=10)
    responder_p = responder_result['odds_ratio']['p_value']
    
    print("\n" + "=" * 60)
    print("V2 SECONDARY ENDPOINT: HR")
    print("=" * 60)
    hr_result = run_hr_mmrM(df)
    hr_p = hr_result['week12_contrast']['p_value']
    
    print("\n" + "=" * 60)
    print("V2 MULTIPLICITY ADJUSTMENT (Fixed-Sequence)")
    print("=" * 60)
    multiplicity_result = run_multiplicity_adjustment(primary_p, dbp_p, responder_p, hr_p)
    
    result = {
        'dbp': dbp_result,
        'responder': responder_result,
        'hr': hr_result,
        'multiplicity': multiplicity_result,
    }
    
    output_path = V2_OUTPUT_DIR / 'secondary_endpoints_results_v2.json'
    with open(output_path, 'w') as f:
        json.dump(result, f, indent=2, default=str)
    
    print(f"\nResults saved to: {output_path}")
    
    for stage in multiplicity_result['stages']:
        status = "SIGNIFICANT" if stage['significant'] else "NOT SIGNIFICANT"
        gate = "GATE PASSED" if stage['gate_passed'] else "GATE FAILED"
        print(f"Stage {stage['stage']}: {stage['endpoint']} - p={stage['p_value']:.6f} - {status} - {gate}")
    
    return result


if __name__ == '__main__':
    run_secondary_analyses_v2()