#!/usr/bin/env python3
"""
Verify simulation evidence integrity.
"""
from pathlib import Path

# Use rglob for recursive NPZ discovery (replicates may be in nested scenario dirs)
npz_files = list(Path('results/simulation_full_R37_optB/replicates').rglob('*.npz'))
assert len(npz_files) == 4000, f'Expected 4000 NPZ files, found {len(npz_files)}'
print(f'NPZ replicates: {len(npz_files)}')

checkpoint_files = list(Path('results/simulation_full_R37_optB/checkpoints').glob('*.json'))
assert len(checkpoint_files) == 12, f'Expected 12 checkpoints, found {len(checkpoint_files)}'
print(f'Checkpoints: {len(checkpoint_files)}')
print('Simulation evidence integrity verified')