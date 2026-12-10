#!/usr/bin/env python3
"""
Simulation-based Operating Characteristic Validation for VASOTONIN MMRM
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats, linalg, optimize
import json
from pathlib import Path
import sys
import warnings


sys.path.insert(0, str(Path(__file__).parent.parent))

from src.mmrm.primary import MMRMModel, prepare_long_data, build_design_matrix, VISITS
from ingest_validate.validate import load_data, convert_types

def simulate_null_dataset(seed: int, n_subjects: int = 272) -> pd.DataFrame:
    """Generate a null dataset (no treatment effect) using the real covariance structure"""
    np.random.seed(seed)

    # Use the covariance from the primary model
    Sigma = np.array([
        [62.80, 41.95, 33.33, 26.45],
        [41.95, 59.97, 41.70, 29.58],
        [33.33, 41.70, 64.21, 45.31],
        [26.45, 29.58, 45.31, 61.16]
    ])

    # Load real data structure
    df_raw = load_data()
    df = convert_types(df_raw)
    long_df_real = prepare_long_data(df)

    subjects = []
    for i in range(n_subjects):
        treatment = 1 if i < 136 else 0
        # Get visit pattern from real data
        subj_long = long_df_real[long_df_real['subject_id'] == f'VST-{i+1:04d}']
        if len(subj_long) == 0:
            # Generate full visit pattern
            v_indices = np.array([0, 1, 2, 3])
        else:
            v_indices = subj_long['visit_num'].values

        # Generate correlated outcomes for this subject's visits
        if len(v_indices) > 0:
            Sigma_subj = Sigma[np.ix_(v_indices, v_indices)]
            y = np.random.multivariate_normal(np.zeros(len(v_indices)), Sigma_subj)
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
                'sbp_baseline_centered': subj_long['sbp_baseline_centered'].iloc[0] if len(subj_long) else 0.0,
                'stratum_sbp': subj_long['stratum_sbp'].iloc[0] if len(subj_long) > 0 else 'low',
                'stratum_age': subj_long['stratum_age'].iloc[0] if len(subj_long) > 0 else 'young',
                'site_id': subj_long['site_id'].iloc[0] if len(subj_long) > 0 else f'SITE-{(i % 12) + 1:02d}',
            })

    return pd.DataFrame(subjects)

def run_mmrM_on_simulated(long_df: pd.DataFrame) -> Dict[str, Any]:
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

def run_type1_error_simulation(n_replicates: int = 1000) -> Dict[str, Any]:
    """Run Type I error simulation under null hypothesis"""
    print(f"Running Type I error simulation with {n_replicates} replicates...")

    rejections = 0
    converged = 0
    estimates = []
    ses = []

    for i in range(n_replicates):
        if (i + 1) % 100 == 0:
            print(f"  Completed {i + 1}/{n_replicates} replicates")

        long_df = simulate_null_dataset(seed=10000 + i)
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

def run_coverage_simulation(n_replicates: int = 1000) -> Dict[str, Any]:
    """Run coverage probability simulation under null"""
    print(f"Running coverage simulation with {n_replicates} replicates...")

    covered = 0
    converged = 0

    for i in range(n_replicates):
        if (i + 1) % 100 == 0:
            print(f"  Completed {i + 1}/{n_replicates} replicates")

        long_df = simulate_null_dataset(seed=20000 + i)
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

def run_power_simulation(n_replicates: int = 500, true_effect: float = -3.39) -> Dict[str, Any]:
    """Run power simulation under alternative hypothesis"""
    print(f"Running power simulation with {n_replicates} replicates (true effect = {true_effect})...")

    rejections = 0
    converged = 0

    for i in range(n_replicates):
        if (i + 1) % 50 == 0:
            print(f"  Completed {i + 1}/{n_replicates} replicates")

        # Generate data with true treatment effect
        np.random.seed(30000 + i)

        # Use real covariance
        Sigma = np.array([
            [62.80, 41.95, 33.33, 26.45],
            [41.95, 59.97, 41.70, 29.58],
            [33.33, 41.70, 64.21, 45.31],
            [26.45, 29.58, 45.31, 61.16]
        ])

        # Load real data structure
        df_raw = load_data()
        df = convert_types(df_raw)
        long_df_real = prepare_long_data(df)

        subjects = []
        for j in range(272):
            treatment = 1 if j < 136 else 0
            subj_long = long_df_real[long_df_real['subject_id'] == f'VST-{j+1:04d}']
            if len(subj_long) == 0:
                v_indices = np.array([0, 1, 2, 3])
            else:
                v_indices = subj_long['visit_num'].values

            if len(v_indices) > 0:
                Sigma_subj = Sigma[np.ix_(v_indices, v_indices)]
                y = np.random.multivariate_normal(np.zeros(len(v_indices)), Sigma_subj)
                # Week 12 may be absent: never shift an earlier observed visit.
                if treatment == 1:
                    y[np.asarray(v_indices) == VISITS.index(12)] += true_effect
            else:
                y = np.array([])

            for k, v_idx in enumerate(v_indices):
                w = VISITS[v_idx]
                subjects.append({
                    'subject_id': f'VST-{j+1:04d}',
                    'treatment': treatment,
                    'visit': w,
                    'visit_num': v_idx,
                    'sbp': y[k] + 140,
                    'sbp_baseline_centered': subj_long['sbp_baseline_centered'].iloc[0] if len(subj_long) else 0.0,
                    'stratum_sbp': subj_long['stratum_sbp'].iloc[0] if len(subj_long) > 0 else 'low',
                    'stratum_age': subj_long['stratum_age'].iloc[0] if len(subj_long) > 0 else 'young',
                    'site_id': subj_long['site_id'].iloc[0] if len(subj_long) > 0 else f'SITE-{(j % 12) + 1:02d}',
                })

        long_df = pd.DataFrame(subjects)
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

def run_convergence_simulation(n_replicates: int = 200) -> Dict[str, Any]:
    """Run convergence rate simulation"""
    print(f"Running convergence simulation with {n_replicates} replicates...")

    converged = 0

    for i in range(n_replicates):
        if (i + 1) % 20 == 0:
            print(f"  Completed {i + 1}/{n_replicates} replicates")

        long_df = simulate_null_dataset(seed=40000 + i)
        result = run_mmrM_on_simulated(long_df)

        if result.get('converged', False):
            converged += 1

    return {
        'n_replicates': n_replicates,
        'converged': converged,
        'convergence_rate': converged / n_replicates
    }

def main():
    repo_root = Path(__file__).parent.parent
    output_dir = repo_root / "results" / "simulation"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("="*60)
    print("SIMULATION-BASED OPERATING CHARACTERISTIC VALIDATION")
    print("="*60)

    # Run all simulations
    print("\n1. Type I Error Simulation")
    type1_result = run_type1_error_simulation(1000)

    print("\n2. Coverage Probability Simulation")
    coverage_result = run_coverage_simulation(1000)

    print("\n3. Power Simulation")
    power_result = run_power_simulation(500, true_effect=-3.39)

    print("\n4. Convergence Rate Simulation")
    convergence_result = run_convergence_simulation(200)

    # Evaluate against targets
    print("\n" + "="*60)
    print("SIMULATION QUALIFICATION RESULTS")
    print("="*60)

    targets = {
        'type1_error': {'target': 0.05, 'tolerance': 0.01, 'observed': type1_result['type1_error']},
        'coverage': {'target': 0.95, 'tolerance': 0.02, 'observed': coverage_result['coverage_probability']},
        'power': {'target': 0.80, 'tolerance': 0.05, 'observed': power_result['power']},
        'convergence': {'target': 0.95, 'tolerance': 0.05, 'observed': convergence_result['convergence_rate']}
    }

    all_passed = True
    for name, target in targets.items():
        obs = target['observed']
        tgt = target['target']
        tol = target['tolerance']
        passed = abs(obs - tgt) <= tol
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: observed={obs:.4f}, target={tgt:.2f}±{tol:.2f} -> {status}")
        if not passed:
            all_passed = False

    # Save results
    output_dir = Path(__file__).parent.parent / "results" / "simulation"
    output_dir.mkdir(parents=True, exist_ok=True)

    results = {
        'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        'type1_error': type1_result,
        'coverage': coverage_result,
        'power': power_result,
        'convergence': convergence_result,
        'qualification': {
            'all_passed': all_passed,
            'targets': targets
        }
    }

    with open(output_dir / "simulation_qualification.json", 'w') as f:
        json.dump(results, f, indent=2, default=str)

    print(f"\nResults saved to: {output_dir / 'simulation_qualification.json'}")
    print(f"\nOVERALL: {'PASS' if all_passed else 'FAIL'}")

    return all_passed

if __name__ == "__main__":
    from datetime import datetime, timezone
    success = main()
    sys.exit(0 if success else 1)