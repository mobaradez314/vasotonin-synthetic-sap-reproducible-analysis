#!/usr/bin/env python3
"""
WEB_OPEN Analysis Pipeline for VASOTONIN Study
Runs the complete analysis using WEB_OPEN evidence mode with separate output directory.
"""

from __future__ import annotations
import sys
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

# WEB_OPEN scripts use web_open output directory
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

def run_script(name: str, script: str, cwd: Path, output_dir: Path) -> bool:
    """Run a single analysis script with WEB_OPEN output directory."""
    print(f"\n{'='*60}")
    print(f"Running: {name} (WEB_OPEN)")
    print(f"Script: {script}")
    print(f"{'='*60}")
    
    # Override OUTPUT_DIR in the script by setting environment
    env = {**__import__('os').environ, "WEB_OPEN_MODE": "web_open"}
    
    start = __import__('time').time()
    result = subprocess.run(
        [sys.executable, script],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=600,
        env=env
    )
    elapsed = __import__('time').time() - start
    
    if result.returncode == 0:
        print(f"✓ {name} completed in {elapsed:.1f}s")
        if result.stdout:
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
    """Run all analyses in WEB_OPEN mode."""
    cwd = Path(__file__).parent.parent
    output_dir = cwd / "results" / "web_open"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("="*60)
    print("VASOTONIN WEB_OPEN Analysis Pipeline")
    print("="*60)
    print(f"Working directory: {cwd}")
    print(f"Output directory: {output_dir}")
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
        success = run_script(name, script, cwd, output_dir)
        results.append((name, success))
    
    # Summary
    print(f"\n{'='*60}")
    print("WEB_OPEN PIPELINE SUMMARY")
    print(f"{'='*60}")
    
    all_passed = True
    for name, success in results:
        status = "PASS" if success else "FAIL"
        print(f"  {name}: {status}")
        if not success:
            all_passed = False
    
    if all_passed:
        print("\n✓ ALL WEB_OPEN ANALYSES COMPLETED SUCCESSFULLY")
        print(f"Results available in: {output_dir}/")
        return 0
    else:
        print("\n✗ SOME WEB_OPEN ANALYSES FAILED")
        return 1

if __name__ == "__main__":
    sys.exit(main())