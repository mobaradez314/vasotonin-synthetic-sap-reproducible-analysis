"""C31 artifact-level acceptance regressions; read only source science.
Run: python -m unittest tests/test_c31_publication_integrity.py -v

Environment variables:
- C30_ARCHIVE_PATH: Path to immutable C30 negative control archive (required for C30 test)
- C31_TEST_SCRATCH_DIR: Scratch directory for mutation tests (default: system temp)
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

R = Path(__file__).resolve().parents[1]
VERIFY = R / 'scripts/verify_report_formats.py'

# C30 archive path MUST be supplied via environment variable
# No fallback to private workstation paths
C30_ENV = os.environ.get('C30_ARCHIVE_PATH')
if C30_ENV:
    C30 = Path(C30_ENV)
else:
    C30 = None

# Configurable scratch directory via environment variable, fallback to system temp
SCRATCH_ENV = os.environ.get('C31_TEST_SCRATCH_DIR')
SCRATCH = Path(SCRATCH_ENV) if SCRATCH_ENV else Path(tempfile.gettempdir()) / 'c31_test_scratch'


class PublicationIntegrity(unittest.TestCase):
    def verify(self, *args):
        run = subprocess.run(
            [sys.executable, str(VERIFY), *map(str, args)],
            capture_output=True, text=True, timeout=180
        )
        self.assertTrue(run.stdout, run.stderr)
        return run.returncode, json.loads(run.stdout)

    def test_current_actual_exports_accept(self):
        rc, d = self.verify('--reports-dir', R / 'reports')
        self.assertEqual((rc, d['result'], d['errors']), (0, 'ACCEPT', []))
        self.assertEqual(d['pdf_embedded_figure_usages'], 11)
        self.assertEqual(d['pdf_overflow_words'], [])

    @unittest.skipIf(C30 is None, 'C30_ARCHIVE_PATH environment variable not set; C30 test skipped')
    def test_immutable_c30_actual_archive_rejects(self):
        assert C30 is not None
        self.assertTrue(C30.is_file(), f'C30 archive not found at {C30}')
        rc, d = self.verify('--archive', C30)
        self.assertEqual((rc, d['result']), (1, 'REJECT'))
        self.assertTrue({'5', '16', '26'}.issubset(d['pdf_page_defect_search']))

    def test_contradictory_markdown_mutation_rejects(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='c31-negative-', dir=SCRATCH) as td:
            out = Path(td)
            stem = 'VASOTONIN_Clinical_Study_Report'
            for suffix in ('md', 'html', 'docx', 'pdf'):
                shutil.copy2(R / 'reports' / f'{stem}.{suffix}', out / f'{stem}.{suffix}')
            shutil.copy2(R / 'reports/C31_scientific_source_manifest.json', out / 'C31_scientific_source_manifest.json')
            shutil.copytree(R / 'reports/figures', out / 'figures')
            md = out / f'{stem}.md'
            md.write_text(md.read_text() + '\nThree endpoints met multiplicity-controlled confirmatory criteria\n')
            rc, d = self.verify('--reports-dir', out)
            self.assertEqual((rc, d['result']), (1, 'REJECT'))
            self.assertTrue(any('md: forbidden' in e for e in d['errors']))
            self.assertTrue(any('Authoritative report Markdown hash mismatch' in e for e in d['errors']))


if __name__ == '__main__':
    unittest.main()
