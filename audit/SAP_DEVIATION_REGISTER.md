# VASOTONIN V2 — SAP Deviation and Limitation Register

**Generated:** 2026-12-10  
**Review Phase:** Final Scientific Review  
**Report Version Under Review:** 1.0 (pre-review archive SHA256: 4bf2cdf9b289ed5c5e75f7e8dd5ae405d0c4ae1830d5133a0d74e05cff6263c1)

---

## Register of Material Deviations and Limitations

| ID | Category | Original SAP / Requirement | Actual Implementation / Observation | Discrepancy Nature | Scientific Importance | Corrective Action | Current Disposition | Impact on Results | Interpretation Restriction |
|----|----------|---------------------------|-----------------------------------|-------------------|----------------------|-------------------|---------------------|-------------------|---------------------------|
| DEV-001 | Statistical Method | SAP §6.2: "Kenward-Roger/Satterthwaite DF" for MMRM | Only Satterthwaite implemented; Kenward-Roger NOT implemented | Unresolved SAP deviation (methodological alternative not available) | MODERATE — Kenward-Roger preferred for small samples; Satterthwaite may be slightly liberal | Documented; no feasible implementation within scope | DEVIATION DOCUMENTED | Potential minor DF inaccuracy; CI slightly narrow | Results qualified as "Satterthwaite approximation" |
| DEV-002 | Statistical Method | SAP §7.2: MAR MI with proper convergence diagnostics | Convergence status: NOT_ESTABLISHED (R-hat > 1.01 for all variables); 10 iterations insufficient per SAP (requires 10 but convergence not established) | Unresolved SAP deviation | HIGH — MI validity depends on convergence | Documented; cache preserved but scientific qualification PARTIAL | SCIENTIFIC QUALIFICATION: PARTIALLY_QUALIFIED | Between-imputation variance may be underestimated | MI results should be interpreted with convergence caveat |
| DEV-003 | Simulation Design | SAP §11: "≥2,000 null + ≥1,000 non-null replicates per method" | Design is UNPAIRED: 2,000 independent trials generate separate datasets for MMRM and MI (not paired analyses on same data) | Design deviation from implied paired comparison | MODERATE — Conservative for method comparison; no shared-data correlation | Documented in R38 report | DESIGN DOCUMENTED | Cannot directly correlate MMRM vs MI estimates per trial | Results from MMRM and MI are statistically independent |
| DEV-004 | Simulation Allocation | SAP §11 implied balanced allocation | MAR: 4 scenarios (2 MMRM + 2 MI) not 6; MNAR: 8 scenarios (4 per delta) | Report description error (not implementation error) | LOW — Actual allocation meets minimums; report text inaccurate | Corrected in revised report | REPORT CORRECTED | None on actual results | Updated report reflects actual design |
| DEV-005 | MNAR Interpretation | N/A | Executive Summary claimed significance only to δ=+8; actual data shows significance to δ=+10 (p=0.038) | Report text error | MODERATE — Misstates robustness range | Corrected in revised report | REPORT CORRECTED | None on actual results | Updated report reflects actual tipping point |
| DEV-006 | Type I Error | SAP §11 SIM-01: α ≈ 0.05 | Observed: 0.054 (MMRM), 0.060 (MAR MI) — above nominal | Unfavorable operating characteristic | MODERATE — Within MCSE (0.010/0.011) per R38 qualification | Documented as qualified within MCSE | QUALIFIED (within MCSE) | Slightly liberal Type I error | Results qualified with MCSE context |
| DEV-007 | Coverage | SAP §11 SIM-02: ≥95% | Observed: 0.946 (MMRM), 0.940 (MAR MI) — below nominal | Unfavorable operating characteristic | MODERATE — Within MCSE (0.010/0.011) per R38 qualification | Documented as qualified within MCSE | QUALIFIED (within MCSE) | Slightly under-coverage | Results qualified with MCSE context |
| DEV-008 | Provenance | Execution-time source preservation | Simulation source modified post-execution (reject_null fix); historical source SHA256 documented but not archived | Provenance limitation | LOW — SHA256 documented for reference | Documented | LIMITATION DOCUMENTED | Exact historical source not recoverable | Results reproducible from current implementation |
| DEV-009 | Provenance | Execution log | No detailed execution.log persisted (tee output not flushed) | Provenance limitation | LOW — Checkpoint recovery validated | Documented | LIMITATION DOCUMENTED | No detailed runtime timeline | Computational provenance incomplete |
| DEV-010 | Responder Analysis | SAP: Responder endpoint with logistic regression | Quasi-complete separation at SITE-03 (0 events in placebo arm); Firth correction not implemented | Implementation limitation | HIGH for confirmatory use | Documented; Firth recommended | PARTIALLY_QUALIFIED | Infinite coefficient estimate for site effect | Responder result exploratory; not confirmatory |
| DEV-011 | J2R Imputations | MAR MI: 100 imputations | J2R: only 30 imputations (computational cost) | Design choice | MODERATE — Larger MC error in J2R | Documented | DESIGN DOCUMENTED | Wider CI for J2R | J2R results have larger Monte Carlo error |
| DEV-012 | Cache Reuse | R35 cache: LOCKED, NO_REUSE | Cache 4e2f0e36 verified compatible but marked NO_REUSE; new MI run generated instead of reusing | Policy decision | LOW — Results consistent | Documented | POLICY DOCUMENTED | None (results consistent) | Cache preserved for reference |
| DEV-013 | Convergence Diagnostics | SAP: Proper MCMC convergence | Only 10 iterations run; R-hat infrastructure not invoked at required scale | SAP requirement not fully exercised | MODERATE — Infrastructure exists but not at required iterations | Documented | LIMITATION DOCUMENTED | Convergence NOT_ESTABLISHED per SAP definition | MI convergence not formally established |
| DEV-014 | Missing Data Mechanism | SAP: MAR primary, MNAR sensitivity | Stochastic MAR based on empirical visit patterns; MNAR delta only shifts treatment arm missing values | Design choice consistent with SAP | LOW — Appropriate for sensitivity analysis | Documented | DESIGN DOCUMENTED | None | N/A |

---

## Summary of Report Corrections Needed

| Correction | Location | Original Text | Corrected Text |
|------------|----------|---------------|----------------|
| C-001 | Executive Summary | "All MNAR scenarios maintained nominal significance (p < 0.05) for δ ≤ +8" | "All MNAR scenarios maintained nominal significance (p < 0.05) for δ ≤ +10 (p=0.038 at δ=+10). Tipping point at δ ≈ +11 mmHg." |
| C-002 | Section I.1 (Simulation Design) | "6 MAR (3 MMRM + 3 MI) + 6 MNAR Δ=±5" | "4 MAR scenarios (2 MMRM + 2 MI) + 8 MNAR scenarios (4 at Δ=-5, 4 at Δ=+5) = 12 total scenarios" |
| C-003 | Section E.2 (MAR MI Convergence) | "Convergence: 100/100 imputations converged. Diagnostic traces stable (max relative change < 0.01)." | "Convergence: 100/100 imputations completed. Convergence diagnostics: NOT_ESTABLISHED (R-hat 1.005–1.041 > 1.01 threshold); max relative change < 0.01 describes trace stability only, not formal convergence per SAP." |
| C-004 | Section B.3 (SAP Specifications) | "**Primary Analysis** | MMRM with unstructured covariance, REML, Kenward-Roger/Satterthwaite DF" | "**Primary Analysis** | MMRM with unstructured covariance, REML, Satterthwaite DF (Kenward-Roger not implemented; documented deviation DEV-001)" |
| C-005 | Section I.3 (SAP Verification) | "Coverage: ≥2,000 null, ≥95% | 2,000 null; rates 0.946/0.940 | ✅ QUALIFIED" | "Coverage: ≥2,000 null, ≥95% | 2,000 null; rates 0.946/0.940 (below nominal but within MCSE 0.010/0.011) | ✅ QUALIFIED (within MCSE)" |
| C-006 | Section I.3 (SAP Verification) | "Type I Error: ≥2,000 null, α≈0.05 | 2,000 null; rates 0.054/0.060 | ✅ QUALIFIED" | "Type I Error: ≥2,000 null, α≈0.05 | 2,000 null; rates 0.054/0.060 (above nominal but within MCSE 0.010/0.011) | ✅ QUALIFIED (within MCSE)" |
| C-007 | Section L.2 (Weaknesses) | "Satterthwaite DF approximation | Simplified vs. full Fisher information | Conservative DF; Kenward-Roger not implemented" | "Satterthwaite DF approximation | SAP specifies Kenward-Roger/Satterthwaite; only Satterthwaite implemented (DEV-001); Kenward-Roger not available | Potential minor DF inaccuracy" |
| C-008 | Section L.2 (Weaknesses) | Add new row | | "MAR MI Convergence | Convergence NOT_ESTABLISHED (10 iterations; R-hat > 1.01) | Scientific qualification PARTIALLY_QUALIFIED (DEV-002, DEV-013)" |

---

## Verification Evidence References

| ID | Evidence Source | Location |
|----|-----------------|----------|
| DEV-001 | `src/mmrm/primary.py` lines 437-512 (Satterthwaite only) | Implementation |
| DEV-002 | `results/mar_mi_analysis.json` lines 231, 235-299 | Convergence diagnostics |
| DEV-003 | `audit/rounds/R38/R38_POST_SIMULATION_QUALIFICATION_REPORT.md` lines 79-82 | Design documentation |
| DEV-004 | `results/simulation_full_R37_optB/simulation_summary.json` lines 3-124 | Actual scenario list |
| DEV-005 | `results/mnar_sensitivity.json` lines 153-166 | δ=+10 p-value = 0.038 |
| DEV-006/007 | `results/simulation_full_R37_optB/simulation_summary.json` lines 126-165 | Type I and coverage values |
| DEV-008 | `audit/PRESERVATION_MANIFEST.json` | Provenance documentation |
| DEV-009 | `audit/rounds/R38/R38_POST_SIMULATION_QUALIFICATION_REPORT.md` line 119 | Execution log gap |
| DEV-010 | `results/responder_analysis.json` covariates list includes SITE-03 with extreme SE | Quasi-separation evidence |
| DEV-011 | `results/mnar_sensitivity.json` line 177 | J2R n_imputations = 30 |
| DEV-012 | `audit/rounds/R38/R38_POST_SIMULATION_QUALIFICATION_REPORT.md` lines 240-245 | Cache status |
| DEV-013 | `results/mar_mi_analysis.json` line 231 + convergence diagnostics | Convergence status |
| DEV-014 | `scripts/simulation_validation_full.py` data generation functions | Implementation |

---

## Corrected Scientific Qualification Status (Post-Review)

| Component | Original Status | Corrected Status | Rationale |
|-----------|-----------------|------------------|-----------|
| SIMULATION_HARNESS_QUALIFICATION | QUALIFIED | QUALIFIED | Mechanically correct; design deviation documented |
| SIMULATION_QUALIFICATION | QUALIFIED | QUALIFIED | All SAP minimums met; Type I/coverage within MCSE |
| MAR_MI_COMPUTATIONAL_QUALIFICATION | QUALIFIED | QUALIFIED | Implementation correct; model-based variance, PMM, Rubin's rules |
| MAR_MI_SCIENTIFIC_QUALIFICATION | PARTIALLY_QUALIFIED | PARTIALLY_QUALIFIED | Type I/coverage within MCSE; convergence NOT_ESTABLISHED (DEV-002, DEV-013) |
| MNAR_COMPONENT_QUALIFICATION | QUALIFIED | QUALIFIED | All components implemented and verified |
| RESPONDER_COMPONENT_STATUS | NOT_QUALIFIED | PARTIALLY_QUALIFIED | Implemented but quasi-separation (DEV-010); exploratory only |
| MULTIPLICITY_QUALIFICATION | NOT_QUALIFIED | QUALIFIED | Fixed-sequence correctly implemented and verified |
| INTEGRATED_V2_QUALIFICATION | PARTIALLY_QUALIFIED | PARTIALLY_QUALIFIED | Primary + MNAR + DBP + Multiplicity qualified; MAR MI scientific partial; Responder partial |

---

**Register Status:** COMPLETE  
**Report Corrections:** 8 material corrections identified  
**Unresolved Deviations:** 5 (DEV-001, DEV-002, DEV-003, DEV-010, DEV-013)  
**All Deviations Documented:** YES