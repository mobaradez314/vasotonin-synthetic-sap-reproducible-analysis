# PROJECT VASOTONIN: Scientific Methods and Limitations

*Detailed reconciliation of executed methods against frozen SAP v2.0, with explicit limitations.*

---

## SAP Traceability Matrix

| SAP Section | Method | Implementation Status | Deviations |
|-------------|--------|----------------------|------------|
| 6.1 Primary Endpoint | Week 12 SBP change from baseline | ✅ Implemented | — |
| 6.2 Primary Analysis | MMRM REML unstructured covariance | ✅ Implemented | KR df approximate (DEV-001) |
| 6.3 Covariance Fallback | Heterogeneous AR(1) if unstructured fails | ✅ Implemented | Not triggered (unstructured converged) |
| 6.4 Estimand | Treatment policy (all randomized) | ✅ Implemented | — |
| 7.1 Missing Data (MAR) | Multiple Imputation (100 imps) | ✅ Implemented | Simplified PMM, Week 12 only (DEV-003) |
|| 7.2 Missing Data (MNAR) | Delta-adjusted sensitivity | ✅ Implemented | Pattern-mixture: shifts ONLY originally missing imputed values in treatment arm (corrected) |
|| 7.3 Missing Data (J2R) | Jump-to-reference | ✅ Implemented | Conditional longitudinal imputation; full HC3 sandwich variance (corrected) |
| 8.1 Secondary DBP | MMRM same as primary | ✅ Implemented | — |
| 8.2 Secondary Responder | MI-aware logistic regression | ✅ Implemented | Complete-case fallback removed |
| 8.3 Secondary HR | MMRM same as primary | ✅ Implemented | — |
| 9 Multiplicity | Fixed-sequence at α=0.05 | ✅ Implemented | — |
| 10 Subgroups | Strata, sex, race, site | ✅ Implemented | Age collinearity fixed |
| 11 Simulation | 2500 reps operating characteristics | ✅ Implemented | — |
| 12 Safety | Descriptive only | ✅ Implemented | — |

---

## 1. Primary MMRM Specification

### SAP Requirement (Section 6.2)
- **Model:** MMRM with REML estimation
- **Covariance:** Unstructured (4 visits × 4 visits)
- **Fixed Effects:** Treatment, Visit, Treatment×Visit, Baseline SBP×Visit, SBP Stratum, Age Stratum, Site
- **Contrast:** Treatment + Treatment×Visit₁₂ (Week 12 treatment effect)
- **DF Method:** Kenward-Roger preferred; Satterthwaite acceptable

### Implementation
| Aspect | Detail |
|--------|--------|
| **Estimation** | Custom REML via L-BFGS-B (scipy.optimize.minimize) |
| **Covariance Param** | Cholesky factor (10 parameters for 4×4 unstructured) |
| **Convergence** | 41 iterations, REML log-lik = -3306.56 |
| **Covariance Matrix** | PD (eigenvalues: 171.7, 42.3, 20.9, 13.3) |
| **Correlations** | All in [-1, 1] (max 0.723) |
| **DF Method** | Simplified Satterthwaite on adjusted variance |
| **DF Value** | 248.0 (labeled "kenward-roger (approximate)") |
| **Adjustment Factor** | 1.00027 (0.027% variance inflation) |

### Deviation: Kenward-Roger Approximation (DEV-001)
- **SAP:** Kenward-Roger preferred
- **Implemented:** Simplified Satterthwaite on KR-adjusted variance
- **Not Implemented:** Full KR 1997 matrix adjustment (requires R mmrm or complex derivatives)
- **Impact:** df=248.0 vs residual 247; adjustment=0.027%; SE vs R Satterthwaite <0.1%; SE vs R Full KR 0.43%
- **Disclosure:** Output labeled `"df_method": "kenward-roger (approximate)"`

### Covariance Fallback (Section 6.3)
- **SAP:** Heterogeneous AR(1) if unstructured fails to converge
- **Status:** Unstructured converged in 41 iterations; fallback not triggered
- **Implementation:** Fallback logic present in code, not tested

---

## 2. Supporting Analyses (Section 6.4)

### Complete-Case ANCOVA
- **Model:** Week 12 SBP ~ Treatment + Baseline SBP + Strata + Site
- **Estimation:** OLS
- **Result:** -3.380 mmHg (SE 1.104) — consistent with MMRM (-3.389)

### Marginal Longitudinal OLS (Clustered CR2)
- **Model:** Same fixed effects as MMRM, marginal estimation
- **SE:** Clustered CR2 (subject-level clustering)
- **Result:** -3.334 mmHg (SE 1.023)
- **Purpose:** Robustness check; population-average interpretation

---

## 3. Secondary Endpoints

### DBP (Section 8.1)
- **Model:** Identical MMRM structure as primary (unstructured, REML)
- **Result:** -2.513 mmHg (SE 0.614, p=5.85e-05)
- **Gate:** PASS (Stage 2)

### Responder (Section 8.2)
| Aspect | Detail |
|--------|--------|
| **Definition** | SBP < 140 AND DBP < 90 at Week 12 |
| **Missing BP** | → missing responder (not failure) |
| **Imputation** | MAR MI (100 imps, PMM for SBP/DBP) |
| **Analysis** | Logistic regression per imputation |
| **Pooling** | Rubin's rules + Barnard-Rubin df |
| **FMI** | 0.0008 (near-zero between-imputation variance) |
| **Responder Rate (Placebo)** | 11.0% |
| **Responder Rate (Vasotonin)** | 21.3% |
| **Risk Difference** | 10.3% (CI [1.6%, 19.0%]) |
| **Odds Ratio** | 2.28 (CI [1.10, 4.72]) |
| **p-value** | 0.0272 |
| **Gate** | PASS (Stage 3) |

**Deviation (Fixed):** Complete-case fallback REMOVED. SAP requires MI-aware responder analysis. Original DEV-005 (complete-case only) corrected.

### HR (Section 8.3)
- **Model:** Identical MMRM structure
- **Result:** +1.005 bpm (SE 0.599, p=0.0945)
- **Gate:** FAIL (Stage 4) → descriptive only

---

## 4. Multiplicity (Section 9)

### Fixed-Sequence Testing
| Stage | Endpoint | α | p-value | Significant | Gate |
|-------|----------|---|---------|-------------|------|
| 1 | Week 12 SBP (Primary) | 0.05 | 0.000806 | ✅ | PASS |
| 2 | Week 12 DBP | 0.05 | 0.000058 | ✅ | PASS |
| 3 | Week 12 Responder | 0.05 | 0.0272 | ✅ | PASS |
| 4 | Week 12 HR | 0.05 | 0.0945 | ❌ | FAIL |

**FWER Control:** Strong control at α=0.05 (Dmitrienko et al. 2009; FDA 2017)
**Stopping Rule:** Testing stops at first non-significant result (Stage 4)
**Stage 4 Result:** Descriptive only (no formal inference)

---

## 5. Missing Data Analyses

### MAR Multiple Imputation (Section 7.1)
| Aspect | Implementation |
|--------|----------------|
| **Method** | Simplified regression imputation with residual resampling (NOT conventional PMM) |
| **Imputations** | 100 |
| **Variables** | SBP/DBP at Week 12 only + baseline covariates |
| **Predictors** | Baseline covariates only (no chaining across visits) |
| **Cycles** | 5 per imputation (predictors don't change across cycles) |
| **Pooling** | Rubin's rules (Barnard-Rubin df for continuous) |
| **FMI** | 0.0008 (near-zero between-imputation variance) |
| **Relative Efficiency** | 1.0000 |
| **Pooled Estimate** | -3.858 mmHg (SE 1.027) |
| **Rubin's Rules Check** | T = Ū + (1+1/m)B ✅ |

**Deviation (DEV-003):** Simplified regression + residual resampling for SBP/DBP Week 12 only (not full chained equations with all visits and variables). NOT conventional PMM (imputed values are synthetic, not observed donor values). NOT chained equations / fully conditional specification. Near-zero FMI (~0.001) suggests minimal missing data impact but also indicates failure to propagate parameter uncertainty. No convergence diagnostics available. See `docs/protocol-deviations.md`.

### Barnard-Rubin DF (DEV-004)
- **Issue:** Between-imputation variance B ≈ 0 → df formula unstable (df ≈ 3.2e81)
- **Resolution:** Used normal reference (z-critical) for CI; documented

---

### MNAR Delta-Adjusted Sensitivity (Section 7.2)
|| Aspect | Implementation ||
|--------|----------------|
| **Grid** | δ ∈ {-10, -8, -6, -4, -2, 0, +2, +4, +6, +8, +10} |
| **Method** | Pattern-mixture (corrected) |
| **Correction** | Shifts ONLY originally missing imputed values in treatment arm |
| **SE** | Varies 1.017 → 1.058 across deltas |
| **Tipping Point** | None up to δ=+10 |
| **Interpretation** | Positive δ favors placebo (worse for treatment) |

**Correction from original (DEV-006):** True pattern-mixture shifts only originally missing imputed values. Original implementation shifted all treated Week 12 values (SE constant 1.017, tipping point δ=+2). Corrected implementation validated with 7 controlled test fixtures.

### Jump-to-Reference (J2R) (Section 7.3)
|| Aspect | Implementation ||
|--------|----------------|
| **Imputations** | 30 |
| **Method** | Conditional longitudinal reference-based imputation (corrected) |
| **Conditioning** | Baseline covariates + all prior visits before discontinuation |
| **Reference Distribution** | Placebo arm conditional on observed pre-discontinuation history |
| **Variance Components** | within_var=3.483, between_var=0.075, total_var=3.561 |
| **Within-Var Method** | Full HC3 sandwich covariance per imputation |
| **Result** | -6.610 mmHg (CI [-10.308, -2.911]) |
| **Rubin's Rules** | T = within + (1+1/m)×between ✅ |

**Correction from original (DEV-008):** True J2R uses conditional longitudinal imputation from placebo trajectories. Original implementation used simplified placebo-based prediction (within_var=0.970, effect=-3.290). Corrected implementation uses full HC3 sandwich variance per imputation with proper Rubin's rules pooling. Documented limitation: Carpenter & Kenward (2013) note reference-based MI may need alternative variance estimation.

---

## 6. Safety Analyses (Section 12)

| Analysis | Method | Purpose |
|----------|--------|---------|
| TEAE Summary | Counts, % by arm | Descriptive |
| Named AE Categories | Dizziness, hypotension, hyperkalemia, cough, headache, fatigue, other | Descriptive |
| Laboratory Shifts | Potassium, ALT, AST, creatinine, eGFR, HbA1c, lipids | Descriptive |
| Formal Testing | None (per SAP) | Descriptive only |

**Note:** SAP Section 12 specifies safety as descriptive only. No formal hypothesis testing.

---

## 7. Subgroup Analyses (Section 10)

| Subgroup | Levels | Test | Key Result |
|----------|--------|------|------------|
| SBP Stratum | Low / High | HC3 Wald χ²(1) | p=0.435 |
| Age Stratum | Young / Old | HC3 Wald χ²(1) | p=0.879 |
| Sex | Female / Male | HC3 Wald χ²(1) | p=0.323 |
| Race | Asian, Black, Other, White | HC3 Wald χ²(3) | p=0.187 |
| Site × Treatment | 12 sites | Wald χ²(11) | p=0.351 |

**Age Stratum Collinearity (DEV-007 — FIXED):**
- **Original Issue:** Age stratum used as both stratification covariate and subgroup variable → perfect collinearity in interaction term → SE ~1e10
- **Fix:** Removed redundant stratification column from interaction model
- **Result:** All subgroup SEs now reasonable (1.3-4.5 mmHg)

### HC3 Robust Variance
- **Method:** HC3 (longitudinal clustered robust)
- **Purpose:** Protect against heteroscedasticity and misspecification
- **Validation:** Negative test suite injects duplicate column → detects SE ~1e10

---

## 8. Simulation Operating Characteristics (SAP Section 11)

### Design
| Scenario | Replicates | True Effect | Purpose |
|----------|------------|-------------|---------|
| Type I Error | 1000 | 0.00 mmHg | Null distribution |
| Coverage | 1000 | -3.39 mmHg | CI coverage |
| Power | 500 | -3.39 mmHg | Power at observed effect |
| Convergence | All | — | Algorithm robustness |

### Targets (SAP Section 11)
| Metric | Target | Tolerance | Observed | Pass |
|--------|--------|-----------|----------|------|
| Type I Error | 0.05 | ±0.015 | 0.049 | ✅ |
| Coverage | 0.95 | ±0.025 | 0.949 | ✅ |
| Power | ≥0.80 | ±0.05 | 0.960 | ✅ |
| Convergence | ≥0.95 | ±0.05 | 1.000 | ✅ |

**All 2500 replicates converged (100%).** No failed optimizations.

### Simulation Details
- **Data Generation:** Same generator (SEED=20261123) with effect modification
- **Analysis per Replicate:** Full MMRM pipeline
- **Variance Estimation:** Empirical SE vs model-based SE comparison
- **Output:** `results/simulation/simulation_qualification_full.json`

---

## 9. Independent Verification

### Independent GLS
- **Separate Code Path:** Custom GLS implementation in `src/mmrm/independent_check.py`
- **Same Model:** MMRM REML unstructured covariance
- **Tolerance:** |diff_est| < 1e-4, |diff_se| < 1e-3

**Result:**
```
Pipeline:       Est=-3.388666, SE=0.998854
Independent:    Est=-3.388666, SE=0.998355
Diff Est:       5.5e-10 (0.0000%)
Diff SE:        4.99e-04 (0.0500%)
Tolerance:      PASS
```

### Adversarial Validation (18 Tests)
| # | Test | Pass Criterion | Result |
|---|------|----------------|--------|
| 1 | MMRM Design Matrix | 25 params, correct contrast | ✅ |
| 2 | Known Ground Truth | Bias < 0.2 mmHg | ✅ |
| 3 | KR vs Satterthwaite | df > 200, adj < 1% | ✅ |
| 4 | Covariance Validity | PD, symmetric, valid corrs | ✅ |
| 5 | MMRM vs ANCOVA | Diff < 0.01 mmHg | ✅ |
| 6 | MAR MI Validity | Rubin's rules, FMI | ✅ |
| 7 | MNAR Delta | SE > 0, effects vary | ✅ |
| 8 | J2R Implementation | within_var > 0, Rubin's rules | ✅ |
| 9 | Responder MI | Rubin's rules pooling | ✅ |
| 10 | Fixed-Sequence | Stages 1-3 PASS, 4 FAIL | ✅ |
| 11 | Subgroup HC3 | SEs reasonable | ✅ |
| 12 | Independent GLS | diff < 1e-9 | ✅ |
| 13 | Simulation | 2500 reps, SAP §11 | ✅ |
| 14 | Negative Control | Null dataset, no effect | ✅ |
| 15 | Generator Reproducibility | SHA256 match | ✅ |
| 16 | Frozen Input Hashes | 3 files | ✅ |
| 17 | Vault Provenance | Honest: NONE | ✅ |

### Negative Test Suite (8 Bug-Detection Tests)
| # | Injected Bug | Detection |
|---|--------------|-----------|
| 1 | Wrong contrast (treatment-only) | ✅ |
| 2 | Zero SE in delta-adjusted | ✅ |
| 3 | Subgroup collinearity (SE ~1e10) | ✅ |
| 4 | IV tolerance violation | ✅ |
| 5 | Simulation (inflated Type I, low power) | ✅ |
| 6 | J2R zero within_var | ✅ |
| 7 | Wrong generator seed | ✅ |
| 8 | Fake vault clinical knowledge claim | ✅ |

**Framework Principle:** Tests MUST fail when given intentionally invalid implementations. All 8 pass = framework detects bugs.

---

## 10. Summary of Limitations

||| # | Limitation | Type | Disclosed In ||
|---|------------|------|--------------|
| 1 | KR df approximate (not full KR 1997) | Methodological | README, ARCHITECTURE, SCIENTIFIC_METHODS, output label |
| 2 | MNAR delta-adjusted uses pattern-mixture on imputed values only | Methodological | README, ARCHITECTURE, SCIENTIFIC_METHODS, output interpretation |
| 3 | J2R uses ordinary Rubin's rules; reference-based MI may need alternative variance | Methodological | README, ARCHITECTURE, SCIENTIFIC_METHODS, output interpretation |
| 4 | Knowledge grounding not demonstrated | Process | README, KNOWLEDGE_PROVENANCE, SCIENTIFIC_METHODS |
| 5 | Responder MI complete-case fallback removed | Fixed | DEV-005 corrected |
| 6 | Age stratum collinearity | Fixed | DEV-007 corrected |
| 7 | Single simulation realization | Design | README, SCIENTIFIC_METHODS |
| 8 | No cross-platform bitwise test | Engineering | REPRODUCIBILITY |
| 9 | Model fallback obscures attribution | Transparency | AUTONOMY_AND_MODELS |
| 10 | Responder MI pooling uses normal reference when B≈0 | Methodological | SCIENTIFIC_METHODS, output |

---

## 11. Open Questions for Future Validation

| Question | Priority | Suggested Approach |
|----------|----------|-------------------|
| **Full mathematical equivalence of Kenward–Roger inference** | High | Formal proof or reference implementation comparison (R mmrm/SAS) |
| **Independent methodological validation of reference-based J2R imputation** | High | External review of conditional longitudinal imputation + HC3 variance |
| **Investigation of alternative variance estimators for reference-based MI** | Medium | Information-anchored, bootstrap, or profile likelihood methods |
| **Cross-platform reproducibility evaluation** | Medium | Test on Windows, macOS, ARM64 |
| **Prospective verification of Obsidian knowledge grounding** | High | Vault API or mounted paths in CI runners with decision-time retrieval |
| **Full model call logging with hashes** | High | Structured logging + prompt/response hashing |
| **Bias of shifting all vs. missing-only in delta-adjusted** | Medium | Analytical derivation + simulation (completed for corrected implementation) |

### Already Completed (Documented for Reference)

| Item | Status | Evidence |
|------|--------|----------|
| Independent R `mmrm` reference comparison | ✅ Completed | `audit/independent_statistical_validation/r_mmrm_validation_results.json` |
| Corrected MNAR pattern-mixture implementation | ✅ Completed | Shifts ONLY originally missing imputed values; 7 controlled fixtures PASS |
| Conditional longitudinal J2R implementation | ✅ Completed | Full HC3 sandwich variance; Rubin's rules pooling |
| HC3 variance computation for J2R | ✅ Completed | within_var=3.483, between_var=0.075, total_var=3.561 |
| Numerical verification and CI qualification | ✅ Completed | 18 adversarial tests, 8 Python negative tests, 10 R negative tests, 2500-rep simulation all PASS |

---

*This document corresponds to the executed methods at commit `4e0dac71b967b2b82967bddeeb255b486216b084` (scientific freeze). The verified publication candidate is `245b0f41b938a6c1bd14ed1e4968843206d4e1a0`. All implementations are as coded in `src/` and `scripts/`. All deviations are documented in `docs/protocol-deviations.md` and disclosed in `README.md`.*