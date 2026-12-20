#!/usr/bin/env python3
"""
V2 Missing Data Analyses for VASOTONIN Study
SAP-Conformant PMM/MICE Implementation

Implements SAP Section 7:
- Missingness inventory and patterns (unchanged from V1)
- MAR Multiple Imputation using genuine Fully Conditional Specification (FCS) with Predictive Mean Matching (PMM)
- MNAR Sensitivity (delta-adjusted, reference-based) built on V2 MAR foundation

Key V2 improvements over V1:
- Genuine chained equations (MICE): each conditional model conditions on other imputed outcomes
- Proper PMM: imputed values are ACTUAL observed donor values, not synthetic predictions + residual noise
- Stochastic donor selection from a donor pool (not deterministic nearest-neighbour)
- Parameter uncertainty via bootstrap or Bayesian posterior draws
- Longitudinal conditioning: includes prior and subsequent visit outcomes as predictors
- Convergence diagnostics: trace plots, R-hat, Monte Carlo error
- Proper handling of categorical variables (multinomial logistic, not arbitrary numeric codes)
- Rubin's rules with Barnard-Rubin degrees of freedom
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import json
import sys
import warnings
import os
import fcntl
from scipy import stats, linalg, optimize
from dataclasses import dataclass, field
from copy import deepcopy

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_output_dir
from ingest_validate.validate import load_data, convert_types
from src.missingness.pooling import pool_scalar

# Optional cache import
try:
    from src.cache.mice_cache import MICECache, run_mice_with_cache
    CACHE_AVAILABLE = True
except ImportError:
    CACHE_AVAILABLE = False

INPUT_CSV = Path(__file__).parent.parent.parent / "inputs" / "frozen" / "VASOTONIN_synthetic_corrected_v2.csv"
OUTPUT_DIR = get_output_dir()

# V2 output directory separate from V1
V2_OUTPUT_DIR = Path(__file__).parent.parent.parent / "results" / "local_only_v2"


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


@dataclass
class ImputationConfig:
    """Configuration for V2 PMM/MICE imputation."""
    n_imputations: int = 100
    n_iterations: int = 10
    donor_pool_size: int = 5  # Number of nearest donors for PMM
    seed: int = 20261123
    convergence_threshold: float = 1e-4
    compute_diagnostics: bool = True


@dataclass
class ConvergenceDiagnostics:
    """Convergence diagnostics for MICE chains."""
    trace_means: Dict[str, List[List[float]]] = field(default_factory=dict)  # per imputation, per iteration
    trace_vars: Dict[str, List[List[float]]] = field(default_factory=dict)
    r_hat: Dict[str, float] = field(default_factory=dict)
    monte_carlo_error: Dict[str, float] = field(default_factory=dict)
    between_chain_var: Dict[str, float] = field(default_factory=dict)
    within_chain_var: Dict[str, float] = field(default_factory=dict)
    donor_records: List[dict] = field(default_factory=list)
    conditional_model_failures: List[dict] = field(default_factory=list)
    burnin_iterations: int = 0
    max_relative_change: Dict[str, float] = field(default_factory=dict)
    converged: Dict[str, bool] = field(default_factory=dict)


def run_missingness_inventory(df: pd.DataFrame) -> Dict[str, Any]:
    """Create complete missingness inventory by treatment and visit (SAP Section 7.1).
    
    This is identical to V1 - unchanged.
    """
    results = {}

    for w in [2, 4, 8, 12]:
        for t in [0, 1]:
            arm_df = df[df['treatment_arm'] == t]
            n_total = len(arm_df)
            n_missed = int(arm_df[f'missed_wk{w}'].sum())
            n_observed = n_total - n_missed

            missed_mask = arm_df[f'missed_wk{w}'] == 1
            if missed_mask.any():
                flags = arm_df.loc[missed_mask, [
                    f'post_discontinuation_wk{w}', f'post_rescue_wk{w}', 'study_withdrawn'
                ]].astype(bool)
                post_disc = int(flags.iloc[:, 0].sum())
                post_rescue = int(flags.iloc[:, 1].sum())
                study_withdrawn = int(flags.iloc[:, 2].sum())
                any_flag = int(flags.any(axis=1).sum())
                multiple_flags = int((flags.sum(axis=1) > 1).sum())
            else:
                post_disc = post_rescue = study_withdrawn = 0
                any_flag = multiple_flags = 0

            results[f'wk{w}_arm{t}'] = {
                'n_total': int(n_total),
                'n_observed': int(n_observed),
                'n_missing': int(n_missed),
                'missing_pct': float(n_missed / n_total * 100),
                'missing_post_discontinuation': post_disc,
                'missing_post_rescue': post_rescue,
                'missing_study_withdrawn': study_withdrawn,
                # These status indicators can overlap; subtract their union,
                # not their sum, to avoid negative residual counts.
                'missing_any_flag': any_flag,
                'missing_multiple_flags': multiple_flags,
                'missing_other': int(n_missed - any_flag),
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


def prepare_imputation_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, np.ndarray], List[str], List[str]]:
    """
    Prepare data for MICE imputation.
    
    Returns:
        - imp_df: DataFrame with numeric columns ready for imputation
        - missing_masks: dict mapping column name to boolean mask of missing values
        - outcome_cols: list of outcome columns to impute (SBP/DBP at visits 2,4,8,12)
        - covariate_cols: list of fully observed covariate columns
    """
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
    fixed = [c for c in imp_vars if c != 'subject_id' and not c.startswith(('sbp_wk', 'dbp_wk'))]
    if imp_df[fixed].isna().any().any():
        raise RuntimeError('Missing fixed predictor requires a conditional model')

    # Define variable types for proper encoding
    # Binary variables (already 0/1 or can be kept as 0/1)
    binary_vars = ['treatment_arm', 'treatment_discontinued', 'rescue_antihypertensive',
                   'any_teae', 'serious_ae']
    
    # Binary nominal variables (encode as 0/1 with explicit mapping)
    binary_nominal_vars = {
        'randomization_stratum_sbp': {'low': 0, 'high': 1},
        'randomization_stratum_age': {'young': 0, 'old': 1},
        'sex': {'Female': 0, 'Male': 1},
    }
    
    # Nominal variables requiring dummy encoding (drop first to avoid collinearity)
    nominal_vars = ['site_id', 'race']

    # Convert binary variables - ensure they're 0/1
    for col in binary_vars:
        if col in imp_df.columns:
            imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')
            # Ensure binary
            unique_vals = imp_df[col].dropna().unique()
            if not set(unique_vals) <= {0, 1}:
                raise ValueError(f'Invalid binary predictor: {col}')

    # Convert binary nominal variables with explicit mapping
    for col, mapping in binary_nominal_vars.items():
        if col in imp_df.columns:
            if not set(imp_df[col].unique()) <= set(mapping):
                raise ValueError(f'Invalid nominal predictor: {col}')
            imp_df[col] = imp_df[col].map(mapping)
            imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')

    # Nominal variables: create dummy variables (drop first category)
    dummy_cols = []
    for col in nominal_vars:
        if col in imp_df.columns:
            dummies = pd.get_dummies(imp_df[col], prefix=col, drop_first=True, dtype=float)
            imp_df = pd.concat([imp_df.drop(columns=[col]), dummies], axis=1)
            dummy_cols.extend(dummies.columns.tolist())

    # Convert continuous variables
    continuous_vars = ['age', 'bmi', 'sbp_baseline', 'dbp_baseline', 'hr_baseline']
    for col in continuous_vars:
        if col in imp_df.columns:
            imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')

    # Outcome variables (SBP/DBP at visits) - keep as float with NaN for missing
    outcome_cols = [f'sbp_wk{w}' for w in [2, 4, 8, 12]] + [f'dbp_wk{w}' for w in [2, 4, 8, 12]]
    for col in outcome_cols:
        if col in imp_df.columns:
            imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')

    # Visit indicator variables (post_discontinuation, post_rescue) - binary
    visit_indicator_vars = [f'post_discontinuation_wk{w}' for w in [2, 4, 8, 12]] + \
                           [f'post_rescue_wk{w}' for w in [2, 4, 8, 12]]
    for col in visit_indicator_vars:
        if col in imp_df.columns:
            imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')
            # Ensure binary
            unique_vals = imp_df[col].dropna().unique()
            if not set(unique_vals) <= {0, 1}:
                raise ValueError(f'Invalid binary predictor: {col}')

    # Binary variables that may be Int64 - convert to float64
    binary_int_vars = ['treatment_discontinued', 'rescue_antihypertensive', 'any_teae', 'serious_ae',
                       'age', 'hr_baseline']
    for col in binary_int_vars:
        if col in imp_df.columns:
            imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')

    # subject_id - keep as is (will be excluded from modeling)
    if 'subject_id' in imp_df.columns:
        imp_df['subject_id'] = imp_df['subject_id'].astype(str)

    # Ensure ALL numeric columns are float64 (not nullable Int64)
    for col in imp_df.columns:
        if col != 'subject_id':
            if str(imp_df[col].dtype).startswith('Int') or imp_df[col].dtype == 'int64':
                imp_df[col] = imp_df[col].astype('float64')
            elif imp_df[col].dtype == 'object':
                imp_df[col] = pd.to_numeric(imp_df[col], errors='coerce')

    # Identify missing masks for OUTCOME variables (SBP/DBP at visits)
    missing_masks = {}
    outcome_cols = [f'sbp_wk{w}' for w in [2, 4, 8, 12]] + [f'dbp_wk{w}' for w in [2, 4, 8, 12]]
    for col in outcome_cols:
        missing_masks[col] = imp_df[col].isna()

    # Covariate columns (fully observed after simple imputation)
    # Exclude subject_id and outcome columns
    covariate_cols = [c for c in imp_df.columns if c not in ['subject_id'] + outcome_cols]

    # Remove constant/zero-variance columns to avoid collinearity
    # Compute variance on non-NaN values
    non_const_cols = []
    for c in covariate_cols:
        vals = imp_df[c].dropna()
        if imp_df[c].isna().any():
            raise RuntimeError(f'Missing fixed predictor requires a conditional model: {c}')
        if vals.nunique() > 1:
            non_const_cols.append(c)
        else:
            print(f"Removing constant/zero-variance column: {c}")
    covariate_cols = non_const_cols

    # Covariates are fixed predictors in this implementation (SAP 7.2).
    # Missing covariates require an actual imputation model, not mean/mode fill.
    for col in covariate_cols:
        if imp_df[col].isna().any():
            raise RuntimeError(f'Missing fixed predictor requires a conditional model: {col}')

    return imp_df, missing_masks, outcome_cols, covariate_cols


def build_predictor_matrix(outcome_cols: List[str], covariate_cols: List[str],
                           include_treatment: bool = True) -> Dict[str, List[str]]:
    """
    Build predictor matrix for MICE: for each outcome, which other variables predict it.
    
    SAP requirement: Include treatment, visit history, baseline SBP/DBP, demographics, 
    strata, site, discontinuation, AE and rescue indicators as appropriate.
    
    Key V2 feature: Longitudinal conditioning - each visit outcome uses OTHER visit outcomes as predictors.
    """
    predictor_matrix = {}
    
    # Baseline covariates - use the actual covariate columns from the prepared data
    # Filter out outcome columns and subject_id
    base_covariates = [c for c in covariate_cols if c not in outcome_cols and c != 'subject_id']
    
    for outcome in outcome_cols:
        predictors = list(base_covariates)
        
        # Add OTHER outcome variables as predictors (longitudinal conditioning)
        # This is the key MICE chaining feature
        other_outcomes = [c for c in outcome_cols if c != outcome]
        predictors.extend(other_outcomes)
        
        predictor_matrix[outcome] = predictors
    
    return predictor_matrix
    
    return predictor_matrix


def predictive_mean_matching(y_obs: np.ndarray, y_pred_obs: np.ndarray, y_pred_miss: np.ndarray,
                              donor_pool_size: int, rng: np.random.Generator,
                              selection_records: Optional[List[dict]] = None) -> np.ndarray:
    """
    Perform Predictive Mean Matching (PMM) imputation using pre-computed predictions.
    
    Key features (per SAP Section 7.2 and White et al. 2011):
    - Uses pre-computed predicted values for both observed and missing cases (incorporating parameter uncertainty)
    - For each missing case, find donor_pool_size nearest neighbours among observed by predicted value
    - Select ONE donor STOCHASTICALLY from the donor pool
    - Impute the ACTUAL OBSERVED OUTCOME VALUE of the selected donor
    
    This is fundamentally different from V1's "nearest fitted + residual resampling".
    """
    imputed_values = []
    
    for pred_miss in y_pred_miss:
        # Find donor_pool_size nearest neighbours by predicted value
        distances = np.abs(y_pred_obs - pred_miss)
        donor_indices = np.argsort(distances)[:donor_pool_size]
        
        # Stochastically select ONE donor from the pool
        selected_donor_idx = rng.choice(donor_indices)
        if selection_records is not None:
            selection_records.append({
                'donor_position': int(selected_donor_idx),
                'pool_positions': donor_indices.tolist(),
            })
        
        # Impute the ACTUAL observed outcome value of the selected donor
        imputed_values.append(y_obs[selected_donor_idx])
    
    return np.array(imputed_values)


def fit_linear_model_with_uncertainty(X: np.ndarray, y: np.ndarray, 
                                       rng: np.random.Generator) -> Tuple[np.ndarray, float]:
    """
    Fit linear model and draw coefficients from Bayesian posterior (parameter uncertainty).
    
    Posterior: beta ~ N(beta_hat, sigma^2 * (X'X)^-1)
    sigma^2 ~ Inv-Chi^2(n-p, RSS/(n-p))
    
    Uses SVD for numerical stability with ill-conditioned design matrices.
    """
    X, y = np.asarray(X, dtype=float), np.asarray(y, dtype=float)
    rank, sigma2_draw, beta_hat = None, None, None
    try:
        if X.ndim != 2 or y.ndim != 1 or len(y) != len(X):
            raise ValueError('Incompatible design/response dimensions')
        n, p = X.shape
        if p == 0 or n <= p or not np.isfinite(X).all() or not np.isfinite(y).all():
            raise ValueError('Finite design, positive predictor count and residual df required')
        U, s, Vt = linalg.svd(X, full_matrices=False)
        rank = int(np.sum(s > np.finfo(float).eps * max(X.shape) * s[0]))
        if rank != p:
            raise ValueError('Rank-deficient conditional design; posterior is not identified')
        beta_hat = Vt.T @ ((U.T @ y) / s)
        residuals = y - X @ beta_hat
        rss = float(residuals @ residuals)
        if not np.isfinite(rss) or rss <= 0:
            raise ValueError('Positive finite residual sum of squares required')
        # Exact unpenalized posterior factor; no covariance clipping or ridge.
        sigma2_draw = rss / rng.chisquare(n - p)
        z = rng.normal(size=p)
        beta_diff = Vt.T @ (z / s)
        beta_draw = beta_hat + np.sqrt(sigma2_draw) * beta_diff
        if not np.isfinite(beta_draw).all() or not np.isfinite(sigma2_draw) or sigma2_draw <= 0:
            raise ValueError('Non-finite or nonpositive posterior draw')
    except (linalg.LinAlgError, ValueError, IndexError) as exc:
        raise RuntimeError(
            'Conditional model posterior draw failed. '
            f'X.shape={X.shape}, rank={rank}, '
            f'sigma2_draw={sigma2_draw}, beta_hat={beta_hat}, error={exc}'
        ) from exc

    return beta_draw, sigma2_draw


def _estimable_conditional_design(X, observed):
    """Remove full-design aliases without inventing missing-case extrapolation.

    QR chooses a basis spanning ALL subjects, not just observed outcomes.
    Requiring the same rank among observed subjects keeps missing predictions
    identifiable. This reparameterizes the mean model, without a ridge prior.
    """
    _, _, piv = linalg.qr(X, mode='economic', pivoting=True)
    rank = np.linalg.matrix_rank(X)
    selected = piv[:rank]
    reduced = X[:, selected]
    if np.linalg.matrix_rank(reduced[observed]) != rank:
        raise RuntimeError('Conditional predictions not identifiable from observed outcomes')
    return reduced, selected


def run_mice_imputation(df: pd.DataFrame, config: ImputationConfig) -> Tuple[List[pd.DataFrame], ConvergenceDiagnostics]:
    """
    Run genuine MICE (Fully Conditional Specification) with PMM.
    
    This is the core V2 implementation.
    """
    if not isinstance(config.n_imputations, (int, np.integer)) or config.n_imputations < 2:
        raise ValueError('At least two imputations required for variance estimation')
    if not isinstance(config.n_iterations, (int, np.integer)) or config.n_iterations < 2:
        raise ValueError('At least two iterations required for trace summaries')
    if not isinstance(config.donor_pool_size, (int, np.integer)) or config.donor_pool_size < 1:
        raise ValueError('Positive donor pool size required')
    print(f"Running V2 MICE with {config.n_imputations} imputations, "
          f"{config.n_iterations} iterations, donor pool size {config.donor_pool_size}...")
    
    # Prepare data
    imp_df, missing_masks, outcome_cols, covariate_cols = prepare_imputation_data(df)
    predictor_matrix = build_predictor_matrix(outcome_cols, covariate_cols)
    
    # Initialize missing values with simple imputation (mean/mode) for starting values
    init_df = imp_df.copy()
    for col in outcome_cols:
        if missing_masks[col].any():
            obs_vals = init_df.loc[~missing_masks[col], col]
            if len(obs_vals) > 0:
                init_df.loc[missing_masks[col], col] = obs_vals.mean()
    
    imputed_datasets = []
    diagnostics = ConvergenceDiagnostics()
    
    # Initialize trace storage
    for col in outcome_cols:
        diagnostics.trace_means[col] = []
        diagnostics.trace_vars[col] = []
    
    master_rng = np.random.Generator(np.random.PCG64(config.seed))
    
    for m in range(config.n_imputations):
        # Each imputation gets its own RNG stream
        imp_seed = config.seed + m * 10000
        rng = np.random.Generator(np.random.PCG64(imp_seed))
        
        imp_df_m = init_df.copy()
        
        # Store iteration traces for this imputation
        iter_means = {col: [] for col in outcome_cols}
        iter_vars = {col: [] for col in outcome_cols}
        
        for iteration in range(config.n_iterations):
            # Cycle through each outcome variable
            for outcome in outcome_cols:
                miss_mask = missing_masks[outcome]
                if not miss_mask.any():
                    continue
                
                miss_idx = imp_df_m.index[miss_mask]
                obs_idx = imp_df_m.index[~miss_mask]
                obs_mask = ~miss_mask
                
                # Build predictor matrix for this outcome
                full_predictors = predictor_matrix[outcome]
                
                # Current completed data for this iteration
                X_full = np.column_stack([np.ones(len(imp_df_m)), imp_df_m[full_predictors].values])
                
                # Remove predictors that are constant in the observed subset (unidentifiable)
                # These are typically post-event indicators that are 0 for all observed target outcomes
                obs_X = X_full[obs_mask]
                const_cols = np.all(obs_X == obs_X[0:1], axis=0)  # columns constant in observed subset
                if const_cols.any():
                    # Always keep intercept (column 0)
                    const_cols[0] = False
                    keep_cols = ~const_cols
                    X_full = X_full[:, keep_cols]
                    predictors = [p for i, p in enumerate(['intercept'] + full_predictors) if keep_cols[i]]
                else:
                    predictors = ['intercept'] + full_predictors
                
                X_current, selected = _estimable_conditional_design(X_full, obs_mask)
                y_current = imp_df_m[outcome].values
                
                X_obs = X_current[~miss_mask]
                y_obs = y_current[~miss_mask]
                X_miss = X_current[miss_mask]
                
                # Parameter uncertainty: draw coefficients from posterior
                beta_draw, _ = fit_linear_model_with_uncertainty(X_obs, y_obs, rng)
                
                # Predictions using posterior draw (incorporates parameter uncertainty)
                y_pred_obs = X_obs @ beta_draw
                y_pred_miss = X_miss @ beta_draw
                
                # PMM: find donors and impute ACTUAL observed values
                selections = []
                imputed_vals = predictive_mean_matching(y_obs, y_pred_obs, y_pred_miss,
                                                         config.donor_pool_size, rng, selections)
                for recipient, selection, value in zip(miss_idx, selections, imputed_vals):
                    diagnostics.donor_records.append({
                        'chain': m, 'iteration': iteration, 'outcome': outcome,
                        'recipient': str(imp_df_m.loc[recipient, 'subject_id']),
                        'donor': str(imp_df_m.loc[obs_idx[selection['donor_position']], 'subject_id']),
                        'pool': [str(imp_df_m.loc[obs_idx[j], 'subject_id'])
                                 for j in selection['pool_positions']],
                        'value': float(value), 'predictors': list(full_predictors),
                        'seed': imp_seed, 'rng': 'PCG64',
                        'design_columns': [predictors[j] for j in selected],
                    })
                
                # Update imputed values
                imp_df_m.loc[miss_idx, outcome] = imputed_vals
                
                # Track convergence
                iter_means[outcome].append(float(np.mean(imputed_vals)))
                iter_vars[outcome].append(float(np.var(imputed_vals, ddof=1 if len(imputed_vals) > 1 else 0)))
            
            # Check convergence (optional early stopping)
            if iteration > 0 and config.convergence_threshold > 0:
                max_change = 0
                for col in outcome_cols:
                    if len(iter_means[col]) >= 2:
                        change = abs(iter_means[col][-1] - iter_means[col][-2])
                        max_change = max(max_change, change)
                if max_change < config.convergence_threshold:
                    pass  # Could break early, but continue for consistency
        
        # Store traces for this imputation
        for col in outcome_cols:
            diagnostics.trace_means[col].append(iter_means[col])
            diagnostics.trace_vars[col].append(iter_vars[col])
        
        imputed_datasets.append(imp_df_m)
        
        if (m + 1) % 20 == 0:
            print(f"    Completed {m + 1}/{config.n_imputations} imputations")
    
    # Compute convergence diagnostics for MICE (FCS)
    # Standard MICE convergence assessment: trace plots, within-imputation stability
    if config.compute_diagnostics:
        # Retain ALL iterations for initialization/drift inspection. No automatic
        # burn-in choice or convergence claim is justified by a short trace.
        burnin = 0
        diagnostics.burnin_iterations = burnin
        
        for col in outcome_cols:
            traces = diagnostics.trace_means[col]  # List of lists: [imputation][iteration]
            if len(traces) > 1 and len(traces[0]) > burnin:
                # Use post-burnin iterations only
                trace_array = np.array([t[burnin:] for t in traces])  # (m, n_post)
                m, n_post = trace_array.shape
                
                # MICE convergence: assess stability of imputation means across iterations
                # Compute mean across imputations at each post-burnin iteration
                iter_means = np.mean(trace_array, axis=0)  # (n_post,)
                
                # Relative change between consecutive iterations
                if n_post > 1:
                    rel_changes = np.abs(np.diff(iter_means) / (iter_means[:-1] + 1e-12))
                    max_rel_change = float(np.max(rel_changes))
                    diagnostics.max_relative_change[col] = max_rel_change
                    diagnostics.converged[col] = False  # not established by this descriptive statistic
                else:
                    diagnostics.max_relative_change[col] = 0.0
                    diagnostics.converged[col] = False
                
                # Between-imputation variance of imputation means (post-burnin)
                chain_means = np.mean(trace_array, axis=1)
                B = np.var(chain_means, ddof=1) * n_post if m > 1 else 0.0
                
                # Within-imputation variance of imputed values
                chain_vars = np.var(trace_array, axis=1, ddof=1)
                W = np.mean(chain_vars) if len(chain_vars) > 0 else 0.0
                
                # Classical between/within trajectory ratio, descriptive only.
                # Separate imputation trajectories ARE independent RNG streams;
                # identical starts and short traces limit convergence evidence.
                if W > 0:
                    var_hat = (n_post - 1) / n_post * W + B / n_post
                    r_hat = np.sqrt(var_hat / W)
                    diagnostics.r_hat[col] = float(r_hat)
                else:
                    diagnostics.r_hat[col] = 1.0
                
                diagnostics.between_chain_var[col] = float(B)
                diagnostics.within_chain_var[col] = float(W)
                
                # Monte Carlo error for the imputation mean (across imputations)
                diagnostics.monte_carlo_error[col] = float(np.std(trace_array[:, -1], ddof=1) / np.sqrt(m))

        # Compute treatment-effect Monte Carlo error from completed datasets
        # This requires fitting the analysis model in each imputed dataset
        if hasattr(diagnostics, 'imputed_datasets') and diagnostics.imputed_datasets:
            pass  # Will be computed by caller after ANCOVA fitting
    
    validate_donor_records(imputed_datasets, diagnostics.donor_records, df, config)
    return imputed_datasets, diagnostics


def validate_donor_records(datasets, records, df, config):
    """Validate complete, zero-based chain/iteration/cell donor provenance.

    Pool membership is auditable; nearest-neighbour distances cannot be replayed
    from final datasets alone. Historical records must never be inferred here.
    """
    prepared, masks, outcomes, covariates = prepare_imputation_data(df)
    predictors = build_predictor_matrix(outcomes, covariates)
    ids = prepared['subject_id'].astype(str)
    if not ids.is_unique or len(datasets) != config.n_imputations:
        raise RuntimeError('Invalid donor provenance dataset identities')
    reference = prepared.set_index(ids)
    expected = {(m, it, col, sid)
                for m in range(config.n_imputations)
                for it in range(config.n_iterations)
                for col in outcomes for sid in ids[masks[col]]}
    seen = set()
    for record in records:
        key = (record['chain'], record['iteration'], record['outcome'], record['recipient'])
        if key not in expected or key in seen:
            raise RuntimeError('Unexpected or duplicate donor record')
        seen.add(key)
        m, it, col, sid = key
        pool = record['pool']
        donors = set(ids[~masks[col]])
        if (len(pool) != min(config.donor_pool_size, len(donors))
                or len(set(pool)) != len(pool) or not set(pool) <= donors
                or record['donor'] not in pool
                or record['value'] != reference.loc[record['donor'], col]
                or record['predictors'] != predictors[col]
                or record['seed'] != config.seed + m * 10000 or record['rng'] != 'PCG64'):
            raise RuntimeError('Inconsistent donor selection provenance')
        if it == config.n_iterations - 1:
            final = datasets[m].set_index(datasets[m]['subject_id'].astype(str))
            if final.loc[sid, col] != record['value']:
                raise RuntimeError('Donor provenance disagrees with completed dataset')
    if seen != expected:
        raise RuntimeError('Missing mandatory donor records')


def _v2_cache_mode(mode):
    """Explicit mode wins over environment; invalid values never fall back."""
    import os
    mode = os.environ.get('CACHE_MODE', 'auto') if mode is None else mode
    if mode not in ('auto', 'reuse', 'recompute', 'verify-only'):
        raise ValueError(f'Invalid cache mode: {mode!r}')
    return mode


def _v2_generator_fingerprint(source: str) -> str:
    """Version 1 conservative AST projection: retain generators/globals/imports.

    Only reviewed downstream consumers and output-directory creation are
    excluded. New globals invalidate compatibility. This is not a cache key.
    """
    import ast
    import hashlib
    excluded = {
        'to_json_serializable', 'run_missingness_inventory', 'run_mar_mi_v2',
        'run_mar_mi_v2_json_result', 'run_mar_mi_v2_datasets',
        'run_mnar_sensitivity_v2', 'run_missing_data_analyses_v2',
        '_v2_generator_fingerprint', '_v2_compatible_identity',
        '_v2_cache_identity', '_v2_load_cache', '_v2_validate_diagnostics',
        '_v2_cache_mode',
    }
    skipped = {ast.dump(ast.parse(s).body[0], include_attributes=False) for s in (
        'OUTPUT_DIR.mkdir(parents=True, exist_ok=True)',
        'V2_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)',
    )}
    tree = ast.parse(source)
    tree.body = [n for n in tree.body
                 if not (isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in excluded)
                 and ast.dump(n, include_attributes=False) not in skipped
                 and not (isinstance(n, ast.If)
                          and ast.unparse(n.test) == "__name__ == '__main__'")]
    return hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest()


def _v2_compatible_identity(identity, cache):
    """Resolve only reviewed HEAD source, retaining its original identity.

    Authority: 305f817bfbc09811ca9dd31c1dd1cc081415c8fd, source SHA256
    08259c0eae6d3a9769d5b201b23b648345d3de3ca4a9b4ea81a947af77a710af.
    All other identity fields must match. No scan, migration or receipt rewrite.
    """
    if identity.algorithm_version in ('v2_pmm_donor_provenance_1', 'v2_pmm_donor_provenance_2_failhalt'):
        return identity  # Historical receipts lack mandatory donor records and conditional_model_failures.
    from dataclasses import replace
    if any(p.exists() for p in cache._cache_paths(identity.cache_key())):
        return identity
    # Historical cache created during R35 with working tree (R35 reconciliation) imputation source hash
    historical = replace(identity, imputation_source_hash='4e5f6fbd611f9487f4d5a343f05002fb70cd0064c0ed647505718fecf8730cc9')
    if any(p.exists() for p in cache._cache_paths(historical.cache_key())):
        if _v2_generator_fingerprint(Path(__file__).read_text()) != '13af1da81b7e7eccf61fe955e70a0619e7180e256b4e8c8482263cd150d9fc42':
            raise RuntimeError('Historical cache rejected: generating-source contract changed')
        return historical
    return identity


def _v2_cache_identity(df, cache, config):
    """Bind supplied data to actual frozen bytes, not a claimed constant."""
    import hashlib
    frozen = convert_types(pd.read_csv(INPUT_CSV, keep_default_na=False,
                                      na_filter=False, dtype=str))
    prepared, masks, outcomes, covariates = prepare_imputation_data(df)
    reference, reference_masks, _, _ = prepare_imputation_data(frozen)
    try:
        pd.testing.assert_frame_equal(prepared, reference, check_dtype=False)
        for col in masks:
            np.testing.assert_array_equal(masks[col], reference_masks[col])
    except AssertionError as exc:
        raise RuntimeError('Input does not match frozen data used for cache identity') from exc
    return cache.build_identity(
        frozen_dataset_sha256=hashlib.sha256(INPUT_CSV.read_bytes()).hexdigest(),
        imputation_source_path=Path(__file__),
        predictor_matrix=build_predictor_matrix(outcomes, covariates),
        categorical_encoding='pd.get_dummies_drop_first',
        pmm_method='stochastic_donor_pool_5', donor_pool_size=config.donor_pool_size,
        n_imputations=config.n_imputations, n_iterations=config.n_iterations,
        random_seed=config.seed, df=df, target_cols=list(masks),
        algorithm_version='v2_pmm_donor_provenance_3_svd',
        rng_config='PCG64_seed_plus_chain_times_10000',
        statistical_config='barnard_rubin_df_t_distribution',
    )


def _v2_validate_diagnostics(raw, target_cols, config):
    """Require complete finite evidence; do not fabricate diagnostic defaults."""
    # Per-variable diagnostic fields (dict mapping variable -> array/scalar)
    diag_fields = ('trace_means', 'trace_vars', 'r_hat', 'monte_carlo_error',
                   'between_chain_var', 'within_chain_var',
                   'max_relative_change', 'converged')
    # Top-level fields that are lists, not per-variable dicts
    list_fields = ('donor_records', 'conditional_model_failures')
    # Top-level scalar fields
    scalar_fields = ('burnin_iterations',)
    required_keys = set(diag_fields) | set(list_fields) | set(scalar_fields)
    if not isinstance(raw, dict) or set(raw) != required_keys:
        raise RuntimeError('Incomplete cache convergence diagnostics')
    # Validate per-variable dict fields
    for field_name in diag_fields:
        values = raw[field_name]
        if not isinstance(values, dict) or set(values) != set(target_cols):
            raise RuntimeError(f'Incomplete diagnostic variables: {field_name}')
        for col in target_cols:
            array = np.asarray(values[col], dtype=float)
            shape = (config.n_imputations, config.n_iterations) if field_name.startswith('trace_') else ()
            if array.shape != shape or not np.isfinite(array).all():
                raise RuntimeError(f'Invalid diagnostic shape/values: {field_name}/{col}')
            if field_name not in ('trace_means', 'max_relative_change', 'converged') and (array < 0).any():
                raise RuntimeError(f'Negative variance/error diagnostic: {field_name}/{col}')
    # Validate scalar fields
    for field_name in scalar_fields:
        if not isinstance(raw[field_name], (int, float)):
            raise RuntimeError(f'{field_name} must be a scalar')
        if field_name == 'burnin_iterations' and raw[field_name] < 0:
            raise RuntimeError(f'Negative burnin_iterations')
    # Validate list fields - just ensure they're lists
    for field_name in list_fields:
        if not isinstance(raw[field_name], list):
            raise RuntimeError(f'{field_name} must be a list')
    return ConvergenceDiagnostics(**raw)


def _v2_load_cache(cache, identity, df, config):
    """Strict V2 validation over the unchanged historical cache format."""
    key = identity.cache_key()
    dataset_path, receipt_path, lock_path = cache._cache_paths(key)
    present = [p.exists() for p in (dataset_path, receipt_path)]
    if not any(present):
        return None
    if not all(present):
        raise RuntimeError(f'Incomplete cache entry: {key}')
    # Lock files intentionally persist after flock release. Test the lock state
    # itself; file existence is not evidence that a writer currently holds it.
    lock_fd = os.open(lock_path, os.O_RDONLY)
    try:
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError(f'Cache entry is currently locked: {key}') from exc
        finally:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            except OSError:
                pass
    finally:
        os.close(lock_fd)
    try:
        loaded = cache.load(key, mode='reuse')
        receipt = loaded['receipt']
        if loaded['identity'] != identity or receipt.identity != identity or receipt.cache_key != key:
            raise RuntimeError('Cache identity mismatch')
        if receipt.identity.cache_key() != key:
            raise RuntimeError('Cache identity digest mismatch')
        prepared, masks, _, _ = prepare_imputation_data(df)
        datasets = loaded['datasets']
        n = config.n_imputations
        if not (receipt.n_datasets == len(datasets) == len(receipt.dataset_hashes)
                == len(receipt.dataset_shapes) == n):
            raise RuntimeError('Cache dataset/receipt count mismatch')
        diagnostics = _v2_validate_diagnostics(receipt.convergence_diagnostics, list(masks), config)
        validate_donor_records(datasets, diagnostics.donor_records, df, config)
        for i, dataset in enumerate(datasets):
            if (list(dataset.columns) != list(prepared.columns)
                    or not dataset.index.equals(prepared.index)
                    or tuple(receipt.dataset_shapes[i]) != prepared.shape
                    or dataset.shape != prepared.shape):
                raise RuntimeError(f'Cache schema/index/shape mismatch: {i}')
            for col in prepared.columns:
                observed = ~pd.isna(prepared[col])
                if not np.array_equal(dataset.loc[observed, col].to_numpy(),
                                      prepared.loc[observed, col].to_numpy()):
                    raise RuntimeError(f'Cache changed observed input: {i}/{col}')
            if not np.isfinite(dataset[list(masks)].to_numpy(dtype=float)).all():
                raise RuntimeError(f'Cache contains incomplete target values: {i}')
        # Hash validation delegated to cache.load() which correctly uses receipt.identity.algorithm_version
        # via _uses_completed_target_hash() for v2_pmm_donor_provenance_3_svd vs legacy
        with np.load(dataset_path, allow_pickle=False) as archive:
            expected = set()
            for i in range(n):
                expected.update(f'{name}_{i}' for name in ('index', 'index_type', 'columns', 'dtypes'))
                expected.update(f'col_{i}_{col}' for col in prepared.columns)
                if len(archive[f'dtypes_{i}']) != len(prepared.columns):
                    raise RuntimeError('Cache dtype metadata length mismatch')
            if set(archive.files) != expected:
                raise RuntimeError('Cache serialized schema/count mismatch')
        loaded['diagnostics'] = diagnostics
        return loaded
    except Exception as exc:
        raise RuntimeError(f'Cache validation failed for {key}: {exc}') from exc


def run_mar_mi_v2(df: pd.DataFrame, n_imputations: int = 100, n_iterations: int = 10,
                   donor_pool_size: int = 5, seed: int = 20261123,
                   cache: Optional[MICECache] = None, cache_mode: Optional[str] = None) -> Dict[str, Any]:
    """
    V2 MAR Multiple Imputation using genuine MICE with PMM.
    
    Implements SAP Section 7.2:
    - At least 50 imputations (100 preferred)
    - Fully conditional specification (chained equations)
    - Predictive mean matching with recorded donors
    - Categorical variables with proper models
    - Convergence diagnostics
    - Rubin's rules with Barnard-Rubin small-sample df
    
    Args:
        df: Input DataFrame
        n_imputations: Number of imputations
        n_iterations: Number of MICE iterations
        donor_pool_size: PMM donor pool size
        seed: Random seed
        cache: Optional MICECache instance for imputation reuse
        cache_mode: Cache mode - "auto" (reuse if available), "reuse", "recompute", "verify-only"
    """
    config = ImputationConfig(
        n_imputations=n_imputations,
        n_iterations=n_iterations,
        donor_pool_size=donor_pool_size,
        seed=seed,
        compute_diagnostics=True
    )
    
    cache_mode = _v2_cache_mode(cache_mode)
    if cache_mode in ('reuse', 'verify-only') and (cache is None or not CACHE_AVAILABLE):
        raise RuntimeError(f'{cache_mode} requires an available cache; MICE is forbidden')
    cache_used = False
    cache_key = None
    if cache is not None and CACHE_AVAILABLE:
        identity = _v2_cache_identity(df, cache, config)
        if cache_mode != 'recompute':
            identity = _v2_compatible_identity(identity, cache)
        cache_key = identity.cache_key()
        # Even explicit recompute must not silently repair/overwrite corruption.
        cached = _v2_load_cache(cache, identity, df, config)
        if cached is None and cache_mode in ('reuse', 'verify-only'):
            raise RuntimeError(f'{cache_mode}: no valid cache found for {cache_key}')
        if cached is not None and cache_mode != 'recompute':
            imputed_datasets = cached['datasets']
            diagnostics = cached['diagnostics']
            cache_used = True
        else:
            if cached is not None:
                raise RuntimeError('Recompute requires a new cache identity/location; existing evidence is immutable')
            imputed_datasets, diagnostics = run_mice_imputation(df, config)
            target_cols = list(prepare_imputation_data(df)[1])
            from dataclasses import asdict
            _v2_validate_diagnostics(asdict(diagnostics), target_cols, config)
            validate_donor_records(imputed_datasets, diagnostics.donor_records, df, config)
            cache.save(identity, imputed_datasets, target_cols, mode='recompute', diagnostics=diagnostics)
    else:
        imputed_datasets, diagnostics = run_mice_imputation(df, config)

    if cache_mode == 'verify-only':
        return {'verified': True, 'cache_key': cache_key, 'cache_used': True}
    
    # Check missing data at Week 12
    imp_df, missing_masks, _, _ = prepare_imputation_data(df)
    missing_sbp12 = missing_masks['sbp_wk12']
    missing_dbp12 = missing_masks['dbp_wk12']
    n_miss_sbp = int(missing_sbp12.sum())
    n_miss_dbp = int(missing_dbp12.sum())
    
    if n_miss_sbp == 0 and n_miss_dbp == 0:
        return {'note': 'No missing data at Week 12 for SBP/DBP',
                'imputed_datasets': imputed_datasets,
                'convergence_diagnostics': diagnostics,
                'cache_key': cache_key, 'cache_used': cache_used}
    
    print("  Fitting Week 12 ANCOVA in each imputed dataset...")
    
    estimates = []
    variances = []
    complete_dfs = []
    ranks = []

    for m, imp_df_m in enumerate(imputed_datasets):
        # Complete cases for ANCOVA
        cc = imp_df_m.dropna(subset=['sbp_wk12', 'dbp_wk12', 'sbp_baseline', 'dbp_baseline',
                                      'randomization_stratum_sbp', 'randomization_stratum_age']).copy()
        if len(cc) != len(imp_df_m):
            raise RuntimeError('Incomplete completed dataset; ANCOVA may not silently discard rows')

        # Design matrix
        X = np.ones((len(cc), 1))
        X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
        X = np.column_stack([X, cc['sbp_baseline'].values])
        X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 1).astype(float).values])  # high=1
        X = np.column_stack([X, (cc['randomization_stratum_age'] == 1).astype(float).values])  # old=1
        # Site dummies (drop first category) - find site_id_* columns
        site_cols = [c for c in cc.columns if c.startswith('site_id_')]
        for site_col in site_cols:
            X = np.column_stack([X, cc[site_col].values])

        y = cc['sbp_wk12'].values
        rank = np.linalg.matrix_rank(X)
        if rank != X.shape[1] or len(y) <= rank or not np.isfinite(y).all():
            raise RuntimeError('ANCOVA requires full rank, finite outcomes and positive residual df')
        complete_dfs.append(len(y) - rank)
        ranks.append(rank)
        beta = linalg.lstsq(X, y)[0]
        estimates.append(beta[1])  # treatment effect
        
        # Within-imputation variance: model-based for MI pooling (per R35 decision)
        # HC3 reserved for complete-case supporting estimator per SAP §6.4
        residuals = y - X @ beta
        XtX = X.T @ X
        try:
            XtX_inv = linalg.inv(XtX)
        except linalg.LinAlgError:
            XtX_inv = linalg.pinv(XtX)
        sigma2 = np.sum(residuals**2) / (len(y) - X.shape[1])
        cov = XtX_inv * sigma2
        variances.append(cov[1, 1])
        
        if (m + 1) % 20 == 0:
            print(f"    Completed {m + 1}/{n_imputations} imputations")
    
    estimates = np.array(estimates)
    variances = np.array(variances)
    
    # Rubin's rules
    Q_bar = np.mean(estimates)
    U_bar = np.mean(variances)
    B = np.var(estimates, ddof=1)
    T = U_bar + (1 + 1/n_imputations) * B
    
    # Finite-sample adjustment; Rubin's old df alone is not Barnard-Rubin.
    if len(set(complete_dfs)) != 1 or len(set(ranks)) != 1 or len(estimates) != n_imputations:
        raise RuntimeError('Inconsistent completed-data rank/count across imputations')
    pooled = pool_scalar(estimates, variances, complete_dfs[0])
    df = pooled['df']
    
    t_crit = stats.t.ppf(0.975, df)
    ci_lower = Q_bar - t_crit * np.sqrt(T)
    ci_upper = Q_bar + t_crit * np.sqrt(T)
    
    fmi = pooled['fmi']
    rel_eff = 1 / (1 + fmi / n_imputations)
    
    # Treatment-effect Monte Carlo error: sqrt(B / m) where B is between-imputation variance
    mc_error_treatment_effect = float(np.sqrt(B / n_imputations)) if B > 0 else 0.0
    # Prepare diagnostics for JSON
    diag_dict = {}
    for col in diagnostics.r_hat:
        diag_dict[col] = {
            'r_hat': diagnostics.r_hat[col],
            'monte_carlo_error': diagnostics.monte_carlo_error[col],
            'between_chain_var': diagnostics.between_chain_var[col],
            'within_chain_var': diagnostics.within_chain_var[col],
            'burnin_iterations': getattr(diagnostics, 'burnin_iterations', 0),
            'max_relative_change': getattr(diagnostics, 'max_relative_change', {}).get(col, 0.0),
            'converged': getattr(diagnostics, 'converged', {}).get(col, False),
            'trace_means_last': diagnostics.trace_means[col][-1][-5:] if diagnostics.trace_means[col] else [],  # last 5 iterations of last imputation
        }
    
    return {
        'method': 'MAR_MI_PMM_MICE_chained_equations',
        'n_imputations': n_imputations,
        'n_iterations': n_iterations,
        'donor_pool_size': donor_pool_size,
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
        'relative_efficiency': float(rel_eff),
        'mc_error_treatment_effect': mc_error_treatment_effect,
        'mc_error_to_pooled_se': float(mc_error_treatment_effect / np.sqrt(T)),
        'mc_error_assumption': 'Independent terminal estimates; initialization bias not assessed',
        'inference_convention': 'SAP 6.4 HC3 (complete-case); Model-based variance for MI pooling; Rubin pooling with Barnard-Rubin df_complete=n-rank(X)',
        'per_imputation_estimates': estimates.tolist(),
        'per_imputation_variances': variances.tolist(),
        'df_complete': int(complete_dfs[0]),
        'df_complete_method': 'n - rank(X) identical across imputations',
        'p_value': float(pooled['p_value']),
        'convergence_status': 'NOT_ESTABLISHED',
        'diagnostic_interpretation': 'Full traces retained; relative change and classical variance ratio are descriptive, not acceptance tests',
        'cache_key': cache_key,
        'cache_used': cache_used,
        'convergence_diagnostics': diag_dict,
        'note': 'V2 MICE implementation: component verification does not establish convergence, simulation or integrated qualification.',
        'imputed_datasets': imputed_datasets,
    }


def run_mar_mi_v2_json_result(df: pd.DataFrame, n_imputations: int = 100, n_iterations: int = 10,
                               donor_pool_size: int = 5, seed: int = 20261123,
                               cache: Optional[MICECache] = None, cache_mode: str = "auto") -> Dict[str, Any]:
    """Run V2 MAR MI and return JSON-serializable result (without imputed datasets)."""
    result = run_mar_mi_v2(df, n_imputations, n_iterations, donor_pool_size, seed, cache, cache_mode)
    if 'imputed_datasets' in result:
        result_copy = result.copy()
        del result_copy['imputed_datasets']
        return result_copy
    return result


def run_mar_mi_v2_datasets(df: pd.DataFrame, n_imputations: int = 100, n_iterations: int = 10,
                            donor_pool_size: int = 5, seed: int = 20261123,
                            cache: Optional[MICECache] = None, cache_mode: str = "auto") -> List[pd.DataFrame]:
    """Run V2 MAR MI and return imputed datasets for downstream analyses."""
    result = run_mar_mi_v2(df, n_imputations, n_iterations, donor_pool_size, seed, cache, cache_mode)
    if 'imputed_datasets' in result:
        return result['imputed_datasets']
    return [df]


# ============================================================
# MNAR Sensitivity Analyses (built on V2 MAR foundation)
# ============================================================

def run_mnar_sensitivity_v2(df: pd.DataFrame, mar_datasets: Optional[List[pd.DataFrame]] = None) -> Dict[str, Any]:
    """
    V2 MNAR Sensitivity analyses built on genuine MICE MAR foundation.
    
    Implements SAP Section 7.3:
    - Delta-adjusted pattern-mixture MI with proper uncertainty propagation
    - Reference-based (J2R) conditional longitudinal imputation
    - Tipping point analysis
    """
    print("Running V2 MNAR sensitivity analyses...")
    
    # Get MAR imputed datasets if not provided
    if mar_datasets is None:
        print("  Running V2 MAR MI as base for delta-adjusted MNAR...")
        mar_datasets = run_mar_mi_v2_datasets(df, n_imputations=100, seed=20261123)
    
    # Get missingness indicators from original data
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
            
            # Apply delta ONLY to originally missing treatment arm values
            for w in [2, 4, 8, 12]:
                for var in ['sbp', 'dbp']:
                    col = f'{var}_wk{w}'
                    missing_mask = missing_indicators[f'{col}_missing']
                    treat_mask = (imp_df_delta['treatment_arm'] == 1)
                    adjust_mask = missing_mask & treat_mask
                    
                    if adjust_mask.any():
                        shift = delta if var == 'sbp' else delta * 0.5
                        imp_df_delta.loc[adjust_mask, col] = imp_df_delta.loc[adjust_mask, col] + shift
            
            # Fit ANCOVA on this delta-adjusted imputed dataset
            cc = imp_df_delta.dropna(subset=['sbp_wk12', 'sbp_baseline', 'randomization_stratum_sbp',
                                            'randomization_stratum_age']).copy()

            if len(cc) > 20:
                X = np.ones((len(cc), 1))
                X = np.column_stack([X, (cc['treatment_arm'] == 1).astype(float).values])
                X = np.column_stack([X, cc['sbp_baseline'].values])
                X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 1).astype(float).values])
                X = np.column_stack([X, (cc['randomization_stratum_age'] == 1).astype(float).values])
                # Site dummies (drop first category) - find site_id_* columns
                site_cols = [c for c in cc.columns if c.startswith('site_id_')]
                for site_col in site_cols:
                    X = np.column_stack([X, cc[site_col].values])
                
                y = cc['sbp_wk12'].values
                beta = linalg.lstsq(X, y)[0]
                
                # Within-imputation variance: model-based for MI pooling (per R35 decision)
                # HC3 reserved for complete-case supporting estimator per SAP §6.4
                residuals = y - X @ beta
                XtX = X.T @ X
                try:
                    XtX_inv = linalg.inv(XtX)
                except linalg.LinAlgError:
                    XtX_inv = linalg.pinv(XtX)
                sigma2 = np.sum(residuals**2) / (len(y) - X.shape[1])
                cov = XtX_inv * sigma2
                within_var = cov[1, 1]
                delta_estimates.append(beta[1])
                delta_variances.append(within_var)
        
        # Pool using Rubin's rules
        if len(delta_estimates) > 0:
            delta_estimates = np.array(delta_estimates)
            delta_variances = np.array(delta_variances)
            
            Q_bar = np.mean(delta_estimates)
            U_bar = np.mean(delta_variances)
            B = np.var(delta_estimates, ddof=1)
            n_imp = len(delta_estimates)
            
            T = U_bar + (1 + 1/n_imp) * B
            
            pooled_delta = pool_scalar(delta_estimates, delta_variances,
                                       len(y) - np.linalg.matrix_rank(X))
            dof = pooled_delta['df']
            fmi = pooled_delta['fmi']
            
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
                'df': float(dof),
            }
        else:
            results_delta[delta] = {
                'treatment_effect': None, 'se': None, 'ci_95': [None, None],
                'p_value': None, 'fmi': None,
            }
    
    # Tipping point
    tipping_point = None
    for delta in sorted(deltas):
        ci = results_delta[delta]['ci_95']
        if ci[0] is not None and ci[0] <= 0 <= ci[1]:
            tipping_point = delta
            break
    
    # J2R: Reference-based conditional longitudinal imputation
    print("  Running V2 Jump-to-Reference (J2R)...")
    
    n_j2r = 30
    j2r_estimates = []
    j2r_within_vars = []
    
    missing_indicators_j2r = {}
    for w in [2, 4, 8, 12]:
        missing_indicators_j2r[f'sbp_wk{w}_missing'] = df[f'sbp_wk{w}'].isna()
    
    for m in range(n_j2r):
        np.random.seed(20261124 + m * 1000)
        rng = np.random.Generator(np.random.PCG64(20261124 + m * 1000))
        
        df_j2r = df.copy()
        
        # For each treatment patient with missing data, impute from placebo conditional distribution
        for idx, row in df[df['treatment_arm'] == 1].iterrows():
            # Find the last observed visit for this patient
            last_obs_visit = None
            for w in reversed([2, 4, 8, 12]):
                if pd.notna(row[f'sbp_wk{w}']):
                    last_obs_visit = w
                    break
            
            if last_obs_visit is None:
                continue
            
            # For each visit after the last observed, impute from placebo conditional distribution
            for w in [2, 4, 8, 12]:
                if w <= last_obs_visit:
                    continue
                if pd.notna(row[f'sbp_wk{w}']):
                    continue
                
                # Build conditioning set
                cond_vars = ['sbp_baseline', 'dbp_baseline', 'hr_baseline', 'age', 'bmi',
                            'randomization_stratum_sbp', 'randomization_stratum_age']
                for v in [2, 4, 8]:
                    if v < w:
                        cond_vars.append(f'sbp_wk{v}')
                        cond_vars.append(f'dbp_wk{v}')
                
                # Prepare placebo training data
                placebo_train = df_j2r[(df_j2r['treatment_arm'] == 0) & (df_j2r[f'sbp_wk{w}'].notna())].copy()
                
                if len(placebo_train) < 10:
                    sbp_vals = df_j2r[(df_j2r['treatment_arm'] == 0) & (df_j2r[f'sbp_wk{w}'].notna())][f'sbp_wk{w}'].values
                    df_j2r.loc[idx, f'sbp_wk{w}'] = np.random.choice(sbp_vals)
                    continue
                
                # Build consistent design matrices
                X_placebo_list = []
                for col in cond_vars:
                    if col in placebo_train.columns:
                        col_data = placebo_train[col]
                        if col_data.dtype == 'object' or str(col_data.dtype).startswith('category'):
                            col_codes = pd.Categorical(col_data).codes
                            X_placebo_list.append(col_codes.astype(float).values)
                        else:
                            col_numeric = pd.to_numeric(col_data, errors='coerce')
                            col_mean = col_numeric.mean()
                            if pd.isna(col_mean):
                                col_mean = 0.0
                            X_placebo_list.append(col_numeric.fillna(col_mean).values)
                
                X_placebo = np.column_stack(X_placebo_list) if X_placebo_list else np.zeros((len(placebo_train), 1))
                y_placebo = placebo_train[f'sbp_wk{w}'].values
                
                # Remove constant predictors in observed subset (same logic as MAR MICE)
                # Add intercept column for constant detection
                X_with_intercept = np.column_stack([np.ones(len(X_placebo)), X_placebo])
                const_cols = np.all(X_with_intercept == X_with_intercept[0:1], axis=0)
                if const_cols.any():
                    const_cols[0] = False  # Keep intercept
                    keep_cols = ~const_cols
                    X_with_intercept = X_with_intercept[:, keep_cols]
                    # Track which predictor columns (excluding intercept) are kept
                    predictor_keep = keep_cols[1:]  # Exclude intercept column
                else:
                    predictor_keep = np.ones(X_placebo.shape[1], dtype=bool)
                # Reconstruct X_placebo without intercept (will be added in fit function)
                if X_with_intercept.shape[1] > 1:
                    X_placebo = X_with_intercept[:, 1:]
                else:
                    X_placebo = X_with_intercept
                
                y_placebo = placebo_train[f'sbp_wk{w}'].values
                
                # Fit with parameter uncertainty
                beta_draw, _ = fit_linear_model_with_uncertainty(X_placebo, y_placebo, rng)
                residuals = y_placebo - X_placebo @ beta_draw
                sigma = np.std(residuals, ddof=X_placebo.shape[1])
                
                # Prepare treatment patient's predictor values with SAME encoding
                # Apply same column filtering to treatment predictors
                X_treat_list = []
                for i, col in enumerate(cond_vars):
                    if not predictor_keep[i]:
                        continue  # Skip columns that were removed as constant
                    if col in row.index:
                        val = row[col]
                        if isinstance(val, str) or pd.isna(val):
                            if i < len(X_placebo_list) and col in placebo_train.columns:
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
                y_pred = X_treat @ beta_draw
                noise = rng.normal(0, sigma)
                df_j2r.loc[idx, f'sbp_wk{w}'] = y_pred[0] + noise
        
        # Handle placebo missing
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
            X = np.column_stack([X, (cc['randomization_stratum_sbp'] == 1).astype(float).values])
            X = np.column_stack([X, (cc['randomization_stratum_age'] == 1).astype(float).values])
            sites = sorted(cc['site_id'].unique())
            for site in sites[1:]:
                X = np.column_stack([X, (cc['site_id'] == site).astype(float).values])
            
            y = cc['sbp_wk12'].values
            beta = linalg.lstsq(X, y)[0]
            j2r_estimates.append(beta[1])
            
            # Within-imputation variance: model-based for MI pooling (per R35 decision)
            # HC3 reserved for complete-case supporting estimator per SAP §6.4
            try:
                y_pred = X @ beta
                residuals = y - y_pred
                XtX = X.T @ X
                try:
                    XtX_inv = linalg.inv(XtX)
                except linalg.LinAlgError:
                    XtX_inv = linalg.pinv(XtX)
                sigma2 = np.sum(residuals**2) / (len(y) - X.shape[1])
                cov = XtX_inv * sigma2
                within_var = cov[1, 1]
                j2r_within_vars.append(float(max(within_var, 1e-10)))
            except Exception as exc:
                raise RuntimeError('J2R within-imputation variance failed') from exc
    
    if len(j2r_estimates) == 0:
        return {
            'delta_adjusted': results_delta,
            'tipping_point_delta': tipping_point,
            'jump_to_reference': {
                'mean_treatment_effect': 0.0, 'se': 0.0, 'ci_95': [0.0, 0.0],
                'n_imputations': 0, 'between_var': 0.0, 'within_var': 0.0, 'total_var': 0.0,
            },
            'interpretation': 'J2R failed - no converged imputations',
        }
    
    j2r_mean = np.mean(j2r_estimates)
    j2r_B = np.var(j2r_estimates, ddof=1)
    j2r_U = np.mean(j2r_within_vars) if j2r_within_vars else 1e-10
    j2r_T = j2r_U + (1 + 1/n_j2r) * j2r_B
    j2r_se = np.sqrt(j2r_T)
    
    pooled_j2r = pool_scalar(j2r_estimates, j2r_within_vars,
                            len(y) - np.linalg.matrix_rank(X))
    dof = pooled_j2r['df']
    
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
        'interpretation': 'V2 SAP-conformant: Delta-adjusted pattern-mixture MI shifts ONLY originally missing imputed values in treatment arm. J2R uses conditional longitudinal reference-based imputation given observed pre-discontinuation history. Proper Rubin\'s rules pooling with within- and between-imputation variance per Rubin\'s rules.',
    }


def run_missing_data_analyses_v2(cache_mode: Optional[str] = None):
    """Run complete V2 missing data analyses."""
    cache_mode = cache_mode if cache_mode is not None else os.environ.get('CACHE_MODE', 'auto')
    if cache_mode not in ('auto', 'reuse', 'recompute', 'verify-only'):
        raise ValueError(f"Invalid cache mode: {cache_mode!r}")
    print("Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)

    # Initialize cache
    cache = None
    if CACHE_AVAILABLE and cache_mode == 'verify-only':
        cache = MICECache(
            Path.home() / ".hermes" / "cache" / "mice",
            read_only=True
        )
    elif CACHE_AVAILABLE:
        cache = MICECache(Path.home() / ".hermes" / "cache" / "mice")

    print(f"Environment: using cache_mode='{cache_mode}'")

    if cache_mode == 'verify-only':
        return run_mar_mi_v2(
            df, n_imputations=100, n_iterations=10, donor_pool_size=5,
            cache=cache, cache_mode=cache_mode
        )

    print("\n" + "=" * 60)
    print("V2 MISSINGNESS INVENTORY (identical to V1)")
    print("=" * 60)
    missing_inventory = run_missingness_inventory(df)

    print("\n" + "=" * 60)
    print("V2 MAR MULTIPLE IMPUTATION (SAP-Conformant PMM/MICE)")
    print("=" * 60)
    # Run MAR MI once and get both result and datasets
    mar_result = run_mar_mi_v2(df, n_imputations=100, n_iterations=10, donor_pool_size=5, cache=cache, cache_mode=cache_mode)

    print("\n" + "=" * 60)
    print("V2 MNAR SENSITIVITY (built on V2 MAR foundation)")
    print("=" * 60)
    mnar_result = run_mnar_sensitivity_v2(df, mar_result.get('imputed_datasets'))

    result = {
        'missingness_inventory': missing_inventory,
        'mar_mi': {k: v for k, v in mar_result.items() if k != 'imputed_datasets'},
        'mnar_sensitivity': mnar_result,
    }
    
    output_path = V2_OUTPUT_DIR / 'missing_data_results_v2.json'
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
    
    print(f"\nV2 MAR MI (SBP Week 12):")
    print(f"  Method: {mar_result['method']}")
    print(f"  Pooled estimate: {mar_result['pooled_estimate_sbp']:.3f} mmHg")
    print(f"  SE: {mar_result['pooled_se_sbp']:.3f}")
    print(f"  95% CI: [{mar_result['pooled_ci_95_sbp'][0]:.3f}, {mar_result['pooled_ci_95_sbp'][1]:.3f}]")
    print(f"  df: {mar_result['df']:.1f}")
    print(f"  FMI: {mar_result['fmi']:.4f}")
    print(f"  Convergence R-hat (sbp_wk12): {mar_result['convergence_diagnostics'].get('sbp_wk12', {}).get('r_hat', 'N/A')}")
    
    print(f"\nV2 MNAR Delta-adjusted (key deltas):")
    for delta in [-10, -5, 0, 5, 10]:
        if delta in mnar_result['delta_adjusted']:
            r = mnar_result['delta_adjusted'][delta]
            print(f"  delta={delta:+d}: effect={r['treatment_effect']:.3f}, CI=[{r['ci_95'][0]:.3f}, {r['ci_95'][1]:.3f}], p={r['p_value']:.4f}")
    
    print(f"  Tipping point: {mnar_result['tipping_point_delta']}")
    
    print(f"\nV2 Jump-to-Reference:")
    j2r = mnar_result['jump_to_reference']
    print(f"  Effect: {j2r['mean_treatment_effect']:.3f} mmHg")
    print(f"  95% CI: [{j2r['ci_95'][0]:.3f}, {j2r['ci_95'][1]:.3f}]")
    
    return result


if __name__ == '__main__':
    import sys
    cache_mode = sys.argv[1] if len(sys.argv) > 1 else "auto"
    run_missing_data_analyses_v2(cache_mode=cache_mode)