# PROJECT VASOTONIN: System Architecture

*Complete workflow description with inputs, outputs, computational dependencies, verification controls, and known failure modes.*

---

## Overview

```
Frozen SAP → Synthetic Data → Scientific Evidence Constraints → AI Agent Implementation
    → Statistical Modules → Independent Checks → Adversarial Tests → Simulations
    → Repository Evidence → GitHub Actions → Final Qualification Decision
```

---

## Component Architecture

```mermaid
graph TB
    subgraph "FROZEN INPUTS (Immutable)"
        SAP[SAP v2.0 DOCX\nSHA256: fcc0fe23...]
        CSV[Dataset CSV\nSHA256: 82abced9...]
        GEN[Generator Python\nSHA256: bc409122...]
    end

    subgraph "KNOWLEDGE SOURCES (LOCAL_ONLY)"
        SB[hermes-second-brain\n/mnt/c/.../hermes-second-brain]
        WK[hermes-wiki\n/mnt/c/.../hermes-wiki]
    end

    subgraph "AI AGENT PIPELINE"
        VAL[validate.py\nData QC + Type Conversion]
        MMRM[primary.py\nMMRM REML Unstructured]
        SUP[supporting.py\nANCOVA + Marginal OLS]
        END[endpoints.py\nDBP, Responder, HR]
        MI[mi_mnar.py\nMAR MI + MNAR Delta + J2R]
        SAF[safety.py\nTEAE + Lab Shifts]
        SUB[subgroups.py\nStrata, Sites, Interactions]
        IV[indpendent_check.py\nIndependent GLS]
    end

    subgraph "VERIFICATION LAYER"
        VER[verify_outputs.py\n4 Release Veto Gates]
        FV[fast_verification.py\n7 Gates × 2 Cycles]
        ADV[adversarial_validation.py\n18 Scientific Tests]
        NEG[negative_test_suite.py\n9 Bug-Detection Tests]
        IC[independent_challenge.py\nAutomated Challenge]
        IVF[independent_verification_framework.py\nIndependent GLS + Simulation]
    end

    subgraph "EVIDENCE & RELEASE"
        AUD[audit/\nMatrices, Status, Decisions]
        EVD[evidence/\nProvenance Ledgers]
        CI[GitHub Actions CI\nRun #47177740751]
        REL[Release Gate\nrelease-gate job]
    end

    SAP --> VAL
    CSV --> VAL
    GEN --> VAL
    SB -.->|LOCAL_ONLY| VAL
    WK -.->|LOCAL_ONLY| VAL

    VAL --> MMRM
    VAL --> SUP
    VAL --> END
    VAL --> MI
    VAL --> SAF
    VAL --> SUB

    MMRM --> IV
    SUP --> IV
    END --> IV
    MI --> IV
    SAF --> IV
    SUB --> IV

    MMRM --> VER
    SUP --> VER
    END --> VER
    MI --> VER
    SAF --> VER
    SUB --> VER
    IV --> VER

    VER --> FV
    VER --> ADV
    VER --> NEG
    VER --> IC
    VER --> IVF

    VER --> AUD
    VER --> EVD
    VER --> CI
    CI --> REL
```

---

## 1. Data Generation (Deterministic)

**Script:** `inputs/frozen/VASOTONIN_generate_corrected_v2.py`  
**Seed:** `20261123` (hardcoded in generator)  
**Output:** `VASOTONIN_synthetic_corrected_v2.csv` (272 rows × 102 columns)

| Feature | Specification |
|---------|---------------|
| Participants | 272 (136 per arm) |
| Sites | 12 (SITE-01 through SITE-12) |
| Visits | Baseline, Week 2, 4, 8, 12 |
| Stratification | Baseline SBP (low/high), Age (young/old) |
| Treatment | 0=Placebo, 1=Vasotonin 10mg |
| Missingness | MAR + MNAR mechanisms embedded |
| Discontinuation | ~10-15% per arm |
| Rescue Medication | ~5-10% per arm |
| AEs | TEAEs, specific categories, lab shifts |

**Verification:** Every pipeline run recomputes SHA256 of generator and output CSV; must match frozen hashes.

---

## 2. Data Validation & Type Conversion

**Script:** `src/ingest_validate/validate.py`  
**Entry Point:** `run_all_checks()` → `load_data()` → `convert_types()`

### Validation Checks (16 total)
| Check | Description |
|-------|-------------|
| `basic_structure` | 272 rows, 102 cols, correct dtypes |
| `treatment_balance` | 136 per arm |
| `sites` | 12 sites, correct IDs |
| `stratification` | SBP/age strata balance |
| `unique_subjects` | 272 unique subject_ids |
| `missing_encoding` | Empty strings → NaN for numeric |
| `responder_missingness` | Missing BP → missing responder (not failure) |
| `ae_hierarchy` | TEAE ≥ named AE categories |
| `visit_consistency` | Visit dates, target days, missed flags |
| `egfr_creatinine` | Physiological relationship |
| `post_discontinuation_rescue` | Flags consistent with discontinuation |
| `randomization_balance` | Sequence in stratum |
| `physiologic_ranges` | BP, HR, lab values in range |
| `derived_variables` | Change scores, controlled flags |

**Type Conversion Strategy:**
- Read all as string (`dtype=str`, `keep_default_na=False`, `na_filter=False`)
- Integer columns: `pd.to_numeric(..., errors='coerce')` → `Int64` (nullable)
- Float columns: `pd.to_numeric(..., errors='coerce')` → `float64`
- String columns: preserve as object
- Empty strings → `NaN` for numeric columns

**Output:** `results/local_only/data_validation_report.json` with `all_checks_passed: true`

---

## 3. Primary MMRM Analysis

**Script:** `src/mmrm/primary.py`  
**Model:** MMRM with REML, unstructured covariance

### Model Specification
```
SBP_ijk = β₀ + β₁×Treatment_i + β₂×Visit_j + β₃×Treatment×Visit
          + β₄×Baseline_SBP×Visit + β₅×Stratum_SBP + β₆×Stratum_Age
          + β₇×Site + ε_ijk
```

- **i** = subject (1..272), **j** = visit (2,4,8,12), **k** = repetition
- **Contrast:** Treatment + Treatment×Visit₁₂ (Week 12 treatment effect)
- **Covariance:** Unstructured (4×4, 10 parameters)
- **Estimation:** REML via L-BFGS-B optimization
- **DF Method:** Kenward-Roger (approximate) — simplified Satterthwaite on adjusted variance

### Convergence
- Iterations: 41
- REML Log-likelihood: -3306.56
- Covariance matrix: Positive definite (eigenvalues: 171.7, 42.3, 20.9, 13.3)
- All correlations in [-1, 1]

### Output
```json
{
  "week12_contrast": {
    "estimate": -3.388666,
    "se": 0.998854,
    "df": 248.0,
    "t_stat": -3.392553,
    "p_value": 0.0008058,
    "ci_95": [-5.355985, -1.421347],
    "df_method": "kenward-roger (approximate)"
  }
}
```

**Known Limitation:** DF method is a simplified Satterthwaite approximation on adjusted variance, not full KR 1997. Labeled "approximate" in output.

---

## 4. Supporting Analyses

**Script:** `src/secondary/supporting.py`

| Analysis | Method | Purpose |
|----------|--------|---------|
| Complete-Case ANCOVA | OLS with baseline SBP | Sensitivity to missing data |
| Marginal Longitudinal OLS | Clustered CR2 SE | Robust population-average |

**Output:** `supporting_analyses_results.json`

---

## 5. Secondary Endpoints

**Script:** `src/secondary/endpoints.py`

| Endpoint | Model | Key Features |
|----------|-------|--------------|
| DBP | MMRM (same as primary) | Unstructured covariance, REML |
| Responder | MI-aware Logistic Regression | 100 imputations, Rubin/Barnard-Rubin pooling |
| HR | MMRM (same as primary) | Unstructured covariance, REML |

### Responder Analysis Details
- **Definition:** SBP < 140 AND DBP < 90 at Week 12
- **Missing BP → missing responder** (not failure)
- **Imputation:** MAR MI (100 imps, PMM for SBP/DBP)
- **Analysis:** Logistic regression in each imputed dataset
- **Pooling:** Rubin's rules with Barnard-Rubin df
- **Complete-case fallback:** REMOVED (SAP requires MI-aware)

### Multiplicity: Fixed-Sequence Testing
| Stage | Endpoint | α | Gate |
|-------|----------|---|------|
| 1 | Week 12 SBP (Primary) | 0.05 | PASS |
| 2 | Week 12 DBP | 0.05 | PASS |
| 3 | Week 12 Responder | 0.05 | PASS |
| 4 | Week 12 HR | 0.05 | FAIL (descriptive only) |

---

## 6. Missing Data Analyses (MAR MI + MNAR Sensitivity)

**Script:** `src/missingness/mi_mnar.py`

### MAR Multiple Imputation
- **Method:** Predictive Mean Matching (PMM)
- **Imputations:** 100
- **Variables:** SBP/DBP at all visits + baseline covariates
- **Pooling:** Rubin's rules (Barnard-Rubin df for continuous)
- **FMI:** 0.0008 (near-zero between-imputation variance)
- **Result:** Pooled estimate -3.858 mmHg (SE 1.027)

### MNAR Delta-Adjusted Sensitivity
- **Grid:** δ ∈ {-10, -8, -6, -4, -2, 0, +2, +4, +6, +8, +10}
- **Method:** Pattern-mixture (corrected — shifts ONLY originally missing imputed values in treatment arm)
- **SE:** Varies 1.017 → 1.058 across deltas
- **Tipping point:** None up to δ = +10
- **Note:** Corrected implementation shifts only originally missing imputed values; validated with 7 controlled test fixtures

### Jump-to-Reference (J2R)
- **Imputations:** 30
- **Method:** Conditional longitudinal reference-based imputation (corrected)
- **Variance:** within=3.483, between=0.075, total=3.561
- **Result:** -6.610 mmHg (CI [-10.308, -2.911])
- **Note:** Full HC3 sandwich variance per imputation; ordinary Rubin's rules pooling; Carpenter & Kenward (2013) note reference-based MI may need alternative variance

---

## 7. Safety Analyses

**Script:** `src/safety/safety.py`

| Analysis | Method |
|----------|--------|
| TEAE Summary | Counts, percentages by arm |
| Named AE Categories | Dizziness, hypotension, hyperkalemia, cough, headache, fatigue, other |
| Laboratory Shifts | Potassium, ALT, AST, creatinine, eGFR, HbA1c, lipids |
| Descriptive Only | No formal hypothesis testing (per SAP) |

---

## 8. Subgroup Analyses

**Script:** `src/subgroups/subgroups.py`

| Subgroup | Levels | Test |
|----------|--------|------|
| Baseline SBP Stratum | Low / High | HC3 Wald χ²(1) |
| Age Stratum | Young / Old | HC3 Wald χ²(1) |
| Sex | Female / Male | HC3 Wald χ²(1) |
| Race | Asian, Black, Other, White | HC3 Wald χ²(3) |
| Site × Treatment | 12 sites | Wald χ²(11), site variance |

**Known Issue (Fixed):** Age stratum collinearity with stratification variable → SE ~1e10. Fixed by removing redundant stratification column from interaction model. All subgroup SEs now reasonable (1.3-4.5).

---

## 9. Independent Verification

**Script:** `src/mmrm/independent_check.py`

### Independent GLS Implementation
- **Same model:** MMRM REML unstructured covariance
- **Independent code path:** Separate implementation from primary
- **Tolerance:** |diff_est| < 1e-4, |diff_se| < 1e-3

**Result:**
```
Pipeline:       Est=-3.388666, SE=0.998854
Independent:    Est=-3.388666, SE=0.998355
Diff Est:       5.5e-10 (0.0000%)
Diff SE:        4.99e-04 (0.0500%)
Tolerance:      PASS
```

---

## 10. Verification Layer

### 10.1 Release Veto Gates (`scripts/verify_outputs.py`)
| Gate | Checks | Fail Action |
|------|--------|-------------|
| 1. Frozen Input Integrity | 3 SHA256 hashes match | Block release |
| 2. Output File Verification | 8 files exist + required keys | Block release |
| 3. Cross-Mode Comparison | 8 files byte-identical (if WEB_OPEN exists) | Block release |
| 4. Evidence Provenance | Both ledgers exist | Block release |

### 10.2 Fast Verification Controller (`scripts/fast_verification.py`)
- 7 tests per cycle, 2 consecutive cycles required
- Tests: Data validation, Primary MMRM, IV, Secondary, Missing Data, Cross-mode, Evidence
- Cycles stored in `audit/rounds/R{NN}/manifest.json`
- Final report: `audit/final_verification_report.json`

### 10.3 Adversarial Validation (`scripts/adversarial_validation.py`)
| Test | Description | Pass Criterion |
|------|-------------|----------------|
| 1. MMRM Design Matrix | 25 params, correct contrast | Match SAP spec |
| 2. Known Ground Truth | Generator with known effect | Bias < 0.2 mmHg |
| 3. KR vs Satterthwaite | Both df reasonable | df > 200, adj < 1% |
| 4. Covariance Validity | PD, symmetric, valid correlations | All checks pass |
| 5. MMRM vs ANCOVA | Consistent estimates | Diff < 0.01 mmHg |
| 6. MAR MI Validity | Rubin's rules, FMI | T = Ū + (1+1/m)B |
| 7. MNAR Delta | SE > 0, effects vary | All SEs positive |
|| 8. J2R Implementation | Rubin's rules, within_var > 0 | within_var = 3.483 |
| 9. Responder MI | Rubin's rules pooling | RD/OR pooled correctly |
| 10. Fixed-Sequence | Stages 1-3 PASS, 4 FAIL | Logic correct |
| 11. Subgroup HC3 | SEs reasonable | No SE > 10 |
| 12. Cross-Mode | 8/8 files identical | Byte-for-byte |
| 13. Independent GLS | diff < 1e-9 | PASS |
| 14. Simulation | 2500 reps, SAP §11 | All targets met |
| 15. Negative Control | Null dataset, no effect | Estimate ~0 |
| 16. Generator Reproducibility | SEED=20261123 | SHA256 match |
| 17. Frozen Input Hashes | 3 files | SHA256 match |
| 18. Vault Provenance | Honest: NONE | Disclosed |

### 10.4 Negative Test Suite (`scripts/negative_test_suite.py`)
| Test | Injected Bug | Detection |
|------|--------------|-----------|
| 1. Broken Contrast | Treatment-only vs Treatment+Visit×Treatment | ✅ Detected |
| 2. Zero SE Bug | Delta-adjusted SE=0 | ✅ Detected |
| 3. Collinearity | SE ~1e10 | ✅ Detected |
| 4. Stale Results | Modified web_open file | ✅ Detected |
| 5. IV Tolerance | Large diff injected | ✅ Detected |
| 6. Simulation | Inflated Type I, under-coverage, low power | ✅ Detected |
| 7. J2R Zero within_var | within_var=0 | ✅ Detected |
| 8. Generator Seed | Wrong seed | ✅ Detected |
| 9. Fake Vault Claim | Clinical trial knowledge from vault | ✅ Detected |

### 10.5 Independent Challenge (`scripts/independent_challenge.py`)
Automated scientific challenge checking:
- KR df implementation (approximate, documented)
- Covariance fallback (unstructured converged)
- MI completeness (responder MI implemented)
- J2R implementation (approximate, documented)
- Subgroup collinearity (fixed)
- Simulation qualification (passed)
- Cross-mode depth (documented)
- Reproducibility infrastructure (complete)
- Release veto gates (implemented)
- Evidence ledger completeness (documented)

### 10.5 Independent Verification Framework (`scripts/independent_verification_framework.py`)
- Independent GLS for SBP, DBP, HR
- Simulation qualification (2500 replicates: 1000 Type I, 1000 Coverage, 500 Power)
- SAP §11 targets: Type I=0.05±0.015, Coverage=0.95±0.025, Power≥0.80, Conv≥0.95

---

## 11. Evidence & Release Artifacts

### Audit Artifacts (`audit/`)
| File | Purpose |
|------|---------|
| `requirements_matrix.json` | SAP section → implementation → test |
| `claim_evidence_matrix.csv` | Claim → evidence artifact |
| `release_status.json` | Gate status, limitations |
| `development_decisions.csv` | Key technical choices |
| `artifact_manifest.json` | File inventory with hashes |
| `final_verification_report.json` | 2-cycle verification result |
| `independent_challenge_results.json` | Challenge findings |

### Evidence Ledgers (`evidence/`)
| File | Mode | Purpose |
|------|------|---------|
| `local_only/ledger.csv` | LOCAL_ONLY | Per-step provenance |
| `web_open/ledger.csv` | WEB_OPEN | (Not generated in CI) |

---

## 11. GitHub Actions CI

**Workflow:** `.github/workflows/ci.yml`

```yaml
jobs:
  verify:
    steps:
      1. Checkout
      2. Setup Python 3.12
      3. Install dependencies
      4. Verify frozen inputs (SHA256)
      5. Verify generator reproducibility
      6. Run full analysis (run_all.py)
      7. Verify outputs (release veto gates)
      8. Fast verification (7 gates × 2 cycles)
      9. Independent challenge
      10. Adversarial validation
      11. Negative test suite
      12. Independent verification framework
      13. Cross-mode comparison (if WEB_OPEN exists)
      14. Upload artifacts

  release-gate:
    needs: verify
    if: github.ref == 'refs/heads/verification/fixes-50573c7'
    steps:
      - Checkout, setup, install
      - Check audit/final_verification_report.json
      - Fail if final_disposition != "QUALIFIED"
```

**Successful Run:** #47177740751 (commit `976241aab89af53b6292ec8c2f416acda833a35e`)

---

## 12. Known Failure Modes & Mitigations

| Failure Mode | Detection | Mitigation |
|--------------|-----------|------------|
| Hardcoded paths | CI failure (FileNotFound) | All paths via `config_loader` |
| Missing vaults in CI | Graceful handling | Existence checks + fallback |
| WEB_OPEN missing | Skip cross-mode | Skip with notice, not failure |
| Generator seed drift | SHA256 mismatch | Veto gate 1 |
| Numerical drift | Independent GLS diff > tolerance | Veto gate 2 |
| Stale results | Cross-mode comparison | Veto gate 3 |
| Missing evidence | Ledger existence check | Veto gate 4 |
|| KR df not full KR | Labeled "approximate" | Documented limitation ||
|| MNAR delta corrected | No tipping point up to δ=+10 | Validated with 7 fixtures ||
|| J2R corrected | HC3 sandwich variance used | Documented limitation (Rubin's rules) ||

---

## 13. Computational Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| numpy | 2.4.6 | Numerical arrays |
| scipy | 1.17.1 | Optimization, stats |
| pandas | 3.0.3 | Data manipulation |
| statsmodels | 0.15.0 | Statistical models (reference) |
| python-docx | 1.2.0 | SAP DOCX parsing |
| pyyaml | 6.0.1 | Config loading |

**Note:** Primary MMRM implemented from scratch (custom REML), not using statsmodels MMRM.

---

*This architecture document corresponds to the executed system at commit `976241aab89af53b6292ec8c2f416acda833a35e` (release preparation) with scientific freeze at `4e0dac71b967b2b82967bddeeb255b486216b084`. All components, dependencies, and verification controls are as implemented.*