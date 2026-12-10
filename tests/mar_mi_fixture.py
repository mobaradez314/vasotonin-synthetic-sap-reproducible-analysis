"""Deterministic completed-data fixtures for MAR MI production testing.
Replaces frozen CSV with minimal synthetic data; bypasses MICE for testing downstream components."""
import numpy as np
import pandas as pd


def mar_mi_fixture(seed=3283, n=272):
    """Create a deterministic dataset matching the frozen CSV structure."""
    rng = np.random.default_rng(seed)
    
    # Balanced randomization
    treatment = np.tile([0, 1], n // 2)
    rng.shuffle(treatment)
    
    # Sites
    site_id = rng.permutation(np.arange(n) % 12)
    site_labels = [f'S{s+1:02d}' for s in site_id]
    
    # Strata
    sbp_stratum = rng.binomial(1, 0.5, n)
    age_stratum = rng.binomial(1, 0.5, n)
    
    # Baseline SBP/DBP/HR
    sbp_base = rng.normal(150, 10, n)
    dbp_base = rng.normal(95, 7, n)
    hr_base = rng.normal(75, 8, n)
    
    # Week outcomes with missingness
    def visit_outcome(base, effect, sd, miss_frac):
        y = base + effect * treatment + rng.normal(0, sd, n)
        miss = rng.random(n) < miss_frac
        y[miss] = np.nan
        return y
    
    sbp_wk2 = visit_outcome(sbp_base, -2.0, 5.0, 0.02)
    sbp_wk4 = visit_outcome(sbp_base, -4.0, 6.0, 0.04)
    sbp_wk8 = visit_outcome(sbp_base, -6.0, 7.0, 0.06)
    sbp_wk12 = visit_outcome(sbp_base, -8.0, 8.0, 0.12)
    
    dbp_wk2 = visit_outcome(dbp_base, -1.0, 3.0, 0.02)
    dbp_wk4 = visit_outcome(dbp_base, -2.0, 4.0, 0.04)
    dbp_wk8 = visit_outcome(dbp_base, -3.0, 5.0, 0.06)
    dbp_wk12 = visit_outcome(dbp_base, -4.0, 6.0, 0.12)
    
    hr_wk2 = visit_outcome(hr_base, 0.5, 2.0, 0.02)
    hr_wk4 = visit_outcome(hr_base, 1.0, 3.0, 0.04)
    hr_wk8 = visit_outcome(hr_base, 1.5, 4.0, 0.06)
    hr_wk12 = visit_outcome(hr_base, 2.0, 5.0, 0.12)
    
    # Discontinuation/rescue indicators
    disc = rng.binomial(1, 0.1, n)
    rescue = rng.binomial(1, 0.1, n)
    
    # Post-discontinuation/rescue flags (only for missing visits)
    post_disc = {}
    post_rescue = {}
    for w in [2, 4, 8, 12]:
        post_disc[w] = ((np.isnan(eval(f'sbp_wk{w}'))) & (disc == 1)).astype(int)
        post_rescue[w] = ((np.isnan(eval(f'sbp_wk{w}'))) & (rescue == 1)).astype(int)
    
    # Missed flags
    missed = {}
    for w in [2, 4, 8, 12]:
        missed[w] = np.isnan(eval(f'sbp_wk{w}')).astype(int)
    
    # Demographics
    age = rng.normal(55, 12, n).clip(18, 80)
    sex = rng.choice(['Female', 'Male'], n)
    race = rng.choice(['White', 'Black', 'Asian', 'Other'], n, p=[0.7, 0.15, 0.1, 0.05])
    bmi = rng.normal(27, 4, n).clip(18.5, 35)
    
    # Labs
    egfr = rng.normal(90, 15, n).clip(45, 150)
    creatinine = rng.normal(1.0, 0.2, n).clip(0.5, 2.0)
    potassium = rng.normal(4.2, 0.4, n).clip(3.0, 5.5)
    alt = rng.normal(25, 10, n).clip(5, 100)
    
    # Safety
    any_teae = rng.binomial(1, 0.3, n)
    serious_ae = rng.binomial(1, 0.05, n)
    dizziness_ae = rng.binomial(1, 0.1, n)
    hypotension_ae = rng.binomial(1, 0.08, n)
    hyperkalemia_ae = rng.binomial(1, 0.05, n)
    cough_ae = rng.binomial(1, 0.07, n)
    headache_ae = rng.binomial(1, 0.12, n)
    fatigue_ae = rng.binomial(1, 0.15, n)
    other_ae = rng.binomial(1, 0.2, n)
    
    # Build DataFrame
    df = pd.DataFrame({
        'subject_id': [f'FIXTURE-{i:04d}' for i in range(n)],
        'site_id': site_labels,
        'randomization_stratum_sbp': ['high' if s else 'low' for s in sbp_stratum],
        'randomization_stratum_age': ['old' if s else 'young' for s in age_stratum],
        'randomization_sequence_in_stratum': np.arange(n) + 1,
        'treatment_arm': treatment,
        'treatment_label': ['Vasotonin' if t else 'Placebo' for t in treatment],
        'age': age, 'sex': sex, 'race': race, 'ethnicity': 'Hispanic',  # placeholder
        'height_cm': np.round(rng.normal(170, 10, n), 1),
        'weight_kg': np.round(rng.normal(75, 15, n), 1),
        'bmi': bmi, 'smoking_status': 'Never', 'alcohol_use': 'None',
        'sbp_baseline': sbp_base, 'dbp_baseline': dbp_base, 'hr_baseline': hr_base,
        'egfr_ml_min_1_73m2': egfr,
        'creatinine_baseline_mg_dl': creatinine,
        'potassium_baseline_mmol_l': potassium,
        'alt_baseline_u_l': alt,
        'total_cholesterol_mg_dl': rng.normal(200, 30, n),
        'ldl_cholesterol_mg_dl': rng.normal(120, 30, n),
        'diabetes': 0, 'ckd': 0, 'statin_use': 0, 'aspirin_use': 0, 'nsaid_use': 0,
        'treatment_discontinued': disc,
        'treatment_discontinuation_day': np.where(disc, rng.integers(1, 85, n), np.nan),
        'treatment_discontinuation_reason': np.where(disc, 'Adverse event', ''),
        'ae_discontinuation': rng.binomial(1, 0.02, n),
        'study_withdrawn': rng.binomial(1, 0.05, n),
        'study_withdrawal_day': np.where(rng.binomial(1, 0.05, n), rng.integers(1, 85, n), np.nan),
        'study_withdrawal_reason': 'Withdrawal',
        'rescue_antihypertensive': rescue,
        'rescue_start_day': np.where(rescue, rng.integers(1, 85, n), np.nan),
        'any_teae': any_teae, 'teae_count': any_teae,
        'serious_ae': serious_ae,
        'dizziness_ae': dizziness_ae, 'hypotension_ae': hypotension_ae,
        'hyperkalemia_ae': hyperkalemia_ae, 'cough_ae': cough_ae,
        'headache_ae': headache_ae, 'fatigue_ae': fatigue_ae, 'other_ae': other_ae,
        'sbp_wk2': sbp_wk2, 'sbp_wk4': sbp_wk4, 'sbp_wk8': sbp_wk8, 'sbp_wk12': sbp_wk12,
        'dbp_wk2': dbp_wk2, 'dbp_wk4': dbp_wk4, 'dbp_wk8': dbp_wk8, 'dbp_wk12': dbp_wk12,
        'hr_wk2': hr_wk2, 'hr_wk4': hr_wk4, 'hr_wk8': hr_wk8, 'hr_wk12': hr_wk12,
        'completed_study_followup': 1, 'completed_randomized_treatment': 1-disc,
        'sbp_change_wk12': sbp_wk12 - sbp_base,
        'dbp_change_wk12': dbp_wk12 - dbp_base,
        'hr_change_wk12': hr_wk12 - hr_base,
        'responder_wk12': np.where((~np.isnan(sbp_wk12)) & (~np.isnan(dbp_wk12)),
                                    ((sbp_wk12 < 140) & (dbp_wk12 < 90)).astype(float), np.nan),
        'sbp_controlled_wk12': np.where(~np.isnan(sbp_wk12), (sbp_wk12 < 140).astype(float), np.nan),
        'dbp_controlled_wk12': np.where(~np.isnan(dbp_wk12), (dbp_wk12 < 90).astype(float), np.nan),
        'creatinine_wk12_mg_dl': rng.normal(1.0, 0.2, n),
        'potassium_wk12_mmol_l': rng.normal(4.2, 0.4, n),
        'alt_wk12_u_l': rng.normal(25, 10, n),
    })
    
    # Add post-discontinuation/rescue columns
    for w in [2, 4, 8, 12]:
        df[f'post_discontinuation_wk{w}'] = post_disc[w]
        df[f'post_rescue_wk{w}'] = post_rescue[w]
        df[f'missed_wk{w}'] = missed[w]
        df[f'visit_target_day_wk{w}'] = [14*w] * n
        df[f'visit_day_wk{w}'] = np.where(missed[w], np.nan, rng.normal(14*w, 3, n))
        df[f'visit_date_wk{w}'] = np.where(missed[w], pd.NaT, pd.Timestamp('2024-01-01') + pd.to_timedelta(rng.normal(14*w, 3, n).astype(int), unit='D'))
        df[f'adherence_wk{w}'] = rng.uniform(0.5, 1.0, n)
    
    return df


if __name__ == '__main__':
    df = mar_mi_fixture()
    print(df.shape)
    print(df.dtypes.value_counts())
    print('Missing SBP wk12:', df['sbp_wk12'].isna().sum())
    print('Missing DBP wk12:', df['dbp_wk12'].isna().sum())
    print('Treatment balance:', df['treatment_arm'].value_counts().to_dict())
    print('Site balance:', df['site_id'].value_counts().sort_index().to_dict())
