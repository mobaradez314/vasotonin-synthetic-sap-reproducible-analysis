#!/usr/bin/env python3
"""
Regression tests for figure source data integrity.

Tests:
- Wrong per-arm counts with same totals (Figure 1)
- Wrong simulation key mapping (Figures 8-10)
- Missing keys in simulation summary (Figures 8-10)
- Subject reconciliation CSV completeness (Figure 1)
- Figure data JSON schema compliance
"""

import pytest
import json
import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts'))
from figure_data import (
    load_frozen_csv,
    compute_arm_summary,
    compute_missingness_by_visit,
    load_simulation_summary,
    verify_simulation_keys,
    build_figure_summary,
    FIG_DATA_DIR,
)


class TestFigure1Disposition:
    """Tests for Figure 1: Participant Disposition."""

    @pytest.fixture(scope='class')
    def df(self):
        return load_frozen_csv()

    @pytest.fixture(scope='class')
    def arm_summary(self, df):
        return compute_arm_summary(df)

    def test_randomized_counts(self, arm_summary):
        """Total randomized should be 272 (136 each arm)."""
        assert arm_summary['randomized']['total'] == 272
        assert arm_summary['randomized']['0'] == 136
        assert arm_summary['randomized']['1'] == 136

    def test_treatment_discontinued_counts(self, arm_summary):
        """Discontinued should be 12/18 (Placebo/Vasotonin) from frozen CSV."""
        # These are the CORRECT values from frozen CSV
        assert arm_summary['treatment_discontinued']['0'] == 12
        assert arm_summary['treatment_discontinued']['1'] == 18
        # Total should be 30
        assert arm_summary['treatment_discontinued']['0'] + arm_summary['treatment_discontinued']['1'] == 30

    def test_rescue_medication_counts(self, arm_summary):
        """Rescue medication should be 15/12 (Placebo/Vasotonin) from frozen CSV."""
        assert arm_summary['rescue_antihypertensive']['0'] == 15
        assert arm_summary['rescue_antihypertensive']['1'] == 12
        # Total should be 27
        assert arm_summary['rescue_antihypertensive']['0'] + arm_summary['rescue_antihypertensive']['1'] == 27

    def test_study_withdrawn_counts(self, arm_summary):
        """Study withdrawn should be 9/6 (Placebo/Vasotonin) from frozen CSV."""
        assert arm_summary['study_withdrawn']['0'] == 9
        assert arm_summary['study_withdrawn']['1'] == 6
        # Total should be 15
        assert arm_summary['study_withdrawn']['0'] + arm_summary['study_withdrawn']['1'] == 15

    def test_completed_followup_counts(self, arm_summary):
        """Completed follow-up should be 127/130 (Placebo/Vasotonin)."""
        assert arm_summary['completed_study_followup']['0'] == 127
        assert arm_summary['completed_study_followup']['1'] == 130

    def test_completed_treatment_counts(self, arm_summary):
        """Completed randomized treatment should be 124/118 (Placebo/Vasotonin)."""
        assert arm_summary['completed_randomized_treatment']['0'] == 124
        assert arm_summary['completed_randomized_treatment']['1'] == 118

    def test_observed_week12_sbp(self, arm_summary):
        """Observed Week 12 SBP should be 119/121 (Placebo/Vasotonin)."""
        assert arm_summary['observed_week12_sbp']['0'] == 119
        assert arm_summary['observed_week12_sbp']['1'] == 121

    def test_overlap_discontinued_rescue(self, arm_summary):
        """Discontinuation AND rescue overlap should be 4/3 (Placebo/Vasotonin)."""
        assert arm_summary['overlap_discontinued_rescue']['0'] == 4
        assert arm_summary['overlap_discontinued_rescue']['1'] == 3

    def test_wrong_per_arm_same_total_fails(self, arm_summary):
        """Regression: wrong per-arm counts with same totals should fail."""
        # The OLD (wrong) values had discontinued 14/16 (total 30) - same total but wrong per-arm
        # The OLD (wrong) values had rescue 12/15 (total 27) - same total but wrong per-arm (swapped)
        # The OLD (wrong) values had withdrawn 7/8 (total 15) - same total but wrong per-arm
        
        # These should FAIL with correct frozen CSV values
        assert arm_summary['treatment_discontinued']['0'] != 14  # was 14, correct is 12
        assert arm_summary['treatment_discontinued']['1'] != 16  # was 16, correct is 18
        assert arm_summary['rescue_antihypertensive']['0'] != 12  # was 12, correct is 15
        assert arm_summary['rescue_antihypertensive']['1'] != 15  # was 15, correct is 12
        assert arm_summary['study_withdrawn']['0'] != 7  # was 7, correct is 9
        assert arm_summary['study_withdrawn']['1'] != 8  # was 8, correct is 6


class TestFigure5Missingness:
    """Tests for Figure 5: Missingness by Visit and Arm."""

    @pytest.fixture(scope='class')
    def df(self):
        return load_frozen_csv()

    @pytest.fixture(scope='class')
    def missingness(self, df):
        return compute_missingness_by_visit(df)

    def test_missingness_percentages(self, missingness):
        """Missingness percentages should match frozen CSV: 3.3%, 5.9%, 6.6%, 11.8%."""
        # Overall missingness (identical across arms for SBP/DBP/HR)
        assert missingness['sbp_wk2']['percent'] == 3.3
        assert missingness['sbp_wk4']['percent'] == 5.9
        assert missingness['sbp_wk8']['percent'] == 6.6
        assert missingness['sbp_wk12']['percent'] == 11.8

    def test_missingness_counts(self, missingness):
        """Missingness counts should match frozen CSV: 9, 16, 18, 32 out of 272."""
        assert missingness['sbp_wk2']['count'] == 9
        assert missingness['sbp_wk4']['count'] == 16
        assert missingness['sbp_wk8']['count'] == 18
        assert missingness['sbp_wk12']['count'] == 32


class TestSimulationKeyMapping:
    """Tests for Figures 8-10: Simulation explicit key mapping."""

    @pytest.fixture(scope='class')
    def sim_summary(self):
        return load_simulation_summary()

    def test_all_12_keys_present(self, sim_summary):
        """All 12 simulation keys must be present in performance data."""
        required_keys = [
            'null_mar_mmr', 'null_mar_mi',
            'null_mnar_delta_m5_mmr', 'null_mnar_delta_m5_mi',
            'nonnull_mar_mmr', 'nonnull_mar_mi',
            'nonnull_mnar_delta_m5_mmr', 'nonnull_mnar_delta_m5_mi',
            'null_mnar_delta_p5_mmr', 'null_mnar_delta_p5_mi',
            'nonnull_mnar_delta_p5_mmr', 'nonnull_mnar_delta_p5_mi',
        ]
        perf = sim_summary['performance']
        for key in required_keys:
            assert key in perf, f"Missing simulation key: {key}"

    def test_required_metrics_per_key(self, sim_summary):
        """Each key must have bias, coverage, rejection_rate, n_replicates."""
        required_metrics = ['bias', 'coverage', 'rejection_rate', 'n_replicates']
        perf = sim_summary['performance']
        for key in perf:
            for metric in required_metrics:
                assert metric in perf[key], f"Missing metric {metric} for key {key}"

    def test_replicate_counts(self, sim_summary):
        """Replicate counts: 4 keys at n=500, 8 keys at n=250, total 4000."""
        perf = sim_summary['performance']
        n_500 = sum(1 for k, v in perf.items() if v['n_replicates'] == 500)
        n_250 = sum(1 for k, v in perf.items() if v['n_replicates'] == 250)
        total_reps = sum(v['n_replicates'] for v in perf.values())
        
        assert n_500 == 4, f"Expected 4 keys with n=500, got {n_500}"
        assert n_250 == 8, f"Expected 8 keys with n=250, got {n_250}"
        assert total_reps == 4000, f"Expected 4000 total replicates, got {total_reps}"

    def test_wrong_key_mapping_fails(self, sim_summary):
        """Regression: wrong simulation key mapping should be detectable."""
        # If someone used a fallback or wrong mapping, keys would be missing
        missing = verify_simulation_keys(sim_summary)
        assert len(missing) == 0, f"Simulation key verification failed: {missing}"

    def test_mnar_delta_sign_convention(self, sim_summary):
        """MNAR delta: positive delta worsens BP (attenuates benefit)."""
        perf = sim_summary['performance']
        # Null MNAR delta=+5 MMRM should have positive bias (worse outcome)
        assert perf['null_mnar_delta_p5_mmr']['bias'] > 0
        # Null MNAR delta=-5 MMRM should have negative bias (better outcome)
        assert perf['null_mnar_delta_m5_mmr']['bias'] < 0


class TestFigureDataOutputs:
    """Tests for figure_data JSON and CSV outputs."""

    @pytest.fixture(scope='class')
    def df(self):
        return load_frozen_csv()

    @pytest.fixture(scope='class')
    def sim_summary(self):
        return load_simulation_summary()

    @pytest.fixture(scope='class')
    def figure_summary(self, df, sim_summary):
        return build_figure_summary(df=df, sim_summary=sim_summary)

    def test_figure_summary_structure(self, figure_summary):
        """figure_data.json must have all required top-level keys."""
        required_keys = [
            'timestamp_utc', 'frozen_csv', 'arm_summary',
            'missingness_by_visit', 'longitudinal_means',
            'source_files', 'source_hashes', 'definitions',
            'simulation_verification', 'overlaps',
        ]
        for key in required_keys:
            assert key in figure_summary, f"Missing key in figure_data.json: {key}"

    def test_source_hashes_present(self, figure_summary):
        """All source files must have SHA256 hashes."""
        hashes = figure_summary['source_hashes']
        required_hashes = [
            'frozen_csv_sha256',
            'primary_mmr_sha256',
            'mar_mi_sha256',
            'secondary_dbp_sha256',
            'secondary_hr_sha256',
            'responder_sha256',
            'multiplicity_sha256',
            'mnar_sensitivity_sha256',
            'simulation_summary_sha256',
            'v2_responder_sha256',
        ]
        for h in required_hashes:
            assert h in hashes, f"Missing hash: {h}"
            assert len(hashes[h]) == 64, f"Invalid SHA256 for {h}"

    def test_definitions_all_figures(self, figure_summary):
        """All 11 figures must have definitions."""
        defs = figure_summary['definitions']
        required_figs = [
            'fig01_disposition', 'fig02_sbp_profiles', 'fig03_dbp_profiles',
            'fig04_forest_plot', 'fig05_missingness', 'fig06_mnar_delta',
            'fig07_multiplicity', 'fig08_sim_bias', 'fig09_sim_coverage',
            'fig10_sim_rejection', 'fig11_ai_workflow',
        ]
        for fig in required_figs:
            assert fig in defs, f"Missing definition for {fig}"
            assert 'source' in defs[fig], f"Missing source for {fig}"
            assert 'note' in defs[fig], f"Missing note for {fig}"

    def test_simulation_verification_passed(self, figure_summary):
        """Simulation verification must pass (all 12 keys, 4000 replicates)."""
        sim_ver = figure_summary['simulation_verification']
        assert sim_ver['all_verified'] is True
        assert sim_ver['total_keys'] == 12
        assert sim_ver['total_replicates'] == 4000

    def test_overlaps_documented(self, figure_summary):
        """Flag overlaps must be documented."""
        overlaps = figure_summary['overlaps']
        assert 'discontinued_and_rescue' in overlaps
        assert overlaps['discontinued_and_rescue']['0'] == 4
        assert overlaps['discontinued_and_rescue']['1'] == 3


class TestSubjectReconciliationCSV:
    """Tests for fig01_subject_reconciliation.csv."""

    @pytest.fixture(scope='class')
    def recon_path(self):
        return FIG_DATA_DIR / 'fig01_subject_reconciliation.csv'

    def test_csv_exists(self, recon_path):
        assert recon_path.exists(), "Subject reconciliation CSV not found"

    def test_csv_columns(self, recon_path):
        df = pd.read_csv(recon_path)
        required_cols = [
            'subject_id', 'treatment_arm', 'randomized',
            'completed_study_followup', 'completed_randomized_treatment',
            'treatment_discontinued', 'rescue_antihypertensive', 'study_withdrawn',
            'sbp_wk12_observed', 'dbp_wk12_observed', 'hr_wk12_observed',
            'all_4_sbp_complete', 'all_4_dbp_complete',
        ]
        for col in required_cols:
            assert col in df.columns, f"Missing column: {col}"

    def test_csv_row_count(self, recon_path):
        df = pd.read_csv(recon_path)
        assert len(df) == 272, f"Expected 272 subjects, got {len(df)}"

    def test_csv_arm_split(self, recon_path):
        df = pd.read_csv(recon_path)
        assert (df['treatment_arm'] == 0).sum() == 136
        assert (df['treatment_arm'] == 1).sum() == 136

    def test_csv_flag_values(self, recon_path):
        df = pd.read_csv(recon_path)
        # All flags should be 0 or 1
        flag_cols = [
            'completed_study_followup', 'completed_randomized_treatment',
            'treatment_discontinued', 'rescue_antihypertensive', 'study_withdrawn',
            'sbp_wk12_observed', 'dbp_wk12_observed', 'hr_wk12_observed',
            'all_4_sbp_complete', 'all_4_dbp_complete',
        ]
        for col in flag_cols:
            assert df[col].isin([0, 1]).all(), f"Column {col} contains non-binary values"

    def test_csv_matches_frozen_counts(self, recon_path):
        df = pd.read_csv(recon_path)
        # Verify key counts match frozen CSV
        assert df['treatment_discontinued'].sum() == 30  # 12 + 18
        assert df['rescue_antihypertensive'].sum() == 27  # 15 + 12
        assert df['study_withdrawn'].sum() == 15  # 9 + 6
        assert df['sbp_wk12_observed'].sum() == 240  # 119 + 121


class TestFigureDataSchemaCompliance:
    """Tests ensuring figure_data.json schema compliance."""

    @pytest.fixture(scope='class')
    def figure_data_path(self):
        return FIG_DATA_DIR / 'figure_data.json'

    def test_json_valid(self, figure_data_path):
        """figure_data.json must be valid JSON."""
        with open(figure_data_path, 'r') as f:
            data = json.load(f)
        assert isinstance(data, dict)

    def test_no_null_required_fields(self, figure_data_path):
        """Required fields must not be null."""
        with open(figure_data_path, 'r') as f:
            data = json.load(f)
        
        # Check that key nested structures are not null
        assert data['frozen_csv'] is not None
        assert data['arm_summary'] is not None
        assert data['definitions'] is not None
        assert data['simulation_verification'] is not None

    def test_longitudinal_means_structure(self, figure_data_path):
        """Longitudinal means must have SBP, DBP, HR with visits 2,4,8,12."""
        with open(figure_data_path, 'r') as f:
            data = json.load(f)
        
        long = data['longitudinal_means']
        for var in ['sbp', 'dbp', 'hr']:
            assert var in long, f"Missing {var} in longitudinal_means"
            for v in [2, 4, 8, 12]:
                wk = f'wk{v}'
                assert wk in long[var], f"Missing {wk} for {var}"
                for arm in ['placebo', 'vasotonin']:
                    assert arm in long[var][wk], f"Missing {arm} for {var} {wk}"
                    for metric in ['n', 'mean', 'std', 'se']:
                        assert metric in long[var][wk][arm], f"Missing {metric} for {var} {wk} {arm}"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])