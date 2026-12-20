#!/usr/bin/env python3
"""
V1 vs V2 Comprehensive Comparison Script
Compares all affected endpoints between V1 and V2 implementations
"""

import json
import numpy as np
import pandas as pd
from pathlib import Path
import sys
import subprocess

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.missingness.mi_mnar import run_missing_data_analyses
from src.missingness.mi_mnar_v2 import run_missing_data_analyses_v2


def run_v1_if_missing():
    """Run V1 pipeline if results don't exist."""
    v1_dir = Path("results/local_only")
    required_files = [
        v1_dir / "missing_data_results.json",
        v1_dir / "secondary_endpoints_results.json",
        v1_dir / "primary_mmrM_results.json"
    ]
    
    if all(f.exists() for f in required_files):
        return
    
    print("V1 results not found. Running V1 pipeline...")
    # Run primary MMRM
    subprocess.run("PYTHONPATH=src python -m src.mmrm.primary", shell=True, check=True)
    # Run V1 missing data analyses
    subprocess.run("PYTHONPATH=src python -m src.missingness.mi_mnar", shell=True, check=True)
    # Run V1 secondary endpoints
    subprocess.run("PYTHONPATH=src python -m src.secondary.endpoints", shell=True, check=True)
    print("V1 pipeline completed.")


def load_v1_results():
    """Load V1 results from local_only directory."""
    run_v1_if_missing()
    
    v1_dir = Path("results/local_only")
    results = {}
    
    # Missing data
    with open(v1_dir / "missing_data_results.json") as f:
        results['missing_data'] = json.load(f)
    
    # Secondary endpoints (responder, DBP, HR)
    with open(v1_dir / "secondary_endpoints_results.json") as f:
        results['secondary'] = json.load(f)
    
    # Primary MMRM
    with open(v1_dir / "primary_mmrM_results.json") as f:
        results['primary'] = json.load(f)
    
    return results


def load_v2_results():
    """Load V2 results from local_only_v2 directory."""
    v2_dir = Path("results/local_only_v2")
    results = {}
    
    # Missing data
    with open(v2_dir / "missing_data_results_v2.json") as f:
        results['missing_data'] = json.load(f)
    
    return results


def compare_mar_mi(v1_md, v2_md):
    """Compare MAR MI results."""
    v1_mi = v1_md['mar_mi']
    v2_mi = v2_md['mar_mi']
    
    print("\n" + "="*80)
    print("MAR MI COMPARISON (SBP Week 12)")
    print("="*80)
    
    print(f"\n{'Metric':<35} {'V1 (Simplified)':<20} {'V2 (PMM/MICE)':<20} {'Diff':<15}")
    print("-"*90)
    
    metrics = [
        ('Method', v1_mi['method'], v2_mi['method']),
        ('Pooled estimate (mmHg)', v1_mi['pooled_estimate_sbp'], v2_mi['pooled_estimate_sbp']),
        ('Pooled SE', v1_mi['pooled_se_sbp'], v2_mi['pooled_se_sbp']),
        ('CI lower', v1_mi['pooled_ci_95_sbp'][0], v2_mi['pooled_ci_95_sbp'][0]),
        ('CI upper', v1_mi['pooled_ci_95_sbp'][1], v2_mi['pooled_ci_95_sbp'][1]),
        ('df', v1_mi['df'], v2_mi['df']),
        ('Within-imputation var', v1_mi['within_var'], v2_mi['within_var']),
        ('Between-imputation var', v1_mi['between_var'], v2_mi['between_var']),
        ('Total var', v1_mi['total_var'], v2_mi['total_var']),
        ('FMI', v1_mi['fmi'], v2_mi['fmi']),
        ('Relative efficiency', v1_mi['relative_efficiency'], v2_mi['relative_efficiency']),
        ('N imputations', v1_mi['n_imputations'], v2_mi['n_imputations']),
    ]
    
    for name, v1, v2 in metrics:
        if isinstance(v1, (int, float)) and isinstance(v2, (int, float)):
            if v1 != 0:
                diff_pct = abs(v1 - v2) / abs(v1) * 100
                diff_str = f"{diff_pct:.1f}%"
            else:
                diff_str = "N/A"
        else:
            diff_str = "Different"
        print(f"{name:<35} {str(v1):<20} {str(v2):<20} {diff_str:<15}")
    
    print(f"\nV1 Note: {v1_mi['note']}")
    print(f"V2 Note: {v2_mi['note']}")
    
    # Convergence diagnostics (V2 only)
    if 'convergence_diagnostics' in v2_mi:
        print(f"\nV2 Convergence Diagnostics:")
        for var, diag in v2_mi['convergence_diagnostics'].items():
            print(f"  {var}: R-hat={diag.get('r_hat', 'N/A'):.4f}, MC Error={diag.get('monte_carlo_error', 'N/A'):.4f}")


def compare_mnar(v1_md, v2_md):
    """Compare MNAR sensitivity results."""
    v1_mnar = v1_md['mnar_sensitivity']
    v2_mnar = v2_md['mnar_sensitivity']
    
    print("\n" + "="*80)
    print("MNAR DELTA-ADJUSTED COMPARISON")
    print("="*80)
    
    print(f"\n{'Delta':<8} {'V1 Effect':<14} {'V2 Effect':<14} {'Diff (mmHg)':<14} {'V1 CI':<25} {'V2 CI':<25}")
    print("-"*100)
    
    for delta in sorted(set(list(v1_mnar['delta_adjusted'].keys()) + list(v2_mnar['delta_adjusted'].keys())), key=lambda x: int(x)):
        v1 = v1_mnar['delta_adjusted'].get(delta, {})
        v2 = v2_mnar['delta_adjusted'].get(delta, {})
        
        v1_eff = v1.get('treatment_effect', 'N/A')
        v2_eff = v2.get('treatment_effect', 'N/A')
        
        if isinstance(v1_eff, (int, float)) and isinstance(v2_eff, (int, float)):
            diff = abs(v1_eff - v2_eff)
            v1_ci = f"[{v1.get('ci_95', [None, None])[0]:.2f}, {v1.get('ci_95', [None, None])[1]:.2f}]"
            v2_ci = f"[{v2.get('ci_95', [None, None])[0]:.2f}, {v2.get('ci_95', [None, None])[1]:.2f}]"
            print(f"{int(delta):+4d}    {v1_eff:<14.3f} {v2_eff:<14.3f} {diff:<14.3f} {v1_ci:<25} {v2_ci:<25}")
        else:
            print(f"{int(delta):+4d}    {str(v1_eff):<14} {str(v2_eff):<14} {'N/A':<14} {'N/A':<25} {'N/A':<25}")
    
    print(f"\nTipping point: V1={v1_mnar['tipping_point_delta']}, V2={v2_mnar['tipping_point_delta']}")
    
    print("\nJUMP-TO-REFERENCE COMPARISON")
    print("-"*80)
    v1_j2r = v1_mnar['jump_to_reference']
    v2_j2r = v2_mnar['jump_to_reference']
    
    print(f"{'Metric':<30} {'V1':<20} {'V2':<20} {'Diff':<15}")
    j2r_metrics = [
        ('Mean treatment effect', v1_j2r.get('mean_treatment_effect'), v2_j2r.get('mean_treatment_effect')),
        ('SE', v1_j2r.get('se'), v2_j2r.get('se')),
        ('CI lower', v1_j2r.get('ci_95', [None, None])[0], v2_j2r.get('ci_95', [None, None])[0]),
        ('CI upper', v1_j2r.get('ci_95', [None, None])[1], v2_j2r.get('ci_95', [None, None])[1]),
        ('N imputations', v1_j2r.get('n_imputations'), v2_j2r.get('n_imputations')),
        ('Between-imputation var', v1_j2r.get('between_var'), v2_j2r.get('between_var')),
        ('Within-imputation var', v1_j2r.get('within_var'), v2_j2r.get('within_var')),
        ('Total var', v1_j2r.get('total_var'), v2_j2r.get('total_var')),
        ('df', v1_j2r.get('dof', v1_j2r.get('df')), v2_j2r.get('dof', v2_j2r.get('df'))),
    ]
    
    for name, v1, v2 in j2r_metrics:
        if isinstance(v1, (int, float)) and isinstance(v2, (int, float)):
            diff = abs(v1 - v2) if v1 != 0 else 'N/A'
            print(f"{name:<30} {v1:<20.3f} {v2:<20.3f} {diff:<15.3f}")
        else:
            print(f"{name:<30} {str(v1):<20} {str(v2):<20} {'N/A':<15}")


def run_v2_downstream_analyses():
    """Run V2 responder analysis and other downstream analyses."""
    print("\n" + "="*80)
    print("RUNNING V2 DOWNSTREAM ANALYSES (Responder, etc.)")
    print("="*80)
    
    # This would require integrating V2 imputed datasets into the secondary endpoint analysis
    # For now, we'll note what needs to be done
    print("TODO: Integrate V2 imputed datasets into:")
    print("  1. Responder analysis (logistic regression on imputed BP)")
    print("  2. Secondary endpoints (DBP, HR - unchanged from V1)")
    print("  3. Fixed-sequence multiplicity assessment")
    print("  4. Safety and subgroup analyses (unchanged)")
    
    # We can compute the responder analysis using V2 imputed datasets
    from src.missingness.mi_mnar_v2 import run_mar_mi_v2_datasets
    from ingest_validate.validate import load_data, convert_types
    
    df_raw = load_data()
    df = convert_types(df_raw)
    
    # Get V2 imputed datasets
    v2_imputed = run_mar_mi_v2_datasets(df, n_imputations=100, n_iterations=10, donor_pool_size=5)
    print(f"\nObtained {len(v2_imputed)} V2 imputed datasets")
    
    # Run responder analysis on V2 imputed data
    from scipy import stats, linalg
    
    responder_rates_placebo = []
    responder_rates_treatment = []
    rd_estimates = []
    rd_variances = []
    log_or_estimates = []
    log_or_variances = []
    
    for m, imp_df in enumerate(v2_imputed):
        # Define responder: SBP<140 AND DBP<90 at Week 12
        imp_df['responder'] = ((imp_df['sbp_wk12'] < 140) & (imp_df['dbp_wk12'] < 90)).astype(int)
        
        # Logistic regression with Rubin's rules
        # Use site_id dummy columns (site_id_*) since original site_id was one-hot encoded
        site_cols = [c for c in imp_df.columns if c.startswith('site_id_')]
        covariate_cols = ['responder', 'treatment_arm', 'sbp_baseline', 'dbp_baseline',
                          'randomization_stratum_sbp', 'randomization_stratum_age'] + site_cols
        cc = imp_df.dropna(subset=covariate_cols).copy()
        
        if len(cc) > 50:
            # Responder rates by arm
            placebo_resp = cc[cc['treatment_arm'] == 0]['responder'].mean()
            treat_resp = cc[cc['treatment_arm'] == 1]['responder'].mean()
            responder_rates_placebo.append(placebo_resp)
            responder_rates_treatment.append(treat_resp)
            
            # Risk difference
            rd = treat_resp - placebo_resp
            rd_estimates.append(rd)
            
            # Variance of risk difference (binomial)
            n0 = len(cc[cc['treatment_arm'] == 0])
            n1 = len(cc[cc['treatment_arm'] == 1])
            var_rd = placebo_resp*(1-placebo_resp)/n0 + treat_resp*(1-treat_resp)/n1
            rd_variances.append(var_rd)
            
            # Odds ratio
            a = cc[(cc['treatment_arm'] == 1) & (cc['responder'] == 1)].shape[0]
            b = cc[(cc['treatment_arm'] == 1) & (cc['responder'] == 0)].shape[0]
            c = cc[(cc['treatment_arm'] == 0) & (cc['responder'] == 1)].shape[0]
            d = cc[(cc['treatment_arm'] == 0) & (cc['responder'] == 0)].shape[0]
            
            if a > 0 and b > 0 and c > 0 and d > 0:
                or_val = (a * d) / (b * c)
                log_or = np.log(or_val)
                var_log_or = 1/a + 1/b + 1/c + 1/d
                log_or_estimates.append(log_or)
                log_or_variances.append(var_log_or)
    
    # Pool using Rubin's rules
    def rubin_pool(estimates, variances):
        estimates = np.array(estimates)
        variances = np.array(variances)
        Q_bar = np.mean(estimates)
        U_bar = np.mean(variances)
        B = np.var(estimates, ddof=1)
        n_imp = len(estimates)
        T = U_bar + (1 + 1/n_imp) * B
        if B < 1e-12:
            df = 1000000.0
            fmi = 0.0
        else:
            r = (1 + 1/n_imp) * B / max(U_bar, 1e-12)
            df = (n_imp - 1) * (1 + 1/r)**2
            fmi = r / (1 + r)
        return Q_bar, np.sqrt(T), df, fmi, U_bar, B, T
    
    if rd_estimates:
        rd_est, rd_se, rd_df, rd_fmi, rd_U, rd_B, rd_T = rubin_pool(rd_estimates, rd_variances)
        print(f"\nV2 Responder Analysis (Risk Difference):")
        print(f"  Placebo responder rate: {np.mean(responder_rates_placebo):.4f}")
        print(f"  Treatment responder rate: {np.mean(responder_rates_treatment):.4f}")
        print(f"  Risk difference: {rd_est:.4f} (SE: {rd_se:.4f})")
        print(f"  95% CI: [{rd_est - 1.96*rd_se:.4f}, {rd_est + 1.96*rd_se:.4f}]")
        print(f"  df: {rd_df:.1f}, FMI: {rd_fmi:.4f}")
    
    if log_or_estimates:
        lor_est, lor_se, lor_df, lor_fmi, lor_U, lor_B, lor_T = rubin_pool(log_or_estimates, log_or_variances)
        or_est = np.exp(lor_est)
        or_ci_lower = np.exp(lor_est - 1.96*lor_se)
        or_ci_upper = np.exp(lor_est + 1.96*lor_se)
        print(f"\nV2 Responder Analysis (Odds Ratio):")
        print(f"  Log OR: {lor_est:.4f} (SE: {lor_se:.4f})")
        print(f"  OR: {or_est:.4f}")
        print(f"  95% CI: [{or_ci_lower:.4f}, {or_ci_upper:.4f}]")
        print(f"  df: {lor_df:.1f}, FMI: {lor_fmi:.4f}")
    
    return v2_imputed


def main():
    print("="*80)
    print("VASOTONIN V1 vs V2 COMPREHENSIVE COMPARISON")
    print("="*80)
    
    # Load V1 results
    print("\nLoading V1 results...")
    v1_results = load_v1_results()
    
    # Load V2 results
    print("Loading V2 results...")
    v2_results = load_v2_results()
    
    # Compare MAR MI
    compare_mar_mi(v1_results['missing_data'], v2_results['missing_data'])
    
    # Compare MNAR
    compare_mnar(v1_results['missing_data'], v2_results['missing_data'])
    
    # Run V2 downstream analyses
    v2_imputed = run_v2_downstream_analyses()
    
    # Save comparison report
    comparison_report = {
        'v1_mar_mi': v1_results['missing_data']['mar_mi'],
        'v2_mar_mi': v2_results['missing_data']['mar_mi'],
        'v1_mnar': v1_results['missing_data']['mnar_sensitivity'],
        'v2_mnar': v2_results['missing_data']['mnar_sensitivity'],
    }
    
    output_path = Path("results/local_only_v2/v1_v2_comparison.json")
    with open(output_path, 'w') as f:
        json.dump(comparison_report, f, indent=2, default=str)
    
    print(f"\n\nComparison report saved to: {output_path}")
    print("\n" + "="*80)
    print("COMPARISON COMPLETE")
    print("="*80)


if __name__ == '__main__':
    main()