#!/usr/bin/env python3
"""
Verify figures exist and match expected schema.
Uses VASOTONIN_FIG_DIR environment variable.
"""

import os
import sys
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))
from figure_data import FIG_DATA_DIR


def get_fig_dir() -> Path:
    return Path(os.environ.get('VASOTONIN_FIG_DIR', 'reports/figures'))


def verify_figures() -> bool:
    """Verify all expected figures exist."""
    fig_dir = get_fig_dir()
    expected = [
        'fig01_disposition.pdf', 'fig01_disposition.png',
        'fig02_sbp_profiles.pdf', 'fig02_sbp_profiles.png',
        'fig03_dbp_profiles.pdf', 'fig03_dbp_profiles.png',
        'fig04_forest_plot.pdf', 'fig04_forest_plot.png',
        'fig05_missingness.pdf', 'fig05_missingness.png',
        'fig06_mnar_delta.pdf', 'fig06_mnar_delta.png',
        'fig07_multiplicity.pdf', 'fig07_multiplicity.png',
        'fig08_sim_bias.pdf', 'fig08_sim_bias.png',
        'fig09_sim_coverage.pdf', 'fig09_sim_coverage.png',
        'fig10_sim_rejection.pdf', 'fig10_sim_rejection.png',
        'fig11_ai_workflow.pdf', 'fig11_ai_workflow.png'
    ]
    
    missing = []
    for fig in expected:
        p = fig_dir / fig
        if not p.exists():
            missing.append(fig)
        elif p.stat().st_size <= 1000:
            missing.append(f'{fig} (too small: {p.stat().st_size} bytes)')
    
    if missing:
        print("Missing or invalid figures:")
        for fig in missing:
            print(f"  {fig}")
        return False
    
    print(f"All {len(expected)} figures verified in {fig_dir}")
    return True


def verify_figure_data() -> bool:
    """Verify figure_data outputs exist."""
    required = [
        FIG_DATA_DIR / 'fig01_subject_reconciliation.csv',
        FIG_DATA_DIR / 'figure_data.json',
    ]
    
    missing = []
    for f in required:
        if not f.exists():
            missing.append(str(f))
    
    if missing:
        print("Missing figure_data files:")
        for f in missing:
            print(f"  {f}")
        return False
    
    print(f"Figure data verified in {FIG_DATA_DIR}")
    return True


def verify_figure_data_schema() -> bool:
    """Verify figure_data.json has expected schema."""
    import json
    
    path = FIG_DATA_DIR / 'figure_data.json'
    with open(path, 'r') as f:
        data = json.load(f)
    
    required_keys = [
        'timestamp_utc',
        'frozen_csv',
        'arm_summary',
        'missingness_by_visit',
        'longitudinal_means',
        'source_files',
        'source_hashes',
        'definitions',
        'simulation_verification',
        'overlaps',
    ]
    
    missing = [k for k in required_keys if k not in data]
    if missing:
        print(f"Missing keys in figure_data.json: {missing}")
        return False
    
    # Verify arm_summary has expected structure
    arm_summary = data['arm_summary']
    required_arm_keys = [
        'randomized',
        'completed_study_followup',
        'completed_randomized_treatment',
        'treatment_discontinued',
        'rescue_antihypertensive',
        'study_withdrawn',
        'observed_week12_sbp',
        'observed_week12_dbp',
        'observed_week12_hr',
        'all_4_sbp_complete',
        'overlap_discontinued_rescue',
    ]
    missing_arm = [k for k in required_arm_keys if k not in arm_summary]
    if missing_arm:
        print(f"Missing arm_summary keys: {missing_arm}")
        return False
    
    # Verify simulation verification
    sim_ver = data['simulation_verification']
    if not sim_ver.get('all_verified', False):
        print(f"Simulation verification failed: {sim_ver.get('missing_keys_or_metrics', [])}")
        return False
    
    print("figure_data.json schema verified")
    return True


def verify_subject_reconciliation() -> bool:
    """Verify subject reconciliation CSV has expected columns."""
    import pandas as pd
    
    path = FIG_DATA_DIR / 'fig01_subject_reconciliation.csv'
    df = pd.read_csv(path)
    
    required_cols = [
        'subject_id', 'treatment_arm', 'randomized',
        'completed_study_followup', 'completed_randomized_treatment',
        'treatment_discontinued', 'rescue_antihypertensive', 'study_withdrawn',
        'sbp_wk12_observed', 'dbp_wk12_observed', 'hr_wk12_observed',
        'all_4_sbp_complete', 'all_4_dbp_complete',
    ]
    
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        print(f"Missing columns in reconciliation CSV: {missing}")
        return False
    
    if len(df) != 272:
        print(f"Expected 272 subjects, got {len(df)}")
        return False
    
    print("Subject reconciliation CSV verified: 272 subjects, all columns present")
    return True


def main() -> int:
    """Main verification entry point."""
    all_ok = True
    
    print("=== Verifying figures ===")
    all_ok &= verify_figures()
    
    print("\n=== Verifying figure_data outputs ===")
    all_ok &= verify_figure_data()
    
    print("\n=== Verifying figure_data.json schema ===")
    all_ok &= verify_figure_data_schema()
    
    print("\n=== Verifying subject reconciliation CSV ===")
    all_ok &= verify_subject_reconciliation()
    
    if all_ok:
        print("\n=== ALL VERIFICATIONS PASSED ===")
        return 0
    else:
        print("\n=== VERIFICATION FAILED ===")
        return 1


if __name__ == '__main__':
    sys.exit(main())