# VASOTONIN V2 — SAP Deviation and Limitation Register

**Generated:** 2026-12-10  
**Review Phase:** Final Provenance Disclosure and Publication Freeze  
**Report Version Under Review:** 1.4 (Final Provenance Disclosure)  
**Definitive Published Report Version:** 1.6 (Figure Integrity and Reproducibility Corrections)

---

## Register of Material Deviations and Limitations

| ID | Category | Original SAP / Requirement | Actual Implementation / Observation | Discrepancy Nature | Scientific Importance | Corrective Action | Current Disposition | Impact on Results | Interpretation Restriction |
|----|----------|---------------------------|-----------------------------------|-------------------|----------------------|-------------------|---------------------|-------------------|---------------------------|
| DEV-001 | Statistical Method | SAP §6.2: "Kenward-Roger/Satterthwaite DF" for MMRM | Only Satterthwaite implemented; Kenward-Roger NOT implemented | Unresolved SAP deviation (methodological alternative not available) | MODERATE — Kenward-Roger preferred for small samples; Satterthwaite may be slightly liberal | Documented; no feasible implementation within scope | DEVIATION DOCUMENTED | Potential minor DF inaccuracy; CI slightly narrow | Results qualified as "Satterthwaite approximation" |
| DEV-002 | Statistical Method | SAP §7.2: MAR MI with proper convergence diagnostics | Convergence status: NOT_ESTABLISHED (R-hat > 1.01 for all variables); 10 iterations insufficient per SAP (requires 10 but convergence not established) | Unresolved SAP deviation | HIGH — MI validity depends on convergence | Documented; cache preserved but scientific qualification PARTIAL | SCIENTIFIC QUALIFICATION: PARTIALLY_QUALIFIED | Between-imputation variance may be underestimated | MI results should be interpreted with convergence caveat |
| DEV-003 | Simulation Design | SAP §11: "For methodological evaluation, rerun ≥2,000 independent simulation replicates for null and non-null scenarios, evaluating rejection rates, effect bias, coverage, convergence and Type-I error under MAR and MNAR conditions." | Design is UNPAIRED: 2,000 independent trials generate separate datasets for MMRM and MI (not paired analyses on same data). SAP does not require paired design. | Design choice, not SAP deviation | MODERATE — No shared-data correlation; conservative for method comparison | Documented in R38 report | DESIGN DOCUMENTED | Cannot directly correlate MMRM vs MI estimates per trial | Results from MMRM and MI are statistically independent |
| DEV-004 | Simulation Allocation | SAP §11 implied balanced allocation | MAR: 4 scenarios (2 MMRM + 2 MI) not 6; MNAR: 8 scenarios (4 per delta). SAP requires ≥2,000 independent replicates for null and non-null combined, not "per method". | Report description error (not implementation error) | LOW — Actual allocation meets SAP minimums; report text inaccurate | Corrected in revised report | REPORT CORRECTED | None on actual results | Updated report reflects actual design |
| DEV-005 | MNAR Interpretation | N/A | Executive Summary claimed significance only to δ=+8; actual data shows significance to δ=+10 (p=0.038) | Report text error | MODERATE — Misstates robustness range | Corrected in revised report | REPORT CORRECTED | None on actual results | Updated report reflects actual tipping point |
| DEV-006 | Type I Error | SAP §11 SIM-01: α ≈ 0.05 | Observed: 0.054 (MMRM), 0.060 (MAR MI) — above nominal | Unfavorable operating characteristic | MODERATE — Within MCSE (0.010/0.011) per R38 qualification | Documented as qualified within MCSE | QUALIFIED (within MCSE) | Slightly liberal Type I error | Results qualified with MCSE context |
| DEV-007 | Coverage | SAP §11 SIM-02: ≥95% | Observed: 0.946 (MMRM), 0.940 (MAR MI) — below nominal | Unfavorable operating characteristic | MODERATE — Within MCSE (0.010/0.011) per R38 qualification | Documented as qualified within MCSE | QUALIFIED (within MCSE) | Slightly under-coverage | Results qualified with MCSE context |
| DEV-008 | Provenance | Execution-time source preservation | Simulation source modified post-execution (reject_null fix); historical source SHA256 documented but not archived | Provenance limitation | LOW — SHA256 documented for reference | Documented | LIMITATION DOCUMENTED | Exact historical source not recoverable | Results reproducible from current implementation |
| DEV-009 | Provenance | Execution log | No detailed execution.log persisted (tee output not flushed) | Provenance limitation | LOW — Checkpoint recovery validated | Documented | LIMITATION DOCUMENTED | No detailed runtime timeline | Computational provenance incomplete |
| DEV-010 | Responder Analysis | SAP §8.3: "Responder: measured Week 12 SBP <140 AND DBP <90 mmHg. Do not convert missing BP values to a negative responder. Estimate treatment effects using marginal standardization from logistic regression on multiply imputed Week 12 BP and covariates; define both absolute risk difference and odds ratio with 95% CIs." | **Provenance discrepancy established:** The canonical implementation (`src/secondary/endpoints_v2.py`) defines the SAP dual-target endpoint (SBP<140 & DBP<90) with MI-aware marginal standardization and Barnard-Rubin pooling. An authentic V2 responder result exists in `results/local_only_v2/secondary_endpoints_results_v2.json` with OR=2.247 (p=0.037), RD=0.099 (p=0.037). However, the final persisted result `results/responder_analysis.json` uses a different endpoint label ("SBP reduction >= threshold"), simple logistic regression (no MI pooling), and yields OR=2.088 (p=0.058). No verified execution-to-result provenance links the persisted result to the canonical implementation. | Provenance discrepancy; quasi-complete separation at SITE-03 (0 events in placebo arm) | HIGH — Confirmatory inference at responder gate requires valid SAP-defined result with established provenance | Documented; V2 local result identified but not integrated into final report | PROVENANCE DISCREPANCY DOCUMENTED | The prespecified responder estimand was not validly tested in the final integrated analysis | Responder result exploratory; valid confirmatory inference at responder gate NOT ESTABLISHED |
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
| C-009 | Section F.3 / G.1 / K.1 / M.3 (Responder Provenance) | Various statements implying the persisted responder result was generated by the canonical implementation or that the responder hypothesis was validly tested and failed | Updated to: The canonical implementation follows the SAP dual-target endpoint with MI-aware marginal standardization and Barnard-Rubin pooling. An authentic V2 result exists locally (OR=2.247, p=0.037). However, the final persisted responder result uses a different endpoint and simple logistic regression (OR=2.088, p=0.058) with no established provenance linking it to the canonical implementation. Valid confirmatory inference at the responder gate was NOT established. |
| C-010 | Section G.1 (Multiplicity) | "Multiplicity Qualification: QUALIFIED — implementation correctly follows SAP §8.1 hierarchy and stopping rule." | "Fixed-sequence algorithm verification: PASS. However, the scientific validity of the responder input for the prespecified estimand remains unresolved. Integrated SAP-defined multiplicity qualification: PARTIAL." |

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
| DEV-010 | `src/secondary/endpoints_v2.py` (canonical implementation); `results/local_only_v2/secondary_endpoints_results_v2.json` (authentic V2 result); `results/responder_analysis.json` (persisted result) | Provenance discrepancy |
| DEV-011 | `results/mnar_sensitivity.json` line 177 | J2R n_imputations = 30 |
| DEV-012 | `audit/rounds/R38/R38_POST_SIMULATION_QUALIFICATION_REPORT.md` lines 240-245 | Cache status |
| DEV-013 | `results/mar_mi_analysis.json` line 231 + convergence diagnostics | Convergence status |
| DEV-014 | `scripts/simulation_validation_full.py` data generation functions | Implementation |

---

## Corrected Scientific Qualification Status (Post-Review)

| Component | Original Status | Corrected Status | Rationale |
|-----------|-----------------|------------------|-----------|
| SIMULATION_HARNESS_QUALIFICATION | QUALIFIED | QUALIFIED | Mechanically correct; design choice documented |
| SIMULATION_QUALIFICATION | QUALIFIED | QUALIFIED | All SAP minimums met; Type I/coverage within MCSE |
| MAR_MI_COMPUTATIONAL_QUALIFICATION | QUALIFIED | QUALIFIED | Implementation correct; model-based variance, PMM, Rubin's rules |
| MAR_MI_SCIENTIFIC_QUALIFICATION | PARTIALLY_QUALIFIED | PARTIALLY_QUALIFIED | Type I/coverage within MCSE; convergence NOT_ESTABLISHED (DEV-002, DEV-013) |
| MNAR_COMPONENT_QUALIFICATION | QUALIFIED | QUALIFIED | All components implemented and verified |
| RESPONDER_COMPONENT_STATUS | PARTIALLY_QUALIFIED | PROVENANCE_DISCREPANCY | Canonical implementation exists with SAP-defined endpoint and MI-aware pooling; persisted result uses different endpoint and simple logistic regression; no established execution-to-result provenance |
| MULTIPLICITY_ALGORITHM_VERIFICATION | QUALIFIED | PASS | Fixed-sequence correctly implemented and verified |
| INTEGRATED_MULTIPLICITY_QUALIFICATION | QUALIFIED | PARTIAL | Algorithm verified; validity of all inferential inputs not fully established |
| INTEGRATED_V2_QUALIFICATION | PARTIALLY_QUALIFIED | PARTIALLY_QUALIFIED | Primary + MNAR + DBP + Multiplicity algorithm qualified; MAR MI scientific partial; Responder provenance discrepancy |

---

## Provenance Disclosure Summary

**Responder Provenance Discrepancy:** Direct independent Git inspection established that the canonical responder implementation (`src/secondary/endpoints_v2.py`, SHA256 `bc18e2b470456d0b5217a38681ff652c01e8e884a9e6b834c4529ace1b9379b2`) defines the SAP dual-target endpoint (SBP<140 & DBP<90) with MI-aware marginal standardization and Barnard-Rubin pooling. An authentic V2 responder result exists in `results/local_only_v2/secondary_endpoints_results_v2.json` with OR=2.247 (p=0.037), RD=0.099 (p=0.037), which would pass the fixed-sequence gate at stage 3. However, the final persisted responder result (`results/responder_analysis.json`) uses a different endpoint label ("SBP reduction >= threshold"), simple logistic regression without MI pooling, and yields OR=2.088 (p=0.058). No verified execution-to-result provenance links the persisted result to the canonical implementation.

**Multiplicity Distinction:** The fixed-sequence algorithm correctly implements the SAP ordering (SBP MMRM → DBP → Responder → HR) and stops at the supplied responder p-value. However, the provenance and scientific validity of that input for the prespecified responder estimand remain unresolved. Distinction: Fixed-sequence algorithm verification = PASS; Validity of all inferential inputs = not fully established; Integrated SAP-defined multiplicity qualification = PARTIAL.

**AI Workflow Limitation:** Hermes produced a canonical responder implementation with the intended SAP-defined endpoint and sophisticated statistical inference. However, the final report incorporated a persisted numerical result whose relationship to the canonical implementation was not established. Multiple final-review completion claims did not identify or resolve this provenance discrepancy. External ChatGPT-assisted scientific review under human supervision identified the discrepancy through direct comparison of committed source code, report statements and numerical artifacts. This demonstrates a limitation in result selection, provenance management and autonomous scientific qualification.

---

**Register Status:** COMPLETE  
**Report Corrections:** 10 material corrections identified  
**Unresolved Deviations:** 5 (DEV-001, DEV-002, DEV-003, DEV-010, DEV-013)  
**All Deviations Documented:** YES