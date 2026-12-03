#!/usr/bin/env python3
"""
Documentation Negative Tests for PROJECT VASOTONIN

Injects representative defects into documentation and verifies that
the documentation_consistency_check.py detects them.

This validates that the checker is not just a hardcoded PASS generator.
"""

import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent

# Import the actual checker
sys.path.insert(0, str(REPO_ROOT / 'scripts'))
from documentation_consistency_check import (
    check_frozen_hashes,
    check_claim_ids_unique,
    check_markdown_links,
    check_evidence_paths,
    check_citation_cff,
    check_qualification_labels_consistent,
    check_no_obsolete_sha_in_docs,
    check_infographic_not_referenced_as_rendered,
    check_j2r_values_consistent,
    check_mnar_values_consistent,
    check_ci_run_current,
    check_release_manifest_populated,
    check_mnar_j2r_descriptions_current,
    check_archived_reports_labeled,
    check_no_premature_publication_claims,
    check_all_active_docs_exist,
)

def run_check_with_fixture(name, fixture_fn, expected_fail=True):
    """Run a check with a fixture and verify it fails/passes as expected."""
    print(f"\n{'='*60}")
    print(f"NEGATIVE TEST: {name}")
    print(f"{'='*60}")
    
    # Apply fixture
    fixture_fn()
    
    # Run all checks
    checks = [
        ("Frozen input hashes", check_frozen_hashes),
        ("Unique claim IDs", check_claim_ids_unique),
        ("All active docs exist", check_all_active_docs_exist),
        ("Markdown links resolve", check_markdown_links),
        ("Evidence paths exist", check_evidence_paths),
        ("CITATION.cff valid", check_citation_cff),
        ("Qualification labels consistent", check_qualification_labels_consistent),
        ("No obsolete SHA in docs", check_no_obsolete_sha_in_docs),
        ("Infographic properly deferred", check_infographic_not_referenced_as_rendered),
        ("J2R values consistent", check_j2r_values_consistent),
        ("MNAR values consistent", check_mnar_values_consistent),
        ("CI run ID current", check_ci_run_current),
        ("Release manifest populated", check_release_manifest_populated),
        ("MNAR/J2R descriptions current", check_mnar_j2r_descriptions_current),
        ("Archived reports labeled", check_archived_reports_labeled),
        ("No premature release claims", check_no_premature_publication_claims),
    ]
    
    any_failed = False
    for check_name, check_fn in checks:
        try:
            passed, msg = check_fn()
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"  {status} | {check_name}: {msg}")
            if not passed:
                any_failed = True
        except Exception as e:
            print(f"  ❌ FAIL | {check_name}: Exception: {e}")
            any_failed = True
    
    if expected_fail:
        if any_failed:
            print(f"\n✅ NEGATIVE TEST PASSED: Checker detected the injected defect")
            return True
        else:
            print(f"\n❌ NEGATIVE TEST FAILED: Checker did NOT detect the injected defect")
            return False
    else:
        if not any_failed:
            print(f"\n✅ POSITIVE TEST PASSED: No defects detected (as expected)")
            return True
        else:
            print(f"\n❌ POSITIVE TEST FAILED: Checker detected defects in clean state")
            return False

def fixture_obsolete_mnar_description():
    """Inject obsolete MNAR description into SCIENTIFIC_METHODS.md"""
    path = REPO_ROOT / 'docs/SCIENTIFIC_METHODS.md'
    content = path.read_text()
    # Replace corrected description with obsolete
    content = content.replace(
        'Shifts ONLY originally missing imputed values in treatment arm',
        'Shifts ALL treatment arm Week 12 values (not just originally missing)'
    )
    path.write_text(content)

def fixture_obsolete_j2r_description():
    """Inject obsolete J2R description into SCIENTIFIC_METHODS.md"""
    path = REPO_ROOT / 'docs/SCIENTIFIC_METHODS.md'
    content = path.read_text()
    content = content.replace(
        'Conditional longitudinal reference-based imputation (corrected)',
        'Simplified placebo-based prediction (approximate)'
    )
    path.write_text(content)

def fixture_empty_manifest():
    """Replace manifest with empty inventory"""
    path = REPO_ROOT / 'audit/release_candidate_manifest.json'
    manifest = json.loads(path.read_text())
    manifest['total_files'] = 0
    manifest['total_bytes'] = 0
    manifest['files'] = []
    path.write_text(json.dumps(manifest, indent=2))

def fixture_corrupt_manifest_hash():
    """Corrupt a SHA256 in the manifest"""
    path = REPO_ROOT / 'audit/release_candidate_manifest.json'
    manifest = json.loads(path.read_text())
    if manifest['files']:
        manifest['files'][0]['sha256'] = '0' * 64  # Invalid hash
    path.write_text(json.dumps(manifest, indent=2))

def fixture_outdated_commit_in_readme():
    """Add obsolete commit to README"""
    path = REPO_ROOT / 'README.md'
    content = path.read_text()
    content += '\n\n<!-- INJECTED: Obsolete commit 4fc5d0082834df44b22d48e4ffdd4bb38b57eb50 -->\n'
    path.write_text(content)

def fixture_broken_markdown_link():
    """Create broken markdown link in README"""
    path = REPO_ROOT / 'README.md'
    content = path.read_text()
    content += '\n[Broken Link](docs/nonexistent_file.md)\n'
    path.write_text(content)

def fixture_duplicate_claim_id():
    """Duplicate a claim ID in claim_evidence_matrix.csv"""
    path = REPO_ROOT / 'audit/claim_evidence_matrix.csv'
    content = path.read_text()
    # Add a duplicate CLM-001 line
    content += '\nCLM-001,"Duplicate claim",6.1,src/test.py,results/test.json,executable_output,IMPLEMENTED,\n'
    path.write_text(content)

def fixture_premature_citation():
    """Add premature date-released to CITATION.cff"""
    path = REPO_ROOT / 'CITATION.cff'
    content = path.read_text()
    if 'date-released' not in content:
        content = content.replace(
            'commit: "e5b50d43c3883b418644613bc0e45b3a389e1e91"',
            'commit: "e5b50d43c3883b418644613bc0e45b3a389e1e91"\ndate-released: "2026-12-03"'
        )
    path.write_text(content)

def fixture_unsupported_full_validation():
    """Add unsupported full validation claim to README"""
    path = REPO_ROOT / 'README.md'
    content = path.read_text()
    content += '\n\n**FULLY SCIENTIFICALLY VALIDATED** - All methods completely proven.\n'
    path.write_text(content)

def fixture_remove_scientific_methods():
    """Remove SCIENTIFIC_METHODS.md to test all_active_docs_exist"""
    path = REPO_ROOT / 'docs/SCIENTIFIC_METHODS.md'
    path.unlink()

def restore_all():
    """Restore all files from git"""
    subprocess.run(['git', 'checkout', '--', '.'], cwd=REPO_ROOT, check=True)

def main():
    """Run all negative tests."""
    print("=" * 70)
    print("DOCUMENTATION NEGATIVE TESTS")
    print("=" * 70)
    print("Testing that documentation_consistency_check.py detects real defects")
    print("=" * 70)
    
    import subprocess
    
    # First, ensure clean state
    restore_all()
    
    # Verify clean state passes
    print("\n>>> BASELINE CHECK (clean state should pass)")
    baseline_passed = run_check_with_fixture("Clean baseline", lambda: None, expected_fail=False)
    if not baseline_passed:
        print("❌ Baseline check failed - cannot run negative tests")
        restore_all()
        return 1
    
    # Define negative test fixtures
    fixtures = [
        ("Obsolete MNAR description in SCIENTIFIC_METHODS.md", fixture_obsolete_mnar_description),
        ("Obsolete J2R description in SCIENTIFIC_METHODS.md", fixture_obsolete_j2r_description),
        ("Empty release manifest", fixture_empty_manifest),
        ("Corrupted manifest SHA256", fixture_corrupt_manifest_hash),
        ("Obsolete commit in README", fixture_outdated_commit_in_readme),
        ("Broken markdown link in README", fixture_broken_markdown_link),
        ("Duplicate claim ID", fixture_duplicate_claim_id),
        ("Premature date-released in CITATION.cff", fixture_premature_citation),
        ("Unsupported full validation claim in README", fixture_unsupported_full_validation),
        ("Missing SCIENTIFIC_METHODS.md", fixture_remove_scientific_methods),
    ]
    
    results = []
    for name, fixture_fn in fixtures:
        restore_all()
        try:
            result = run_check_with_fixture(name, fixture_fn, expected_fail=True)
            results.append((name, result))
        except Exception as e:
            print(f"❌ ERROR in {name}: {e}")
            results.append((name, False))
        finally:
            restore_all()
    
    # Summary
    print("\n" + "=" * 70)
    print("NEGATIVE TEST SUMMARY")
    print("=" * 70)
    for name, passed in results:
        status = "✅ DETECTED" if passed else "❌ MISSED"
        print(f"  {status} | {name}")
    
    all_detected = all(r for _, r in results)
    print("=" * 70)
    if all_detected:
        print("ALL NEGATIVE TESTS PASSED: Checker detects all injected defects")
        return 0
    else:
        print("SOME NEGATIVE TESTS FAILED: Checker missed some defects")
        return 1

if __name__ == '__main__':
    import subprocess
    sys.exit(main())