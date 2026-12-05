# Archived Verification Receipt Provenance

## Source Verification Execution

- **Execution Timestamp**: 2026-12-04T20:39:42Z (final_verification_report.json cycles 1-2)
- **Independent Challenge Timestamp**: 2026-12-04T20:40:51Z
- **Originating Commit SHA**: `7582b852c10860baca3d975f0fbe75aad469286e`
- **Commit Message**: "FIX: Update release manifest with documentation_negative_tests.py SHA256"
- **Branch at Execution**: `fix/final-publication-integrity` (ancestor of current HEAD)
- **Verification Controller**: `scripts/verification_controller.py`
- **Independent Challenge Script**: `scripts/independent_challenge.py`

## Issue Identified

This verification execution **overwrote historical audit records** R01 and R02 in place:

- Historical R01/R02 (committed at HEAD `b32d32a`): From commit `0c976f2d983b6b157ef4160d790e005586ac5e29`, timestamp `2026-12-04T10:35:12Z`
- This execution wrote to same paths: `audit/rounds/R01/manifest.json`, `audit/rounds/R02/manifest.json`
- Also overwrote: `audit/final_verification_report.json`, `audit/independent_challenge_results.json`

## Key Differences from Historical Records

| Aspect | Historical (R01/R02) | This Execution |
|--------|---------------------|----------------|
| Commit SHA | `0c976f2d983b6b157ef4160d790e005586ac5e29` | `7582b852c10860baca3d975f0fbe75aad469286e` |
| Timestamp | `2026-12-04T10:35:12Z` | `2026-12-04T20:39:42Z` |
| Test Count (GATE-DATA) | 7 tests | 6 tests |
| `cross_mode_all` test | Present (PASS) | **Absent** |
| GATE-CROSS gate | Present (OPEN) | **Absent** |
| Evidence provenance message | "Both evidence ledgers exist" | "LOCAL_ONLY evidence ledger exists" |

## Root Cause

The `VerificationController.run_multiple_cycles()` method in `scripts/verification_controller.py` writes cycle manifests to fixed paths `audit/rounds/R{i:02d}/manifest.json` for cycles 1, 2, etc. When re-run, cycles 1 and 2 overwrite the historical R01 and R02 manifests.

## Resolution

Historical R01-R02 manifests restored to committed versions at HEAD `b32d32a`. This execution's results archived here with full provenance metadata for traceability.

## Files in This Archive

- `final_verification_report.json` - Complete verification report with 2 cycles
- `independent_challenge_results.json` - Independent challenge results
- `R01_manifest.json` - Cycle 1 manifest (would have been R01)
- `R02_manifest.json` - Cycle 2 manifest (would have been R02)
- `PROVENANCE.md` - This file

## Verification Configuration

- Requirements spec: `requirements_spec.json` (as of commit `7582b85`)
- Frozen inputs: Verified (SAP, dataset, generator hashes match expected)
- Test inventory: 6 tests per cycle (data_validation, primary_mmrM_output, independent_verification, secondary_endpoints, missing_data, evidence_provenance)
- Gates evaluated: GATE-DATA, GATE-PRIMARY, GATE-IV, GATE-SECONDARY, GATE-MISSING, GATE-EVIDENCE (GATE-CROSS not evaluated due to missing cross_mode_all test)
- Result hashes: See individual JSON files

## Source File References

- Verification controller: `scripts/verification_controller.py` (as of commit `7582b85`)
- Independent challenge: `scripts/independent_challenge.py` (as of commit `7582b85`)
- Requirements spec: `requirements_spec.json` (as of commit `7582b85`)

---
*Archived during PROJECT VASOTONIN autonomous recovery campaign on 2026-12-05*