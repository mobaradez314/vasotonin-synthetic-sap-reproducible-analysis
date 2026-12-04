#!/usr/bin/env python3
"""
Documentation Negative Tests for PROJECT VASOTONIN

Injects representative defects into documentation using truly isolated
temporary Git worktrees and verifies that the documentation_consistency_check.py
detects them.

This validates that the checker is not just a hardcoded PASS generator.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent

# Import the actual checker - we'll import it dynamically with a custom REPO_ROOT
sys.path.insert(0, str(REPO_ROOT / 'scripts'))


class IsolatedGitWorktree:
    """Context manager for isolated Git worktree execution."""
    
    def __init__(self, repo_root, commit=None):
        self.repo_root = Path(repo_root)
        self.commit = commit or self._get_head_commit()
        self.worktree_path = None
        self.temp_dir = None
    
    def _get_head_commit(self):
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=self.repo_root, capture_output=True, text=True, check=True
        )
        return result.stdout.strip()
    
    def __enter__(self):
        # Create temporary directory for worktree
        self.temp_dir = tempfile.mkdtemp(prefix="vasotonin_negtest_")
        self.worktree_path = Path(self.temp_dir) / "worktree"
        
        # Create git worktree at the exact commit
        subprocess.run(
            ["git", "worktree", "add", "--detach", str(self.worktree_path), self.commit],
            cwd=self.repo_root, check=True, capture_output=True
        )
        
        # Copy generated results (not tracked by git) to worktree
        self._copy_generated_results()
        
        return self
    
    def _copy_generated_results(self):
        """Copy generated results to worktree since they're gitignored."""
        results_src = self.repo_root / "results"
        results_dst = self.worktree_path / "results"
        if results_src.exists():
            shutil.copytree(results_src, results_dst, dirs_exist_ok=True)
    
    def run_all_checks(self):
        """Run all documentation checks against the worktree."""
        import importlib.util
        checker_path = self.worktree_path / 'scripts' / 'documentation_consistency_check.py'
        spec = importlib.util.spec_from_file_location("doc_check", checker_path)
        checker = importlib.util.module_from_spec(spec)
        checker.REPO_ROOT = self.worktree_path
        spec.loader.exec_module(checker)
        
        checks = [
            ("Frozen input hashes", checker.check_frozen_hashes),
            ("Unique claim IDs", checker.check_claim_ids_unique),
            ("All active docs exist", checker.check_all_active_docs_exist),
            ("Markdown links resolve", checker.check_markdown_links),
            ("Evidence paths exist", checker.check_evidence_paths),
            ("CITATION.cff valid", checker.check_citation_cff),
            ("Qualification labels consistent", checker.check_qualification_labels_consistent),
            ("No obsolete SHA in docs", checker.check_no_obsolete_sha_in_docs),
            ("Infographic properly deferred", checker.check_infographic_not_referenced_as_rendered),
            ("J2R values consistent", checker.check_j2r_values_consistent),
            ("MNAR values consistent", checker.check_mnar_values_consistent),
            ("CI run ID current", checker.check_ci_run_current),
            ("Release manifest populated", checker.check_release_manifest_populated),
            ("MNAR/J2R descriptions current", checker.check_mnar_j2r_descriptions_current),
            ("No premature release claims", checker.check_no_premature_publication_claims),
            ("Release status metadata current", checker.check_release_status_metadata_current),
            ("Scientific freeze manifest current", checker.check_scientific_freeze_manifest_current),
            # NEW CHECKS FOR TASK D
            ("Python vs R comparison correct", checker.check_python_vs_r_comparison),
            ("R vs R reference separate", checker.check_r_vs_reference_separately),
            ("MNAR delta grid complete", checker.check_mnar_delta_grid),
            ("README test counts correct", checker.check_readme_test_counts),
            ("No retired cross-mode claims", checker.check_no_retired_cross_mode_claims),
            ("Authoritative report link valid", checker.check_authoritative_report_link),
        ]
        
        results = {}
        for name, check_fn in checks:
            try:
                passed, msg = check_fn()
                results[name] = {"passed": passed, "message": msg}
            except Exception as e:
                results[name] = {"passed": False, "message": f"Exception: {e}"}
        return results
    
    def modify_file(self, rel_path, modify_fn):
        """Modify a file in the worktree."""
        full_path = self.worktree_path / rel_path
        if not full_path.exists():
            raise FileNotFoundError(f"File not found in worktree: {rel_path}")
        
        content = full_path.read_text()
        new_content = modify_fn(content)
        full_path.write_text(new_content)
        return full_path
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        # Remove worktree
        if self.worktree_path and self.worktree_path.exists():
            subprocess.run(
                ["git", "worktree", "remove", "--force", str(self.worktree_path)],
                cwd=self.repo_root, capture_output=True
            )
        # Clean up temp directory
        if self.temp_dir and Path(self.temp_dir).exists():
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        return False


def run_check_with_fixture(name, fixture_fn, expected_check, expected_fail=True):
    """Run a check with a fixture in isolated worktree."""
    print(f"\n{'='*60}")
    print(f"NEGATIVE TEST: {name}")
    print(f"{'='*60}")
    
    # Run in isolated worktree
    with IsolatedGitWorktree(REPO_ROOT) as worktree:
        # Apply fixture
        fixture_fn(worktree)
        
        # Run all checks
        results = worktree.run_all_checks()
        
        any_failed = False
        failed_checks = []
        for check_name, result in results.items():
            passed = result["passed"]
            msg = result["message"]
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"  {status} | {check_name}: {msg}")
            if not passed:
                any_failed = True
                failed_checks.append({"check": check_name, "reason": msg})
    
    # Verify the specific expected check failed
    if expected_fail:
        expected_failed = any(f["check"] == expected_check for f in failed_checks)
        if expected_failed:
            print(f"\n✅ NEGATIVE TEST PASSED: Checker detected the injected defect")
            print(f"   Target check '{expected_check}' correctly failed")
            return {"passed": True, "failed_checks": failed_checks, "target_check_failed": True}
        else:
            print(f"\n❌ NEGATIVE TEST FAILED: Checker did NOT detect the injected defect")
            print(f"   Target check '{expected_check}' did NOT fail (other checks may have: {', '.join(f['check'] for f in failed_checks) if failed_checks else 'none'})")
            return {"passed": False, "failed_checks": failed_checks, "target_check_failed": False}
    else:
        if not any_failed:
            print(f"\n✅ POSITIVE TEST PASSED: No defects detected (as expected)")
            return {"passed": True, "failed_checks": [], "target_check_failed": False}
        else:
            print(f"\n❌ POSITIVE TEST FAILED: Checker detected defects in clean state")
            return {"passed": False, "failed_checks": failed_checks, "target_check_failed": False}


def fixture_obsolete_mnar_description(worktree):
    """Inject obsolete MNAR description into SCIENTIFIC_METHODS.md"""
    def modify(content):
        # Replace the entire MNAR table section to present obsolete method as current
        old_section = """### MNAR Delta-Adjusted Sensitivity (Section 7.2)
|| Aspect | Implementation ||
|--------|----------------|
| **Grid** | δ ∈ {-10, -8, -6, -4, -2, 0, +2, +4, +6, +8, +10} |
| **Method** | Pattern-mixture (corrected) |
| **Correction** | Shifts ONLY originally missing imputed values in treatment arm |
| **SE** | Varies 1.017 → 1.058 across deltas |
| **Tipping Point** | None up to δ=+10 |
| **Interpretation** | Positive δ favors placebo (worse for treatment) |"""
        new_section = """### MNAR Delta-Adjusted Sensitivity (Section 7.2)
|| Aspect | Implementation ||
|--------|----------------|
| **Grid** | δ ∈ {-10, -8, -6, -4, -2, 0, +2, +4, +6, +8, +10} |
| **Method** | Pattern-mixture |
| **Correction** | Shifts all treated values in treatment arm (not just originally missing) |
| **SE** | Constant 1.017 across deltas |
| **Tipping Point** | δ=+2 |
| **Interpretation** | Positive δ favors placebo (worse for treatment) |"""
        return content.replace(old_section, new_section)
    worktree.modify_file('docs/SCIENTIFIC_METHODS.md', modify)


def fixture_obsolete_j2r_description(worktree):
    """Inject obsolete J2R description into SCIENTIFIC_METHODS.md"""
    def modify(content):
        return content.replace(
            'Conditional longitudinal reference-based imputation (corrected)',
            'Simplified placebo prediction (approximate)'
        )
    worktree.modify_file('docs/SCIENTIFIC_METHODS.md', modify)


def fixture_empty_manifest(worktree):
    """Replace manifest with empty inventory"""
    def modify(content):
        manifest = json.loads(content)
        manifest['total_files'] = 0
        manifest['total_bytes'] = 0
        manifest['files'] = []
        return json.dumps(manifest, indent=2)
    worktree.modify_file('audit/release_candidate_manifest.json', modify)


def fixture_corrupt_manifest_hash(worktree):
    """Corrupt a SHA256 in the manifest"""
    def modify(content):
        manifest = json.loads(content)
        if manifest['files']:
            manifest['files'][0]['sha256'] = '0' * 64  # Invalid hash
        return json.dumps(manifest, indent=2)
    worktree.modify_file('audit/release_candidate_manifest.json', modify)


def fixture_outdated_commit_in_readme(worktree):
    """Add obsolete commit to README"""
    def modify(content):
        return content + '\n\n<!-- INJECTED: Obsolete commit 4fc5d0082834df44b22d48e4ffdd4bb38b57eb50 -->\n'
    worktree.modify_file('README.md', modify)


def fixture_broken_markdown_link(worktree):
    """Create broken markdown link in README"""
    def modify(content):
        return content + '\n[Broken Link](docs/nonexistent_file.md)\n'
    worktree.modify_file('README.md', modify)


def fixture_duplicate_claim_id(worktree):
    """Duplicate a claim ID in claim_evidence_matrix.csv"""
    def modify(content):
        return content + '\nCLM-001,"Duplicate claim",6.1,src/test.py,results/test.json,executable_output,IMPLEMENTED,\n'
    worktree.modify_file('audit/claim_evidence_matrix.csv', modify)


def fixture_premature_citation(worktree):
    """Add premature date-released to CITATION.cff"""
    def modify(content):
        if 'date-released' not in content:
            # Add date-released after commit line
            return content.replace(
                'commit: "',
                'commit: "\ndate-released: "2026-12-03"\ncommit: "'
            ).replace(
                'date-released: "2026-12-03"\ncommit: "\ndate-released: "2026-12-03"\ncommit: "',
                'date-released: "2026-12-03"\ncommit: "'
            )
        return content
    worktree.modify_file('CITATION.cff', modify)


def fixture_unsupported_full_validation(worktree):
    """Add unsupported full validation claim to README"""
    def modify(content):
        return content + '\n\n**FULLY VALIDATED** - All methods completely proven.\n'
    worktree.modify_file('README.md', modify)


def fixture_remove_scientific_methods(worktree):
    """Remove SCIENTIFIC_METHODS.md to test all_active_docs_exist"""
    full_path = worktree.worktree_path / 'docs/SCIENTIFIC_METHODS.md'
    if not full_path.exists():
        raise FileNotFoundError("SCIENTIFIC_METHODS.md not found in worktree")
    full_path.unlink()


def fixture_old_ci_run_in_release_status(worktree):
    """Set old CI run ID in release_status.json"""
    def modify(content):
        return content.replace('47421195578', '47145185881')
    worktree.modify_file('audit/release_status.json', modify)


def fixture_old_candidate_in_scientific_freeze(worktree):
    """Set old candidate commit in scientific_freeze_manifest.json"""
    def modify(content):
        return content.replace('46818200437e05503ba171cea1e417a5d925a8e3', 'd99bf6480f7c8aa5bbebe700d6861723c3a294b2')
    worktree.modify_file('audit/scientific_freeze_manifest.json', modify)


# NEW FIXTURES FOR TASK D

def fixture_mislabelled_python_vs_r(worktree):
    """Inject mislabelled Python vs R comparison (claims 1e-11 diffs for Python vs R Full KR)"""
    def modify(content):
        # Find the Python vs R Full KR differences table and replace with 1e-11 values
        old = """**Differences (Python approx KR vs R Full KR):**
| Parameter | Python | R Full KR | Absolute Difference | Relative Difference |
|---|---|---|---|---|
| Estimate (mmHg) | −3.388666 | −3.388993 | 0.000327 | 0.0096% |
| SE (mmHg) | 0.998854 | 0.994547 | 0.004307 | 0.431% |
| DF | 248.0 | 258.406 | 10.406 | 4.20% |
| p-value | 0.000806 | 0.000760 | 0.000046 | — |"""
        new = """**Differences (Python approx KR vs R Full KR):**
| Parameter | Python | R Full KR | Absolute Difference | Relative Difference |
|---|---|---|---|---|
| Estimate (mmHg) | −3.388666 | −3.388993 | 2.86×10⁻¹¹ | 0.000001% |
| SE (mmHg) | 0.998854 | 0.994547 | 2.84×10⁻¹² | 0.0000003% |
| DF | 248.0 | 258.406 | 3.64×10⁻¹² | 0.000001% |
| p-value | 0.000806 | 0.000760 | 2.91×10⁻¹⁵ | — |"""
        return content.replace(old, new)
    worktree.modify_file('reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md', modify)


def fixture_invalid_mnar_delta_row(worktree):
    """Inject invalid MNAR delta row (δ = -5, which is not in the prespecified grid)"""
    def modify(content):
        # Add an invalid δ=-5 row to the MNAR table
        old = """| −6 | −4.510 | 1.033 | [−6.534, −2.486] | 1.25×10⁻⁵ |
| −4 | −4.281 | 1.024 | [−6.289, −2.274] | 2.92×10⁻⁵ |"""
        new = """| −6 | −4.510 | 1.033 | [−6.534, −2.486] | 1.25×10⁻⁵ |
| −5 | −4.395 | 1.029 | [−6.412, −2.379] | 2.12×10⁻⁵ |
| −4 | −4.281 | 1.024 | [−6.289, −2.274] | 2.92×10⁻⁵ |"""
        return content.replace(old, new)
    worktree.modify_file('reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md', modify)


def fixture_retired_cross_mode_in_readme(worktree):
    """Inject retired cross-mode equivalence claim as current in README"""
    def modify(content):
        # Add cross-mode claim in the qualification table
        return content.replace(
            '| Release Veto Gates | ✅ PASS | 3/3 gates passed |',
            '| Cross-Mode Equivalence | ✅ PASS | 8/8 outputs byte-identical |\n| Release Veto Gates | ✅ PASS | 3/3 gates passed |'
        )
    worktree.modify_file('README.md', modify)


def fixture_obsolete_readme_test_counts(worktree):
    """Inject obsolete test counts in README (9/9 instead of 8/8)"""
    def modify(content):
        return content.replace(
            'Negative Test Suite | ✅ PASS | 8/8 detect invalid implementations',
            'Negative Test Suite | ✅ PASS | 9/9 detect invalid implementations'
        ).replace(
            '10/10',
            '10/10 (was 9/9 historically)'  # Keep R count but add confusing note
        )
    worktree.modify_file('README.md', modify)


def fixture_missing_authoritative_report_link(worktree):
    """Remove the authoritative final report link from README"""
    def modify(content):
        # Remove the link to the authoritative final report
        return content.replace(
            '**[reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md](reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md)**',
            ''
        ).replace(
            'reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md',
            ''
        )
    worktree.modify_file('README.md', modify)


def fixture_merged_r_vs_r_into_python_vs_r(worktree):
    """Merge R vs R reference into Python vs R section (conflating the two)"""
    def modify(content):
        # Remove the R vs R reference section entirely
        old = """### 3.3 R Computation vs Archived R Reference (Reproducibility)

This comparison evaluates the numerical reproducibility of the R `mmrm` package execution against the frozen archived reference results (`audit/independent_statistical_validation/r_mmrm_validation_results.json`, SHA256: `c059c27ff18d0dd9ca7763b442ccbdcf94aacebc7ea979f9d7e57ae0552bd0d2`).

| Check | Elements | Max Abs Diff | Max Rel Diff | Tolerance | Status |
|---|---|---|---|---|---|
| KR Contrast | 4 stats | < 1×10⁻¹⁰ | < 1×10⁻¹² | 1×10⁻⁶ / 1×10⁻⁶ | ✅ PASS |
| Satterthwaite Contrast | 4 stats | < 1×10⁻¹⁰ | < 1×10⁻¹² | 1×10⁻⁶ / 1×10⁻⁶ | ✅ PASS |
| KR Covariance | 16 elements | 4.03×10⁻¹¹ | 1.40×10⁻¹² | 1×10⁻⁴ / 1×10⁻⁴ | ✅ PASS |
| Satterthwaite Covariance | 16 elements | 4.03×10⁻¹¹ | 1.40×10⁻¹² | 1×10⁻⁴ / 1×10⁻⁴ | ✅ PASS |
| KR Fixed Effects | 25 coeffs | 4.46×10⁻¹¹ | 3.75×10⁻¹¹ | 1×10⁻⁴ / 1×10⁻⁴ | ✅ PASS |
| Satterthwaite Fixed Effects | 25 coeffs | 4.46×10⁻¹¹ | 3.75×10⁻¹¹ | 1×10⁻⁴ / 1×10⁻⁴ | ✅ PASS |

**Interpretation:** The R `mmrm` package produces bitwise-reproducible results against the frozen reference. All differences are at floating-point precision (~10⁻¹¹), confirming the R validation is numerically stable and reproducible. This is a **within-R reproducibility comparison** and should not be conflated with the **Python-vs-R methodological comparison** in Section 3.1.

### 3.4 Summary"""
        new = """### 3.4 Summary"""
        return content.replace(old, new)
    worktree.modify_file('reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md', modify)


def main():
    """Run all negative tests."""
    print("=" * 70)
    print("DOCUMENTATION NEGATIVE TESTS (TRULY ISOLATED)")
    print("=" * 70)
    print("Testing that documentation_consistency_check.py detects real defects")
    print("Using isolated Git worktrees - production checkout untouched")
    print("=" * 70)
    
    # First, ensure clean state passes
    print("\n>>> BASELINE CHECK (clean state should pass)")
    baseline_result = run_check_with_fixture("Clean baseline", lambda w: None, "N/A", expected_fail=False)
    if not baseline_result["passed"]:
        print("❌ Baseline check failed - cannot run negative tests")
        return 1
    
    # Define negative test fixtures with their expected target checks
    fixtures = [
        ("Obsolete MNAR description in SCIENTIFIC_METHODS.md", 
         fixture_obsolete_mnar_description, 
         "MNAR/J2R descriptions current"),
        ("Obsolete J2R description in SCIENTIFIC_METHODS.md", 
         fixture_obsolete_j2r_description, 
         "MNAR/J2R descriptions current"),
        ("Empty release manifest", 
         fixture_empty_manifest, 
         "Release manifest populated"),
        ("Corrupted manifest SHA256", 
         fixture_corrupt_manifest_hash, 
         "Release manifest populated"),
        ("Obsolete commit in README", 
         fixture_outdated_commit_in_readme, 
         "No obsolete SHA in docs"),
        ("Broken markdown link in README", 
         fixture_broken_markdown_link, 
         "Markdown links resolve"),
        ("Duplicate claim ID", 
         fixture_duplicate_claim_id, 
         "Unique claim IDs"),
        ("Premature date-released in CITATION.cff", 
         fixture_premature_citation, 
         "CITATION.cff valid"),
        ("Unsupported full validation claim in README", 
         fixture_unsupported_full_validation, 
         "Qualification labels consistent"),
        ("Missing SCIENTIFIC_METHODS.md", 
         fixture_remove_scientific_methods, 
         "All active docs exist"),
        ("Old CI run in release_status.json", 
         fixture_old_ci_run_in_release_status, 
         "Release status metadata current"),
        ("Old candidate in scientific_freeze_manifest.json", 
         fixture_old_candidate_in_scientific_freeze, 
         "Scientific freeze manifest current"),
        # NEW FIXTURES FOR TASK D
        ("Mislabelled Python vs R comparison (1e-11 diffs)", 
         fixture_mislabelled_python_vs_r, 
         "Python vs R comparison correct"),
        ("Invalid MNAR delta row (δ=-5 not in grid)", 
         fixture_invalid_mnar_delta_row, 
         "MNAR delta grid complete"),
        ("Retired cross-mode claim in README", 
         fixture_retired_cross_mode_in_readme, 
         "No retired cross-mode claims"),
        ("Obsolete README test counts (9/9)", 
         fixture_obsolete_readme_test_counts, 
         "README test counts correct"),
        ("Missing authoritative report link", 
         fixture_missing_authoritative_report_link, 
         "Authoritative report link valid"),
        ("Conflated R vs R into Python vs R", 
         fixture_merged_r_vs_r_into_python_vs_r, 
         "R vs R reference separate"),
    ]
    
    results = []
    for name, fixture_fn, expected_check in fixtures:
        try:
            result = run_check_with_fixture(name, fixture_fn, expected_check, expected_fail=True)
            results.append((name, result["passed"], result["failed_checks"], result["target_check_failed"]))
        except Exception as e:
            print(f"❌ ERROR in {name}: {e}")
            results.append((name, False, [], False))
    
    # Summary
    print("\n" + "=" * 70)
    print("NEGATIVE TEST SUMMARY")
    print("=" * 70)
    for name, passed, failed_checks, target_failed in results:
        status = "✅ DETECTED" if passed else "❌ MISSED"
        target_status = " (target check ✓)" if target_failed else " (target check ✗)"
        print(f"  {status} | {name}{target_status}")
        for fc in failed_checks:
            print(f"       → {fc['check']}: {fc['reason'][:80]}...")
    
    all_detected = all(r[1] for r in results)
    all_targets_hit = all(r[3] for r in results)
    print("=" * 70)
    if all_detected and all_targets_hit:
        print("ALL NEGATIVE TESTS PASSED: Checker detects all injected defects with correct target checks")
        return 0
    else:
        if not all_detected:
            print("SOME NEGATIVE TESTS FAILED: Checker missed some defects")
        if not all_targets_hit:
            print("SOME TARGET CHECKS MISSED: Defects detected but not by the expected validation")
        return 1


if __name__ == '__main__':
    sys.exit(main())