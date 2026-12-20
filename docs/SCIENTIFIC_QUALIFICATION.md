# VASOTONIN Synthetic Clinical Trial — Scientific Qualification and Limitations

**Publication:** Owner-accepted, path-sanitised manuscript (`v2.3.0-final-publication`). [Acceptance and artifact hashes](OWNER_ACCEPTANCE.md). Historical paths and result identities below describe the scientific development record. They are not download links or evidence of a new execution. See [reproducibility A–E](REPRODUCIBILITY.md) for public scope.

**Overall Scientific Qualification:** PARTIALLY_QUALIFIED  
**SAP Compliance:** PARTIAL  
**Responder Confirmatory Eligibility:** NOT_ESTABLISHED  
**HR Interpretation:** DESCRIPTIVE_ONLY

---

## Executive Statement

This document consolidates all material scientific limitations, SAP deviations, and qualification decisions for the Vasotonin synthetic clinical trial study. The study is entirely synthetic — no real-world therapeutic efficacy, clinical safety, regulatory compliance, or validation for regulated clinical use has been established. The PARTIALLY_QUALIFIED status does not prevent publication; it accurately reflects the achieved scientific assurance level. All limitations below are disclosed to enable independent scientific assessment.

---

## 1. Historical Approximate Degrees-of-Freedom Calculations (DEV-001)

**What occurred:** The original Python MMRM implementation used Satterthwaite approximate degrees of freedom. The frozen SAP specifies Kenward–Roger/Satterthwaite inference.

**Relevant SAP requirement:** §6.2 "Use an actual mixed model for repeated measurements... method = 'KR'"

**Available evidence:** Authoritative R `mmrm` 0.3.19 full Kenward–Roger inference was implemented and used for all report results (primary SBP, secondary DBP, secondary HR). Python implementation unchanged.

**Whether corrected:** YES — Report correctly cites authoritative R full-KR results. Python implementation remains Satterthwaite for reference.

**Remaining uncertainty:** None for report results. The authoritative inference source is R `mmrm` full KR.

**Scientific implications:** Report results are based on the SAP-specified full KR method. The Python approximate pathway is preserved for historical comparison only.

**Effect on interpretation:** No effect on reported conclusions. The qualification is resolved for the report.

---

## 2. Preserved Full Kenward–Roger Primary and Secondary Analyses

**What occurred:** All primary (SBP) and secondary (DBP, HR) MMRM analyses use preserved R `mmrm` 0.3.19 full Kenward–Roger inference. These are preserved results; no new fit was performed for this publication.

**Relevant SAP requirement:** §6.2 (primary), §8.2 (DBP), §8.4 (HR) — all specify MMRM with KR inference.

**Available evidence:** 
- SBP: `r_mmrm_validation.json` (SHA256: `a47a9a22e08f58c5cef43229a112add42eab188b573ecebbe0ebb34dc980bf83`)
- DBP: `r_mmrm_dbp_validation.json` (SHA256: `000ef113333b833ad7ad9dcddefb8e1ab99a2e4713fc714a802f5c8460fcbb18`)
- HR: `r_mmrm_hr_validation.json` (SHA256: `9dbe549d073f613db9136108dccf191687b9484a94535aaba7e41dc9cbe076be`)

**Whether corrected:** N/A — These are the authoritative current results.

**Remaining uncertainty:** Minor numerical variation possible with different compiler/BLAS versions (TMB compilation). R `mmrm` package requires TMB; results may vary slightly.

**Scientific implications:** Primary and secondary MMRM results have the highest available scientific assurance in this study.

**Effect on interpretation:** SBP and DBP confirmatory conclusions are based on these preserved full-KR results.

---

## 3. Responder Firth Fitting Qualification (DEV-010)

**What occurred:** The SAP specifies a dual-target responder (Week 12 SBP <140 AND DBP <90 mmHg) with marginal standardisation after MI. The preserved C30 result uses a post hoc Firth bias-reduced logistic regression (introduced after SAP freezing due to quasi-separation in all 100 imputations).

**Relevant SAP requirement:** §8.3 "Estimate treatment effects using marginal standardisation from logistic regression on multiply imputed datasets"

**Available evidence:** 
- C30 preserved 100 imputation-level records with Firth fit
- Pooling arithmetic independently verified conditional on supplied records (Barnard–Rubin, df_complete=255)
- Firth routine has no explicit convergence status; silent inverse/pseudoinverse fallbacks possible
- `results/responder_analysis.json` is a name used for different records during development. A legacy simple logistic result is not a substitute for the C30 record

**Whether corrected:** NO — Firth was post hoc; convergence and fallback behavior not independently verified; SAP confirmatory eligibility not established.

**Remaining uncertainty:** 
- Execution-time Firth convergence unproven
- Silent numerical fallback use possible
- Post hoc method deviation from SAP-specified logistic regression
- Canonical V2 implementation exists with SAP endpoint and MI-aware pooling (OR=2.247, p=0.037) but was not integrated

**Scientific implications:** The responder result (RD 0.106, p=0.024602) is numerically significant but remains **supportive only**. A statistically small p-value alone does not establish confirmatory Gate 3 eligibility.

**Effect on interpretation:** Multiplicity Gate 3 confirmatory eligibility is NOT ESTABLISHED. The fixed-sequence testing cannot scientifically progress through Gate 3. HR Gate 4 has no established confirmatory progression downstream of unresolved Gate 3.

---

## 4. Conditional Verification of Barnard–Rubin Pooling

**What occurred:** Independent review verified the Barnard–Rubin pooling arithmetic for the 100 supplied imputation-level estimates, variances, and df_complete=255.

**Relevant SAP requirement:** §7.2 "pool with Rubin's rules and Barnard–Rubin small-sample degrees of freedom"

**Available evidence:** Finite-sample pooling reproduced RD p=0.024602 and log-OR p=0.027652 exactly.

**Whether corrected:** N/A — Verification successful conditional on supplied records.

**Remaining uncertainty:** Verification is **conditional on the supplied 100 records**. It does not independently validate:
- The underlying Firth model fits
- Absence of silent fallbacks during fitting
- Convergence of the actual fits
- The 10-iteration MI configuration used for imputation

**Scientific implications:** Pooling arithmetic is correct for the given inputs, but input provenance has unresolved qualifications (see DEV-010, DEV-002/013).

**Effect on interpretation:** The responder p-values are arithmetically correct for the supplied records, but the records themselves have unresolved fit and MI convergence qualifications.

---

## 5. Ten-Iteration MI Convergence Qualification (DEV-002/013)

**What occurred:** The primary MAR MI and responder pooling use a 10-iteration MICE configuration. R-hat diagnostics for 10 iterations exceeded 1.01 for multiple variables (sbp_wk8=1.0208, sbp_wk12=1.0102).

**Relevant SAP requirement:** §7.2 "Implement at least 50 imputations (100 preferred), with burn-in/convergence diagnostics"

**Available evidence:** 
- 10-iter primary cache: `1d470259f31784c2433c3b55219e7a82` (LOCKED, NO_REUSE)
- 20-iter diagnostic cache: `2d6866e8dbe7ace69fd01f2fc5f7791e` (descriptive only, different RNG/algorithm)
- 20-iter diagnostics improved (6/8 variables ≤1.01) but separate configuration

**Whether corrected:** NO — 10-iteration convergence remains NOT_ESTABLISHED. The 20-iteration diagnostic run is a separate configuration (different RNG, algorithm) and cannot validate the 10-iteration set.

**Remaining uncertainty:** Between-imputation variance for both MAR MI sensitivity and responder pooling may be affected by incomplete convergence. Initialization bias not eliminated.

**Scientific implications:** MAR MI supporting result (Table 8) and responder pooling (Table 11) carry this uncertainty. The qualification is explicitly documented in Table 8 and Table 11.

**Effect on interpretation:** MAR MI is correctly classified as SUPPORTING SENSITIVITY (not a separate confirmatory gate). Responder pooling uncertainty is propagated to Gate 3 eligibility.

---

## 6. Distinction from Separate Twenty-Iteration Diagnostics

**What occurred:** A separate 20-iteration MI diagnostic run was conducted with different RNG (PCG64_seed_plus_chain_times_10000) and algorithm (v2_pmm_donor_provenance_3_svd). It showed improved R-hat (6/8 ≤1.01).

**Relevant SAP requirement:** §7.2 convergence diagnostics

**Available evidence:** Two distinct cache keys with different configurations.

**Whether corrected:** N/A — The distinction is explicitly documented.

**Remaining uncertainty:** The 20-iteration improvement does not transfer to the 10-iteration configuration used for primary analysis and responder pooling.

**Scientific implications:** Prevents erroneous claim that "MI convergence is established" based on separate diagnostic run.

**Effect on interpretation:** Explicitly stated in Table 8, Section 6.2, and Section 13 — 20-iter diagnostics are descriptive only.

---

## 7. Unresolved Responder Confirmatory Eligibility

**What occurred:** Multiple unresolved issues prevent establishing confirmatory eligibility for the responder endpoint at Gate 3.

**Relevant SAP requirement:** §8.1 Fixed-sequence: Gate 3 = Week 12 dual-target responder; §8.3 Responder specification

**Available evidence:** See DEV-010 (Firth post hoc, convergence unverified), DEV-002/013 (10-iter MI convergence), canonical V2 vs persisted result discrepancy.

**Whether corrected:** NO — Cannot be resolved without new computation (which is not authorised for publication closure).

**Remaining uncertainty:** Fundamental — the responder analysis deviates from SAP in method (Firth vs logistic), has unverified fit convergence, and uses MI configuration with unresolved convergence.

**Scientific implications:** Gate 3 confirmatory eligibility is NOT ESTABLISHED. The nominal p=0.024602 is a numerical result only. No downstream confirmatory claim for HR (Gate 4) can follow.

**Effect on interpretation:** Multiplicity progression stops at Gate 3. HR is reported descriptively without confirmatory eligibility. This is explicitly stated in Table 12, Figure 7, and Section 7.4.

---

## 8. Fixed-Sequence Multiplicity Implications

**What occurred:** The fixed-sequence algorithm (SAP §8.1) tests: (1) SBP → (2) DBP → (3) Responder → (4) HR. Gates 1 and 2 pass with confirmatory eligibility. Gate 3 nominal p=0.024602 but confirmatory eligibility NOT ESTABLISHED. Gate 4 HR p=0.0922 (non-significant) and not eligible downstream.

**Relevant SAP requirement:** §8.1 "Once a test fails, subsequent outcomes are descriptive/exploratory only"

**Available evidence:** `results/multiplicity_analysis.json`; Table 12; Figure 7

**Whether corrected:** YES — Report correctly documents the numerical sequence and the scientific qualification stop at Gate 3.

**Remaining uncertainty:** Whether the responder analysis could be made confirmatory-eligible with additional work (not in scope for publication closure).

**Scientific implications:** Only SBP and DBP have established confirmatory inference. The fixed-sequence procedure is correctly executed numerically but scientific progression stops at the unresolved Gate 3.

**Effect on interpretation:** Report makes no confirmatory claim for responder or HR. This is a transparent, scientifically defensible position.

---

## 9. Descriptive Heart Rate Interpretation

**What occurred:** HR full-KR result is numerically non-significant (p=0.0922). No confirmatory Gate 4 eligibility exists while Gate 3 is unresolved.

**Relevant SAP requirement:** §8.1 fixed-sequence; §8.4 HR analysis

**Available evidence:** `r_mmrm_hr_validation.json`; Table 10

**Whether corrected:** YES — Report correctly classifies HR as DESCRIPTIVE ONLY.

**Remaining uncertainty:** None beyond standard estimation uncertainty.

**Scientific implications:** HR result is a numerical secondary finding without confirmatory standing.

**Effect on interpretation:** Clearly stated in Table 10, Table 12, and Section 7.2 — no confirmatory claim.

---

## 10. Historical Simulation Pathway Limitations (DEV-003)

**What occurred:** The preserved 4,000-analysis simulation campaign (R37) evaluated the historical Python approximate-KR implementation under its specific synthetic data-generating model.

**Relevant SAP requirement:** §11 "Sample size and simulation operating characteristics"

**Available evidence:** `simulation_summary.json`; Table 15, Table 16, Table 17; Figures 8–10

**Whether corrected:** NO — Cannot be resolved without new simulation campaign (not authorised).

**Remaining uncertainty:** 
- Historical operating characteristics (Type I error 0.054/0.060, Coverage 0.946/0.940) do NOT validate current R full-KR pipeline
- MNAR-labelled scenarios combine MAR missingness with outcome perturbations; pure MNAR operating characteristics not isolated
- Simulation does not qualify Firth responder analysis
- "Per method" replicate criterion is subsequently derived, not original SAP wording

**Scientific implications:** SAP §11 qualification for current methods is INCOMPLETE (HISTORICAL_ONLY). The simulation is a preserved historical artifact, not current-method validation.

**Effect on interpretation:** Explicitly stated in Table 17 and Section 9.3 — "Historical simulation qualification: HISTORICAL_ONLY."

---

## 11. MNAR Scenario-Design Limitations

**What occurred:** Delta-adjusted and J2R MNAR sensitivity analyses implement outcome perturbations on MAR missingness patterns.

**Relevant SAP requirement:** §9 "Reference-based and delta approaches are proposed SAP procedures... Analyses should preserve the primary treatment-policy target where feasible"

**Available evidence:** `mnar_sensitivity.json`; Table 13, Table 14; Figure 6

**Whether corrected:** N/A — This is a documented design limitation, not an error.

**Remaining uncertainty:** Pure MNAR missingness mechanisms cannot be isolated from this design. The delta shifts and J2R reference assumptions are untestable.

**Scientific implications:** MNAR results are qualified sensitivity analyses, not confirmatory gates. No tipping point identified in δ∈[−10,+10] is a finding within this specific scenario design.

**Effect on interpretation:** Clearly qualified in Section 8.1, Section 8.2, and Section 11.4 — "MNAR-labelled scenarios implement outcome perturbations on MAR missingness; pure MNAR operating characteristics cannot be isolated."

---

## 12. Incomplete Historical Execution Provenance

**What occurred:** 
- Execution-time simulation source modified post-execution (reject_null fix); historical source SHA256 documented but not archived (DEV-008)
- No detailed execution.log persisted (tee output not flushed) (DEV-009)
- Exact environment dependencies (BLAS, libc, compiler) may vary

**Relevant SAP requirement:** §13 "Store generator version and seed, analysis source code and Git commit, software versions and lockfile, QC outputs and complete execution logs"

**Available evidence:** SHA256s documented for execution-time vs current source; software-versions.txt preserved

**Whether corrected:** PARTIAL — Source identities documented; execution log gap remains.

**Remaining uncertainty:** Full execution reproduction may have minor environmental variations.

**Scientific implications:** Computational reproducibility at levels C–D (clinical and simulation re-execution) has documented environmental limitations.

**Effect on interpretation:** Documented in Section 15.7 — does not affect numerical results (preserved).

---

## 13. Incomplete Knowledge Retrieval Provenance

**What occurred:** Two registered Obsidian vaults (hermes-second-brain, hermes-wiki) are the intended combined primary knowledge resource. Targeted external retrieval supplemented documented gaps. Complete decision-time retrieval provenance is not established for every methodological assertion.

**Relevant SAP requirement:** Not directly specified; relates to AI methodology transparency.

**Available evidence:** `evidence/web_open/search_receipts.json`; `evidence/local_only/ledger.csv`; Appendix E of C43 report.

**Whether corrected:** N/A — This is a workflow limitation, not a scientific error.

**Remaining uncertainty:** Some methodological decisions may lack traceable decision-time evidence.

**Scientific implications:** Scientific claims limited to cited preserved evidence. External human-supervised review was essential for detecting report and provenance errors.

**Effect on interpretation:** Documented in Section 3.1, Section 12.4, and Appendix E — "complete decision-time retrieval provenance is not established."

---

## 14. Figure 4 Graphical Approximation

**What occurred:** The externally corrected Figure 4 (forest plot) retains the original C27 vector geometry. The documented graphical endpoint displacement is approximately 0.182 PDF points (≈0.76 pixels at 300 DPI) per `forest_geometry.json`.

**Relevant SAP requirement:** Not directly specified; relates to figure integrity.

**Available evidence:** External figure package `forest_geometry.json`; [forest geometry](../reports/figure_provenance/forest_geometry.json).

**Whether corrected:** N/A — This is a documented graphical approximation, not a numerical error. Plot-data JSON uses correct signs, CIs, units, and method labels.

**Remaining uncertainty:** Visual positioning approximation only; numerical values are correct.

**Scientific implications:** Figure 4 numerical traceability is verified; visual geometry has documented minor displacement.

**Effect on interpretation:** Explicitly disclosed in the manuscript — "Figure 4 documented as 3-row BP only with graphical approximation per `forest_geometry.json`."

---

## 15. External Scientific and Graphical Intervention

**What occurred:** 
- External ChatGPT review (under human supervision) identified material discrepancies after previous completion claims (multiplicity hierarchy, responder definition, simulation requirements, clinical meaningfulness, provenance discrepancies, AI workflow limitations, figure integrity)
- Four final figures (1, 2, 4, 7) underwent externally controlled vector-level corrections using preserved historical figure assets and authoritative numerical results
- Final report production required externally controlled implementation
- Seven figure pairs (3, 5, 6, 8, 9, 10, 11) preserved unchanged from owner-accepted C27 assets

**Relevant SAP requirement:** Not directly specified; relates to workflow integrity.

**Available evidence:** [accepted report](../reports/report.md), Sections 3 and 12; Appendix E; external figure package.

**Whether corrected:** YES — External intervention was necessary and is transparently documented.

**Remaining uncertainty:** Autonomous verification did not detect every material defect; some completion assessments were false positives.

**Scientific implications:** The study workflow is accurately described as **supervised, knowledge-grounded, agent-assisted** with transparent scientific assurance and documented limitations — not fully autonomous.

**Effect on interpretation:** Central to the publication message (see AI_METHODOLOGY.md).

---

## 16. Defensible Conclusions Despite Limitations

Despite the above limitations, the following conclusions remain scientifically defensible:

1. **Primary SBP (MMRM full KR):** −3.39 mmHg (95% CI: −5.35, −1.43; p=0.0008) — CONFIRMATORY eligible. Based on preserved authoritative R `mmrm` full-KR inference with frozen dataset.

2. **Secondary DBP (MMRM full KR):** −2.51 mmHg (95% CI: −3.71, −1.31; p=0.00005) — CONFIRMATORY eligible. Same authoritative inference framework.

3. **Supporting MAR MI SBP:** −3.33 mmHg (95% CI: −5.32, −1.33; p=0.0012) — Consistent with primary; correctly classified as supporting sensitivity.

4. **MNAR Sensitivity:** Significance maintained across δ∈[−10,+10]; no tipping point in tested range. J2R yields larger effect (−6.47 mmHg). Robustness within tested scenario design.

5. **Historical Simulation:** 4,000 analyses preserved and recoverable; operating characteristics documented for historical Python approximate-KR pipeline.

6. **AI-Assisted Workflow:** Demonstrated end-to-end statistical pipeline implementation with vault-first knowledge retrieval, independent verification, and computational preservation — but required essential external supervision.

7. **Transparent Reporting:** All limitations, deviations, and external interventions are explicitly documented. No misleading confirmatory claims are made for responder or HR.

---

## 17. Summary of Qualification Classifications

| Endpoint/Analysis | Classification | Basis |
|-------------------|----------------|-------|
| Primary SBP (MMRM full KR) | CONFIRMATORY | Preserved R `mmrm` full-KR; frozen dataset; SAP-eligible |
| Supporting MAR MI SBP | SUPPORTING SENSITIVITY | Preserved MI; 10-iter convergence NOT_ESTABLISHED |
| Secondary DBP (MMRM full KR) | CONFIRMATORY | Preserved R `mmrm` full-KR; frozen dataset; SAP-eligible |
| Secondary HR (MMRM full KR) | DESCRIPTIVE ONLY | Full-KR numerical result; Gate 4 not eligible downstream |
| Responder (Firth/MI pooled) | SUPPORTIVE / CONFIRMATORY NOT_ESTABLISHED | Conditional pooling verified; fit/MI/SAP qualifications unresolved |
| MNAR Delta-Adjusted | QUALIFIED SENSITIVITY | No tipping point in tested range; scenario design limitations |
| J2R | SENSITIVITY ONLY | 30 imputations; reference-based assumptions |
| Multiplicity Progression | STOPS AT GATE 3 | Gate 3 confirmatory eligibility NOT_ESTABLISHED |
| Historical Simulation | HISTORICAL_ONLY | Applies to Python approximate-KR only; not current methods |

---

**This document does not imply that partial scientific qualification prevents publication. It provides the transparent limitation disclosure required for a faithful scientific publication.**
