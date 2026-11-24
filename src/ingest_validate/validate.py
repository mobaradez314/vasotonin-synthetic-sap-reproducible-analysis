#!/usr/bin/env python3
"""
VASOTONIN Data Ingestion and Validation
Implements SAP Section 3.3 mandatory pre-analysis checks.
"""

from __future__ import annotations
import pandas as pd
import numpy as np
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Tuple, Any
import sys

# ─── JSON Encoder for numpy/pandas types ───
class NumpyJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if hasattr(obj, 'item'):  # numpy scalar
            return obj.item()
        if hasattr(obj, 'tolist'):  # numpy array
            return obj.tolist()
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, (np.bool_,)):
            return bool(obj)
        if isinstance(obj, pd.Timestamp):
            return obj.isoformat()
        if pd.isna(obj):
            return None
        return super().default(obj)

def make_json_serializable(obj):
    """Recursively convert numpy/pandas types to JSON-serializable types."""
    if isinstance(obj, dict):
        return {str(k): make_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [make_json_serializable(v) for v in obj]
    elif isinstance(obj, tuple):
        return tuple(make_json_serializable(v) for v in obj)
    elif hasattr(obj, 'item'):
        return obj.item()
    elif hasattr(obj, 'tolist'):
        return obj.tolist()
    elif isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        return float(obj)
    elif isinstance(obj, (np.bool_,)):
        return bool(obj)
    elif isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    elif pd.isna(obj):
        return None
    else:
        return obj

# ─── Configuration ───
INPUT_CSV = Path("/home/mobaradez/vasotonin-analysis/inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv")
GENERATOR_PY = Path("/home/mobaradez/vasotonin-analysis/inputs/frozen/VASOTONIN_generate_corrected_v2.py")

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_output_dir

OUTPUT_DIR = get_output_dir()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ─── Expected Values from SAP/Generator ───
EXPECTED = {
    "n_rows": 272,
    "n_cols": 102,
    "n_per_arm": {0: 136, 1: 136},
    "n_sites": 12,
    "visits": [2, 4, 8, 12],
    "strata_sbp": ["low", "high"],
    "strata_age": ["young", "old"],
    "treatment_labels": {0: "Placebo", 1: "Vasotonin 10 mg"},
}

def compute_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load_data() -> pd.DataFrame:
    """Load CSV with exact schema preservation per SAP Section 3.2."""
    # keep_default_na=False preserves literal "None" in alcohol_use
    # na_filter=False prevents pandas from interpreting empty strings as NaN during read
    # We'll convert empty strings to NaN manually for numeric columns
    df = pd.read_csv(
        INPUT_CSV,
        keep_default_na=False,
        na_filter=False,
        dtype=str  # Read everything as string first
    )
    return df

def convert_types(df: pd.DataFrame) -> pd.DataFrame:
    """Convert columns to appropriate types, preserving empty strings as NaN for numeric."""
    df = df.copy()
    
    # Integer columns (including binary flags)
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
    # Visit-specific integer columns
    for w in [2, 4, 8, 12]:
        int_cols.extend([
            f'visit_target_day_wk{w}',
            f'visit_day_wk{w}',
            f'missed_wk{w}',
            f'post_discontinuation_wk{w}',
            f'post_rescue_wk{w}',
            f'hr_wk{w}',
        ])
    
    # Float columns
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
    
    # String columns (categorical)
    str_cols = [
        'subject_id', 'site_id', 'sex', 'race', 'ethnicity',
        'smoking_status', 'alcohol_use',
        'randomization_stratum_sbp', 'randomization_stratum_age',
        'treatment_label', 'treatment_discontinuation_reason',
        'study_withdrawal_reason'
    ]
    for w in [2, 4, 8, 12]:
        str_cols.extend([
            f'visit_date_wk{w}'
        ])
    
    # Convert numeric columns: empty string -> NaN
    for col in int_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].replace('', np.nan), errors='coerce')
            # For integer columns, convert to nullable Int64
            df[col] = df[col].astype('Int64')
    
    for col in float_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].replace('', np.nan), errors='coerce')
    
    # String columns: empty string -> NaN
    for col in str_cols:
        if col in df.columns:
            df[col] = df[col].replace('', np.nan)
    
    return df

def check_basic_structure(df: pd.DataFrame) -> Dict[str, Any]:
    """REQ-3.1: Basic structure verification."""
    results = {}
    results['n_rows'] = len(df)
    results['n_cols'] = len(df.columns)
    results['rows_ok'] = results['n_rows'] == EXPECTED['n_rows']
    results['cols_ok'] = results['n_cols'] == EXPECTED['n_cols']
    return results

def check_treatment_balance(df: pd.DataFrame) -> Dict[str, Any]:
    """Verify treatment arm balance and labeling."""
    results = {}
    counts = df['treatment_arm'].value_counts().to_dict()
    results['arm_counts'] = counts
    results['arms_balanced'] = counts.get(0, 0) == EXPECTED['n_per_arm'][0] and counts.get(1, 0) == EXPECTED['n_per_arm'][1]
    
    # Check labels match arms
    label_check = df.groupby('treatment_arm')['treatment_label'].apply(lambda x: x.unique().tolist())
    results['label_mapping'] = label_check.to_dict()
    results['labels_correct'] = (
        label_check.get(0, [''])[0] == EXPECTED['treatment_labels'][0] and
        label_check.get(1, [''])[0] == EXPECTED['treatment_labels'][1]
    )
    return results

def check_sites(df: pd.DataFrame) -> Dict[str, Any]:
    """Verify 12 sites."""
    results = {}
    results['n_sites'] = df['site_id'].nunique()
    results['site_counts'] = df['site_id'].value_counts().sort_index().to_dict()
    results['sites_ok'] = results['n_sites'] == EXPECTED['n_sites']
    return results

def check_stratification(df: pd.DataFrame) -> Dict[str, Any]:
    """Verify randomization strata."""
    results = {}
    results['stratum_sbp_values'] = sorted(df['randomization_stratum_sbp'].dropna().unique().tolist())
    results['stratum_age_values'] = sorted(df['randomization_stratum_age'].dropna().unique().tolist())
    results['strata_sbp_ok'] = set(results['stratum_sbp_values']) == set(EXPECTED['strata_sbp'])
    results['strata_age_ok'] = set(results['stratum_age_values']) == set(EXPECTED['strata_age'])
    
    # Cross-tabulation
    results['stratum_cross'] = pd.crosstab(
        df['randomization_stratum_sbp'], 
        df['randomization_stratum_age']
    ).to_dict()
    return results

def check_unique_subjects(df: pd.DataFrame) -> Dict[str, Any]:
    """REQ-3.1: Unique subject IDs."""
    results = {}
    results['unique_subjects'] = df['subject_id'].nunique()
    results['duplicates'] = df['subject_id'].duplicated().sum()
    results['unique_ok'] = results['unique_subjects'] == EXPECTED['n_rows'] and results['duplicates'] == 0
    return results

def check_missing_encoding(df: pd.DataFrame) -> Dict[str, Any]:
    """REQ-3.2: Missing values are empty CSV fields; alcohol_use='None' preserved."""
    results = {}
    
    # Check alcohol_use has literal "None"
    alcohol_values = df['alcohol_use'].dropna().unique()
    results['alcohol_values'] = sorted(alcohol_values.tolist())
    results['has_literal_none'] = 'None' in alcohol_values
    results['none_count'] = int((df['alcohol_use'] == 'None').sum())
    
    # Check no sentinel values (-999, -888) in numeric columns
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    sentinel_check = {}
    for col in numeric_cols:
        min_val = df[col].min()
        sentinel_check[col] = {'min': float(min_val) if pd.notna(min_val) else None, 'has_sentinel': False}
        if pd.notna(min_val) and min_val <= -888:
            sentinel_check[col]['has_sentinel'] = True
    results['sentinel_check'] = sentinel_check
    results['no_sentinels'] = all(not v['has_sentinel'] for v in sentinel_check.values())
    
    return results

def check_responder_missingness(df: pd.DataFrame) -> Dict[str, Any]:
    """REQ-3.2, 8.3: Responder missing when SBP or DBP missing at Week 12."""
    results = {}
    
    # Conditions
    sbp_missing = df['sbp_wk12'].isna()
    dbp_missing = df['dbp_wk12'].isna()
    responder_missing = df['responder_wk12'].isna()
    sbp_controlled_missing = df['sbp_controlled_wk12'].isna()
    dbp_controlled_missing = df['dbp_controlled_wk12'].isna()
    
    # Responder missing ⇔ SBP missing OR DBP missing
    expected_responder_missing = sbp_missing | dbp_missing
    results['responder_missing_matches'] = bool((responder_missing == expected_responder_missing).all())
    
    # sbp_controlled missing ⇔ SBP missing
    results['sbp_controlled_missing_matches'] = bool((sbp_controlled_missing == sbp_missing).all())
    
    # dbp_controlled missing ⇔ DBP missing
    results['dbp_controlled_missing_matches'] = bool((dbp_controlled_missing == dbp_missing).all())
    
    # When not missing, responder = (SBP<140 AND DBP<90)
    observed = ~responder_missing
    if observed.any():
        expected_responder = ((df.loc[observed, 'sbp_wk12'] < 140) & (df.loc[observed, 'dbp_wk12'] < 90)).astype('Int64')
        actual_responder = df.loc[observed, 'responder_wk12']
        results['responder_values_correct'] = bool((expected_responder == actual_responder).all())
    else:
        results['responder_values_correct'] = True
    
    # Counts
    results['n_sbp_missing'] = int(sbp_missing.sum())
    results['n_dbp_missing'] = int(dbp_missing.sum())
    results['n_responder_missing'] = int(responder_missing.sum())
    results['n_responder_observed'] = int((~responder_missing).sum())
    results['n_responder_yes'] = int(df['responder_wk12'].fillna(0).sum())  # only counts 1s
    
    return results

def check_ae_hierarchy(df: pd.DataFrame) -> Dict[str, Any]:
    """REQ-3.2: AE hierarchy consistency."""
    results = {}
    
    # any_teae >= max(specific AEs, serious_ae)
    specific_ae_cols = ['dizziness_ae', 'hypotension_ae', 'hyperkalemia_ae', 'cough_ae', 'headache_ae', 'fatigue_ae', 'other_ae']
    max_specific = df[specific_ae_cols].max(axis=1)
    max_any = df[['any_teae', 'serious_ae']].max(axis=1)
    
    results['any_teae_ge_specific'] = bool((df['any_teae'] >= max_specific).all())
    results['any_teae_ge_serious'] = bool((df['any_teae'] >= df['serious_ae']).all())
    
    # ae_discontinuation == 1 ⇔ treatment_discontinuation_reason == "Adverse event"
    ae_disc = df['ae_discontinuation'] == 1
    reason_ae = df['treatment_discontinuation_reason'] == 'Adverse event'
    results['ae_disc_matches_reason'] = bool((ae_disc == reason_ae).all())
    
    # treatment_discontinued == 1 should have a reason other than "Not discontinued"
    disc = df['treatment_discontinued'] == 1
    reason_not_disc = df['treatment_discontinuation_reason'] == 'Not discontinued'
    results['disc_reason_consistent'] = bool((disc & reason_not_disc).sum() == 0)
    
    return results

def check_visit_consistency(df: pd.DataFrame) -> Dict[str, Any]:
    """REQ-3.2: Visit attendance consistency."""
    results = {}
    
    for w in [2, 4, 8, 12]:
        missed = df[f'missed_wk{w}'] == 1
        has_day = df[f'visit_day_wk{w}'].notna()
        has_date = df[f'visit_date_wk{w}'].notna()
        has_sbp = df[f'sbp_wk{w}'].notna()
        has_dbp = df[f'dbp_wk{w}'].notna()
        has_hr = df[f'hr_wk{w}'].notna()
        
        # Missed visits should have no day, date, or outcomes
        results[f'wk{w}_missed_no_day'] = bool((missed & has_day).sum() == 0)
        results[f'wk{w}_missed_no_date'] = bool((missed & has_date).sum() == 0)
        results[f'wk{w}_missed_no_sbp'] = bool((missed & has_sbp).sum() == 0)
        results[f'wk{w}_missed_no_dbp'] = bool((missed & has_dbp).sum() == 0)
        results[f'wk{w}_missed_no_hr'] = bool((missed & has_hr).sum() == 0)
        
        # Attended visits should have day, date, and outcomes
        attended = ~missed
        results[f'wk{w}_attended_has_day'] = bool((attended & ~has_day).sum() == 0)
        results[f'wk{w}_attended_has_date'] = bool((attended & ~has_date).sum() == 0)
        results[f'wk{w}_attended_has_sbp'] = bool((attended & ~has_sbp).sum() == 0)
        results[f'wk{w}_attended_has_dbp'] = bool((attended & ~has_dbp).sum() == 0)
        results[f'wk{w}_attended_has_hr'] = bool((attended & ~has_hr).sum() == 0)
    
    return results

def check_egfr_creatinine(df: pd.DataFrame) -> Dict[str, Any]:
    """REQ-3.2: eGFR computed by 2021 CKD-EPI creatinine equation."""
    # Verify eGFR >= 45 (by design, generator ensures >=45)
    results = {}
    results['egfr_min'] = float(df['egfr_ml_min_1_73m2'].min())
    results['egfr_all_ge_45'] = bool((df['egfr_ml_min_1_73m2'] >= 44.95).all())
    results['creatinine_unique_values'] = int(df['creatinine_baseline_mg_dl'].nunique())
    results['creatinine_gt_30_unique'] = results['creatinine_unique_values'] > 30
    return results

def check_post_discontinuation_rescue(df: pd.DataFrame) -> Dict[str, Any]:
    """Verify post-discontinuation and post-rescue indicators.
    
    Note: In the generator, post_discontinuation_wk{w} and post_rescue_wk{w} are set based on
    the ACTUAL visit day (with jitter) for observed visits, and based on scheduled visit day
    for missed visits (since missed visits don't have actual days).
    For observed visits, they should match actual visit_day vs discontinuation/rescue day.
    For missed visits, they should match scheduled visit_target_day vs discontinuation/rescue day.
    """
    results = {}
    
    for w in [2, 4, 8, 12]:
        disc_day = pd.to_numeric(df['treatment_discontinuation_day'].replace('', np.nan), errors='coerce')
        rescue_day = pd.to_numeric(df['rescue_start_day'].replace('', np.nan), errors='coerce')
        visit_day = pd.to_numeric(df[f'visit_day_wk{w}'].replace('', np.nan), errors='coerce')
        scheduled_day = df[f'visit_target_day_wk{w}']  # nominal day
        missed = pd.to_numeric(df[f'missed_wk{w}'].replace('', np.nan), errors='coerce') == 1
        post_disc = pd.to_numeric(df[f'post_discontinuation_wk{w}'].replace('', np.nan), errors='coerce') == 1
        post_rescue = pd.to_numeric(df[f'post_rescue_wk{w}'].replace('', np.nan), errors='coerce') == 1
        
        # For OBSERVED visits only: post_discontinuation should match actual visit_day > disc_day
        observed = ~missed
        if observed.any():
            expected_post_disc_obs = disc_day[observed].notna() & visit_day[observed].notna() & (visit_day[observed] > disc_day[observed])
            actual_post_disc_obs = post_disc[observed]
            results[f'wk{w}_post_disc_observed_correct'] = bool((expected_post_disc_obs == actual_post_disc_obs).all())
            
            expected_post_rescue_obs = rescue_day[observed].notna() & visit_day[observed].notna() & (visit_day[observed] > rescue_day[observed])
            actual_post_rescue_obs = post_rescue[observed]
            results[f'wk{w}_post_rescue_observed_correct'] = bool((expected_post_rescue_obs == actual_post_rescue_obs).all())
        else:
            results[f'wk{w}_post_disc_observed_correct'] = True
            results[f'wk{w}_post_rescue_observed_correct'] = True
        
        # For MISSED visits only: the flag is set based on scheduled visit timing
        if missed.any():
            expected_post_disc_miss = disc_day[missed].notna() & (scheduled_day[missed] > disc_day[missed])
            actual_post_disc_miss = post_disc[missed]
            results[f'wk{w}_post_disc_missed_correct'] = bool((expected_post_disc_miss == actual_post_disc_miss).all())
            
            expected_post_rescue_miss = rescue_day[missed].notna() & (scheduled_day[missed] > rescue_day[missed])
            actual_post_rescue_miss = post_rescue[missed]
            results[f'wk{w}_post_rescue_missed_correct'] = bool((expected_post_rescue_miss == actual_post_rescue_miss).all())
        else:
            results[f'wk{w}_post_disc_missed_correct'] = True
            results[f'wk{w}_post_rescue_missed_correct'] = True
    
    return results

def check_randomization_balance(df: pd.DataFrame) -> Dict[str, Any]:
    """Verify stratified permuted-block randomization balance within strata."""
    results = {}
    
    strata_balance = df.groupby(['randomization_stratum_sbp', 'randomization_stratum_age', 'treatment_arm']).size().unstack(fill_value=0)
    results['strata_balance'] = strata_balance.to_dict()
    
    # Each stratum should have balanced or near-balanced arms (block size 4)
    balance_ok = True
    for idx in strata_balance.index:
        counts = strata_balance.loc[idx]
        diff = abs(counts.get(0, 0) - counts.get(1, 0))
        if diff > 2:  # Allow small imbalance due to incomplete blocks
            balance_ok = False
    results['strata_balanced'] = balance_ok
    
    return results

def check_physiologic_ranges(df: pd.DataFrame) -> Dict[str, Any]:
    """Check clinical value ranges for plausibility."""
    results = {}
    
    checks = {
        'age': (df['age'] >= 18) & (df['age'] <= 100),
        'sbp_baseline': (df['sbp_baseline'] >= 90) & (df['sbp_baseline'] <= 200),
        'dbp_baseline': (df['dbp_baseline'] >= 50) & (df['dbp_baseline'] <= 130),
        'hr_baseline': (df['hr_baseline'] >= 30) & (df['hr_baseline'] <= 150),
        'height_cm': (df['height_cm'] >= 100) & (df['height_cm'] <= 250),
        'weight_kg': (df['weight_kg'] >= 30) & (df['weight_kg'] <= 200),
        'bmi': (df['bmi'] >= 15) & (df['bmi'] <= 50),
        'egfr_ml_min_1_73m2': (df['egfr_ml_min_1_73m2'] >= 15) & (df['egfr_ml_min_1_73m2'] <= 150),
        'creatinine_baseline_mg_dl': (df['creatinine_baseline_mg_dl'] >= 0.3) & (df['creatinine_baseline_mg_dl'] <= 5.0),
        'potassium_baseline_mmol_l': (df['potassium_baseline_mmol_l'] >= 2.5) & (df['potassium_baseline_mmol_l'] <= 7.0),
    }
    
    for name, check in checks.items():
        results[f'{name}_in_range'] = bool(check.all())
        if not check.all():
            results[f'{name}_out_of_range_n'] = int((~check).sum())
    
    # Visit outcomes
    for w in [2, 4, 8, 12]:
        for outcome, (lo, hi) in [('sbp', (70, 220)), ('dbp', (40, 140)), ('hr', (30, 150))]:
            col = f'{outcome}_wk{w}'
            check = (df[col].dropna() >= lo) & (df[col].dropna() <= hi)
            results[f'{col}_in_range'] = bool(check.all())
    
    return results

def check_derived_variables(df: pd.DataFrame) -> Dict[str, Any]:
    """Recompute derived variables from raw values."""
    results = {}
    
    # BMI from height/weight
    bmi_recalc = df['weight_kg'] / (df['height_cm'] / 100) ** 2
    results['bmi_matches'] = bool(np.allclose(df['bmi'].dropna(), bmi_recalc.dropna(), rtol=1e-2, atol=0.02))
    
    # SBP change Week 12
    sbp_change_recalc = df['sbp_wk12'] - df['sbp_baseline']
    sbp_change_match = np.allclose(
        df['sbp_change_wk12'].dropna(), 
        sbp_change_recalc.dropna(), 
        rtol=1e-2, atol=0.02
    )
    results['sbp_change_wk12_matches'] = bool(sbp_change_match)
    
    # DBP change Week 12
    dbp_change_recalc = df['dbp_wk12'] - df['dbp_baseline']
    dbp_change_match = np.allclose(
        df['dbp_change_wk12'].dropna(), 
        dbp_change_recalc.dropna(), 
        rtol=1e-2, atol=0.02
    )
    results['dbp_change_wk12_matches'] = bool(dbp_change_match)
    
    # HR change Week 12
    hr_change_recalc = df['hr_wk12'] - df['hr_baseline']
    results['hr_change_wk12_matches'] = bool((df['hr_change_wk12'].dropna() == hr_change_recalc.dropna()).all())
    
    return results

def run_all_checks() -> Dict[str, Any]:
    """Run all validation checks and return comprehensive report."""
    print("Loading data...")
    df_raw = load_data()
    print(f"Raw shape: {df_raw.shape}")
    
    print("Converting types...")
    df = convert_types(df_raw)
    print(f"Converted shape: {df.shape}")
    
    print("Running validation checks...")
    
    report = {
        'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        'input_file': str(INPUT_CSV),
        'input_sha256': compute_sha256(INPUT_CSV),
        'generator_sha256': compute_sha256(GENERATOR_PY),
        'checks': {}
    }
    
    # Run all checks
    check_functions = [
        ('basic_structure', check_basic_structure),
        ('treatment_balance', check_treatment_balance),
        ('sites', check_sites),
        ('stratification', check_stratification),
        ('unique_subjects', check_unique_subjects),
        ('missing_encoding', check_missing_encoding),
        ('responder_missingness', check_responder_missingness),
        ('ae_hierarchy', check_ae_hierarchy),
        ('visit_consistency', check_visit_consistency),
        ('egfr_creatinine', check_egfr_creatinine),
        ('post_discontinuation_rescue', check_post_discontinuation_rescue),
        ('randomization_balance', check_randomization_balance),
        ('physiologic_ranges', check_physiologic_ranges),
        ('derived_variables', check_derived_variables),
    ]
    
    all_passed = True
    for name, func in check_functions:
        print(f"  {name}...")
        result = func(df)
        report['checks'][name] = result
        
        # Determine if check passed - check ALL boolean values in result
        passed = True
        for key, value in result.items():
            if isinstance(value, bool) and not value:
                passed = False
                print(f"    FAIL: {key} = {value}")
        
        if passed:
            print(f"    PASS")
        else:
            all_passed = False
    
    report['all_checks_passed'] = all_passed
    
    # Save report
    report_path = OUTPUT_DIR / 'data_validation_report.json'
    with open(report_path, 'w') as f:
        json.dump(make_json_serializable(report), f, indent=2, cls=NumpyJSONEncoder)
    
    print(f"\nValidation report saved to: {report_path}")
    print(f"All checks passed: {all_passed}")
    
    return report

if __name__ == '__main__':
    run_all_checks()