#!/usr/bin/env python3
"""
Verify Outputs for VASOTONIN Analysis
Checks that all expected output files exist and have valid content.
"""

import json
import sys
from pathlib import Path

EXPECTED_OUTPUTS = [
    ("Data Validation", "results/local_only/data_validation_report.json"),
    ("Primary MMRM", "results/local_only/primary_mmrM_results.json"),
    ("Supporting Analyses", "results/local_only/supporting_analyses_results.json"),
    ("Secondary Endpoints", "results/local_only/secondary_endpoints_results.json"),
    ("Missing Data", "results/local_only/missing_data_results.json"),
    ("Safety", "results/local_only/safety_results.json"),
    ("Subgroups", "results/local_only/subgroup_results.json"),
    ("Independent Verification", "results/local_only/independent_verification.json"),
]

REQUIRED_KEYS = {
    "data_validation_report.json": ["all_checks_passed", "checks"],
    "primary_mmrM_results.json": ["week12_contrast", "covariance", "fixed_effects"],
    "supporting_analyses_results.json": ["complete_case_ancova", "marginal_ols_clustered"],
    "secondary_endpoints_results.json": ["dbp", "responder", "hr", "multiplicity"],
    "missing_data_results.json": ["missingness_inventory", "mar_mi", "mnar_sensitivity"],
    "safety_results.json": ["teae_summary", "named_ae_categories", "laboratory"],
    "subgroup_results.json": ["subgroups", "site_analysis"],
    "independent_verification.json": ["primary_mmrM", "independent_gls", "comparison"],
}

def verify_file(name: str, path: Path) -> tuple[bool, str]:
    """Verify a single output file."""
    if not path.exists():
        return False, f"File not found: {path}"
    
    try:
        with open(path, 'r') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return False, f"Invalid JSON: {e}"
    
    # Check required keys
    if path.name in REQUIRED_KEYS:
        for key in REQUIRED_KEYS[path.name]:
            if key not in data:
                return False, f"Missing required key: {key}"
    
    # Specific checks
    if path.name == "data_validation_report.json":
        if not data.get("all_checks_passed"):
            return False, "Data validation checks failed"
    
    if path.name == "primary_mmrM_results.json":
        contrast = data.get("week12_contrast", {})
        if "estimate" not in contrast or "se" not in contrast:
            return False, "Primary contrast missing estimate or SE"
    
    if path.name == "independent_verification.json":
        comp = data.get("comparison", {})
        if not comp.get("passed_tolerance"):
            return False, "Independent verification failed tolerance check"
    
    return True, "OK"

def main():
    """Verify all outputs."""
    cwd = Path(__file__).parent.parent
    print("="*60)
    print("VASOTONIN Output Verification")
    print("="*60)
    
    all_passed = True
    for name, rel_path in EXPECTED_OUTPUTS:
        path = cwd / rel_path
        success, message = verify_file(name, path)
        status = "✓" if success else "✗"
        print(f"  {status} {name}: {message}")
        if not success:
            all_passed = False
    
    print(f"\n{'='*60}")
    if all_passed:
        print("✓ ALL OUTPUTS VERIFIED SUCCESSFULLY")
        return 0
    else:
        print("✗ SOME OUTPUTS FAILED VERIFICATION")
        return 1

if __name__ == "__main__":
    sys.exit(main())