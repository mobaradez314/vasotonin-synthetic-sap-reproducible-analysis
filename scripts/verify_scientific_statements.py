#!/usr/bin/env python3
"""
Verify key scientific statements in report.
"""
import json

# Check primary result
with open('results/primary_mmr_analysis.json') as f:
    primary = json.load(f)
assert abs(primary['estimate'] + 3.39) < 0.01, 'Primary MMRM estimate mismatch'
print(f'Primary MMRM: {primary["estimate"]:.2f} mmHg')

# Check DBP result
with open('results/secondary_dbp_analysis.json') as f:
    dbp = json.load(f)
assert abs(dbp['estimate'] + 2.51) < 0.01, 'DBP estimate mismatch'
print(f'DBP: {dbp["estimate"]:.2f} mmHg')

# Check multiplicity
with open('results/multiplicity_analysis.json') as f:
    mult = json.load(f)
assert 'primary_sbp_mmr' in mult['final_inference']
assert 'CONFIRMATORY' in mult['final_inference']['primary_sbp_mmr']
print('Multiplicity structure verified')

# Check simulation summary
with open('results/simulation_full_R37_optB/simulation_summary.json') as f:
    sim = json.load(f)
assert sim['total_replicates'] == 4000
print(f'Total simulation replicates: {sim["total_replicates"]}')

print('All key scientific statements verified')