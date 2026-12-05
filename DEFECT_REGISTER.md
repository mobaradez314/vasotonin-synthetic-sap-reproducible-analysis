# Defect Register - PROJECT VASOTONIN Publication Consistency Campaign

## DEF-001: CRITICAL - Authoritative report references obsolete commit and CI run
**File:** `reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md` (lines 9-10)
**Issue:** "Verified Commit: `7582b852c10860baca3d975f0fbe75aad469286e`" and "Verified CI Run: 47410218004" refer to an older candidate
**Current truth:** Commit `9e960191b74fe4baf5a6dbd5c8b2caf62aba8401`, CI Run `47508511825`
**Fix:** Update to current verified commit and CI run; clarify historical vs current provenance

## DEF-002: HIGH - README references obsolete commit and CI run
**File:** `README.md` (lines 149, 327, 328)
**Issue:** References commit `46818200437e05503ba171cea1e417a5d925a8e3` and CI run `47421195578`
**Current truth:** Commit `9e96019`, CI Run `47508511825`
**Fix:** Update all references to current verified state

## DEF-003: HIGH - README describes fast_verification.py as 7-gate controller
**File:** `README.md` (line 244)
**Issue:** "fast_verification.py — 7-gate verification controller" - actually has 6 gates (GATE-CROSS removed)
**Fix:** Correct to "6-gate verification controller"

## DEF-004: HIGH - REPRODUCIBILITY.md references historical commit for clean-clone
**File:** `docs/REPRODUCIBILITY.md` (lines 132, 332, 361, 407, 429)
**Issue:** References commit `ffea1450402059815c02b76c5d493baf15eef213` and CI run `47397583552`
**Fix:** Update to current verified commit `9e96019` and CI run `47508511825`

## DEF-005: HIGH - SCIENTIFIC_METHODS.md references historical publication candidate
**File:** `docs/SCIENTIFIC_METHODS.md` (line 333)
**Issue:** "The verified publication candidate is `ffea1450402059815c02b76c5d493baf15eef213`"
**Fix:** Update to current verified commit

## DEF-006: HIGH - release_status.json references obsolete commit and CI run
**File:** `audit/release_status.json` (lines 6-11)
**Issue:** References commit `46818200437e05503ba171cea1e417a5d925a8e3` and CI run `47421195578`
**Fix:** Update to current verified state

## DEF-007: HIGH - scientific_freeze_manifest.json references obsolete commit and CI run
**File:** `audit/scientific_freeze_manifest.json` (lines 4-6)
**Issue:** References commit `46818200437e05503ba171cea1e417a5d925a8e3` and CI run `47421195578`
**Fix:** Update to current verified state

## DEF-008: MEDIUM - "bitwise-reproducible" claim for R vs R reference
**File:** `reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md` (line 226)
**Issue:** "The R `mmrm` package produces bitwise-reproducible results against the frozen reference. All differences are at floating-point precision (~10⁻¹¹)" - "bitwise-reproducible" is incorrect for floating-point differences
**Fix:** Change to "numerically reproducible within floating-point precision" or "reproducible to floating-point precision (~10⁻¹¹)"

## DEF-009: MEDIUM - Unsupported claim about vault non-involvement
**File:** `reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md` (line 643)
**Issue:** "All methodological decisions were derived from the frozen SAP, standard statistical literature, and direct human instruction — not from specific vault notes." This exceeds evidence.
**Fix:** Soften to "Methodological decisions were derived from the frozen SAP, standard statistical literature, and direct human instruction; decision-time retrieval from the authoritative vaults was not established in the executed pipeline."

## DEF-010: MEDIUM - LOCAL_ONLY_final.md remains as active report with superseded content
**File:** `reports/LOCAL_ONLY_final.md`
**Issue:** Contains superseded material (responder MI missing, age stratum collinearity, J2R variance issues) in active reports directory
**Fix:** Move to `docs/archive/historical_reports/` or clearly label as historical

## DEF-011: LOW - CITATION.cff has placeholder commit
**File:** `CITATION.cff` (line 11)
**Issue:** `commit: "c5a04e77e8a9b2c3d4e5f6a7b8c9d0e1f2a3b4c5"` is a placeholder
**Fix:** Update to actual commit `9e960191b74fe4baf5a6dbd5c8b2caf62aba8401`

## DEF-012: LOW - fast_verification.py repo guide in README says 7-gate
**File:** `README.md` (line 244 in repo guide section)
**Issue:** "fast_verification.py — 7-gate verification controller"
**Fix:** Same as DEF-003

## DEF-013: LOW - scientific_freeze_manifest.json infographic data contract references historical commit
**File:** `audit/scientific_freeze_manifest.json` (lines 171, 173)
**Issue:** References commit `ffea1450402059815c02b76c5d493baf15eef213` and CI run `47397583552`
**Fix:** Update to current verified state

## DEF-014: LOW - Multiple documentation files reference "cross-mode" as retired but some still imply it was a validation
**Files:** Various
**Issue:** Need to ensure consistent messaging that cross-mode was a historical experiment, not a validation
**Fix:** Review and standardize messaging

## DEF-015: LOW - Report generation date in final report
**File:** `reports/VASOTONIN_FINAL_SCIENTIFIC_REPORT.md` (line 675)
**Issue:** "*Report generated: 2026-12-04*" - should reflect current date
**Fix:** Update to 2026-12-05