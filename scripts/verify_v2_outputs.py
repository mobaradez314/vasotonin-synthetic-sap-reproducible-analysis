#!/usr/bin/env python3
"""
Verify V2 Outputs for VASOTONIN Analysis
Checks that all expected V2 output files exist and have valid content.
Implements V2-specific validation gates.
"""

import json
import sys
import hashlib
from pathlib import Path

# Frozen input hashes (must match exactly)
FROZEN_INPUTS = {
    "inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx": "fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a",
    "inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv": "82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd",
    "inputs/frozen/VASOTONIN_generate_corrected_v2.py": "bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c",
}

V2_EXPECTED_OUTPUTS = [
    ("V2 MAR MI + MNAR", "results/local_only_v2/missing_data_results_v2.json"),
    ("V2 Secondary Endpoints", "results/local_only_v2/secondary_endpoints_results_v2.json"),
    ("V1 vs V2 Comparison", "results/local_only_v2/v1_v2_comparison.json"),
]

V2_REQUIRED_KEYS = {
    "missing_data_results_v2.json": ["missingness_inventory", "mar_mi", "mnar_sensitivity"],
    "secondary_endpoints_results_v2.json": ["dbp", "responder", "hr", "multiplicity"],
    "v1_v2_comparison.json": ["v1_mar_mi", "v2_mar_mi", "v1_mnar", "v2_mnar"],
}

def compute_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_frozen_inputs() -> tuple[bool, str]:
    """Verify frozen input integrity - V2 GATE 1"""
    for rel_path, expected_hash in FROZEN_INPUTS.items():
        path = Path(rel_path)
        if not path.exists():
            return False, f"V2 GATE 1 FAIL: Missing frozen input: {rel_path}"
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            return False, f"V2 GATE 1 FAIL: Hash mismatch for {rel_path}: expected {expected_hash}, got {actual_hash}"
    return True, "V2 GATE 1 PASS: Frozen inputs verified"

def verify_v2_file(name: str, path: Path) -> tuple[bool, str]:
    """Verify a single V2 output file."""
    if not path.exists():
        return False, f"File not found: {path}"

    try:
        with open(path, 'r') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return False, f"Invalid JSON: {e}"

    # Check required keys
    if path.name in V2_REQUIRED_KEYS:
        for key in V2_REQUIRED_KEYS[path.name]:
            if key not in data:
                return False, f"Missing required key: {key}"

    # Specific V2 checks
    if path.name == "missing_data_results_v2.json":
        mar = data.get("mar_mi", {})
        # Check V2-specific: FMI should be realistic (>0.05, not near-zero like V1)
        fmi = mar.get("fmi", 0)
        if fmi < 0.05:
            return False, f"V2 GATE 2 FAIL: FMI too low ({fmi:.4f}) - indicates simplified imputation, not proper MICE"
        # Check convergence diagnostics exist
        if "convergence_diagnostics" not in mar:
            return False, "V2 GATE 2 FAIL: Missing convergence diagnostics"
        # Check R-hat < 1.1
        for var, diag in mar["convergence_diagnostics"].items():
            rhat = diag.get("r_hat", 999)
            if rhat >= 1.1:
                return False, f"V2 GATE 2 FAIL: R-hat >= 1.1 for {var}: {rhat}"
        # Check donor pool size
        if mar.get("donor_pool_size") != 5:
            return False, f"V2 GATE 2 FAIL: donor_pool_size not 5: {mar.get('donor_pool_size')}"
        # Check iterations
        if mar.get("n_iterations") != 10:
            return False, f"V2 GATE 2 FAIL: n_iterations not 10: {mar.get('n_iterations')}"

    if path.name == "secondary_endpoints_results_v2.json":
        # Check fixed-sequence gates
        gates = data.get("multiplicity", {}).get("stages", [])
        if len(gates) < 4:
            return False, "V2 GATE 2 FAIL: Missing fixed-sequence stages"
        # Stages 1-3 should pass
        for i in range(3):
            if not gates[i].get("gate_passed", False):
                return False, f"V2 GATE 2 FAIL: Fixed-sequence stage {i+1} should pass but didn't"
        # Stage 4 (HR) should not pass
        if gates[3].get("gate_passed", True):
            return False, "V2 GATE 2 FAIL: HR stage should not pass (descriptive only)"
        # Responder should use t-distribution with realistic df
        resp = data.get("responder", {})
        rd_df = resp.get("rd_df", 0)
        or_df = resp.get("or_df", 0)
        if rd_df > 100000 or or_df > 100000:
            return False, f"V2 GATE 2 FAIL: Responder df inflated (RD={rd_df:.0f}, OR={or_df:.0f})"

    if path.name == "v1_v2_comparison.json":
        v1_fmi = data.get("v1_mar_mi", {}).get("fmi", 0)
        v2_fmi = data.get("v2_mar_mi", {}).get("fmi", 0)
        if v2_fmi <= v1_fmi * 10:
            return False, f"V2 GATE 2 FAIL: V2 FMI ({v2_fmi:.4f}) not substantially higher than V1 ({v1_fmi:.4f})"

    return True, "OK"

def main():
    """Verify all V2 outputs with V2-specific validation gates."""
    cwd = Path(__file__).parent.parent
    print("="*60)
    print("VASOTONIN V2 Output Verification (V2-Specific Gates)")
    print("="*60)

    # V2 GATE 1: Frozen input integrity
    print("\n[V2 GATE 1] Frozen Input Integrity")
    success, message = verify_frozen_inputs()
    status = "✓" if success else "✗ V2 GATE 1 FAIL"
    print(f"  {status} {message}")
    if not success:
        print("V2 VERIFICATION FAILED: Frozen input integrity check failed")
        return 1

    # V2 GATE 2: Output file existence, structure, and scientific validity
    print("\n[V2 GATE 2] V2 Output File Verification")
    all_passed = True
    for name, rel_path in V2_EXPECTED_OUTPUTS:
        path = cwd / rel_path
        success, message = verify_v2_file(name, path)
        status = "✓" if success else "✗ V2 GATE 2 FAIL"
        print(f"  {status} {name}: {message}")
        if not success:
            all_passed = False

    # V2 GATE 3: Evidence provenance
    print("\n[V2 GATE 3] Evidence Provenance")
    local_ledger = cwd / "evidence/local_only/ledger.csv"
    if local_ledger.exists():
        print("  ✓ LOCAL_ONLY evidence ledger exists")
    else:
        print(f"  ⚠ WARNING: Missing LOCAL_ONLY ledger: {local_ledger} (not a V2 gate failure)")

    print(f"\n{'='*60}")
    if all_passed:
        print("✓ ALL V2 VALIDATION GATES PASSED")
        return 0
    else:
        print("✗ V2 VERIFICATION FAILED: One or more V2 gates failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())