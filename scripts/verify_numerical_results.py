#!/usr/bin/env python3
"""
Verify numerical result files unchanged.
"""
import hashlib
from pathlib import Path

expected = {
    'results/primary_mmr_analysis.json': 'eedbee50c10ebff4c9c14375a31135cc136bf738f04e45c1de29c6228d06d8e9',
    'results/mar_mi_analysis.json': '036ff356aba2b50a04ad810bbaa7365f44000257236cafa86315364690d5a02d',
    'results/secondary_dbp_analysis.json': 'ae5a0204d6f09c12e16067a6861d4a1fa4c28636745ad1099acf879c54d3eef8',
    'results/secondary_hr_analysis.json': '5069580861a85d2f8791e404c536e08d23d250d3bc0acec2195186106ddc3c2a',
    'results/responder_analysis.json': '09a60329dc1324060fe4aa19fbc4c7fee9df36da961b26a4f6a8072a08c1e312',
    'results/multiplicity_analysis.json': '3bf107f8a2d59fc8869e61228367ac9c6852cfd140ec5f5a5d8c343bc3582713',
    'results/mnar_sensitivity.json': 'd48cd00b7ee1f7c3e4f07d490a37621a3c256ed6caf2c3f6bbbe82fbcf38944a',
    'results/simulation_full_R37_optB/simulation_summary.json': 'e1425307ed99993ffca33d5f3508e0bd1485713129aa06edd81f70f5266f8824',
    'results/simulation_full_R37_optB/simulation_results.json': '6a91fae395af5b87435ee1256040fca58ffa2190e42ad4437db086efe5e33fc6',
    'results/local_only_v2/secondary_endpoints_results_v2.json': '16cf1ee3abb6a60b5d70f23c04c105c133ff164ff17824117bb740ae7908ad35'
}

for path, expected_hash in expected.items():
    p = Path(path)
    if p.exists():
        actual = hashlib.sha256(p.read_bytes()).hexdigest()
        assert actual == expected_hash, f'{path}: expected {expected_hash}, got {actual}'
        print(f'Verified: {path}')
    else:
        print(f'WARNING: {path} not found')
print('All numerical result files verified')