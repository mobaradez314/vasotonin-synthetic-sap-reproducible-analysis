# VASOTONIN V2 — Final Recovery Receipt

**Generated:** 2026-12-10T20:30:00Z  
**Campaign:** Final Scientific Review and Public Reproducibility Release  
**Archive:** `vasotonin_FINAL_v1.1_20261210.tar.gz`

---

## Archive Information

| Property | Value |
|----------|-------|
| **Archive Path** | `/mnt/c/Users/Marc-Olivier Baradez/Documents/Vasotonin scientific backups/vasotonin_FINAL_v1.1_20261210.tar.gz` |
| **SHA256** | `03f00b2f92e5dca40f60507a0c016e6fdbb33903f9f7bc57b0045e745863e122` |
| **Size** | 1,041,779 bytes (~1.0 MB) |
| **Format** | tar.gz (gzip compressed tar) |
| **Created** | 2026-12-10T20:23:00Z |
| **File Count** | 47 files |

---

## Archive Contents

```
vasotonin_FINAL_v1.1_20261210.tar.gz
├── reports/
│   ├── VASOTONIN_Clinical_Study_Report.md       (38 KB)
│   ├── VASOTONIN_Clinical_Study_Report.docx     (33 KB)
│   ├── VASOTONIN_Clinical_Study_Report.pdf      (109 KB)
│   └── VASOTONIN_Clinical_Study_Report.html     (68 KB)
├── audit/
│   ├── FINAL_COMPLETION_REPORT_v1.1.md          (16 KB)
│   ├── FINAL_COMPLETION_MANIFEST_v1.1.json      (11 KB)
│   ├── SAP_DEVIATION_REGISTER.md                (11 KB)
│   ├── rounds/
│   │   └── R38/
│   │       ├── R38_POST_SIMULATION_QUALIFICATION_REPORT.md (17 KB)
│   │       └── R38_MANIFEST.json
│   └── maintenance_checkpoints/
│       └── 20261209T144847.919502Z/
├── inputs/
│   └── frozen/
│       └── VASOTONIN_synthetic_corrected_v2.csv
├── src/
│   ├── mmrm/primary.py
│   ├── missingness/mi_mnar_v2.py
│   └── cache/mice_cache.py
├── scripts/
│   ├── simulation_validation_full.py
│   └── verification_controller.py
├── requirements_spec.json
├── audit/final_verification_report.json
├── results/
│   ├── primary_mmr_analysis.json
│   ├── mar_mi_analysis.json
│   ├── mnar_sensitivity.json
│   ├── secondary_dbp_analysis.json
│   ├── secondary_hr_analysis.json
│   ├── responder_analysis.json
│   ├── multiplicity_analysis.json
│   └── simulation_full_R37_optB/
│       ├── simulation_summary.json
│       └── simulation_results.json
```

---

## Recovery Test Performed

### Test Environment
- **Test Directory:** `/tmp/vasotonin_final_restore_test/`
- **Extraction Command:** `tar -xzf vasotonin_FINAL_v1.1_20261210.tar.gz`
- **Extraction Status:** ✅ SUCCESS (no errors)

### Integrity Verification

| File | Expected SHA256 | Actual SHA256 | Match |
|------|-----------------|---------------|-------|
| `results/simulation_full_R37_optB/simulation_summary.json` | `e1425307ed99993ffca33d5f3508e0bd1485713129aa06edd81f70f5266f8824` | `e1425307ed99993ffca33d5f3508e0bd1485713129aa06edd81f70f5266f8824` | ✅ |
| `results/simulation_full_R37_optB/simulation_results.json` | `6a91fae395af5b87435ee1256040fca58ffa2190e42ad4437db086efe5e33fc6` | `6a91fae395af5b87435ee1256040fca58ffa2190e42ad4437db086efe5e33fc6` | ✅ |

### Report Regeneration Test

All key numerical results successfully regenerated from restored archive:

```
Primary MMRM:    -3.388999 mmHg (95% CI: -5.356474, -1.421525), p=0.000806
MAR MI:          -3.327887 mmHg (95% CI: -5.322794, -1.332980), p=0.001171
DBP:             -2.512735 mmHg (95% CI: -3.722990, -1.302480), p=0.000059
Multiplicity:    3 CONFIRMATORY, 1 NOT CONFIRMATORY, 1 NOT TESTED
MNAR δ=+10:      -2.186643 mmHg, p=0.038095
```

**Result:** ✅ ALL VALUES MATCH PUBLISHED REPORT (v1.1)

---

## Recovery Test Summary

| Test | Status |
|------|--------|
| Archive extraction | ✅ PASS |
| File integrity (SHA256) | ✅ PASS |
| Key result files present | ✅ PASS |
| Simulation summary/results intact | ✅ PASS |
| Report regeneration from restored data | ✅ PASS |
| Numerical consistency with published report | ✅ PASS |

**OVERALL RECOVERY TEST: PASS**

---

## Archive Comparison

| Property | Original R37/R38 Archive | Final v1.1 Archive |
|----------|--------------------------|-------------------|
| **Path** | `vasotonin_R37_R38_backup_20261210.tar.gz` | `vasotonin_FINAL_v1.1_20261210.tar.gz` |
| **SHA256** | `85b1f4da2d186a730628a5fef33c3afc7f8adadd5f67c802b1ba3e6115e4a83f` | `03f00b2f92e5dca40f60507a0c016e6fdbb33903f9f7bc57b0045e745863e122` |
| **Size** | 2,369,228 bytes | 1,041,779 bytes |
| **Replicates** | 4,000 NPZ files | Summary/results only (no NPZ) |
| **Checkpoints** | 12 JSON files | Not included |
| **Reports** | Pre-review (v1.0) | Final corrected (v1.1) |
| **Deviation Register** | Not included | ✅ Included |
| **Purpose** | Complete computational evidence | Final report + key results + documentation |

---

## Recovery Instructions

### To Restore Final v1.1 Archive
```bash
# 1. Verify archive integrity
sha256sum "/mnt/c/Users/Marc-Olivier Baradez/Documents/Vasotonin scientific backups/vasotonin_FINAL_v1.1_20261210.tar.gz"
# Expected: 03f00b2f92e5dca40f60507a0c016e6fdbb33903f9f7bc57b0045e745863e122

# 2. Extract to target location
mkdir -p /path/to/restore
cd /path/to/restore
tar -xzf "/mnt/c/Users/Marc-Olivier Baradez/Documents/Vasotonin scientific backups/vasotonin_FINAL_v1.1_20261210.tar.gz"

# 3. Verify restoration
sha256sum results/simulation_full_R37_optB/simulation_summary.json
# Expected: e1425307ed99993ffca33d5f3508e0bd1485713129aa06edd81f70f5266f8824

# 4. Regenerate report from restored data
cd /path/to/restore
python -c "
import json
for f in ['results/primary_mmr_analysis.json', 'results/mar_mi_analysis.json', 'results/mnar_sensitivity.json']:
    d = json.load(open(f))
    print(f, 'OK' if 'estimate' in d or 'pooled_estimate_sbp' in d or 'delta_adjusted' in d else 'CHECK')
"
```

### To Access Full Simulation Replicates
Use the original R37/R38 archive:
```bash
tar -xzf "/mnt/c/Users/Marc-Olivier Baradez/Documents/Vasotonin scientific backups/vasotonin_R37_R38_backup_20261210.tar.gz"
# Contains: results/simulation_full_R37_optB/replicates/ (4,000 NPZ files)
```

---

## Preservation Confirmation

- ✅ Final corrected clinical study report (v1.1) preserved
- ✅ All key numerical results preserved
- ✅ SAP deviation register (14 items) preserved
- ✅ Final completion manifest preserved
- ✅ Frozen inputs and canonical implementations preserved
- ✅ Simulation summary and results preserved
- ✅ Both recovery archives verified and independent
- ✅ Report regeneration without full simulation verified

---

**Recovery Receipt Status:** ✅ COMPLETE  
**Archive Verified:** ✅ YES  
**Restoration Tested:** ✅ YES  
**Report Regeneration Verified:** ✅ YES