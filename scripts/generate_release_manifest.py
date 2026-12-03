#!/usr/bin/env python3
"""Generate release candidate manifest with actual file inventory."""

import hashlib
import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

REPO_ROOT = Path(__file__).parent.parent

# Files to include in release candidate manifest - use git tracked files for completeness
INCLUDE_PATTERNS = [
    "*.md",
    "*.json",
    "*.py",
    "*.yml",
    "*.yaml",
    "*.txt",
    "*.cff",
    "*.docx",
    "*.csv",
    "LICENSE",
    "SECURITY.md",
]

# Paths to exclude with rationale
EXCLUDE_PATHS = [
    "docs/archive",                    # Historical superseded reports
    ".git",                            # Git metadata
    "results/local_only",              # Generated outputs (reproducible from frozen inputs)
    "results/simulation",              # Generated simulation outputs
    "evidence",                        # Provenance ledgers (not release artifacts)
    "audit/rounds",                    # Historical verification rounds
    "audit/final_verification_report.json",     # CI-generated
    "audit/final_verification_report.json*",    # CI-generated
    "audit/artifact_manifest.json",    # Historical, not release-candidate
    "audit/claim_evidence_matrix.csv", # Updated by CI
    "audit/release_status.json",       # Updated by CI
    "audit/scientific_freeze_manifest.json",    # Updated by CI
    "audit/independent_challenge_results.json", # CI-generated
    "audit/independent_challenge_results.json*", # CI-generated
    "__pycache__",                     # Python cache
    ".pytest_cache",                   # Pytest cache
    ".venv",                           # Virtual environment
    "venv",                            # Virtual environment
    "*.pyc",                           # Compiled Python
    "audit/release_candidate_manifest.json",    # Exclude self
]

# Classification mapping
CLASSIFICATION = {
    "README.md": "documentation",
    "LICENSE": "license",
    "SECURITY.md": "security_policy",
    "CITATION.cff": "citation_metadata",
    ".github/workflows/ci.yml": "ci_configuration",
    "requirements.txt": "dependencies",
    "requirements_spec.json": "dependencies_detailed",
    "config/analysis.yaml": "analysis_configuration",
    "config/local_only.yaml": "analysis_configuration",
    "config/seeds.yaml": "analysis_configuration",
    "config/software-versions.txt": "environment_specification",
    "config/web_open.yaml": "analysis_configuration",
    "inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx": "frozen_input_sap",
    "inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv": "frozen_input_dataset",
    "inputs/frozen/VASOTONIN_generate_corrected_v2.py": "frozen_input_generator",
    "inputs/manifest.json": "input_manifest",
}

# Mandatory frozen inputs that must be present
MANDATORY_FROZEN_INPUTS = [
    "inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx",
    "inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv",
    "inputs/frozen/VASOTONIN_generate_corrected_v2.py",
]

def get_classification(path_str):
    """Get artifact classification."""
    for pattern, cls in CLASSIFICATION.items():
        if path_str.endswith(pattern) or path_str == pattern:
            return cls
    if path_str.startswith("docs/"):
        return "documentation"
    if path_str.startswith("src/"):
        return "source_code"
    if path_str.startswith("scripts/"):
        return "scripts"
    if path_str.startswith("audit/"):
        return "audit_evidence"
    if path_str.startswith("results/"):
        return "results"
    if path_str.startswith("reports/"):
        return "reports"
    if path_str.startswith("config/"):
        return "configuration"
    if path_str.startswith("inputs/"):
        return "inputs"
    return "other"

def should_exclude(path):
    """Check if path should be excluded."""
    path_str = str(path)
    for excl in EXCLUDE_PATHS:
        if excl.endswith("*"):
            if path_str.startswith(excl[:-1]):
                return True
        elif excl in path_str:
            return True
    return False

def get_file_info(path):
    """Get file size and SHA256."""
    try:
        stat = path.stat()
        size = stat.st_size
        sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        return size, sha256
    except Exception as e:
        return None, str(e)

def get_git_commit():
    """Get current git commit."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT, capture_output=True, text=True, check=True
        )
        return result.stdout.strip()
    except:
        return "unknown"

def get_git_tracked_files():
    """Get all git-tracked files for comprehensive inventory."""
    try:
        result = subprocess.run(
            ["git", "ls-files"],
            cwd=REPO_ROOT, capture_output=True, text=True, check=True
        )
        return set(line.strip() for line in result.stdout.strip().split('\n') if line.strip())
    except:
        return set()

def main():
    # Collect files using both patterns and git-tracked files for completeness
    seen_paths = set()
    files = []
    total_bytes = 0
    
    # First, get all git-tracked files
    git_files = get_git_tracked_files()
    
    # Then filter by our include patterns and exclusions
    for path_str in sorted(git_files):
        path = REPO_ROOT / path_str
        if not path.is_file():
            continue
        if should_exclude(path):
            continue
        
        # Deduplicate
        if path_str in seen_paths:
            continue
        seen_paths.add(path_str)
        
        size, sha256 = get_file_info(path)
        if size is None:
            print(f"Warning: Could not read {path_str}: {sha256}")
            continue
        
        classification = get_classification(path_str)
        
        files.append({
            "path": path_str,
            "size_bytes": size,
            "sha256": sha256,
            "classification": classification
        })
        total_bytes += size
    
    # Verify mandatory frozen inputs are present
    missing_frozen = [f for f in MANDATORY_FROZEN_INPUTS if f not in seen_paths]
    if missing_frozen:
        print(f"ERROR: Missing mandatory frozen inputs: {missing_frozen}")
        return 1
    
    # Get current commit (source snapshot, not self-referential future commit)
    current_commit = get_git_commit()
    
    manifest = {
        "project": "PROJECT VASOTONIN",
        "manifest_purpose": "Current release-candidate artifact inventory",
        "source_snapshot_commit": current_commit,  # Snapshot commit, not self-referential
        "scientific_freeze_commit": "4e0dac71b967b2b82967bddeeb255b486216b084",
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "total_files": len(files),
        "total_bytes": total_bytes,
        "status": "CURRENT_RELEASE_CANDIDATE",
        "exclusions_documented": {
            "docs/archive": "Historical superseded reports",
            ".git": "Git metadata",
            "results/local_only": "Generated outputs (reproducible from frozen inputs)",
            "results/simulation": "Generated simulation outputs",
            "evidence": "Provenance ledgers (not release artifacts)",
            "audit/rounds": "Historical verification rounds",
            "audit/final_verification_report.json*": "CI-generated",
            "audit/artifact_manifest.json": "Historical, not release-candidate",
            "audit/claim_evidence_matrix.csv": "Updated by CI",
            "audit/release_status.json": "Updated by CI",
            "audit/scientific_freeze_manifest.json": "Updated by CI",
            "audit/independent_challenge_results.json*": "CI-generated",
            "__pycache__": "Python cache",
            ".pytest_cache": "Pytest cache",
            ".venv": "Virtual environment",
            "venv": "Virtual environment",
            "*.pyc": "Compiled Python",
            "audit/release_candidate_manifest.json": "Exclude self"
        },
        "mandatory_frozen_inputs_verified": MANDATORY_FROZEN_INPUTS,
        "files": files
    }
    
    # Write manifest
    manifest_path = REPO_ROOT / "audit" / "release_candidate_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    
    print(f"Generated manifest: {manifest_path}")
    print(f"Total files: {len(files)}")
    print(f"Total bytes: {total_bytes}")
    print(f"Source snapshot commit: {current_commit}")
    print(f"Mandatory frozen inputs verified: {len(MANDATORY_FROZEN_INPUTS)}")
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())