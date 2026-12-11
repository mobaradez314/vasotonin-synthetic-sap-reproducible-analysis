#!/usr/bin/env python3
"""
Verify report formats exist.
"""
from pathlib import Path

reports_dir = Path('reports')
expected = [
    'VASOTONIN_Clinical_Study_Report.md',
    'VASOTONIN_Clinical_Study_Report.html',
    'VASOTONIN_Clinical_Study_Report.docx',
    'VASOTONIN_Clinical_Study_Report.pdf'
]
for rpt in expected:
    assert (reports_dir / rpt).exists(), f'Missing report: {rpt}'
print('All 4 report formats verified')