#!/usr/bin/env python3
"""
Safety Analyses for VASOTONIN Study
Implements SAP Section 9:
- TEAE summary (any, serious, AE discontinuation)
- Named AE categories with risk difference and Newcombe CI
- Laboratory summaries (creatinine, eGFR, potassium, ALT)
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any
import json
import sys
from scipy import stats
from statsmodels.stats.proportion import proportion_confint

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
from utils.config_loader import get_output_dir
from ingest_validate.validate import load_data, convert_types

INPUT_CSV = Path(__file__).parent.parent.parent / "inputs" / "frozen" / "VASOTONIN_synthetic_corrected_v2.csv"
OUTPUT_DIR = get_output_dir()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def newcombe_ci(p1: float, n1: int, p2: float, n2: int, alpha: float = 0.05) -> Tuple[float, float]:
    """Newcombe hybrid score confidence interval for risk difference.
    
    Uses Wilson score intervals for each proportion and combines.
    """
    z = stats.norm.ppf(1 - alpha/2)
    
    # Wilson score intervals for each proportion
    def wilson_ci(p, n):
        if n == 0:
            return 0.0, 0.0
        denom = 1 + z**2 / n
        centre = (p + z**2 / (2*n)) / denom
        half = z * np.sqrt(p*(1-p)/n + z**2/(4*n**2)) / denom
        return centre - half, centre + half
    
    l1, u1 = wilson_ci(p1, n1)
    l2, u2 = wilson_ci(p2, n2)
    
    # Newcombe CI for RD = p1 - p2
    lower = p1 - p2 - np.sqrt((p1 - l1)**2 + (u2 - p2)**2)
    upper = p1 - p2 + np.sqrt((u1 - p1)**2 + (p2 - l2)**2)
    
    return float(lower), float(upper)

def run_safety_analyses():
    """Run all safety analyses per SAP Section 9."""
    print("Loading data...")
    df_raw = load_data()
    df = convert_types(df_raw)
    
    # Denominator: all randomized (exposed)
    n_placebo = 136
    n_vasotonin = 136
    
    results = {}
    
    # 1. TEAE Summary
    print("\n" + "=" * 60)
    print("TEAE SUMMARY")
    print("=" * 60)
    
    teae_results = {}
    
    # Any TEAE
    any_teae_placebo = int(df[(df['treatment_arm'] == 0) & (df['any_teae'] == 1)].shape[0])
    any_teae_vasotonin = int(df[(df['treatment_arm'] == 1) & (df['any_teae'] == 1)].shape[0])
    
    p_placebo = any_teae_placebo / n_placebo
    p_vasotonin = any_teae_vasotonin / n_vasotonin
    rd = p_vasotonin - p_placebo
    rd_ci = newcombe_ci(p_vasotonin, n_vasotonin, p_placebo, n_placebo)
    
    teae_results['any_teae'] = {
        'placebo': {'n': any_teae_placebo, 'N': n_placebo, 'pct': float(p_placebo * 100)},
        'vasotonin': {'n': any_teae_vasotonin, 'N': n_vasotonin, 'pct': float(p_vasotonin * 100)},
        'risk_difference': {'estimate': float(rd), 'ci_95': list(rd_ci)},
        'p_value_fisher': float(stats.fisher_exact([
            [any_teae_placebo, n_placebo - any_teae_placebo],
            [any_teae_vasotonin, n_vasotonin - any_teae_vasotonin]
        ])[1]),
    }
    print(f"  Any TEAE: Placebo {any_teae_placebo}/{n_placebo} ({p_placebo*100:.1f}%), Vasotonin {any_teae_vasotonin}/{n_vasotonin} ({p_vasotonin*100:.1f}%), RD={rd*100:.1f}% (95% CI: {rd_ci[0]*100:.1f}%, {rd_ci[1]*100:.1f}%)")
    
    # Serious AE
    sae_placebo = int(df[(df['treatment_arm'] == 0) & (df['serious_ae'] == 1)].shape[0])
    sae_vasotonin = int(df[(df['treatment_arm'] == 1) & (df['serious_ae'] == 1)].shape[0])
    
    p_sae_p = sae_placebo / n_placebo
    p_sae_v = sae_vasotonin / n_vasotonin
    rd_sae = p_sae_v - p_sae_p
    rd_sae_ci = newcombe_ci(p_sae_v, n_vasotonin, p_sae_p, n_placebo)
    
    teae_results['serious_ae'] = {
        'placebo': {'n': sae_placebo, 'N': n_placebo, 'pct': float(p_sae_p * 100)},
        'vasotonin': {'n': sae_vasotonin, 'N': n_vasotonin, 'pct': float(p_sae_v * 100)},
        'risk_difference': {'estimate': float(rd_sae), 'ci_95': list(rd_sae_ci)},
        'p_value_fisher': float(stats.fisher_exact([
            [sae_placebo, n_placebo - sae_placebo],
            [sae_vasotonin, n_vasotonin - sae_vasotonin]
        ])[1]),
    }
    print(f"  Serious AE: Placebo {sae_placebo}/{n_placebo} ({p_sae_p*100:.1f}%), Vasotonin {sae_vasotonin}/{n_vasotonin} ({p_sae_v*100:.1f}%), RD={rd_sae*100:.1f}%")
    
    # AE Discontinuation
    ae_disc_placebo = int(df[(df['treatment_arm'] == 0) & (df['ae_discontinuation'] == 1)].shape[0])
    ae_disc_vasotonin = int(df[(df['treatment_arm'] == 1) & (df['ae_discontinuation'] == 1)].shape[0])
    
    p_aed_p = ae_disc_placebo / n_placebo
    p_aed_v = ae_disc_vasotonin / n_vasotonin
    rd_aed = p_aed_v - p_aed_p
    rd_aed_ci = newcombe_ci(p_aed_v, n_vasotonin, p_aed_p, n_placebo)
    
    teae_results['ae_discontinuation'] = {
        'placebo': {'n': ae_disc_placebo, 'N': n_placebo, 'pct': float(p_aed_p * 100)},
        'vasotonin': {'n': ae_disc_vasotonin, 'N': n_vasotonin, 'pct': float(p_aed_v * 100)},
        'risk_difference': {'estimate': float(rd_aed), 'ci_95': list(rd_aed_ci)},
        'p_value_fisher': float(stats.fisher_exact([
            [ae_disc_placebo, n_placebo - ae_disc_placebo],
            [ae_disc_vasotonin, n_vasotonin - ae_disc_vasotonin]
        ])[1]),
    }
    print(f"  AE Discontinuation: Placebo {ae_disc_placebo}/{n_placebo} ({p_aed_p*100:.1f}%), Vasotonin {ae_disc_vasotonin}/{n_vasotonin} ({p_aed_v*100:.1f}%), RD={rd_aed*100:.1f}%")
    
    results['teae_summary'] = teae_results
    
    # 2. Named AE Categories
    print("\n" + "=" * 60)
    print("NAMED AE CATEGORIES")
    print("=" * 60)
    
    ae_categories = [
        'dizziness_ae', 'hypotension_ae', 'hyperkalemia_ae',
        'cough_ae', 'headache_ae', 'fatigue_ae', 'other_ae'
    ]
    
    ae_results = {}
    for ae_col in ae_categories:
        n_placebo_ae = int(df[(df['treatment_arm'] == 0) & (df[ae_col] == 1)].shape[0])
        n_vasotonin_ae = int(df[(df['treatment_arm'] == 1) & (df[ae_col] == 1)].shape[0])
        
        p_p = n_placebo_ae / n_placebo
        p_v = n_vasotonin_ae / n_vasotonin
        rd = p_v - p_p
        rd_ci = newcombe_ci(p_v, n_vasotonin, p_p, n_placebo)
        
        p_fisher = stats.fisher_exact([
            [n_placebo_ae, n_placebo - n_placebo_ae],
            [n_vasotonin_ae, n_vasotonin - n_vasotonin_ae]
        ])[1]
        
        ae_results[ae_col] = {
            'placebo': {'n': n_placebo_ae, 'N': n_placebo, 'pct': float(p_p * 100)},
            'vasotonin': {'n': n_vasotonin_ae, 'N': n_vasotonin, 'pct': float(p_v * 100)},
            'risk_difference': {'estimate': float(rd), 'ci_95': list(rd_ci)},
            'p_value_fisher': float(p_fisher),
        }
        print(f"  {ae_col}: Placebo {n_placebo_ae}/{n_placebo} ({p_p*100:.1f}%), Vasotonin {n_vasotonin_ae}/{n_vasotonin} ({p_v*100:.1f}%), RD={rd*100:.1f}% (95% CI: {rd_ci[0]*100:.1f}%, {rd_ci[1]*100:.1f}%), p={p_fisher:.4f}")
    
    results['named_ae_categories'] = ae_results
    
    # 3. TEAE Count Distribution
    print("\n" + "=" * 60)
    print("TEAE COUNT DISTRIBUTION")
    print("=" * 60)
    
    for t in [0, 1]:
        arm_df = df[df['treatment_arm'] == t]
        count_dist = arm_df['teae_count'].value_counts().sort_index()
        print(f"  Arm {t} (Placebo={t==0}, Vasotonin={t==1}):")
        for count, n in count_dist.items():
            print(f"    {count} events: {n} ({n/136*100:.1f}%)")
    
    results['teae_count_distribution'] = {
        'placebo': df[df['treatment_arm'] == 0]['teae_count'].value_counts().sort_index().to_dict(),
        'vasotonin': df[df['treatment_arm'] == 1]['teae_count'].value_counts().sort_index().to_dict(),
    }
    
    # 4. Laboratory Summaries
    print("\n" + "=" * 60)
    print("LABORATORY SUMMARIES")
    print("=" * 60)
    
    lab_results = {}
    
    # Baseline labs
    for lab in ['creatinine_baseline_mg_dl', 'egfr_ml_min_1_73m2', 'potassium_baseline_mmol_l', 'alt_baseline_u_l']:
        for t in [0, 1]:
            arm_df = df[df['treatment_arm'] == t]
            vals = arm_df[lab].dropna()
            key = f"{lab}_arm{t}"
            lab_results[key] = {
                'n': int(vals.count()),
                'mean': float(vals.mean()),
                'sd': float(vals.std()),
                'median': float(vals.median()),
                'min': float(vals.min()),
                'max': float(vals.max()),
            }
    
    # Week 12 labs (only for those with Week 12 SBP observed)
    for lab in ['creatinine_wk12_mg_dl', 'potassium_wk12_mmol_l', 'alt_wk12_u_l']:
        for t in [0, 1]:
            arm_df = df[(df['treatment_arm'] == t) & (df['sbp_wk12'].notna())]
            vals = arm_df[lab].dropna()
            key = f"{lab}_arm{t}"
            lab_results[key] = {
                'n': int(vals.count()),
                'mean': float(vals.mean()) if len(vals) > 0 else None,
                'sd': float(vals.std()) if len(vals) > 0 else None,
                'median': float(vals.median()) if len(vals) > 0 else None,
                'min': float(vals.min()) if len(vals) > 0 else None,
                'max': float(vals.max()) if len(vals) > 0 else None,
            }
    
    # Lab shifts (baseline to Week 12) - for those with both measurements
    for lab_pair in [('creatinine_baseline_mg_dl', 'creatinine_wk12_mg_dl'),
                     ('potassium_baseline_mmol_l', 'potassium_wk12_mmol_l'),
                     ('alt_baseline_u_l', 'alt_wk12_u_l')]:
        for t in [0, 1]:
            arm_df = df[(df['treatment_arm'] == t) & (df[lab_pair[0]].notna()) & (df[lab_pair[1]].notna())]
            if len(arm_df) > 0:
                change = arm_df[lab_pair[1]] - arm_df[lab_pair[0]]
                key = f"{lab_pair[0]}_to_{lab_pair[1]}_change_arm{t}"
                lab_results[key] = {
                    'n': int(len(change)),
                    'mean_change': float(change.mean()),
                    'sd_change': float(change.std()),
                }
    
    results['laboratory'] = lab_results
    
    # Print lab summaries
    for lab in ['creatinine_baseline_mg_dl', 'egfr_ml_min_1_73m2', 'potassium_baseline_mmol_l', 'alt_baseline_u_l']:
        for t in [0, 1]:
            key = f"{lab}_arm{t}"
            if key in lab_results:
                lr = lab_results[key]
                print(f"  {lab} Arm {t}: N={lr['n']}, Mean={lr['mean']:.2f}, SD={lr['sd']:.2f}")
    
    print("\n  Lab shifts (Baseline to Week 12):")
    for lab_pair in [('creatinine_baseline_mg_dl', 'creatinine_wk12_mg_dl'),
                     ('potassium_baseline_mmol_l', 'potassium_wk12_mmol_l'),
                     ('alt_baseline_u_l', 'alt_wk12_u_l')]:
        for t in [0, 1]:
            key = f"{lab_pair[0]}_to_{lab_pair[1]}_change_arm{t}"
            if key in lab_results:
                lr = lab_results[key]
                print(f"    {lab_pair[0]} -> {lab_pair[1]} Arm {t}: N={lr['n']}, Mean change={lr['mean_change']:.3f}, SD={lr['sd_change']:.3f}")
    
    # Save results
    output_path = OUTPUT_DIR / 'safety_results.json'
    with open(output_path, 'w') as f:
        json.dump(to_json_serializable(results), f, indent=2)
    
    print(f"\nResults saved to: {output_path}")
    
    return results

if __name__ == '__main__':
    run_safety_analyses()