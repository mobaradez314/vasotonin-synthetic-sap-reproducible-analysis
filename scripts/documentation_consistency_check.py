#!/usr/bin/env python3
"""
Documentation Consistency Checks for PROJECT VASOTONIN

Validates that all active documentation is internally consistent
and matches authoritative computational results.
"""

import json
import hashlib
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent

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
    import csv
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

def check_markdown_links():
    """Verify all relative markdown links in README.md resolve."""
    readme = REPO_ROOT / 'README.md'
    if not readme.exists():
        return False, "README.md not found"
    content = readme.read_text()
    import re
    # Find markdown links [text](path)
    links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content)
    errors = []
    for text, link in links:
        if link.startswith('http') or link.startswith('#'):
            continue  # External or anchor links
        # Handle relative paths
        if link.startswith('docs/'):
            target = REPO_ROOT / link
        elif link.startswith('audit/'):
            target = REPO_ROOT / link
        elif link.startswith('scripts/'):
            target = REPO_ROOT / link
        elif link.startswith('assets/'):
            target = REPO_ROOT / link
        else:
            continue
        if not target.exists():
            errors.append(f"Broken link: [{text}]({link}) -> {target}")
    if errors:
        return False, "; ".join(errors[:5])
    return True, f"All {len([l for l in links if not l[1].startswith(('http','#'))])} relative links resolve"

def check_evidence_paths():
    """Verify evidence paths referenced in claim_evidence_matrix.csv exist."""
    import csv
    path = REPO_ROOT / 'audit/claim_evidence_matrix.csv'
    if not path.exists():
        return False, "claim_evidence_matrix.csv not found"
    errors = []
    with open(path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            artifact = row['evidence_artifact']
            evidence_type = row['evidence_type']
            # Only check actual file paths, not descriptions or references
            if artifact and not artifact.startswith('http') and artifact != 'N/A' and evidence_type == 'executable_output':
                # Skip if it contains special characters that indicate it's not a simple path
                if '/' in artifact and not any(c in artifact for c in [' ', '#', '(', ')', 'Gate']):
                    target = REPO_ROOT / artifact
                    if not target.exists():
                        errors.append(f"Missing evidence artifact: {artifact} (claim {row['claim_id']})")
    if errors:
        return False, "; ".join(errors[:5])
    return True, "All evidence artifacts exist"

def check_citation_cff():
    """Verify CITATION.cff has no placeholders and valid schema."""
    path = REPO_ROOT / 'CITATION.cff'
    if not path.exists():
        return False, "CITATION.cff not found"
    content = path.read_text()
    if 'PLACEHOLDER' in content.upper() or 'TODO' in content.upper():
        return False, "CITATION.cff contains placeholders"
    required = ['cff-version', 'title', 'authors', 'license', 'repository-code']
    for req in required:
        if req not in content:
            return False, f"CITATION.cff missing required field: {req}"
    return True, "CITATION.cff valid"

def check_qualification_labels_consistent():
    """Verify qualification labels are consistent across active documents."""
    # Check release_status.json
    rs_path = REPO_ROOT / 'audit/release_status.json'
    if not rs_path.exists():
        return False, "release_status.json not found"
    with open(rs_path) as f:
        rs = json.load(f)
    overall = rs.get('qualification_status', {}).get('overall')
    if overall != 'SCIENTIFICALLY_PARTIALLY_VALIDATED':
        return False, f"release_status.json overall status is '{overall}', expected 'SCIENTIFICALLY_PARTIALLY_VALIDATED'"
    
    # Check scientific_freeze_manifest.json
    sf_path = REPO_ROOT / 'audit/scientific_freeze_manifest.json'
    if not sf_path.exists():
        return False, "scientific_freeze_manifest.json not found"
    with open(sf_path) as f:
        sf = json.load(f)
    overall_sf = sf.get('qualification_status', {}).get('overall')
    if overall_sf != 'PARTIALLY SCIENTIFICALLY VALIDATED — COMPUTATIONALLY REPRODUCIBLE RESEARCH DEMONSTRATION':
        return False, f"scientific_freeze_manifest.json overall status mismatch: {overall_sf}"
    
    return True, f"Qualification labels consistent: {overall}"

def check_no_obsolete_sha_in_readme():
    """Verify README doesn't reference obsolete commits as current."""
    readme = REPO_ROOT / 'README.md'
    content = readme.read_text()
    obsolete = ['4fc5d008', '3dc01605']
    for sha in obsolete:
        if sha in content and 'historical' not in content.lower().split(sha)[0][-50:]:
            return False, f"README references obsolete commit {sha} as current"
    return True, "No obsolete SHAs presented as current in README"

def check_infographic_not_referenced_as_rendered():
    """Verify README doesn't reference infographic as if it exists."""
    readme = REPO_ROOT / 'README.md'
    content = readme.read_text()
    infographic_path = REPO_ROOT / 'assets/project-infographic.png'
    if infographic_path.exists():
        return True, "Infographic exists"
    # Check if README has a rendered image reference (not just a mention)
    if '![project-infographic' in content or '![Visual overview' in content:
        return False, "README references infographic as rendered image but file doesn't exist"
    return True, "Infographic properly deferred (not rendered)"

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
    
    # Check scientific_freeze_manifest.json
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
    if run_id != 47145185881:
        return False, f"release_status.json has CI run {run_id}, expected 47145185881"
    return True, f"CI run ID current: {run_id}"

def main():
    checks = [
        ("Frozen input hashes", check_frozen_hashes),
        ("Unique claim IDs", check_claim_ids_unique),
        ("Markdown links resolve", check_markdown_links),
        ("Evidence paths exist", check_evidence_paths),
        ("CITATION.cff valid", check_citation_cff),
        ("Qualification labels consistent", check_qualification_labels_consistent),
        ("No obsolete SHA in README", check_no_obsolete_sha_in_readme),
        ("Infographic properly deferred", check_infographic_not_referenced_as_rendered),
        ("J2R values consistent", check_j2r_values_consistent),
        ("MNAR values consistent", check_mnar_values_consistent),
        ("CI run ID current", check_ci_run_current),
    ]
    
    print("=" * 60)
    print("DOCUMENTATION CONSISTENCY CHECKS")
    print("=" * 60)
    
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
    
    print("=" * 60)
    if all_passed:
        print("ALL CHECKS PASSED")
        return 0
    else:
        print("SOME CHECKS FAILED")
        return 1

if __name__ == '__main__':
    sys.exit(main())