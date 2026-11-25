#!/usr/bin/env python3
"""
Full Simulation-based Operating Characteristic Validation for VASOTONIN MMRM
Runs ≥1000 replicates for Type I error and coverage, ≥500 for power, per SAP Section 11.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats, linalg
import json
from pathlib import Path
import sys
import warnings
warnings.filterwarnings('ignore')

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.mmrm.primary import MMRMModel, prepare_long_data, build_design_matrix, VISITS
from ingest_validate.validate import load_data, convert_types

# Pre-load data structures once
df_raw = load_data()
df = convert_types(df_raw)
long_df_real = prepare_long_data(df)

# True covariance from primary analysis (from primary MMRM output)
TRUE_SIGMA = np.array([
    [62.80, 41.95, 33.33, 26.45],
    [41.95, 59.97, 41.70, 29.58],
    [33.33, 41.70, 64.21, 45.31],
    [26.45, 29.58, 45.31, 61.16]
])

# Pre-compute subject visit patterns
SUBJECT_VISIT_PATTERNS = {}
for i in range(272):
    subj_long = long_df_real[long_df_real['subject_id'] == f'VST-{i+1:04d}']
    if len(subj_long) == 0:
        v_indices = np.array([0, 1, 2, 3])
        stratum_sbp = 'low'
        stratum_age = 'young'
        site_id = f'SITE-{(i % 12) + 1:02d}'
    else:
        v_indices = subj_long['visit_num'].values
        stratum_sbp = subj_long['stratum_sbp'].iloc[0]
        stratum_age = subj_long['stratum_age'].iloc[0]
        site_id = subj_long['site_id'].iloc[0]
    SUBJECT_VISIT_PATTERNS[i] = {
        'v_indices': v_indices,
        'stratum_sbp': stratum_sbp,
        'stratum_age': stratum_age,
        'site_id': site_id
    }

def simulate_dataset(seed: int, treatment_effect: float = 0.0) -> pd.DataFrame:
    """Generate a dataset with given treatment effect"""
    np.random.seed(seed)

    subjects = []
    for i in range(272):
        treatment = 1 if i < 136 else 0
        pattern = SUBJECT_VISIT_PATTERNS[i]
        v_indices = pattern['v_indices']

        if len(v_indices) > 0:
            Sigma_subj = TRUE_SIGMA[np.ix_(v_indices, v_indices)]
            y = np.random.multivariate_normal(np.zeros(len(v_indices)), Sigma_subj)
            # Add treatment effect at week 12 (last visit) for treatment group
            if treatment == 1 and len(y) > 0:
                y[-1] += treatment_effect
        else:
            y = np.array([])

        for j, v_idx in enumerate(v_indices):
            w = VISITS[v_idx]
            subjects.append({
                'subject_id': f'VST-{i+1:04d}',
                'treatment': treatment,
                'visit': w,
                'visit_num': v_idx,
                'sbp': y[j] + 140,
                'sbp_baseline_centered': 0,
                'stratum_sbp': pattern['stratum_sbp'],
                'stratum_age': pattern['stratum_age'],
                'site_id': pattern['site_id'],
            })

    return pd.DataFrame(subjects)

def run_mmrM_on_simulated(long_df: pd.DataFrame) -> dict:
    """Run MMRM on simulated data and return results"""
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
            'reject_null': p_val < 0.05
        }
    except Exception as e:
        return {'converged': False, 'error': str(e)}

def run_type1_error_simulation(n_replicates: int = 1000) -> dict:
    """Run Type I error simulation under null hypothesis"""
    print(f"Running Type I error simulation with {n_replicates} replicates...")

    rejections = 0
    converged = 0
    estimates = []
    ses = []

    for i in range(n_replicates):
        if (i + 1) % 100 == 0:
            print(f"  Completed {i + 1}/{n_replicates} replicates")

        long_df = simulate_dataset(seed=10000 + i, treatment_effect=0.0)
        result = run_mmrM_on_simulated(long_df)

        if result.get('converged', False):
            converged += 1
            estimates.append(result['estimate'])
            ses.append(result['se'])
            if result['reject_null']:
                rejections += 1

    type1_error = rejections / converged if converged > 0 else 0

    return {
        'n_replicates': n_replicates,
        'converged': converged,
        'convergence_rate': converged / n_replicates,
        'rejections': rejections,
        'type1_error': type1_error,
        'mean_estimate': np.mean(estimates) if estimates else 0,
        'mean_se': np.mean(ses) if ses else 0,
        'empirical_se': np.std(estimates, ddof=1) if len(estimates) > 1 else 0
    }

def run_coverage_simulation(n_replicates: int = 1000) -> dict:
    """Run coverage probability simulation under null"""
    print(f"Running coverage simulation with {n_replicates} replicates...")

    covered = 0
    converged = 0

    for i in range(n_replicates):
        if (i + 1) % 100 == 0:
            print(f"  Completed {i + 1}/{n_replicates} replicates")

        long_df = simulate_dataset(seed=20000 + i, treatment_effect=0.0)
        result = run_mmrM_on_simulated(long_df)

        if result.get('converged', False):
            converged += 1
            ci = result['ci_95']
            if ci[0] <= 0 <= ci[1]:
                covered += 1

    coverage = covered / converged if converged > 0 else 0

    return {
        'n_replicates': n_replicates,
        'converged': converged,
        'convergence_rate': converged / n_replicates,
        'covered': covered,
        'coverage_probability': coverage
    }

def run_power_simulation(n_replicates: int = 500, true_effect: float = -3.39) -> dict:
    """Run power simulation under alternative hypothesis"""
    print(f"Running power simulation with {n_replicates} replicates (true effect = {true_effect})...")

    rejections = 0
    converged = 0

    for i in range(n_replicates):
        if (i + 1) % 100 == 0:
            print(f"  Completed {i + 1}/{n_replicates} replicates")

        long_df = simulate_dataset(seed=30000 + i, treatment_effect=true_effect)
        result = run_mmrM_on_simulated(long_df)

        if result.get('converged', False):
            converged += 1
            if result['reject_null']:
                rejections += 1

    power = rejections / converged if converged > 0 else 0

    return {
        'n_replicates': n_replicates,
        'true_effect': true_effect,
        'converged': converged,
        'convergence_rate': converged / n_replicates,
        'rejections': rejections,
        'power': power
    }

def main():
    repo_root = Path("/home/mobaradez/vasotonin-analysis")
    output_dir = repo_root / "results" / "simulation"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("="*60)
    print("FULL SIMULATION-BASED OPERATING CHARACTERISTIC VALIDATION")
    print("="*60)
    print("Per SAP Section 11: ≥1000 null replicates, ≥1000 coverage replicates, ≥500 power replicates")

    # Run all simulations with full replicates per SAP Section 11
    print("\n1. Type I Error Simulation (1000 replicates)")
    type1_result = run_type1_error_simulation(1000)

    print("\n2. Coverage Probability Simulation (1000 replicates)")
    coverage_result = run_coverage_simulation(1000)

    print("\n3. Power Simulation (500 replicates)")
    power_result = run_power_simulation(500, true_effect=-3.39)

    # Evaluate against targets (one-sided for power and convergence)
    print("\n" + "="*60)
    print("SIMULATION QUALIFICATION RESULTS")
    print("="*60)

    targets = {
        'type1_error': {'target': 0.05, 'tolerance': 0.015, 'observed': type1_result['type1_error']},
        'coverage': {'target': 0.95, 'tolerance': 0.025, 'observed': coverage_result['coverage_probability']},
        'power': {'target': 0.80, 'tolerance': 0.05, 'observed': power_result['power']},  # one-sided: power >= target - tolerance
        'convergence': {'target': 0.95, 'tolerance': 0.05, 'observed': type1_result['convergence_rate']},  # one-sided: convergence >= target - tolerance
    }

    all_passed = True
    for name, target in targets.items():
        obs = target['observed']
        tgt = target['target']
        tol = target['tolerance']
        
        # For power and convergence, use one-sided tolerance (exceeding target is GOOD)
        if name in ['power', 'convergence']:
            passed = obs >= (tgt - tol)
        else:
            passed = abs(obs - tgt) <= tol
        
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: observed={obs:.4f}, target={tgt:.2f}±{tol:.2f} (one-sided={'yes' if name in ['power','convergence'] else 'no'}) -> {status}")
        if not passed:
            all_passed = False

    # Save results
    from datetime import datetime, timezone
    results = {
        'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        'type1_error': type1_result,
        'coverage': coverage_result,
        'power': power_result,
        'qualification': {
            'all_passed': all_passed,
            'targets': targets
        }
    }

    output_dir = Path("/home/mobaradez/vasotonin-analysis/results/simulation")
    output_dir.mkdir(parents=True, exist_ok=True)

    with open(output_dir / "simulation_qualification_full.json", 'w') as f:
        json.dump(results, f, indent=2, default=str)

    print(f"\nResults saved to: {output_dir / 'simulation_qualification_full.json'}")
    print(f"\nOVERALL: {'PASS' if all_passed else 'FAIL'}")

    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)