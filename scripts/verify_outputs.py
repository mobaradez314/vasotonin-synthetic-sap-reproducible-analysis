#!/usr/bin/env python3
"""
Verify Outputs for VASOTONIN Analysis
Checks that all expected output files exist and have valid content.
Implements release veto gates per SAP Section 13.
"""

import json
import sys
import hashlib
from pathlib import Path

# Release veto configuration
RELEASE_VETO_ENABLED = True
REQUIRED_COMMIT_SHA = None  # Set to specific SHA for release locking

# Frozen input hashes (must match exactly)
FROZEN_INPUTS = {
    "inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx": "fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a",
    "inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv": "82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd",
    "inputs/frozen/VASOTONIN_generate_corrected_v2.py": "bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c",
}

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

def compute_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_frozen_inputs() -> tuple[bool, str]:
    """Verify frozen input integrity - RELEASE VETO GATE"""
    for rel_path, expected_hash in FROZEN_INPUTS.items():
        path = Path(rel_path)
        if not path.exists():
            return False, f"RELEASE VETO: Missing frozen input: {rel_path}"
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            return False, f"RELEASE VETO: Hash mismatch for {rel_path}: expected {expected_hash}, got {actual_hash}"
    return True, "Frozen inputs verified"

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
        # Check df_method is documented (SAP requires KR or Satterthwaite)
        if "df_method" not in contrast:
            return False, "Primary contrast missing df_method"

    if path.name == "independent_verification.json":
        comp = data.get("comparison", {})
        if not comp.get("passed_tolerance"):
            return False, "Independent verification failed tolerance check"

    return True, "OK"

def main():
    """Verify all outputs with release veto gates."""
    cwd = Path(__file__).parent.parent
    print("="*60)
    print("VASOTONIN Output Verification (with Release Veto Gates)")
    print("="*60)

    # RELEASE VETO GATE 1: Frozen input integrity
    print("\n[RELEASE VETO GATE 1] Frozen Input Integrity")
    success, message = verify_frozen_inputs()
    status = "✓" if success else "✗ RELEASE VETO"
    print(f"  {status} {message}")
    if not success:
        print("RELEASE VETO TRIGGERED: Frozen input integrity check failed")
        return 1

    # RELEASE VETO GATE 2: Output file existence and structure
    print("\n[RELEASE VETO GATE 2] Output File Verification")
    all_passed = True
    for name, rel_path in EXPECTED_OUTPUTS:
        path = cwd / rel_path
        success, message = verify_file(name, path)
        status = "✓" if success else "✗ RELEASE VETO"
        print(f"  {status} {name}: {message}")
        if not success:
            all_passed = False

    # RELEASE VETO GATE 3: Cross-mode comparison (if WEB_OPEN results exist)
    print("\n[RELEASE VETO GATE 3] Cross-Mode Comparison")
    cross_mode_outputs = [
        "data_validation_report.json",
        "primary_mmrM_results.json",
        "supporting_analyses_results.json",
        "secondary_endpoints_results.json",
        "missing_data_results.json",
        "safety_results.json",
        "subgroup_results.json",
        "independent_verification.json",
    ]
    cross_mode_passed = True
    for fname in cross_mode_outputs:
        local_file = cwd / f"results/local_only/{fname}"
        web_file = cwd / f"results/web_open/{fname}"
        if local_file.exists() and web_file.exists():
            with open(local_file) as f1, open(web_file) as f2:
                d1 = json.load(f1)
                d2 = json.load(f2)
            for d in [d1, d2]:
                if "timestamp" in d:
                    del d["timestamp"]
            if d1 == d2:
                print(f"  ✓ Cross-mode {fname} identical")
            else:
                print(f"  ✗ RELEASE VETO: Cross-mode {fname} differs")
                cross_mode_passed = False
                all_passed = False
        else:
            print(f"  ⊘ WEB_OPEN {fname} not available, skipping cross-mode check")
            # Don't fail if WEB_OPEN results don't exist - LOCAL_ONLY qualification doesn't require them
    if cross_mode_passed:
        print("  ✓ All cross-mode results identical")

    # RELEASE VETO GATE 4: Evidence provenance
    print("\n[RELEASE VETO GATE 4] Evidence Provenance")
    web_ledger = cwd / "evidence/web_open/ledger.csv"
    local_ledger = cwd / "evidence/local_only/ledger.csv"
    if web_ledger.exists() and local_ledger.exists():
        print("  ✓ Both evidence ledgers exist")
    else:
        print(f"  ✗ RELEASE VETO: Missing ledgers: web={web_ledger.exists()}, local={local_ledger.exists()}")
        all_passed = False

    print(f"\n{'='*60}")
    if all_passed:
        print("✓ ALL RELEASE VETO GATES PASSED")
        return 0
    else:
        print("✗ RELEASE VETO TRIGGERED: One or more gates failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())