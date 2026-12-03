#!/usr/bin/env python3
"""Generate release candidate manifest with actual file inventory."""

import hashlib
import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

REPO_ROOT = Path(__file__).parent.parent

# Files to include in release candidate manifest
INCLUDE_PATTERNS = [
    "*.md",
    "*.json",
    "*.py",
    "*.yml",
    "*.yaml",
    "*.txt",
    "*.cff",
    "LICENSE",
]

# Paths to exclude
EXCLUDE_PATHS = [
    "docs/archive",
    ".git",
    "results/local_only",
    "results/simulation",
    "evidence",
    "audit/rounds",
    "audit/final_verification_report.json",  # CI-generated
    "audit/final_verification_report.json*",  # CI-generated
    "audit/artifact_manifest.json",  # Historical, not release-candidate
    "audit/claim_evidence_matrix.csv",  # Updated by CI
    "audit/release_status.json",  # Updated by CI
    "audit/scientific_freeze_manifest.json",  # Updated by CI
    "audit/independent_challenge_results.json",  # CI-generated
    "audit/independent_challenge_results.json*",  # CI-generated
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    "*.pyc",
    "audit/release_candidate_manifest.json",  # Exclude self
]

# Classification mapping
CLASSIFICATION = {
    "README.md": "documentation",
    "LICENSE": "license",
    "CITATION.cff": "citation_metadata",
    "SECURITY.md": "security_policy",
    ".github/workflows/ci.yml": "ci_configuration",
    "requirements.txt": "dependencies",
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

def main():
    # Collect files (use set to deduplicate)
    seen_paths = set()
    files = []
    total_bytes = 0
    
    for pattern in INCLUDE_PATTERNS:
        for path in REPO_ROOT.rglob(pattern):
            if not path.is_file():
                continue
            if should_exclude(path):
                continue
            rel_path = path.relative_to(REPO_ROOT)
            path_str = str(rel_path)
            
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
    
    # Sort by path for reproducibility
    files.sort(key=lambda x: x["path"])
    
    # Get current commit
    current_commit = get_git_commit()
    
    manifest = {
        "project": "PROJECT VASOTONIN",
        "manifest_purpose": "Current release-candidate artifact inventory",
        "source_commit": current_commit,
        "scientific_freeze_commit": "4e0dac71b967b2b82967bddeeb255b486216b084",
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "total_files": len(files),
        "total_bytes": total_bytes,
        "status": "CURRENT_RELEASE_CANDIDATE",
        "files": files
    }
    
    # Write manifest
    manifest_path = REPO_ROOT / "audit" / "release_candidate_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    
    print(f"Generated manifest: {manifest_path}")
    print(f"Total files: {len(files)}")
    print(f"Total bytes: {total_bytes}")
    print(f"Source commit: {current_commit}")

if __name__ == "__main__":
    main()