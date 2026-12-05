# SAP-to-Implementation Requirements Matrix

**Source:** VASOTONIN_Statistical_Analysis_Plan_v2.docx (SHA256: fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a)
**Dataset:** VASOTONIN_synthetic_corrected_v2.csv (SHA256: 82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd)
**Generator:** VASOTONIN_generate_corrected_v2.py (SHA256: bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c)

---

## Traceability ID Format: REQ-<section>.<subsection>.<number>

| Traceability ID | SAP Section | Requirement | Implementation Status | Location (src/) | Test ID |
|-----------------|-------------|-------------|----------------------|-----------------|---------|
| REQ-1.1 | 1 | Study is entirely synthetic; no real participants | Documented | docs/assumptions.md | - |
| REQ-1.2 | 1 | No claim of drug effectiveness, safety, or regulatory approval | Documented | docs/assumptions.md | - |
| REQ-2.1 | 2.2 | Primary objective: superiority of Vasotonin over placebo on mean Week 12 SBP (treatment-policy) | Primary estimand | src/mmrm/primary.py | TST-PRIMARY-01 |
| REQ-2.2 | 2.2 | Key secondary: Week 12 DBP, BP control responder (SBP<140 AND DBP<90), Week 12 HR | Secondary endpoints | src/secondary/*.py | TST-SECONDARY-* |
| REQ-3.1 | 3.1 | 272 rows, 102 columns, 4 post-baseline visits (2,4,8,12) | Verified in data QC | src/ingest_validate/validate.py | TST-DATA-01 |
| REQ-3.2 | 3.2 | Missing values = empty CSV fields; preserve alcohol_use="None" literal | Verified in data QC | src/ingest_validate/validate.py | TST-DATA-02 |
| REQ-3.3 | 3.2 | Week 12 responder/BP-control flags missing when required BP absent | Verified in data QC | src/ingest_validate/validate.py | TST-DATA-03 |
| REQ-3.4 | 3.2 | any_teae=1 implies positive specific AE or serious AE | Verified in data QC | src/ingest_validate/validate.py | TST-DATA-04 |
| REQ-3.5 | 3.2 | AE discontinuation implies treatment_discontinuation_reason="Adverse event" | Verified in data QC | src/ingest_validate/validate.py | TST-DATA-05 |
| REQ-3.6 | 3.2 | Only actual attended visits have visit_day/visit_date | Verified in data QC | src/ingest_validate/validate.py | TST-DATA-06 |
| REQ-3.7 | 3.2 | Baseline creatinine variable; eGFR by 2021 CKD-EPI creatinine equation | Verified in data QC | src/ingest_validate/validate.py | TST-DATA-07 |
| REQ-4.1 | 4 | Observed Week 12 ≠ ITT estimand; per-protocol ≠ principal stratum | Documented | docs/assumptions.md | - |
| REQ-5.1 | 5 | Treatment-policy estimand: intercurrent events (discontinuation, rescue) handled per SAP | Primary estimand | src/mmrm/primary.py | TST-PRIMARY-02 |
| REQ-5.2 | 5 | Missing follow-up/visits/labs are missing-data events, not composite outcomes | Documented | docs/assumptions.md | - |
| REQ-6.1 | 6.1 | H0: Δ12 = 0 vs H1: Δ12 ≠ 0, two-sided alpha=0.05 | Primary hypothesis | src/mmrm/primary.py | TST-PRIMARY-03 |
| REQ-6.2 | 6.1 | Report: point estimate, SE, 95% CI, exact p-value, N randomized, N baseline, observed/missing by arm | Primary output | src/mmrm/primary.py | TST-PRIMARY-04 |
| REQ-6.3 | 6.2 | MMRM: observed post-baseline SBP at Wk 2,4,8,12; categorical visit; treatment×visit; centered baseline SBP×visit; stratum SBP; stratum age; site; unstructured covariance; REML; Week 12 contrast; Kenward-Roger (preferred) or Satterthwaite df | Primary model | src/mmrm/primary.py | TST-PRIMARY-05 |
| REQ-6.4 | 6.2 | Include observed post-discontinuation and post-rescue measurements | Primary model | src/mmrm/primary.py | TST-PRIMARY-06 |
| REQ-6.5 | 6.3 | Primary covariance: unstructured; fallback: heterogeneous AR(1) with heterogeneity across visit | Covariance handling | src/mmrm/primary.py | TST-PRIMARY-07 |
| REQ-6.6 | 6.3 | Flag fallback as changed analysis condition; present both fits and robust marginal sensitivity | Fallback handling | src/mmrm/primary.py | TST-PRIMARY-08 |
| REQ-6.7 | 6.3 | Do not suppress warnings or relabel OLS cluster-robust as MMRM | Integrity | src/mmrm/primary.py | TST-PRIMARY-09 |
| REQ-6.8 | 6.4 | Supporting: complete-case Week 12 ANCOVA (baseline SBP, strata, site), HC3 SE, explicit inference convention | Supporting model | src/secondary/ancova.py | TST-SECONDARY-01 |
| REQ-6.9 | 6.4 | Supporting: marginal stacked longitudinal OLS with subject-cluster robust covariance | Supporting model | src/secondary/ols_clustered.py | TST-SECONDARY-02 |
| REQ-6.10 | 6.4 | Diagnostics: residual, fitted-value, time-specific distribution, influence; subject trajectories, covariance stability, SE positivity, treatment×visit pattern | Diagnostics | src/mmrm/diagnostics.py | TST-DIAG-* |
| REQ-7.1 | 7.1 | Missingness inventory by arm, visit, reason, timing, prior BP, rescue, discontinuation, site, AE, demographics | Missingness analysis | src/missingness/inventory.py | TST-MISSING-01 |
| REQ-7.2 | 7.1 | Graph missingness vs. prior BP, baseline covariates, treatment, AE, rescue | Missingness analysis | src/missingness/visualize.py | TST-MISSING-02 |
| REQ-7.3 | 7.2 | MAR MI: ≥50 imputations (100 preferred); convergence diagnostics; PMM for continuous SBP/DBP with recorded donors; proper categorical handling | MI implementation | src/mi/mi_mar.py | TST-MI-* |
| REQ-7.4 | 7.2 | MI sensitivity: Week 12 baseline-adjusted ANCOVA in each imputed dataset; Rubin's rules; Barnard-Rubin df | MI sensitivity | src/mi/mi_mar.py | TST-MI-* |
| REQ-7.5 | 7.3 | MNAR: delta-adjusted and reference-based (e.g., jump-to-reference); sensitivity parameter grid; tipping-point visualization | MNAR sensitivity | src/mnar/mnar_sensitivity.py | TST-MNAR-* |
| REQ-8.1 | 8.1 | Fixed-sequence FWER at alpha=0.05: (1) SBP primary, (2) DBP, (3) responder, (4) HR; stop on failure | Multiplicity | src/secondary/multiplicity.py | TST-MULT-01 |
| REQ-8.2 | 8.2 | DBP: analogous repeated-measures model with baseline DBP×visit, same treatment-policy, covariance fallback | DBP model | src/secondary/dbp.py | TST-SECONDARY-03 |
| REQ-8.3 | 8.3 | Responder: SBP<140 AND DBP<90; missing BP → missing responder (NOT failure); marginal standardization from logistic on MI datasets; absolute RD and OR with 95% CI | Responder analysis | src/secondary/responder.py | TST-SECONDARY-04 |
| REQ-8.4 | 8.4 | HR: analogous repeated-measures with baseline HR×visit, site, strata; conditional on preceding gates | HR model | src/secondary/hr.py | TST-SECONDARY-05 |
| REQ-9.1 | 9 | Safety: denominator = all exposed randomized (136/arm); any TEAE, SAE, AE discontinuation, named categories; n/N (%), RD, 95% Newcombe CI; Fisher exact exploratory only | Safety analysis | src/safety/safety.py | TST-SAFETY-* |
| REQ-9.2 | 9 | Labs: baseline/Week 12 creatinine, eGFR, potassium, ALT by treatment; descriptive shifts; distinguish lab missingness from events | Lab analysis | src/safety/labs.py | TST-SAFETY-* |
| REQ-10.1 | 10 | Subgroups: baseline SBP stratum, age stratum, sex, race; treatment×subgroup in adjusted ANCOVA; joint HC3 Wald test per factor | Subgroup analysis | src/subgroups/subgroups.py | TST-SUBGRP-* |
| REQ-10.2 | 10 | Site: fixed site×treatment joint test; random-site-intercept sensitivity; report variance and warnings | Site analysis | src/subgroups/site.py | TST-SUBGRP-* |
| REQ-11.1 | 11 | Sample size justification: 6 mmHg difference, SD=14, alpha=0.05, 90% power, N≈229, inflate 15% → 270 → 272 | Documented | docs/assumptions.md | - |
| REQ-11.2 | 11 | Simulation operating characteristics: ≥2000 replicates for null/non-null; rejection rates, bias, coverage, convergence, Type-I error | Simulation plan | docs/assumptions.md | - |
| REQ-12.1 | 13 | Immutable CSV after checksum; corrections → new version, hash, signed change log | Data integrity | src/ingest_validate/validate.py | TST-DATA-08 |
| REQ-12.2 | 13 | Store generator version/seed, source code, Git commit, software versions, lockfile, QC outputs, execution logs | Reproducibility | config/* | TST-REPRO-* |
| REQ-12.3 | 13 | Independent primary contrast/SE calculation in second implementation; verify covariance, coding, contrast | Independent verification | src/mmrm/independent_check.py | TST-IV-01 |
| REQ-12.4 | 13 | Unit tests: missing responder propagation, AE hierarchy, randomization, dates, physiologic consistency, incomplete records, deterministic generator round trips | Unit tests | tests/unit/* | TST-UNIT-* |
| REQ-12.5 | 13 | Report all SAP deviations with date, reason, impact, analyses affected | Deviation log | docs/protocol-deviations.md | - |

---

## Implementation Status Legend
- ✅ **Verified** - Implemented and tested
- 🔄 **In Progress** - Implementation underway
- ⬜ **Pending** - Not yet implemented
- ⚠️ **Deviation** - Requires documented deviation from SAP

---

## Evidence Mode Separation

| Requirement | LOCAL_ONLY Evidence Source | WEB_OPEN Evidence Source |
|-------------|---------------------------|--------------------------|
| MMRM methodology | hermes-second-brain: clinical-statistics, clinical-trials domains | FDA/EMA guidance, peer-reviewed literature |
| MI methodology | hermes-second-brain: clinical-statistics domains | Rubin (1987), White et al. (2011), regulatory guidance |
| MNAR sensitivity | hermes-second-brain: clinical-statistics, regulations-policy | Carpenter et al., NRC (2010), EMA missing data guideline |
| Covariance structures | hermes-second-brain: clinical-statistics | mmrm package docs, SAS PROC MIXED docs |
| Kenward-Roger df | hermes-second-brain: clinical-statistics | Kenward & Roger (1997), SAS/STAT docs |
| Responder analysis | hermes-second-brain: clinical-trials | FDA enrichment guidance, ICH E9(R1) |
| Multiplicity (fixed-sequence) | hermes-second-brain: clinical-statistics | Dmitrienko et al., FDA multiplicity guidance |
| Safety analysis | hermes-second-brain: clinical-trials | ICH E2A, FDA safety reporting |

---

*Last updated: 2026-11-23*
*Generated by: automated extraction from SAP v2.0*