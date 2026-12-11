#!/usr/bin/env python3
"""
Verify figures exist.
"""
from pathlib import Path

fig_dir = Path('reports/figures')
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
for fig in expected:
    assert (fig_dir / fig).exists(), f'Missing figure: {fig}'
print(f'All {len(expected)} figures verified')