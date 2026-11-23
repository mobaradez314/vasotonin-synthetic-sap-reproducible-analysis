#!/usr/bin/env python3
"""
Run All Analyses for VASOTONIN Study
Single-command execution of the complete analysis pipeline.
"""

import subprocess
import sys
from pathlib import Path
import time

SCRIPTS = [
    ("Data Validation", "src/ingest_validate/validate.py"),
    ("Primary MMRM", "src/mmrm/primary.py"),
    ("Supporting Analyses", "src/secondary/supporting.py"),
    ("Secondary Endpoints", "src/secondary/endpoints.py"),
    ("Missing Data (MI/MNAR)", "src/missingness/mi_mnar.py"),
    ("Safety", "src/safety/safety.py"),
    ("Subgroup Analyses", "src/subgroups/subgroups.py"),
    ("Independent Verification", "src/mmrm/independent_check.py"),
]

def run_script(name: str, script: str, cwd: Path) -> bool:
    """Run a single analysis script."""
    print(f"\n{'='*60}")
    print(f"Running: {name}")
    print(f"Script: {script}")
    print(f"{'='*60}")
    
    start = time.time()
    result = subprocess.run(
        [sys.executable, script],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=600
    )
    elapsed = time.time() - start
    
    if result.returncode == 0:
        print(f"✓ {name} completed in {elapsed:.1f}s")
        if result.stdout:
            # Print last few lines of output
            lines = result.stdout.strip().split('\n')
            for line in lines[-5:]:
                print(f"  {line}")
        return True
    else:
        print(f"✗ {name} FAILED after {elapsed:.1f}s")
        print(f"  Return code: {result.returncode}")
        if result.stderr:
            print(f"  Error: {result.stderr[:500]}")
        if result.stdout:
            print(f"  Output: {result.stdout[-500:]}")
        return False

def main():
    """Run all analyses in sequence."""
    cwd = Path(__file__).parent.parent
    print("="*60)
    print("VASOTONIN Analysis Pipeline - Full Run")
    print("="*60)
    print(f"Working directory: {cwd}")
    print(f"Python: {sys.executable}")
    
    # Check input files
    inputs = cwd / "inputs" / "frozen"
    required = [
        "VASOTONIN_Statistical_Analysis_Plan_v2.docx",
        "VASOTONIN_synthetic_corrected_v2.csv",
        "VASOTONIN_generate_corrected_v2.py",
    ]
    for f in required:
        if not (inputs / f).exists():
            print(f"ERROR: Missing input file: {f}")
            return 1
    
    print("\nAll input files present.")
    
    # Run all scripts
    results = []
    for name, script in SCRIPTS:
        success = run_script(name, script, cwd)
        results.append((name, success))
    
    # Summary
    print(f"\n{'='*60}")
    print("PIPELINE SUMMARY")
    print(f"{'='*60}")
    
    all_passed = True
    for name, success in results:
        status = "PASS" if success else "FAIL"
        print(f"  {name}: {status}")
        if not success:
            all_passed = False
    
    if all_passed:
        print("\n✓ ALL ANALYSES COMPLETED SUCCESSFULLY")
        print(f"Results available in: {cwd}/results/local_only/")
        return 0
    else:
        print("\n✗ SOME ANALYSES FAILED")
        return 1

if __name__ == "__main__":
    sys.exit(main())