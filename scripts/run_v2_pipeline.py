#!/usr/bin/env python3
"""
V2 Complete Pipeline Runner
Runs all V2 analyses in sequence
"""

import subprocess
import sys
from pathlib import Path

def run_cmd(cmd, cwd=None, description=""):
    """Run a command and return result."""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {cmd}")
    print(f"{'='*60}")
    
    result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    
    if result.stdout:
        print(result.stdout[-2000:])  # Last 2000 chars
    if result.stderr:
        print("STDERR:", result.stderr[-1000:])
    
    print(f"Exit code: {result.returncode}")
    return result.returncode == 0

def main():
    repo_root = Path(__file__).parent.parent
    
    print("="*60)
    print("VASOTONIN V2 COMPLETE PIPELINE")
    print("="*60)
    
    # 0. Primary MMRM (frozen, same as V1 - needed for multiplicity)
    success = run_cmd(
        "PYTHONPATH=src python -m src.mmrm.primary",
        cwd=repo_root,
        description="Primary MMRM (frozen, unchanged from V1)"
    )
    if not success:
        print("Primary MMRM FAILED")
        return 1
    
    # 1. V2 Missing Data Analyses (MAR MI + MNAR)
    success = run_cmd(
        "PYTHONPATH=src python -m src.missingness.mi_mnar_v2",
        cwd=repo_root,
        description="V2 MAR MI (PMM/MICE) + MNAR Sensitivity"
    )
    if not success:
        print("V2 Missing Data FAILED")
        return 1
    
    # 2. V2 Secondary Endpoints (DBP, Responder, HR, Multiplicity)
    success = run_cmd(
        "PYTHONPATH=src python -m src.secondary.endpoints_v2",
        cwd=repo_root,
        description="V2 Secondary Endpoints (DBP, Responder, HR, Multiplicity)"
    )
    if not success:
        print("V2 Secondary Endpoints FAILED")
        return 1
    
    # 3. V2 Independent R Validation (optional - only if R is available)
    import shutil
    if shutil.which("Rscript"):
        success = run_cmd(
            "Rscript scripts/v2_r_validation_focused.R",
            cwd=repo_root,
            description="V2 Independent R Validation (mice)"
        )
        if not success:
            print("V2 R Validation FAILED (non-blocking)")
            # Don't return 1 - R validation is optional in main pipeline
    else:
        print("Rscript not found - skipping V2 R Validation (handled by r-validation-v2 job)")
    
    # 4. V1 vs V2 Comparison (will run V1 pipeline if results don't exist)
    success = run_cmd(
        "PYTHONPATH=src python scripts/v1_v2_comparison.py",
        cwd=repo_root,
        description="V1 vs V2 Comprehensive Comparison"
    )
    if not success:
        print("V1 vs V2 Comparison FAILED")
        return 1
    
    # 5. V2 Verification
    success = run_cmd(
        "PYTHONPATH=src python scripts/verify_v2_outputs.py",
        cwd=repo_root,
        description="Verify V2 outputs (V2-specific validation gates)"
    )
    if not success:
        print("V2 Verification FAILED")
        return 1
    
    print("\n" + "="*60)
    print("V2 PIPELINE COMPLETE")
    print("="*60)
    
    return 0

if __name__ == '__main__':
    sys.exit(main())