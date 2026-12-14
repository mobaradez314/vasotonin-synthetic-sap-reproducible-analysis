import pandas as pd
import numpy as np

df = pd.read_csv('/home/mobaradez/.hermes/cache/scratch/vasotonin-figure-repair/inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv')

print('Total subjects:', len(df))
print('Treatment arm 0 (Placebo):', (df['treatment_arm'] == 0).sum())
print('Treatment arm 1 (Vasotonin):', (df['treatment_arm'] == 1).sum())
print()

for arm in [0, 1]:
    arm_df = df[df['treatment_arm'] == arm]
    print('Arm {} (n={}):'.format(arm, len(arm_df)))
    for col in ['completed_study_followup', 'completed_randomized_treatment', 'treatment_discontinued', 'rescue_antihypertensive', 'study_withdrawn']:
        print('  {}: 1={}, 0={}'.format(col, arm_df[col].sum(), (arm_df[col]==0).sum()))
    print('  Observed Week 12 SBP (not NaN): {}'.format(arm_df['sbp_wk12'].notna().sum()))
    print('  Observed Week 12 DBP (not NaN): {}'.format(arm_df['dbp_wk12'].notna().sum()))
    print('  Observed Week 12 HR (not NaN): {}'.format(arm_df['hr_wk12'].notna().sum()))
    all4 = ((arm_df['sbp_wk2'].notna()) & (arm_df['sbp_wk4'].notna()) & (arm_df['sbp_wk8'].notna()) & (arm_df['sbp_wk12'].notna())).sum()
    print('  All 4 SBP visits complete: {}'.format(all4))
    print()

for v in [2, 4, 8, 12]:
    col = 'sbp_wk{}'.format(v)
    total_missing = df[col].isna().sum()
    pct = total_missing / len(df) * 100
    print('Week {} SBP missing: {} ({:.1f}%)'.format(v, total_missing, pct))

print()
print('Overlap discontinued AND rescue:')
for arm in [0, 1]:
    arm_df = df[df['treatment_arm'] == arm]
    overlap = ((arm_df['treatment_discontinued'] == 1) & (arm_df['rescue_antihypertensive'] == 1)).sum()
    print('  Arm {}: {}'.format(arm, overlap))

# Subject-level reconciliation data
print()
print('=== SUBJECT-LEVEL RECONCILIATION ===')
# Create reconciliation dataframe
recon = pd.DataFrame()
recon['subject_id'] = df['subject_id']
recon['treatment_arm'] = df['treatment_arm']
recon['randomized'] = 1
recon['completed_study_followup'] = df['completed_study_followup']
recon['completed_randomized_treatment'] = df['completed_randomized_treatment']
recon['treatment_discontinued'] = df['treatment_discontinued']
recon['rescue_antihypertensive'] = df['rescue_antihypertensive']
recon['study_withdrawn'] = df['study_withdrawn']
recon['sbp_wk12_observed'] = df['sbp_wk12'].notna().astype(int)
recon['dbp_wk12_observed'] = df['dbp_wk12'].notna().astype(int)
recon['hr_wk12_observed'] = df['hr_wk12'].notna().astype(int)
recon['all_4_sbp_complete'] = ((df['sbp_wk2'].notna()) & (df['sbp_wk4'].notna()) & (df['sbp_wk8'].notna()) & (df['sbp_wk12'].notna())).astype(int)

# Save to CSV
output_path = '/home/mobaradez/.hermes/cache/scratch/vasotonin-figure-repair/figure_data'
import os
os.makedirs(output_path, exist_ok=True)
recon.to_csv(os.path.join(output_path, 'fig01_subject_reconciliation.csv'), index=False)
print('Subject reconciliation CSV saved to', os.path.join(output_path, 'fig01_subject_reconciliation.csv'))