#!/usr/bin/env python3
"""
Figure data helper module for Vasotonin V2 figure generation.

Provides frozen-source data loading, subject-level reconciliation,
and aggregate summary JSON with sources/hashes/definitions/overlaps.
All summaries are deterministic - no fits/sims/inference changes.
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Tuple
import pandas as pd
import numpy as np


# ============================================================
# Paths and constants
# ============================================================
PROJECT_ROOT = Path(__file__).parent.parent
FROZEN_CSV = PROJECT_ROOT / 'inputs' / 'frozen' / 'VASOTONIN_synthetic_corrected_v2.csv'
RESULTS_DIR = PROJECT_ROOT / 'results'
FIG_DATA_DIR = PROJECT_ROOT / 'figure_data'

# Ensure figure_data directory exists
FIG_DATA_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# File hash utilities
# ============================================================
def file_sha256(path: Path) -> str:
    """Compute SHA256 hash of file."""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> Dict[str, Any]:
    """Load JSON file."""
    with open(path, 'r') as f:
        return json.load(f)


# ============================================================
# Frozen CSV reconciliation
# ============================================================
def load_frozen_csv() -> pd.DataFrame:
    """Load the frozen synthetic dataset."""
    return pd.read_csv(FROZEN_CSV)


def compute_subject_reconciliation(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute subject-level reconciliation from frozen CSV.
    Distinguishes missing endpoints from visit completion.
    Does NOT infer attendance if no visit flag.
    """
    recon = pd.DataFrame()
    recon['subject_id'] = df['subject_id']
    recon['treatment_arm'] = df['treatment_arm']
    recon['randomized'] = 1
    recon['completed_study_followup'] = df['completed_study_followup'].astype(int)
    recon['completed_randomized_treatment'] = df['completed_randomized_treatment'].astype(int)
    recon['treatment_discontinued'] = df['treatment_discontinued'].astype(int)
    recon['rescue_antihypertensive'] = df['rescue_antihypertensive'].astype(int)
    recon['study_withdrawn'] = df['study_withdrawn'].astype(int)
    recon['sbp_wk12_observed'] = df['sbp_wk12'].notna().astype(int)
    recon['dbp_wk12_observed'] = df['dbp_wk12'].notna().astype(int)
    recon['hr_wk12_observed'] = df['hr_wk12'].notna().astype(int)
    recon['all_4_sbp_complete'] = (
        df['sbp_wk2'].notna() & df['sbp_wk4'].notna() & 
        df['sbp_wk8'].notna() & df['sbp_wk12'].notna()
    ).astype(int)
    recon['all_4_dbp_complete'] = (
        df['dbp_wk2'].notna() & df['dbp_wk4'].notna() & 
        df['dbp_wk8'].notna() & df['dbp_wk12'].notna()
    ).astype(int)
    return recon


def save_subject_reconciliation(recon: pd.DataFrame, output_path: Path = None) -> Path:
    """Save subject-level reconciliation CSV."""
    if output_path is None:
        output_path = FIG_DATA_DIR / 'fig01_subject_reconciliation.csv'
    recon.to_csv(output_path, index=False)
    return output_path


def compute_arm_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute per-arm summary counts matching audit."""
    arm0 = df[df['treatment_arm'] == 0]
    arm1 = df[df['treatment_arm'] == 1]
    
    summary = {
        'randomized': {'0': len(arm0), '1': len(arm1), 'total': len(df)},
        'completed_study_followup': {
            '0': int(arm0['completed_study_followup'].sum()),
            '1': int(arm1['completed_study_followup'].sum()),
        },
        'completed_randomized_treatment': {
            '0': int(arm0['completed_randomized_treatment'].sum()),
            '1': int(arm1['completed_randomized_treatment'].sum()),
        },
        'treatment_discontinued': {
            '0': int(arm0['treatment_discontinued'].sum()),
            '1': int(arm1['treatment_discontinued'].sum()),
        },
        'rescue_antihypertensive': {
            '0': int(arm0['rescue_antihypertensive'].sum()),
            '1': int(arm1['rescue_antihypertensive'].sum()),
        },
        'study_withdrawn': {
            '0': int(arm0['study_withdrawn'].sum()),
            '1': int(arm1['study_withdrawn'].sum()),
        },
        'observed_week12_sbp': {
            '0': int(arm0['sbp_wk12'].notna().sum()),
            '1': int(arm1['sbp_wk12'].notna().sum()),
        },
        'observed_week12_dbp': {
            '0': int(arm0['dbp_wk12'].notna().sum()),
            '1': int(arm1['dbp_wk12'].notna().sum()),
        },
        'observed_week12_hr': {
            '0': int(arm0['hr_wk12'].notna().sum()),
            '1': int(arm1['hr_wk12'].notna().sum()),
        },
        'all_4_sbp_complete': {
            '0': int(((arm0['sbp_wk2'].notna()) & (arm0['sbp_wk4'].notna()) & 
                      (arm0['sbp_wk8'].notna()) & (arm0['sbp_wk12'].notna())).sum()),
            '1': int(((arm1['sbp_wk2'].notna()) & (arm1['sbp_wk4'].notna()) & 
                      (arm1['sbp_wk8'].notna()) & (arm1['sbp_wk12'].notna())).sum()),
        },
        'overlap_discontinued_rescue': {
            '0': int(((arm0['treatment_discontinued'] == 1) & (arm0['rescue_antihypertensive'] == 1)).sum()),
            '1': int(((arm1['treatment_discontinued'] == 1) & (arm1['rescue_antihypertensive'] == 1)).sum()),
        },
    }
    return summary


def compute_missingness_by_visit(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute missingness percentages by visit (SBP, DBP, HR identical)."""
    missing = {}
    for v in [2, 4, 8, 12]:
        for var in ['sbp', 'dbp', 'hr']:
            col = f'{var}_wk{v}'
            total_missing = df[col].isna().sum()
            pct = total_missing / len(df) * 100
            missing[f'{var}_wk{v}'] = {'count': int(total_missing), 'percent': round(pct, 1)}
    return missing


def compute_longitudinal_means(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Compute descriptive longitudinal means, std, sqrt(n) for F2/F3.
    Uses observed, nonmissing arm-specific measurements at each visit.
    Returns means, standard errors (std/sqrt(n)), and n per arm per visit.
    """
    visits = [2, 4, 8, 12]
    results = {'sbp': {}, 'dbp': {}, 'hr': {}}
    
    for var in ['sbp', 'dbp', 'hr']:
        for v in visits:
            col = f'{var}_wk{v}'
            p_data = df[df['treatment_arm'] == 0][col].dropna()
            v_data = df[df['treatment_arm'] == 1][col].dropna()
            
            p_n = len(p_data)
            v_n = len(v_data)
            
            results[var][f'wk{v}'] = {
                'placebo': {
                    'n': p_n,
                    'mean': float(p_data.mean()) if p_n > 0 else None,
                    'std': float(p_data.std()) if p_n > 1 else None,
                    'se': float(p_data.std() / np.sqrt(p_n)) if p_n > 1 else None,
                },
                'vasotonin': {
                    'n': v_n,
                    'mean': float(v_data.mean()) if v_n > 0 else None,
                    'std': float(v_data.std()) if v_n > 1 else None,
                    'se': float(v_data.std() / np.sqrt(v_n)) if v_n > 1 else None,
                }
            }
    return results


# ============================================================
# Simulation data loading and verification
# ============================================================
def load_simulation_summary() -> Dict[str, Any]:
    """Load simulation_summary.json with all 12 keys."""
    path = RESULTS_DIR / 'simulation_full_R37_optB' / 'simulation_summary.json'
    return load_json(path)


def verify_simulation_keys(sim_summary: Dict[str, Any]) -> List[str]:
    """Verify all 12 required simulation keys and metrics exist."""
    required_keys = [
        'null_mar_mmr', 'null_mar_mi',
        'null_mnar_delta_m5_mmr', 'null_mnar_delta_m5_mi',
        'nonnull_mar_mmr', 'nonnull_mar_mi',
        'nonnull_mnar_delta_m5_mmr', 'nonnull_mnar_delta_m5_mi',
        'null_mnar_delta_p5_mmr', 'null_mnar_delta_p5_mi',
        'nonnull_mnar_delta_p5_mmr', 'nonnull_mnar_delta_p5_mi',
    ]
    required_metrics = ['bias', 'coverage', 'rejection_rate', 'n_replicates']
    
    missing = []
    for key in required_keys:
        if key not in sim_summary['performance']:
            missing.append(f'Missing key: {key}')
        else:
            for metric in required_metrics:
                if metric not in sim_summary['performance'][key]:
                    missing.append(f'Missing metric: {key}.{metric}')
    return missing


# ============================================================
# Aggregate figure summary JSON
# ============================================================
def build_figure_summary(
    recon_path: Path = None,
    df: pd.DataFrame = None,
    sim_summary: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Build aggregate summary JSON with sources, hashes, definitions, overlaps.
    Prefer output as figure_data.json.
    """
    if df is None:
        df = load_frozen_csv()
    if sim_summary is None:
        sim_summary = load_simulation_summary()
    
    arm_summary = compute_arm_summary(df)
    missingness = compute_missingness_by_visit(df)
    longitudinal = compute_longitudinal_means(df)
    
    # Source file hashes
    source_files = {
        'frozen_csv': str(FROZEN_CSV),
        'frozen_csv_sha256': file_sha256(FROZEN_CSV),
        'primary_mmr': str(RESULTS_DIR / 'primary_mmr_analysis.json'),
        'primary_mmr_sha256': file_sha256(RESULTS_DIR / 'primary_mmr_analysis.json'),
        'mar_mi': str(RESULTS_DIR / 'mar_mi_analysis.json'),
        'mar_mi_sha256': file_sha256(RESULTS_DIR / 'mar_mi_analysis.json'),
        'secondary_dbp': str(RESULTS_DIR / 'secondary_dbp_analysis.json'),
        'secondary_dbp_sha256': file_sha256(RESULTS_DIR / 'secondary_dbp_analysis.json'),
        'secondary_hr': str(RESULTS_DIR / 'secondary_hr_analysis.json'),
        'secondary_hr_sha256': file_sha256(RESULTS_DIR / 'secondary_hr_analysis.json'),
        'responder': str(RESULTS_DIR / 'responder_analysis.json'),
        'responder_sha256': file_sha256(RESULTS_DIR / 'responder_analysis.json'),
        'multiplicity': str(RESULTS_DIR / 'multiplicity_analysis.json'),
        'multiplicity_sha256': file_sha256(RESULTS_DIR / 'multiplicity_analysis.json'),
        'mnar_sensitivity': str(RESULTS_DIR / 'mnar_sensitivity.json'),
        'mnar_sensitivity_sha256': file_sha256(RESULTS_DIR / 'mnar_sensitivity.json'),
        'simulation_summary': str(RESULTS_DIR / 'simulation_full_R37_optB' / 'simulation_summary.json'),
        'simulation_summary_sha256': file_sha256(RESULTS_DIR / 'simulation_full_R37_optB' / 'simulation_summary.json'),
        'v2_responder': str(RESULTS_DIR / 'local_only_v2' / 'secondary_endpoints_results_v2.json'),
        'v2_responder_sha256': file_sha256(RESULTS_DIR / 'local_only_v2' / 'secondary_endpoints_results_v2.json'),
    }
    
    # Simulation key verification
    sim_missing = verify_simulation_keys(sim_summary)
    
    # Definitions for each figure
    definitions = {
        'fig01_disposition': {
            'source': 'Frozen CSV disposition flags',
            'fields': [
                'randomized',
                'completed_study_followup',
                'completed_randomized_treatment', 
                'treatment_discontinued',
                'rescue_antihypertensive',
                'study_withdrawn',
                'observed_week12_sbp',
            ],
            'note': 'Completed Week 12 is not a single flag; observed Week-12 BP = 119/121; completed follow-up = 127/130; completed randomized treatment = 124/118. Discontinuation AND rescue overlap: 4/3.',
        },
        'fig02_sbp_profiles': {
            'source': 'Frozen CSV observed SBP at visits 2,4,8,12 + primary_mmr_analysis.json',
            'method': 'Descriptive arm-specific means at each visit (nonmissing); SE = std/sqrt(n)',
            'note': 'Legends N=136 denote randomized denominators, not every plotted visit observed sample.',
        },
        'fig03_dbp_profiles': {
            'source': 'Frozen CSV observed DBP at visits 2,4,8,12 + secondary_dbp_analysis.json',
            'method': 'Descriptive arm-specific means at each visit (nonmissing); SE = std/sqrt(n)',
            'note': 'Legends N=136 denote randomized denominators, not every plotted visit observed sample.',
        },
        'fig04_forest_plot': {
            'source': 'primary_mmr_analysis.json, mar_mi_analysis.json, secondary_dbp_analysis.json',
            'note': 'MAR MI convergence NOT_ESTABLISHED; supporting sensitivity analysis, not confirmatory gate.',
        },
        'fig05_missingness': {
            'source': 'Frozen CSV missing masks (identical for SBP, DBP, HR)',
            'values': '3.3%, 5.9%, 6.6%, 11.8% (counts 9,16,18,32 / 272)',
            'note': 'Missingness counts alone cannot prove MAR; treat MAR text as assumption.',
        },
        'fig06_mnar_delta': {
            'source': 'mnar_sensitivity.json delta_adjusted, mi_mnar_v2.py lines 1150-1160',
            'note': 'Positive delta ADDS to missing treatment SBP (DBP adds half delta), worsening BP/attenuating benefit. X-axis label: "shift added to originally missing treatment-arm values"; negative=lower BP, positive=higher BP. No tipping point in tested range δ∈[-10,+10].',
        },
        'fig07_multiplicity': {
            'source': 'multiplicity_analysis.json, responder_analysis.json, local_only_v2/secondary_endpoints_results_v2.json',
            'note': 'Responder NOT ESTABLISHED (provenance discrepancy). Legacy HR NOT TESTED (stopped at Responder) but V2 MI responder p=0.037 advances to HR p=0.095. Both provenances preserved.',
        },
        'fig08_sim_bias': {
            'source': 'simulation_summary.json performance.bias with explicit SIM_KEYS mapping',
            'note': 'All 12 keys mapped explicitly; 4 keys n=500, 8 keys n=250; 4000 distinct replicate IDs. Configured-reference metrics (not true-MNAR bias).',
        },
        'fig09_sim_coverage': {
            'source': 'simulation_summary.json performance.coverage with explicit SIM_KEYS mapping',
            'note': 'Full 0-1 range. Configured-reference metrics.',
        },
        'fig10_sim_rejection': {
            'source': 'simulation_summary.json performance.rejection_rate with explicit SIM_KEYS mapping',
            'note': 'Full 0-1 range. Null MNAR-labelled scenarios are shifted observations under MAR missingness; NOT genuine Type I error. Pure MNAR operating characteristics cannot be isolated.',
        },
        'fig11_ai_workflow': {
            'source': 'Methodology narrative; R36 mutation receipt; R37 manifest',
            'note': 'Historical 164 tests from R37 manifest (not current HEAD). Mutation 11/11 claim: R36 receipt summary says detected=11, collection_errors=0, but remove_pmm_donor_matching (IndentationError, 7 collection errors) and break_donor_record_provenance (SyntaxError, 7 collection errors) are malformed mutants, not scientific detections. Distinguish workflow intent/historical receipts from verified results.',
        },
    }
    
    summary = {
        'timestamp_utc': pd.Timestamp.utcnow().isoformat() + 'Z',
        'frozen_csv': {
            'path': str(FROZEN_CSV),
            'sha256': source_files['frozen_csv_sha256'],
            'n_subjects': len(df),
            'n_arms': 2,
            'arm_sizes': arm_summary['randomized'],
        },
        'arm_summary': arm_summary,
        'missingness_by_visit': missingness,
        'longitudinal_means': longitudinal,
        'source_files': {k: v for k, v in source_files.items() if not k.endswith('_sha256')},
        'source_hashes': {k: v for k, v in source_files.items() if k.endswith('_sha256')},
        'definitions': definitions,
        'simulation_verification': {
            'total_keys': 12,
            'total_replicates': 4000,
            'missing_keys_or_metrics': sim_missing,
            'all_verified': len(sim_missing) == 0,
        },
        'overlaps': {
            'discontinued_and_rescue': arm_summary['overlap_discontinued_rescue'],
            'note': 'Flags are not mutually exclusive. Discontinuation AND rescue: 4/3.',
        },
    }
    
    return summary


def save_figure_summary(summary: Dict[str, Any], output_path: Path = None) -> Path:
    """Save aggregate figure summary JSON."""
    if output_path is None:
        output_path = FIG_DATA_DIR / 'figure_data.json'
    with open(output_path, 'w') as f:
        json.dump(summary, f, indent=2)
    return output_path


# ============================================================
# Main entry point for standalone use
# ============================================================
def main():
    """Compute and save all figure data products."""
    print("Loading frozen CSV...")
    df = load_frozen_csv()
    
    print("Computing subject-level reconciliation...")
    recon = compute_subject_reconciliation(df)
    recon_path = save_subject_reconciliation(recon)
    print(f"Saved: {recon_path}")
    
    print("Loading simulation summary...")
    sim_summary = load_simulation_summary()
    
    print("Building aggregate figure summary...")
    summary = build_figure_summary(df=df, sim_summary=sim_summary)
    summary_path = save_figure_summary(summary)
    print(f"Saved: {summary_path}")
    
    print("Done.")


if __name__ == '__main__':
    main()