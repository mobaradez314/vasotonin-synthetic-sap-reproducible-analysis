#!/usr/bin/env python3
"""
Documentation Negative Tests for PROJECT VASOTONIN

Injects representative defects into documentation using isolated temporary
fixtures and verifies that the documentation_consistency_check.py detects them.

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
    check_all_active_docs_exist,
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
    check_no_premature_publication_claims,
    check_release_status_metadata_current,
    check_scientific_freeze_manifest_current,
)

class IsolatedFixture:
    """Context manager for isolated file modifications that auto-restores on exit."""
    
    def __init__(self, repo_root):
        self.repo_root = Path(repo_root)
        self.backups = {}
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.restore_all()
        return False
    
    def modify_file(self, rel_path, modify_fn):
        """Modify a file with a function that takes content and returns new content."""
        full_path = self.repo_root / rel_path
        if not full_path.exists():
            raise FileNotFoundError(f"File not found: {rel_path}")
        
        # Backup original content
        if rel_path not in self.backups:
            self.backups[rel_path] = full_path.read_text()
        
        content = full_path.read_text()
        new_content = modify_fn(content)
        full_path.write_text(new_content)
        return full_path
    
    def restore_all(self):
        """Restore all modified files to their original state."""
        for rel_path, original_content in self.backups.items():
            full_path = self.repo_root / rel_path
            full_path.write_text(original_content)
        self.backups.clear()

def run_check_with_fixture(name, fixture_fn, expected_fail=True):
    """Run a check with a fixture and verify it fails/passes as expected."""
    print(f"\n{'='*60}")
    print(f"NEGATIVE TEST: {name}")
    print(f"{'='*60}")
    
    # Apply fixture within isolated context
    with IsolatedFixture(REPO_ROOT) as fixture:
        fixture_fn(fixture)
        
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
            ("No premature release claims", check_no_premature_publication_claims),
            ("Release status metadata current", check_release_status_metadata_current),
            ("Scientific freeze manifest current", check_scientific_freeze_manifest_current),
        ]
        
        any_failed = False
        failed_checks = []
        for check_name, check_fn in checks:
            try:
                passed, msg = check_fn()
                status = "✅ PASS" if passed else "❌ FAIL"
                print(f"  {status} | {check_name}: {msg}")
                if not passed:
                    any_failed = True
                    failed_checks.append(check_name)
            except Exception as e:
                print(f"  ❌ FAIL | {check_name}: Exception: {e}")
                any_failed = True
                failed_checks.append(check_name)
    
    if expected_fail:
        if any_failed:
            print(f"\n✅ NEGATIVE TEST PASSED: Checker detected the injected defect")
            print(f"   Failed checks: {', '.join(failed_checks)}")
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

def fixture_obsolete_mnar_description(fixture):
    """Inject obsolete MNAR description into SCIENTIFIC_METHODS.md"""
    def modify(content):
        return content.replace(
            'Shifts ONLY originally missing imputed values in treatment arm',
            'Shifts ALL treatment arm Week 12 values (not just originally missing)'
        )
    fixture.modify_file('docs/SCIENTIFIC_METHODS.md', modify)

def fixture_obsolete_j2r_description(fixture):
    """Inject obsolete J2R description into SCIENTIFIC_METHODS.md"""
    def modify(content):
        return content.replace(
            'Conditional longitudinal reference-based imputation (corrected)',
            'Simplified placebo-based prediction (approximate)'
        )
    fixture.modify_file('docs/SCIENTIFIC_METHODS.md', modify)

def fixture_empty_manifest(fixture):
    """Replace manifest with empty inventory"""
    def modify(content):
        manifest = json.loads(content)
        manifest['total_files'] = 0
        manifest['total_bytes'] = 0
        manifest['files'] = []
        return json.dumps(manifest, indent=2)
    fixture.modify_file('audit/release_candidate_manifest.json', modify)

def fixture_corrupt_manifest_hash(fixture):
    """Corrupt a SHA256 in the manifest"""
    def modify(content):
        manifest = json.loads(content)
        if manifest['files']:
            manifest['files'][0]['sha256'] = '0' * 64  # Invalid hash
        return json.dumps(manifest, indent=2)
    fixture.modify_file('audit/release_candidate_manifest.json', modify)

def fixture_outdated_commit_in_readme(fixture):
    """Add obsolete commit to README"""
    def modify(content):
        return content + '\n\n<!-- INJECTED: Obsolete commit 4fc5d0082834df44b22d48e4ffdd4bb38b57eb50 -->\n'
    fixture.modify_file('README.md', modify)

def fixture_broken_markdown_link(fixture):
    """Create broken markdown link in README"""
    def modify(content):
        return content + '\n[Broken Link](docs/nonexistent_file.md)\n'
    fixture.modify_file('README.md', modify)

def fixture_duplicate_claim_id(fixture):
    """Duplicate a claim ID in claim_evidence_matrix.csv"""
    def modify(content):
        return content + '\nCLM-001,"Duplicate claim",6.1,src/test.py,results/test.json,executable_output,IMPLEMENTED,\n'
    fixture.modify_file('audit/claim_evidence_matrix.csv', modify)

def fixture_premature_citation(fixture):
    """Add premature date-released to CITATION.cff"""
    def modify(content):
        if 'date-released' not in content:
            return content.replace(
                'commit: "976241aab89af53b6292ec8c2f416acda833a35e"',
                'commit: "976241aab89af53b6292ec8c2f416acda833a35e"\ndate-released: "2026-12-03"'
            )
        return content
    fixture.modify_file('CITATION.cff', modify)

def fixture_unsupported_full_validation(fixture):
    """Add unsupported full validation claim to README"""
    def modify(content):
        return content + '\n\n**FULLY SCIENTIFICALLY VALIDATED** - All methods completely proven.\n'
    fixture.modify_file('README.md', modify)

def fixture_remove_scientific_methods(fixture):
    """Remove SCIENTIFIC_METHODS.md to test all_active_docs_exist"""
    full_path = REPO_ROOT / 'docs/SCIENTIFIC_METHODS.md'
    if not full_path.exists():
        raise FileNotFoundError("SCIENTIFIC_METHODS.md not found")
    # Backup
    fixture.backups['docs/SCIENTIFIC_METHODS.md'] = full_path.read_text()
    # Remove
    full_path.unlink()

def fixture_old_ci_run_in_release_status(fixture):
    """Set old CI run ID in release_status.json"""
    def modify(content):
        return content.replace('47177740751', '47145185881')
    fixture.modify_file('audit/release_status.json', modify)

def fixture_old_candidate_in_scientific_freeze(fixture):
    """Set old candidate commit in scientific_freeze_manifest.json"""
    def modify(content):
        return content.replace('976241aab89af53b6292ec8c2f416acda833a35e', '2f0fa9c4b35872248cad42c1f24ff20c3e9f081f')
    fixture.modify_file('audit/scientific_freeze_manifest.json', modify)

def main():
    """Run all negative tests."""
    print("=" * 70)
    print("DOCUMENTATION NEGATIVE TESTS")
    print("=" * 70)
    print("Testing that documentation_consistency_check.py detects real defects")
    print("=" * 70)
    
    # First, ensure clean state passes
    print("\n>>> BASELINE CHECK (clean state should pass)")
    baseline_passed = run_check_with_fixture("Clean baseline", lambda f: None, expected_fail=False)
    if not baseline_passed:
        print("❌ Baseline check failed - cannot run negative tests")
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
        ("Old CI run in release_status.json", fixture_old_ci_run_in_release_status),
        ("Old candidate in scientific_freeze_manifest.json", fixture_old_candidate_in_scientific_freeze),
    ]
    
    results = []
    for name, fixture_fn in fixtures:
        try:
            result = run_check_with_fixture(name, fixture_fn, expected_fail=True)
            results.append((name, result))
        except Exception as e:
            print(f"❌ ERROR in {name}: {e}")
            results.append((name, False))
    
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
    sys.exit(main())