#!/usr/bin/env python3
"""
Documentation Consistency Checks for PROJECT VASOTONIN

Validates that all active documentation is internally consistent
and matches authoritative computational results.
"""

import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent

# Active documentation files to check
ACTIVE_DOCS = [
    "README.md",
    "docs/SCIENTIFIC_METHODS.md",
    "docs/ARCHITECTURE.md",
    "docs/PROJECT_STORY.md",
    "docs/KNOWLEDGE_PROVENANCE.md",
    "docs/AUTONOMY_AND_MODELS.md",
    "docs/REPRODUCIBILITY.md",
    "docs/SOURCE_EVIDENCE_LEDGER.md",
    "docs/protocol-deviations.md",
    "docs/study-limitations.md",
    "docs/data-dictionary.md",
    "docs/assumptions.md",
    "docs/analysis-plan-extraction.md",
]

CURRENT_CI_RUN = 47208350433
CURRENT_RELEASE_CANDIDATE = "d99bf6480f7c8aa5bbebe700d6861723c3a294b2"
SCIENTIFIC_FREEZE = "4e0dac71b967b2b82967bddeeb255b486216b084"
OBSOLETE_COMMITS = ['4fc5d008', '3dc01605', '2f0fa9c4', 'e5b50d43', '976241aa']

def check_frozen_hashes():
    """Verify frozen input SHA256 hashes match actual files."""
    expected = {
        'inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx': 'fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a',
        'inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv': '82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd',
        'inputs/frozen/VASOTONIN_generate_corrected_v2.py': 'bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c'
    }
    for path, expected_hash in expected.items():
        full_path = REPO_ROOT / path
        if not full_path.exists():
            return False, f"Missing frozen input: {path}"
        actual_hash = hashlib.sha256(full_path.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            return False, f"Hash mismatch for {path}: expected {expected_hash}, got {actual_hash}"
    return True, "All frozen input hashes verified"

def check_claim_ids_unique():
    """Verify claim IDs in claim_evidence_matrix.csv are unique."""
    path = REPO_ROOT / 'audit/claim_evidence_matrix.csv'
    if not path.exists():
        return False, "claim_evidence_matrix.csv not found"
    ids = set()
    with open(path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            cid = row['claim_id']
            if cid in ids:
                return False, f"Duplicate claim_id: {cid}"
            ids.add(cid)
    return True, f"All {len(ids)} claim IDs unique"

def check_all_active_docs_exist():
    """Verify all expected active documentation files exist."""
    missing = []
    for doc_path in ACTIVE_DOCS:
        if not (REPO_ROOT / doc_path).exists():
            missing.append(doc_path)
    if missing:
        return False, f"Missing active documentation: {missing}"
    return True, f"All {len(ACTIVE_DOCS)} active documentation files exist"

def check_markdown_links():
    """Verify all relative markdown links in all active docs resolve."""
    all_errors = []
    total_links = 0
    for doc_path in ACTIVE_DOCS:
        full_path = REPO_ROOT / doc_path
        if not full_path.exists():
            continue
        content = full_path.read_text()
        links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content)
        for text, link in links:
            if link.startswith('http') or link.startswith('#') or link.startswith('mailto:'):
                continue
            # Handle relative paths
            if link.startswith('docs/'):
                target = REPO_ROOT / link
            elif link.startswith('audit/'):
                target = REPO_ROOT / link
            elif link.startswith('scripts/'):
                target = REPO_ROOT / link
            elif link.startswith('assets/'):
                target = REPO_ROOT / link
            elif link.startswith('results/'):
                target = REPO_ROOT / link
            elif link.startswith('inputs/'):
                target = REPO_ROOT / link
            elif link.startswith('config/'):
                target = REPO_ROOT / link
            elif link.startswith('./'):
                target = REPO_ROOT / link[2:]
            else:
                continue
            if not target.exists():
                all_errors.append(f"Broken link in {doc_path}: [{text}]({link}) -> {target}")
            total_links += 1
    if all_errors:
        return False, "; ".join(all_errors[:5])
    return True, f"All {total_links} relative links resolve across {len(ACTIVE_DOCS)} active documents"

def check_evidence_paths():
    """Verify evidence paths referenced in claim_evidence_matrix.csv exist."""
    path = REPO_ROOT / 'audit/claim_evidence_matrix.csv'
    if not path.exists():
        return False, "claim_evidence_matrix.csv not found"
    errors = []
    with open(path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            artifact = row['evidence_artifact']
            evidence_type = row['evidence_type']
            if artifact and not artifact.startswith('http') and artifact != 'N/A' and evidence_type == 'executable_output':
                if '/' in artifact and not any(c in artifact for c in [' ', '#', '(', ')', 'Gate']):
                    target = REPO_ROOT / artifact
                    if not target.exists():
                        errors.append(f"Missing evidence artifact: {artifact} (claim {row['claim_id']})")
    if errors:
        return False, "; ".join(errors[:5])
    return True, "All evidence artifacts exist"

def check_citation_cff():
    """Verify CITATION.cff has no placeholders, no premature release claims, and valid schema."""
    path = REPO_ROOT / 'CITATION.cff'
    if not path.exists():
        return False, "CITATION.cff not found"
    content = path.read_text()
    
    if 'PLACEHOLDER' in content.upper() or 'TODO' in content.upper():
        return False, "CITATION.cff contains placeholders"
    
    if 'date-released' in content:
        return False, "CITATION.cff contains 'date-released' but no public release exists yet"
    
    if 'version:' in content:
        version_match = re.search(r'version:\s*["\']?([^"\']+)["\']?', content)
        if version_match and 'release' in version_match.group(1).lower():
            return False, f"CITATION.cff version '{version_match.group(1)}' implies release that hasn't occurred"
    
    required = ['cff-version', 'title', 'authors', 'license', 'repository-code']
    for req in required:
        if req not in content:
            return False, f"CITATION.cff missing required field: {req}"
    
    try:
        result = subprocess.run(['cffconvert', '--validate', str(path)], 
                              capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return False, f"CITATION.cff schema validation failed: {result.stderr}"
    except FileNotFoundError:
        pass
    except subprocess.TimeoutExpired:
        return False, "CITATION.cff validation timed out"
    
    return True, "CITATION.cff valid (no placeholders, no premature release claims, schema OK)"

def check_qualification_labels_consistent():
    """Verify qualification labels are consistent across active documents."""
    rs_path = REPO_ROOT / 'audit/release_status.json'
    if not rs_path.exists():
        return False, "release_status.json not found"
    with open(rs_path) as f:
        rs = json.load(f)
    overall = rs.get('qualification_status', {}).get('overall')
    if overall != 'SCIENTIFICALLY_PARTIALLY_VALIDATED':
        return False, f"release_status.json overall status is '{overall}', expected 'SCIENTIFICALLY_PARTIALLY_VALIDATED'"
    
    sf_path = REPO_ROOT / 'audit/scientific_freeze_manifest.json'
    if not sf_path.exists():
        return False, "scientific_freeze_manifest.json not found"
    with open(sf_path) as f:
        sf = json.load(f)
    overall_sf = sf.get('qualification_status', {}).get('overall')
    if overall_sf != 'PARTIALLY SCIENTIFICALLY VALIDATED — COMPUTATIONALLY REPRODUCIBLE RESEARCH DEMONSTRATION':
        return False, f"scientific_freeze_manifest.json overall status mismatch: {overall_sf}"
    
    readme = REPO_ROOT / 'README.md'
    content = readme.read_text()
    if 'SCIENTIFICALLY_PARTIALLY_VALIDATED' not in content and 'PARTIALLY SCIENTIFICALLY VALIDATED' not in content:
        return False, "README missing correct qualification terminology"
    if 'FULLY VALIDATED' in content.upper() or 'COMPLETELY VALIDATED' in content.upper():
        return False, "README contains unsupported full validation claim"
    
    return True, f"Qualification labels consistent: {overall}"

def check_no_obsolete_sha_in_docs():
    """Verify no active docs reference obsolete commits as current."""
    errors = []
    for doc_path in ACTIVE_DOCS:
        full_path = REPO_ROOT / doc_path
        if not full_path.exists():
            continue
        content = full_path.read_text()
        for sha in OBSOLETE_COMMITS:
            if sha in content:
                idx = content.find(sha)
                context = content[max(0, idx-100):idx].lower()
                if 'historical' not in context and 'archive' not in context and 'superseded' not in context:
                    errors.append(f"{doc_path} references obsolete commit {sha} as current")
    if errors:
        return False, "; ".join(errors[:5])
    return True, "No obsolete SHAs presented as current in active documentation"

def check_infographic_not_referenced_as_rendered():
    """Verify no active docs reference infographic as if it exists."""
    infographic_path = REPO_ROOT / 'assets/project-infographic.png'
    errors = []
    for doc_path in ACTIVE_DOCS:
        full_path = REPO_ROOT / doc_path
        if not full_path.exists():
            continue
        content = full_path.read_text()
        if '![project-infographic' in content or '![Visual overview' in content:
            if not infographic_path.exists():
                errors.append(f"{doc_path} references infographic as rendered image but file doesn't exist")
    if errors:
        return False, "; ".join(errors[:3])
    return True, "Infographic properly deferred (not rendered as image)"

def check_j2r_values_consistent():
    """Verify J2R values match authoritative results."""
    md_path = REPO_ROOT / 'results/local_only/missing_data_results.json'
    if not md_path.exists():
        return False, "missing_data_results.json not found"
    with open(md_path) as f:
        md = json.load(f)
    j2r = md['mnar_sensitivity']['jump_to_reference']
    expected_effect = j2r['mean_treatment_effect']
    expected_se = j2r['se']
    expected_within = j2r['within_var']
    expected_between = j2r['between_var']
    expected_total = j2r['total_var']
    
    sf_path = REPO_ROOT / 'audit/scientific_freeze_manifest.json'
    with open(sf_path) as f:
        sf = json.load(f)
    j2r_sf = sf['scientific_implementation']['jump_to_reference']['variance_components']
    if abs(j2r_sf['within_var'] - expected_within) > 0.001:
        return False, f"J2R within_var mismatch: manifest={j2r_sf['within_var']}, results={expected_within}"
    if abs(j2r_sf['between_var'] - expected_between) > 0.001:
        return False, f"J2R between_var mismatch: manifest={j2r_sf['between_var']}, results={expected_between}"
    if abs(j2r_sf['total_var'] - expected_total) > 0.001:
        return False, f"J2R total_var mismatch: manifest={j2r_sf['total_var']}, results={expected_total}"
    
    return True, f"J2R values consistent: effect={expected_effect:.3f}, SE={expected_se:.3f}, within={expected_within:.3f}, between={expected_between:.3f}, total={expected_total:.3f}"

def check_mnar_values_consistent():
    """Verify MNAR delta values match authoritative results."""
    md_path = REPO_ROOT / 'results/local_only/missing_data_results.json'
    with open(md_path) as f:
        md = json.load(f)
    mnar = md['mnar_sensitivity']['delta_adjusted']
    delta0 = mnar['0']
    delta10 = mnar['10']
    tp = md['mnar_sensitivity']['tipping_point_delta']
    
    if tp is not None:
        return False, f"Tipping point should be None but is {tp}"
    
    if abs(delta0['treatment_effect'] - (-3.822531919373503)) > 0.001:
        return False, f"MNAR delta=0 effect mismatch: {delta0['treatment_effect']}"
    
    if abs(delta10['treatment_effect'] - (-2.6760804826772517)) > 0.001:
        return False, f"MNAR delta=10 effect mismatch: {delta10['treatment_effect']}"
    
    se_vals = [mnar[str(d)]['se'] for d in sorted([int(k) for k in mnar.keys()])]
    se_range = max(se_vals) - min(se_vals)
    if se_range < 0.01:
        return False, f"MNAR SE should vary but range is only {se_range}"
    
    return True, f"MNAR values consistent: delta=0 effect={delta0['treatment_effect']:.3f}, delta=10 effect={delta10['treatment_effect']:.3f}, SE range={se_range:.4f}, tipping_point=None"

def check_ci_run_current():
    """Verify CI run ID in release_status.json matches latest successful run."""
    rs_path = REPO_ROOT / 'audit/release_status.json'
    with open(rs_path) as f:
        rs = json.load(f)
    run_id = rs['release_candidate']['github_actions_run']
    if run_id != CURRENT_CI_RUN:
        return False, f"release_status.json has CI run {run_id}, expected {CURRENT_CI_RUN}"
    return True, f"CI run ID current: {run_id}"

def check_release_manifest_populated():
    """Verify release_candidate_manifest.json has real inventory."""
    path = REPO_ROOT / 'audit/release_candidate_manifest.json'
    if not path.exists():
        return False, "release_candidate_manifest.json not found"
    with open(path) as f:
        manifest = json.load(f)
    
    if manifest.get('total_files', 0) == 0:
        return False, "Manifest has total_files=0 (empty inventory)"
    if manifest.get('total_bytes', 0) == 0:
        return False, "Manifest has total_bytes=0 (empty inventory)"
    if not manifest.get('files'):
        return False, "Manifest has empty files array"
    
    # Check for duplicate paths
    paths = [entry['path'] for entry in manifest['files']]
    if len(paths) != len(set(paths)):
        duplicates = [p for p in paths if paths.count(p) > 1]
        return False, f"Manifest has duplicate paths: {set(duplicates)}"
    
    # Check mandatory frozen inputs are present
    mandatory_frozen = [
        'inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx',
        'inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv',
        'inputs/frozen/VASOTONIN_generate_corrected_v2.py',
    ]
    manifest_paths = set(paths)
    for mf in mandatory_frozen:
        if mf not in manifest_paths:
            return False, f"Manifest missing mandatory frozen input: {mf}"
    
    # Verify each entry
    for entry in manifest['files']:
        if entry.get('size_bytes', 0) <= 0:
            return False, f"Manifest entry {entry['path']} has invalid size: {entry.get('size_bytes')}"
        if not entry.get('sha256') or len(entry['sha256']) != 64:
            return False, f"Manifest entry {entry['path']} has invalid SHA256"
        full_path = REPO_ROOT / entry['path']
        if full_path.exists():
            actual_hash = hashlib.sha256(full_path.read_bytes()).hexdigest()
            if actual_hash != entry['sha256']:
                return False, f"Manifest entry {entry['path']} SHA256 mismatch: manifest={entry['sha256']}, actual={actual_hash}"
            if full_path.stat().st_size != entry['size_bytes']:
                return False, f"Manifest entry {entry['path']} size mismatch: manifest={entry['size_bytes']}, actual={full_path.stat().st_size}"
        else:
            return False, f"Manifest entry {entry['path']} file does not exist"
    
    # Verify total counts match
    if len(manifest['files']) != manifest.get('total_files', -1):
        return False, f"File count mismatch: manifest total_files={manifest.get('total_files')}, actual entries={len(manifest['files'])}"
    
    total_bytes_calc = sum(entry.get('size_bytes', 0) for entry in manifest['files'])
    if total_bytes_calc != manifest.get('total_bytes', -1):
        return False, f"Byte total mismatch: manifest total_bytes={manifest.get('total_bytes')}, calculated={total_bytes_calc}"
    
    # Check for untracked/unsafe paths
    for entry in manifest['files']:
        entry_path = entry['path']
        if entry_path.startswith('..') or entry_path.startswith('/') or '~' in entry_path:
            return False, f"Manifest contains unsafe path: {entry_path}"
        # Ensure it's a tracked file (git ls-files)
        try:
            result = subprocess.run(['git', 'ls-files', '--error-unmatch', entry_path], 
                                  cwd=REPO_ROOT, capture_output=True, text=True)
            if result.returncode != 0:
                return False, f"Manifest entry {entry_path} is not a tracked git file"
        except:
            pass  # git not available, skip this check
    
    return True, f"Manifest populated: {manifest['total_files']} files, {manifest['total_bytes']} bytes, all hashes verified, mandatory frozen inputs present, no duplicates, totals verified"

def check_mnar_j2r_descriptions_current():
    """Verify SCIENTIFIC_METHODS.md has current (not historical) MNAR/J2R descriptions."""
    path = REPO_ROOT / 'docs/SCIENTIFIC_METHODS.md'
    if not path.exists():
        return False, "SCIENTIFIC_METHODS.md not found"
    content = path.read_text()
    
    if 'Shifts all treated values' in content and 'corrected' not in content.split('Shifts all treated values')[0][-50:]:
        return False, "SCIENTIFIC_METHODS.md contains obsolete MNAR description 'Shifts all treated values' in current section"
    if 'Simplified placebo prediction' in content and 'corrected' not in content.split('Simplified placebo prediction')[0][-50:]:
        return False, "SCIENTIFIC_METHODS.md contains obsolete J2R description 'Simplified placebo prediction' in current section"
    
    if 'Shifts ONLY originally missing imputed values' not in content:
        return False, "SCIENTIFIC_METHODS.md missing current MNAR description"
    if 'Conditional longitudinal imputation' not in content or 'HC3 sandwich' not in content:
        return False, "SCIENTIFIC_METHODS.md missing current J2R description"
    
    return True, "SCIENTIFIC_METHODS.md has current MNAR/J2R descriptions"

def check_no_premature_publication_claims():
    """Verify no active docs claim public release has occurred."""
    release_indicators = [
        'public release', 'published release', 'released on', 'release date',
        'version 1.0.0', 'v1.0.0-release'
    ]
    errors = []
    for doc_path in ACTIVE_DOCS:
        full_path = REPO_ROOT / doc_path
        if not full_path.exists():
            continue
        content = full_path.read_text().lower()
        for indicator in release_indicators:
            if indicator in content:
                if 'not yet' in content or 'pending' in content or 'future' in content or 'planned' in content:
                    continue
                errors.append(f"{doc_path} contains potential premature release claim: '{indicator}'")
    if errors:
        return False, "; ".join(errors[:5])
    return True, "No premature publication claims in active documentation"

def check_release_status_metadata_current():
    """Verify release_status.json has current commit and CI run references."""
    rs_path = REPO_ROOT / 'audit/release_status.json'
    with open(rs_path) as f:
        rs = json.load(f)
    
    rc = rs.get('release_candidate', {})
    if rc.get('release_preparation_commit') != CURRENT_RELEASE_CANDIDATE:
        return False, f"release_status.json release_preparation_commit is {rc.get('release_preparation_commit')}, expected {CURRENT_RELEASE_CANDIDATE}"
    if rc.get('ci_execution_commit') != CURRENT_RELEASE_CANDIDATE:
        return False, f"release_status.json ci_execution_commit is {rc.get('ci_execution_commit')}, expected {CURRENT_RELEASE_CANDIDATE}"
    if rc.get('github_actions_run') != CURRENT_CI_RUN:
        return False, f"release_status.json github_actions_run is {rc.get('github_actions_run')}, expected {CURRENT_CI_RUN}"
    
    return True, f"release_status.json references current candidate and CI run {CURRENT_CI_RUN}"

def check_scientific_freeze_manifest_current():
    """Verify scientific_freeze_manifest.json has current candidate commit and CI run."""
    sf_path = REPO_ROOT / 'audit/scientific_freeze_manifest.json'
    with open(sf_path) as f:
        sf = json.load(f)
    
    if sf.get('final_candidate_commit') != CURRENT_RELEASE_CANDIDATE:
        return False, f"scientific_freeze_manifest.json final_candidate_commit is {sf.get('final_candidate_commit')}, expected {CURRENT_RELEASE_CANDIDATE}"
    if sf.get('github_actions_run') != str(CURRENT_CI_RUN):
        return False, f"scientific_freeze_manifest.json github_actions_run is {sf.get('github_actions_run')}, expected {CURRENT_CI_RUN}"
    
    return True, f"scientific_freeze_manifest.json references current candidate and CI run {CURRENT_CI_RUN}"

def main():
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
    
    print("=" * 70)
    print("DOCUMENTATION CONSISTENCY CHECKS (COMPREHENSIVE)")
    print("=" * 70)
    
    all_passed = True
    for name, check_fn in checks:
        try:
            passed, msg = check_fn()
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{status} | {name}: {msg}")
            if not passed:
                all_passed = False
        except Exception as e:
            print(f"❌ FAIL | {name}: Exception: {e}")
            all_passed = False
    
    print("=" * 70)
    if all_passed:
        print("ALL CHECKS PASSED")
        return 0
    else:
        print("SOME CHECKS FAILED")
        return 1

if __name__ == '__main__':
    sys.exit(main())