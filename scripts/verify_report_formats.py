#!/usr/bin/env python3
"""
Verify report formats exist - simple existence check for CI.
"""
import sys
from pathlib import Path

reports_dir = Path('reports')
expected = [
    'VASOTONIN_Clinical_Study_Report.md',
    'VASOTONIN_Clinical_Study_Report.html',
    'VASOTONIN_Clinical_Study_Report.docx',
    'VASOTONIN_Clinical_Study_Report.pdf'
]

for rpt in expected:
    if not (reports_dir / rpt).exists():
        print(f'Missing report: {rpt}')
        sys.exit(1)

# Check figures
fig_dir = reports_dir / 'figures'
expected_figures = [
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

for fig in expected_figures:
    if not (fig_dir / fig).exists():
        print(f'Missing figure: {fig}')
        sys.exit(1)

print('All 4 report formats verified')
print(f'All {len(expected_figures)} figures verified')