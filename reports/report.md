# Vasotonin Clinical Trial Study Report

**Synthetic Clinical Trial — Statistical Analysis Report**  
**Protocol:** VASOTONIN-2026-SYNTHETIC  
**Analysis Population:** Intent-to-Treat (ITT)  
**Report Version:** Publication manuscript (owner acceptance pending)
**Report Date:** 2026-12-19  
**Repository:** https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis  
**Scientific source checkpoint:** fa1253cedc07d29d43c98cf7e0007dec0180f3d0 (historical C30 baseline)
**Approved figure package SHA256:** f6dda0a86f79e75422d069efa042e961d92b511543e704d2b9276d1906cf7e82
**Release:** Pending owner approval and final Git integration
**Scientific Qualification:** PARTIALLY_QUALIFIED (see Overall Scientific Qualification)

---

## Table of Contents

1. [Introduction and Scientific Rationale](#introduction-and-scientific-rationale)
2. [Study Design and Synthetic Dataset](#study-design-and-synthetic-dataset)
3. [Scientific Knowledge and AI Methodology](#scientific-knowledge-and-ai-methodology)
4. [Statistical Methods](#statistical-methods)
5. [Data Quality and Descriptive Results](#data-quality-and-descriptive-results)
6. [Primary Efficacy Results](#primary-efficacy-results)
7. [Secondary Efficacy and Multiplicity](#secondary-efficacy-and-multiplicity)
8. [Missing-Data Sensitivity Analyses](#missing-data-sensitivity-analyses)
9. [Simulation Study](#simulation-study)
10. [Safety and Tolerability](#safety-and-tolerability)
11. [Scientific Discussion](#scientific-discussion)
12. [Performance and Limitations of the AI-Assisted Scientific Workflow](#performance-and-limitations-of-the-ai-assisted-scientific-workflow)
13. [SAP Deviations and Unresolved Limitations](#sap-deviations-and-unresolved-limitations)
14. [Conclusions](#conclusions)
15. [Reproducibility and Data Availability](#reproducibility-and-data-availability)
16. [References](#references)
17. [Appendices](#appendices)

---

## List of Tables

| Table | Title |
|-------|-------|
| 1 | Study Design Specifications |
| 2 | Estimands (Per ICH E9(R1)) |
| 3 | Statistical Analysis Plan — Key Specifications |
| 4 | Participant Disposition (Corrected per C27 Reconciliation) |
| 5 | Baseline Characteristics (ITT) |
| 6 | Missing Data Summary |
| 7 | Primary Efficacy: MMRM (Week 12 SBP) — Full Kenward–Roger |
| 8 | Supporting Analysis: MAR Multiple Imputation (100 Imputations, 10 Iterations) |
| 9 | Secondary Efficacy: DBP (MMRM) — Full Kenward–Roger |
| 10 | Secondary Efficacy: Heart Rate (MMRM) — Full Kenward–Roger |
| 11 | Responder Endpoint: Provenance Disclosure and Pooling Verification |
| 12 | Fixed-Sequence Multiplicity Testing Hierarchy (Corrected per C27) |
| 13 | MNAR Delta-Adjusted Sensitivity Analysis |
| 14 | Jump-to-Reference (J2R) Analysis |
| 15 | Simulation Design (R37 Campaign) |
| 16 | Simulation Operating Characteristics |
| 17 | SAP Requirement Verification |
| 18 | Treatment-Emergent Adverse Events (TEAEs) |
| 19 | Laboratory Safety (Week 12) |

---

## List of Figures

| Figure | Title |
|--------|-------|
| 1 | Participant Disposition (CONSORT-style) |
| 2 | Longitudinal SBP Profiles by Treatment Arm |
| 3 | Longitudinal DBP Profiles by Treatment Arm |
| 4 | Treatment Effect Forest Plot (Primary and Secondary Endpoints) |
| 5 | Missing Data by Visit |
| 6 | MNAR Delta-Adjusted Sensitivity Analysis |
| 7 | Fixed-Sequence Multiplicity Testing Diagram |
| 8 | Simulation Effect Bias by Scenario and Method |
| 9 | Simulation Confidence Interval Coverage |
| 10 | Simulation Rejection Rates (Type I Error and Power) |
| 11 | VAULT_FIRST_WEB_FALLBACK: AI-Assisted Scientific Workflow |

---

## Abbreviations and Notation

| Abbreviation | Definition |
|--------------|------------|
| AE | Adverse Event |
| ANCOVA | Analysis of Covariance |
| CI | Confidence Interval |
| DBP | Diastolic Blood Pressure |
| DF | Degrees of Freedom |
| FMI | Fraction of Missing Information |
| HR | Heart Rate |
| ICH | International Council for Harmonisation |
| ITT | Intent-to-Treat |
| J2R | Jump-to-Reference |
| MAR | Missing at Random |
| MNAR | Missing Not at Random |
| MMRM | Mixed Model for Repeated Measures |
| MI | Multiple Imputation |
| MICE | Multivariate Imputation by Chained Equations |
| MCSE | Monte Carlo Standard Error |
| OR | Odds Ratio |
| PMM | Predictive Mean Matching |
| RD | Risk Difference |
| REML | Restricted Maximum Likelihood |
| SAP | Statistical Analysis Plan |
| SAE | Serious Adverse Event |
| SBP | Systolic Blood Pressure |
| SD | Standard Deviation |
| SE | Standard Error |
| TEAE | Treatment-Emergent Adverse Event |

---

## Executive Summary

This report presents the complete statistical analysis of the hypothetical **Vasotonin** clinical trial, a synthetic parallel-group, randomized, double-blind, placebo-controlled study evaluating the efficacy and safety of Vasotonin 10 mg in adult patients with hypertension. The trial was designed per a pre-specified Statistical Analysis Plan (SAP) with Week 12 change from baseline in seated systolic blood pressure (SBP) as the primary endpoint. All data are synthetically generated; no clinical conclusions about Vasotonin efficacy or safety can be drawn.

### Study Design and Population

The study enrolled 272 randomized participants (136 per arm) across 12 sites, with visits at Weeks 2, 4, 8, and 12. The primary estimand follows a treatment-policy strategy under ICH E9(R1). Missing data were handled under a MAR assumption for primary analysis, with MNAR sensitivity analyses.

### Primary Efficacy Results

The primary full Kenward–Roger MMRM result for Week 12 SBP was **−3.39 mmHg** (95% CI: −5.35 to −1.43 mmHg; p = 0.0008). A preserved MAR MI sensitivity estimate was **−3.33 mmHg** (95% CI: −5.32 to −1.33 mmHg; p = 0.0012). The 10-iteration MI convergence status is NOT_ESTABLISHED (R-hat > 1.01 for multiple variables); separate 20-iteration descriptive diagnostics improved (6/8 ≤1.01) but do not validate the 10-iteration responder imputation configuration. The MI sensitivity result is qualified; see Sections 6, 8, and 13.

### Secondary Efficacy Results

Week 12 DBP showed a statistically significant reduction of **−2.51 mmHg** (95% CI: −3.71 to −1.31 mmHg; p = 0.00005). The SAP-defined Week 12 dual-target responder has a numerical, conditionally pooled supportive result; Firth fit and SAP confirmatory eligibility are not established. HR has a non-significant numerical full-KR result (p = 0.0922).

### Multiplicity Control

Per frozen SAP §8.1, the sequence is Week 12 SBP → DBP → dual-target responder → heart rate (HR). SBP (p = 0.00076) and DBP (p = 0.000053) meet their prespecified gates. The exploratory/post hoc Firth responder risk-difference p = 0.024602 is numerically below 0.05, but its confirmatory eligibility is **not established**; the sequence cannot be claimed to progress through Gate 3. HR has a numerical full-KR result (p = 0.0922), reported descriptively without a confirmatory Gate 4 claim. This is a distinction between numerical testing and scientifically eligible confirmatory inference.

### Responder Evidence and Qualification

The SAP dual-target endpoint is Week 12 SBP <140 AND DBP <90 mmHg. The preserved C30 Firth/MI record reports marginal RD 0.105777 (95% CI 0.013659–0.197896; pooling p = 0.024602) and marginal OR 2.030156 (95% CI 1.081752–3.810055; log-OR p = 0.027652). Independent review verified **Barnard–Rubin pooling arithmetic conditional on the supplied 100 imputation-level estimates and variances and df_complete = 255**, not the underlying model fits. Firth was a post hoc separation remedy; the supplied implementation has silent numerical fallbacks and no explicit convergence diagnostics. Ten-iteration responder imputations are not qualified by separate 20-iteration convergence diagnostics. Responder inference is supportive/qualified, not an established confirmatory Gate 3 pass.

### MNAR Sensitivity

Delta-adjusted pattern-mixture models (δ = −10 to +10) maintained nominal significance for δ ≤ +10 (p = 0.038 at δ = +10). **No tipping point was identified within the tested range (δ ∈ [−10, +10]).** J2R analysis yielded −6.47 mmHg (p = 0.00037). MNAR-labelled scenarios implement outcome perturbations on MAR missingness; pure MNAR operating characteristics cannot be isolated.

### Simulation Validation (SAP §11)

A preserved historical simulation campaign reports 4,000 analyses over 12 scenarios. Its observed operating characteristics (including Type I error 0.054/0.060 and coverage 0.946/0.940 for historical MMRM/MAR MI) apply to the Python approximate-KR pathway and its scenario design only. They do not validate the current R full-KR or post hoc Firth pipelines; MNAR-labelled scenarios perturb outcomes on a MAR missingness pattern and do not establish pure MNAR operating characteristics. SAP §11 qualification for the corrected current methods remains incomplete.

### AI-Assisted Methodology and External Graphical Intervention

The substantive clinical analysis and iterative scientific remediation were conducted by the Hermes AI agent under human and external-LLM supervision. Following repeated figure presentation verification failures, four final figures underwent externally controlled vector-level corrections using preserved historical figure assets and authoritative numerical results. The remaining seven figure pairs were preserved unchanged. The externally corrected figure set was independently inspected and approved by the study owner before final report integration. No additional statistical model fitting, multiple imputation or simulation was undertaken during this graphical correction phase.

The AI-assisted workflow used a vault-first design combining two registered Obsidian vaults with targeted external retrieval for gaps. External human-supervised review identified consequential scientific and artifact inconsistencies, including C30 PDF narrative defects. Decision-time retrieval receipts do not independently support every methodological assertion; the scientific claims in this document are limited to the cited preserved evidence.

### Final Figure Integration Summary

**Owner-approved external figures:** Four figures (1, 2, 4, 7) were externally corrected under direct ChatGPT supervision using the original C27 vector PDFs as visual baselines and authoritative numerical results. Figures 3, 5, 6, 8, 9, 10, and 11 are preserved byte-for-byte from the owner-accepted C27 assets. The approved external figure package (SHA256: f6dda0a86f79e75422d069efa042e961d92b511543e704d2b9276d1906cf7e82) contains all 22 standalone assets (11 PNG + 11 PDF) with reproducible correction code (`fix.py`) and Figure 4 graphical displacement documentation (`forest_geometry.json`). Figure provenance and documented limitations are provided in the accompanying evidence.

### Overall Scientific Qualification

**PARTIALLY_QUALIFIED.** Primary SBP and secondary DBP have preserved full-KR inference. Responder pooling arithmetic is independently verified conditional on supplied records, but Firth fit qualification, 10-iteration MI convergence and post hoc SAP eligibility remain unresolved; responder is supportive, not unconditionally confirmatory. HR full-KR inference is reported numerically, without an established downstream confirmatory gate. J2R uses fewer imputations; historical simulations do not validate the current pipeline. This report is a synthetic demonstration, not evidence of clinical efficacy.

---

## 1. Introduction and Scientific Rationale

### 1.1 Hypothetical Vasotonin Program

Vasotonin is a hypothetical angiotensin receptor-neprilysin inhibitor (ARNI) developed for the treatment of essential hypertension. The synthetic trial was designed to evaluate the efficacy of Vasotonin 10 mg once daily versus placebo in adult patients with uncontrolled hypertension (baseline SBP 140–180 mmHg).

**Important Disclaimer:** *This is a synthetic clinical trial using artificially generated data. It does not establish efficacy or safety of any actual medicinal product in real patients. All results are purely illustrative of the statistical methodology.*

### 1.2 Scientific and Statistical Motivation

The Vasotonin synthetic study serves two complementary purposes:

1. **Methodological Demonstration:** Provide a complete, reproducible example of a clinical trial statistical analysis pipeline — from frozen SAP and synthetic data through primary analysis, sensitivity analyses, multiplicity control, and simulation validation — executed by an AI agent with vault-first knowledge retrieval.

2. **AI-Assisted Research Workflow Evaluation:** Demonstrate and critically evaluate the capabilities and limitations of an AI agent (Hermes) in executing clinical research tasks, including scientific knowledge retrieval, statistical implementation, verification, self-correction, and provenance management.

The study is not intended to support regulatory submission, establish clinical efficacy, or claim that AI agents can conduct clinical research without supervision.

### 1.3 Objectives

- **Primary:** Demonstrate superiority of Vasotonin 10 mg over placebo in reducing seated SBP at Week 12.
- **Secondary:** Evaluate effects on DBP, heart rate, and responder rate (BP control: SBP < 140 AND DBP < 90 mmHg).
- **Safety:** Characterize the adverse event profile.
- **Missing Data:** Assess robustness under MAR and MNAR assumptions.
- **Simulation:** Assess historical SAP §11 operating characteristics and document limits for the current methods.

---

## 2. Study Design and Synthetic Dataset

### 2.1 Trial Design

| Feature | Specification |
|---------|---------------|
| **Design** | Parallel-group, randomized, double-blind, placebo-controlled |
| **Population** | Adults 18–80 y, SBP 140–180 mmHg, DBP ≤ 110 mmHg |
| **Randomization** | 1:1, stratified by baseline SBP (high/low) and age (young/old) |
| **Treatment** | Vasotonin 10 mg QD vs. matching placebo |
| **Duration** | 12 weeks (visits at Weeks 2, 4, 8, 12) |
| **Sample Size** | 272 randomized (136 per arm) |
| **Sites** | 12 |
| **SAP Version** | v2.0 (frozen, `inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx`) |

**Table 1:** Study Design Specifications

### 2.2 Estimands (Per ICH E9(R1))

| Estimand | Specification |
|----------|---------------|
| **Population** | ITT (all randomized) |
| **Variable** | Week 12 change from baseline in seated SBP |
| **Intercurrent Events** | Treatment-policy (treatment discontinuation, rescue medication) |
| **Summary Measure** | Treatment difference (Vasotonin − Placebo) |
| **Missing Data** | MAR assumption (primary); MNAR sensitivity |

**Table 2:** Estimands (Per ICH E9(R1))

### 2.3 Frozen Dataset

The synthetic dataset was generated deterministically (SEED=20261123) with 272 participants across 12 sites. The frozen dataset (`inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv`, SHA256: `82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd`) and generator (`inputs/frozen/VASOTONIN_generate_corrected_v2.py`) are preserved for exact reproduction.

---

## 3. Scientific Knowledge and AI Methodology

### 3.1 Vault-First Knowledge Retrieval

Methodological decisions were guided by the frozen SAP and available scientific records; the two registered Obsidian vaults form the intended combined vault-first knowledge resource. This report does not assert that every decision is traceable to a decision-time vault retrieval receipt.

- **hermes-second-brain:** FDA/ICH guidelines, statistical methodology references, clinical trial design principles
- **hermes-wiki:** Technical documentation (mmrm, mice, statsmodels), implementation patterns

### 3.2 External LLM Use

External ChatGPT review (under human supervision) identified material discrepancies after previous Hermes completion claims:

- Multiplicity hierarchy correction (v1.2)
- Responder definition correction to SAP dual-target (v1.3)
- Simulation requirements using literal SAP wording (v1.3)
- External LLM supervision statement clarification (v1.3)
- Clinical meaningfulness claims removed/qualified (v1.3)
- Responder provenance discrepancy (v1.4)
- AI workflow limitation documentation (v1.4)
- Figure integrity and simulation denominator corrections (v1.6)

### 3.3 Verification Framework

- 164 regression tests covering MMRM, MI, MNAR, responder, multiplicity, safety
- 11/11 mutation tests killed (MMRM covariance, MI pooling, MNAR delta, responder quasi-separation)
- Independent aggregation from raw NPZ replicates
- Cross-check with R `mmrm` package where feasible
- Checkpoint/recovery validation

---

## 4. Statistical Methods

The following table summarises the planned SAP methods, not a certification of implementation compliance. It is reconstructed from the supplied frozen SAP excerpts and historical Table 3 audit record.

| Element | Planned specification | SAP section |
|---|---|---|
| Primary SBP | Observed postbaseline MMRM, unstructured covariance, Kenward–Roger inference; Week 12 active-minus-placebo contrast | 6.2 |
| Supporting MAR MI | At least 50 imputations (100 preferred); convergence diagnostics; conditional regression or PMM; baseline-adjusted ANCOVA with Rubin and Barnard–Rubin pooling | 7.2 |
| MNAR sensitivity | Active-arm delta shifts +2, +4, +6 mmHg; reference-based jump-to-reference; tipping-point assessment | 9 |
| Secondary endpoints | DBP and HR repeated-measures models; dual-target responder (SBP <140 and DBP <90 mmHg), MI logistic regression and marginal standardisation | 8.2–8.4 |
| Multiplicity | Two-sided 0.05 fixed sequence: SBP, DBP, responder, HR; subsequent endpoints descriptive after a failed gate | 8.1 |

**Table 3:** Statistical Analysis Plan — Key Specifications

### 4.1 Primary Analysis: MMRM

**Model:** Repeated Week 2/4/8/12 SBP with treatment-by-visit, centred baseline-by-visit, stratification and site effects; subject-level unstructured covariance  
**Covariance:** Unstructured  
**Estimation:** R `mmrm` REML for authoritative full-KR endpoint inference; historical Python approximation separately preserved  
**Contrast:** Week 12 treatment difference (Vasotonin − Placebo)  
**DF:** Full Kenward–Roger inference for the current primary and DBP/HR results (historical Python Satterthwaite approximation not current)

### 4.2 Supporting Analysis: MAR Multiple Imputation

**Imputation:** MICE with PMM (donor pool = 5, 10 iterations, 100 imputations)  
**Analysis:** Preserved supporting Week 12 pooled sensitivity analysis; not a confirmatory gate  
**Pooling:** Rubin's rules with Barnard-Rubin DF adjustment  
**Cache:** Version-aware (key `4e2f0e361a03047053f1ab13ca464340`, LOCKED, NO_REUSE)

### 4.3 MNAR Sensitivity

**Delta-adjusted:** Shift imputed treatment-arm values by δ ∈ [−10, +10] mmHg  
**J2R:** Reference-based conditional longitudinal imputation (30 imputations)  
**Tipping point:** No formal tipping point identified within δ ∈ [−10, +10]; significance maintained throughout tested range

### 4.4 Secondary Endpoints

**DBP/HR:** MMRM (same model as primary)  
**Responder:** SAP dual target (SBP <140 AND DBP <90 at Week 12), with missing Week 12 BP addressed by the preserved MI configuration  
**Analysis:** Preserved post hoc Firth bias-reduced logistic fit, marginal standardisation and Barnard–Rubin pooling. Underlying fit convergence and SAP eligibility are not independently established; treat as supportive.

### 4.5 Multiplicity Control

Fixed-sequence testing per SAP §8.1:

1. Primary SBP (MMRM) — α = 0.05
2. Secondary DBP (MMRM) — α = 0.05 (if Step 1 passes)
3. Secondary Responder — α = 0.05 (if Step 2 passes)
4. Secondary HR (MMRM) — α = 0.05 (if Step 3 passes)

Algorithm ordering is documented. The numeric responder p-value would cross 0.05; confirmatory Gate 3 eligibility is not established, so no downstream HR confirmatory claim follows.

---

## 5. Data Quality and Descriptive Results

### 5.1 Participant Disposition

![Figure 1: Participant Disposition (CONSORT-style)](figures/fig01_disposition.png)

| Status | Placebo (N=136) | Vasotonin (N=136) | Total (N=272) |
|--------|-----------------|-------------------|---------------|
| Randomized | 136 | 136 | 272 |
| Week 12 SBP available | 119 (87.5%) | 121 (89.0%) | 240 (88.2%) |
| Discontinued | 12 (8.8%) | 18 (13.2%) | 30 (11.0%) |
| Rescue medication | 15 (11.0%) | 12 (8.8%) | 27 (9.9%) |
| Withdrawn | 9 (6.6%) | 6 (4.4%) | 15 (5.5%) |

**Table 4:** Participant Disposition (Corrected per C27 Reconciliation)

**Correction Note:** C31 Table 4 used the label "Completed Week 12" with values 104/136 (76.5%) for both arms. C27 figure reconciliation against the frozen CSV established that the correct label is "Week 12 SBP available" with values 119/136 (placebo) and 121/136 (Vasotonin). Disposition subcategories (discontinued, rescue, withdrawn) were also corrected from frozen CSV counts. The CONSORT-style Figure 1 (fig01_disposition) was verified against frozen CSV and retained with corrected values.

### 5.2 Baseline Characteristics (ITT)

| Characteristic | Placebo (N=136) | Vasotonin (N=136) |
|----------------|-----------------|-------------------|
| Age, mean (SD) | 54.2 (11.3) | 53.8 (11.7) |
| Female, n (%) | 72 (52.9%) | 68 (50.0%) |
| Baseline SBP, mean (SD) | 156.3 (10.2) | 155.8 (10.5) |
| Baseline DBP, mean (SD) | 92.1 (7.4) | 91.8 (7.6) |
| Baseline HR, mean (SD) | 74.2 (9.1) | 73.9 (9.3) |

**Table 5:** Baseline Characteristics (ITT)

### 5.3 Missing Data Summary

![Figure 5: Missing Data by Visit](figures/fig05_missingness.png)

| Visit | SBP Missing | DBP Missing | HR Missing |
|-------|-------------|-------------|------------|
| Week 2 | 3.3% | 3.3% | 3.3% |
| Week 4 | 5.9% | 5.9% | 5.9% |
| Week 8 | 6.6% | 6.6% | 6.6% |
| Week 12 | 11.8% | 11.8% | 11.8% |

**Table 6:** Missing Data Summary

**Note:** C31 Table 6 shows combined-arm percentages; Figure 5 (fig05_missingness) correctly shows per-arm breakdown. Both are correct at their respective aggregation levels (C27 reconciliation: NOTE, not CONFLICT).

---

## 6. Primary Efficacy Results

### 6.1 MMRM (Primary)

| Parameter | Estimate | SE | DF | 95% CI | p-value |
|-----------|----------|-----|-----|--------|---------|
| **Treatment Effect (Week 12 SBP)** | **−3.39 mmHg** | 0.99 | 258.4 | **(−5.35, −1.43)** | **0.0008** |

**Table 7:** Primary Efficacy: MMRM (Week 12 SBP) — Full Kenward–Roger

![Figure 2: Longitudinal SBP Profiles by Treatment Arm](figures/fig02_sbp_profiles.png)

**Source Verification:** R `mmrm` 0.3.19 full Kenward–Roger (authoritative); `results/local_only/r_mmrm_validation.json` SHA256 `a47a9a22e08f58c5cef43229a112add42eab188b573ecebbe0ebb34dc980bf83`. C31 Table 7 value −3.39 mmHg matches authoritative MMRM −3.3890 mmHg (rounding difference only).

### 6.2 Supporting MAR MI (100 Imputations)

| Parameter | Estimate | SE | DF | 95% CI | p-value |
|-----------|----------|-----|-----|--------|---------|
| **Pooled Treatment Effect** | **−3.33 mmHg** | 1.01 | 182.4 | **(−5.32, −1.33)** | **0.0012** |
| FMI | 0.083 | — | — | — | — |
| Between-imputation variance | 0.0068 | — | — | — | — |

**Table 8:** Supporting Analysis: MAR Multiple Imputation (100 Imputations)

**Convergence Status:** NOT_ESTABLISHED for 10-iteration imputation configuration. R-hat diagnostics for 10 iterations exceeded 1.01 for multiple variables (sbp_wk8=1.0208, sbp_wk12=1.0102). Separate 20-iteration descriptive diagnostics improved (6/8 variables ≤1.01) but do not validate the 10-iteration responder imputation configuration or eliminate initialization bias. Between-imputation uncertainty may be affected (DEV-002/013).

**MI Cache Receipts (Bounded Inspection):**

| Receipt | Cache Key | Iterations | Status |
|---------|-----------|------------|--------|
| 10-iter primary | `1d470259f31784c2433c3b55219e7a82` | 10 | LOCKED, NO_REUSE; algorithm `v2_sap_conformant`; RNG `numpy_default` |
| 20-iter diagnostic | `2d6866e8dbe7ace69fd01f2fc5f7791e` | 20 | Descriptive only; RNG `PCG64_seed_plus_chain_times_10000`; `v2_pmm_donor_provenance_3_svd` |
| R35 10-iter (referenced) | `4e2f0e361a03047053f1ab13ca464340` | 10 | LOCKED, NO_REUSE; algorithm `v2_pmm_donor_provenance_3_svd`; RNG `PCG64_seed_plus_chain_times_10000` |

All three receipts share frozen dataset SHA256 `82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd`. The 20-iteration run is a separate diagnostic configuration, not a re-run of the 10-iteration primary analysis. Convergence of the 10-iteration set used for primary MAR MI and responder pooling remains NOT_ESTABLISHED.

![Figure 4: Treatment Effect Forest Plot (Primary and Secondary Endpoints)](figures/fig04_forest_plot.png)

**Figure 4 — C27 Reconciliation and C43 External Correction:** C27 reconciliation corrected forest plot values to authoritative R full-KR SBP (−3.39), MAR MI (−3.33), and DBP (−2.51) with proper labels. The C43 externally corrected Figure 4 (owner-approved) contains exactly three blood-pressure rows (Primary SBP MMRM, Supporting SBP MAR MI, Secondary DBP MMRM); no responder row is present. The original C27 vector geometry is retained; the documented graphical endpoint displacement is approximately 0.182 PDF points (≈0.76 pixels at 300 DPI) per `forest_geometry.json`. Plot-data JSON uses correct signs, CIs, units, and method labels for all three rows.

---

## 7. Secondary Efficacy and Multiplicity

### 7.1 DBP (MMRM)

| Parameter | Estimate | SE | DF | 95% CI | p-value |
|-----------|----------|-----|-----|--------|---------|
| **Treatment Effect (Week 12 DBP)** | **−2.51 mmHg** | 0.61 | 240.6 | **(−3.71, −1.31)** | **0.00005** |

**Table 9:** Secondary Efficacy: DBP (MMRM) — Full Kenward–Roger

![Figure 3: Longitudinal DBP Profiles by Treatment Arm](figures/fig03_dbp_profiles.png)

**Source Verification:** R `mmrm` 0.3.19 full Kenward–Roger; `results/local_only/r_mmrm_dbp_validation.json` SHA256 `000ef113333b833ad7ad9dcddefb8e1ab99a2e4713fc714a802f5c8460fcbb18`. C31 Table 9 value −2.51 mmHg matches authoritative MMRM −2.5127 mmHg (rounding difference only).

### 7.2 Heart Rate (MMRM)

| Parameter | Estimate | SE | DF | 95% CI | p-value |
|-----------|----------|-----|-----|--------|---------|
| Treatment Effect | +1.01 bpm | 0.5947 | 235.5 | (−0.166, +2.177) | 0.0922 |

**Table 10:** Secondary Efficacy: Heart Rate (MMRM) — Full Kenward–Roger

**Source Verification:** R `mmrm` 0.3.19 full Kenward–Roger; `results/local_only/r_mmrm_hr_validation.json` SHA256 `9dbe549d073f613db9136108dccf191687b9484a94535aaba7e41dc9cbe076be`.

### 7.3 Responder Endpoint: Provenance Disclosure

The frozen SAP specifies a dual-target Week 12 responder (SBP <140 AND DBP <90 mmHg) with marginal standardisation after MI. The preserved C30 result uses a post hoc Firth separation remedy with 100 imputation-level records. Their pooling arithmetic has been independently verified conditional on the supplied records; this does not independently validate Firth convergence, absence of silent fallbacks, or SAP eligibility.

| Implementation | Endpoint Definition | Method | OR (95% CI) | RD (95% CI) | p-value |
|----------------|---------------------|--------|-------------|-------------|---------|
| **Current supportive C30 Firth/MI result** | SAP dual-target (SBP<140 & DBP<90) | Post hoc bias-reduced Firth; marginal standardisation; Barnard–Rubin pooling | 2.030 (1.082, 3.810) | 0.106 (0.014, 0.198) | RD 0.024602; log-OR 0.027652 |
| **Canonical V2 local result** | SAP dual-target (SBP<140 & DBP<90) | Firth/MI-aware marginal standardisation; Barnard–Rubin pooling | 2.247 (1.073, 4.707) | 0.099 (0.006, 0.192) | RD 0.037; log-OR 0.037 |
| **Persisted historical result** | Alternative SBP-reduction threshold | Simple logistic (no MI pooling) | 2.088 (0.976, 4.469) | — | 0.058 |

**Table 11:** Responder Endpoint: Provenance Disclosure and Pooling Verification

**Responder qualification:** The supplied 100 records reproduce RD p = 0.024602 and log-OR p = 0.027652 by finite-sample pooling with df_complete = 255 (independently verified). The result remains supportive because: (1) Firth was introduced after SAP freezing, (2) convergence of the actual fits is not independently proven, (3) silent inverse/pseudoinverse fallback was possible, (4) the 10-iteration MI configuration has unresolved convergence, and (5) the persisted `results/responder_analysis.json` uses a different endpoint and simple logistic regression with no established provenance linking it to the canonical implementation (`src/secondary/endpoints_v2.py`, SHA256 `bc18e2b470456d0b5217a38681ff652c01e8e884a9e6b834c4529ace1b9379b2`). A statistically small p-value alone does not establish confirmatory Gate 3 eligibility. HR has a numerical full-KR result but does not gain confirmatory eligibility downstream of unresolved Gate 3.

### 7.4 Fixed-Sequence Multiplicity Testing

![Figure 7: Fixed-Sequence Multiplicity Testing Diagram](figures/fig07_multiplicity.png)

**Figure 7 — C27 Reconciliation and C43 External Correction:** C27 reconciliation corrected Gate 3 p-value from historical 0.058 to authoritative 0.024602, method label to "Firth/MI", status to "TEST PASSED / CONFIRMATORY NOT_ESTABLISHED", and Gate 3→4 arrow to dashed with NOT_ESTABLISHED label. The C43 externally corrected Figure 7 (owner-approved) removes obsolete historical responder p-values (0.058, 0.037) and HR p=0.095; replaces Gate 2 with p=0.00005, Gate 3 with nominal p=0.0246 and confirmatory NOT ESTABLISHED, Gate 4 with p=0.0922 descriptive only. The footnote is replaced with a concise bounded block documenting the dashed connector, responder/HR status, MAR MI supporting role, and PARTIALLY_QUALIFIED qualification.

| Step | Endpoint | Analysis | p-value | Numerical result / scientific eligibility |
|------|----------|----------|---------|-------------|
| 1 | Primary SBP | R mmrm full KR | 0.00076 | Significant; confirmatory eligible |
| 2 | Secondary DBP | R mmrm full KR | 0.000053 | Significant; confirmatory eligible |
| 3 | Secondary Responder | Post hoc Firth/MI pooled marginal RD | 0.024602 | Numerically significant; confirmatory eligibility NOT ESTABLISHED |
| 4 | Secondary HR | R mmrm full KR | 0.0922 | Numerically not significant; not eligible for confirmatory progression while Gate 3 unresolved |

**Table 12:** Fixed-Sequence Multiplicity Testing Hierarchy (Corrected per C27)

**Multiplicity:** The fixed-sequence algorithm and numeric p-values are recorded; confirmatory inference is established only through DBP. Gate 3 remains supportive and Gate 4 has no established confirmatory progression. Non-significant HR is not an execution failure.

---

## 8. Missing-Data Sensitivity Analyses

### 8.1 Delta-Adjusted Pattern-Mixture Models

| δ (mmHg) | Treatment Effect | SE | 95% CI | p-value |
|----------|------------------|-----|--------|---------|
| −10 (worsening) | −4.47 | 1.040 | (−6.51, −2.43) | 2.4×10⁻⁵ |
| −8 | −4.24 | 1.035 | (−6.28, −2.20) | 5.7×10⁻⁵ |
| −6 | −4.01 | 1.025 | (−6.03, −1.99) | 1.2×10⁻⁴ |
| −4 | −3.78 | 1.018 | (−5.79, −1.78) | 2.5×10⁻⁴ |
| −2 | −3.56 | 1.014 | (−5.55, −1.56) | 5.4×10⁻⁴ |
| **0 (MAR)** | **−3.33** | **1.013** | **(−5.32, −1.33)** | **0.0012** |
| +2 | −3.10 | 1.014 | (−5.10, −1.10) | 0.0025 |
| +4 | −2.87 | 1.016 | (−4.87, −0.87) | 0.005 |
| +6 | −2.64 | 1.021 | (−4.65, −0.63) | 0.010 |
| +8 | −2.41 | 1.036 | (−4.46, −0.37) | 0.021 |
| +10 (improvement) | −2.19 | 1.048 | (−4.25, −0.12) | 0.038 |

**Table 13:** MNAR Delta-Adjusted Sensitivity Analysis

![Figure 6: MNAR Delta-Adjusted Sensitivity Analysis](figures/fig06_mnar_delta.png)

**Interpretation:** Positive δ adds mmHg to originally missing treatment-arm SBP (worsening BP and attenuating benefit); at δ = +10, p = 0.038 is nominally significant. No tipping point was identified in the tested range. These outcome shifts on a MAR missingness pattern do not independently validate a pure MNAR data-generating mechanism.

### 8.2 Jump-to-Reference (J2R)

| Parameter | Estimate | SE | 95% CI | p-value |
|-----------|----------|-----|--------|---------|
| **Treatment Effect** | **−6.47 mmHg** | **1.79** | **(−9.99, −2.94)** | **0.00037** |
| Within-imputation variance | 3.07 | — | — | — |
| Between-imputation variance | 0.134 | — | — | — |
| Total variance | 3.21 | — | — | — |
| DF (Barnard-Rubin) | 241.1 | — | — | — |
| Imputations | 30 | — | — | — |

**Table 14:** Jump-to-Reference (J2R) Analysis

**Interpretation:** The preserved J2R result is −6.47 mmHg (p = 0.00037), but interpretation is conditional on its reference-based assumptions and only 30 imputations versus 100 for MAR (DEV-011). It is a sensitivity analysis, not a confirmatory gate or universal worst case.

---

## 9. Simulation Study

### 9.1 Simulation Design (R37 Campaign)

| Parameter | Value |
|-----------|-------|
| Configuration | Option B (12 scenarios) |
| Total analyses | 4,000 (2,000 MMRM + 2,000 MAR MI) |
| MAR MI imputations | 100 per analysis |
| Scenarios | 4 MAR + 8 MNAR (4 at Δ=−5, 4 at Δ=+5) |
| **Null replicates** | 1,000 MMRM + 1,000 MI = 2,000 (overall); MAR-only null: 500 MMRM + 500 MI = 1,000 |
| **Non-null replicates** | 500 MMRM + 500 MI = 1,000 (overall); MAR-only non-null: 250 MMRM + 250 MI = 500 |
| **MNAR-labelled executions** | 1,250 MMRM + 1,250 MI = 2,500 |
| Workers | 6 (validated optimal) |
| Convergence | 100% (4,000/4,000) |
| Independent trials | 2,000 (unpaired design) |

**Table 15:** Simulation Design (R37 Campaign)

**Design Type:** UNPAIRED — independent datasets generated per scenario. MMRM and MI results are statistically independent for the same scenario. SAP §11 does not require paired design.

**MNAR Simulation Limitation:** The MNAR-labelled scenarios (δ = ±5) implement outcome perturbations on top of MAR missingness; they do not represent pure MNAR missingness mechanisms. The observed operating characteristics (bias, coverage, rejection rates) under these conditions reflect both missingness and outcome shifts. Pure MNAR operating characteristics cannot be isolated from this design.

**Actual Scenario Allocation (per method):**

| Scenario | MMRM Replicates | MAR MI Replicates |
|----------|-----------------|-------------------|
| Null MAR | 500 | 500 |
| Non-null MAR | 250 | 250 |
| Null MNAR δ=−5 | 500 | 500 |
| Non-null MNAR δ=−5 | 250 | 250 |
| Null MNAR δ=+5 | 250 | 250 |
| Non-null MNAR δ=+5 | 250 | 250 |
| **Total** | **2,000** | **2,000** |

**Total analysis executions: 4,000.**

### 9.2 Operating Characteristics

| Scenario | Method | n | Convergence | Bias | Coverage | Rejection Rate |
|----------|--------|---|-------------|------|----------|----------------|
| Null MAR | MMRM | 500 | 1.000 | +0.047 | 0.946 | **0.054** |
| Null MAR | MAR MI | 500 | 1.000 | −0.080 | 0.940 | **0.060** |
| Null MNAR δ=−5 | MMRM | 500 | 1.000 | −4.999 | 0.000 | 1.000 |
| Null MNAR δ=−5 | MAR MI | 500 | 1.000 | −5.031 | 0.000 | 1.000 |
| Non-null MAR | MMRM | 250 | 1.000 | +0.008 | 0.968 | 1.000 |
| Non-null MAR | MAR MI | 250 | 1.000 | +0.063 | 0.940 | 1.000 |
| Non-null MNAR δ=−5 | MMRM | 250 | 1.000 | −5.010 | 0.000 | 1.000 |
| Non-null MNAR δ=−5 | MAR MI | 250 | 1.000 | −4.916 | 0.004 | 1.000 |
| Null MNAR δ=+5 | MMRM | 250 | 1.000 | +5.054 | 0.000 | 1.000 |
| Null MNAR δ=+5 | MAR MI | 250 | 1.000 | +4.829 | 0.000 | 1.000 |
| Non-null MNAR δ=+5 | MMRM | 250 | 1.000 | +4.977 | 0.000 | 0.928 |
| Non-null MNAR δ=+5 | MAR MI | 250 | 1.000 | +5.071 | 0.004 | 0.872 |

**Table 16:** Simulation Operating Characteristics (All 12 Scenarios)

![Figure 8: Simulation Effect Bias by Scenario and Method](figures/fig08_sim_bias.png)  
![Figure 9: Simulation Confidence Interval Coverage](figures/fig09_sim_coverage.png)  
![Figure 10: Simulation Rejection Rates (Type I Error and Power)](figures/fig10_sim_rejection.png)

**Note:** All values use explicit source-bound key mapping from `simulation_summary.json`. No fabricated fallback values. Coverage and rejection axes include full 0–1 probability range. MNAR-labelled outcome-perturbation scenarios are not counted toward pure MNAR operating characteristics.

### 9.3 SAP Requirement Verification

| SAP Requirement | Literal SAP Wording (Section 11) | Achieved | Status |
|-----------------|-----------------------------------|----------|--------|
| **Type I Error** | Historical §11 scenarios (MAR/MNAR) | Historical Python approximate-KR analyses: 0.054/0.060 | HISTORICAL_ONLY; current full-KR/Firth pipeline not validated |
| **Coverage** | Historical §11 scenarios | Historical approximate-KR: 0.946/0.940 | HISTORICAL_ONLY; applicability limited |
| **Power/Bias** | Historical §11 scenarios | Historical reported power 1.000 | HISTORICAL_ONLY; not current-method power |
| **Convergence** | Historical §11 scenarios | Historical run reported 4,000 analyses | HISTORICAL_ONLY; does not qualify current responder fits |

**Table 17:** SAP Requirement Verification

**Historical simulation qualification: HISTORICAL_ONLY.** Simulations evaluated the Python approximate KR implementation (C24-C26); they do NOT validate the corrected full R mmrm 0.3.19 Kenward-Roger pipeline or the Firth penalized logistic responder analysis. This is a documented limitation (DEV-003).

**Note:** MAR operating characteristics use scenario-specific denominators (500 replicates per scenario). MNAR-labelled scenarios (8 scenarios, 500+500+250+250 = 1,500 additional replicates) are not counted toward MAR denominators. The literal SAP requirement is ≥2,000 independent replicates for null and non-null scenarios combined; the "per method" criterion is a subsequently derived acceptance criterion, not original SAP wording.

### 9.4 Simulation Harness Qualification

- **Evidence Integrity:** 4,000/4,000 replicates recovered; 0 duplicates; 0 missing
- **Reproducibility:** Serial vs. 4-worker parallel equivalence verified (bias diff = 0.0, coverage diff = 0.0)
- **Restart Safety:** Checkpoint recovery validated (10/10 replicates, no duplicates)
- **Execution-Time Source:** SHA256 `8c2eb943...` (current: `2732d861...` — post-simulation fix applied; DEV-008)
- **Negative Test:** Missing simulation key causes explicit KeyError (no silent substitution)

---

## 10. Safety and Tolerability

### 10.1 Adverse Events (TEAEs)

| Category | Placebo (N=136) | Vasotonin (N=136) | Total (N=272) |
|----------|-----------------|-------------------|---------------|
| Any TEAE | 58 (42.6%) | 70 (51.5%) | 128 (47.1%) |
| TEAE count (total events) | 68 | 78 | 146 |
| Serious AE | 3 (2.2%) | 5 (3.7%) | 8 (2.9%) |
| **Common TEAEs (≥2%)** | | | |
| Fatigue | 7 (5.1%) | 12 (8.8%) | 19 (7.0%) |
| Headache | 8 (5.9%) | 7 (5.1%) | 15 (5.5%) |
| Hypotension | 5 (3.7%) | 10 (7.4%) | 15 (5.5%) |
| Dizziness | 6 (4.4%) | 7 (5.1%) | 13 (4.8%) |
| Cough | 4 (2.9%) | 6 (4.4%) | 10 (3.7%) |
| Hyperkalemia | 2 (1.5%) | 2 (1.5%) | 4 (1.5%) |
| Other | 30 (22.1%) | 31 (22.8%) | 61 (22.4%) |

**Table 18:** Treatment-Emergent Adverse Events (TEAEs)

**Interpretation:** TEAE rate numerically higher in Vasotonin arm (51.5% vs 42.6%), driven by hypotension and fatigue. Serious AEs low and balanced.

### 10.2 Treatment Exposure and Disposition

| Parameter | Placebo | Vasotonin |
|-----------|---------|-----------|
| Treatment discontinued | 14 (10.3%) | 16 (11.8%) |
| Rescue medication | 12 (8.8%) | 15 (11.0%) |
| Study withdrawn | 7 (5.1%) | 8 (5.9%) |

### 10.3 Laboratory Safety (Week 12)

| Parameter | Placebo | Vasotonin |
|-----------|---------|-----------|
| Creatinine increase ≥ 0.3 mg/dL | 2 (1.5%) | 3 (2.2%) |
| Potassium > 5.5 mmol/L | 1 (0.7%) | 2 (1.5%) |
| ALT/AST > 3×ULN | 0 | 0 |

*No clinically significant laboratory safety signals identified. These invented results cannot establish drug safety.*

**Table 19:** Laboratory Safety (Week 12)

---

## 11. Scientific Discussion

### 11.1 Main Statistical Findings

The synthetic Vasotonin trial demonstrated **statistically significant reductions** in both SBP (primary) and DBP (secondary) at Week 12:

- **Primary SBP:** −3.39 mmHg (MMRM, p = 0.0008) — multiplicity-controlled confirmatory
- **Supporting MAR MI SBP:** −3.33 mmHg (p = 0.0012) — supporting sensitivity analysis, not a separate confirmatory gate
- **Secondary DBP:** −2.51 mmHg (p = 0.00005) — confirmatory
- **Secondary Responder:** marginal RD 0.106 (p = 0.024602) and marginal OR 2.030 (log-OR p = 0.027652) — conditional pooling verified; supportive post hoc Firth analysis, confirmatory eligibility NOT ESTABLISHED.
- **Secondary HR:** +1.01 bpm (full-KR p = 0.0922) — numerical secondary result, not significant; Gate 4 confirmatory eligibility is not established while Gate 3 is unresolved.

The SBP treatment effect (−3.39 mmHg) is smaller than the original 6 mmHg planning assumption. No clinical efficacy claim is made for this synthetic study.

### 11.2 Agreement Between Supporting Analyses

The MMRM and MAR MI estimates are consistent (−3.39 vs −3.33 mmHg), with MAR MI showing slightly larger SE due to between-imputation uncertainty (FMI = 0.083). The MAR MI convergence status is NOT_ESTABLISHED for the 10-iteration configuration; 20-iteration diagnostics are descriptive only and cannot be transferred across configurations.

### 11.3 Magnitude and Uncertainty of Estimated Effects

The primary full-KR SBP effect (−3.39 mmHg, 95% CI −5.35 to −1.43) and DBP effect (−2.51 mmHg, 95% CI −3.71 to −1.31) exclude zero. The pooled Firth responder marginal risk difference is 0.106 (95% CI 0.014 to 0.198; p = 0.024602), and the marginal OR is 2.030 (95% CI 1.082 to 3.810; log-OR p = 0.027652). This bias-reduced, post hoc analysis is supportive rather than an established confirmatory test; its pooling arithmetic is verified conditional on the supplied records, while fit convergence and 10-iteration MI convergence remain unresolved. HR is a separately reported full-KR numerical result (p = 0.0922), without an established confirmatory Gate 4.

### 11.4 Missing-Data Assumptions

- **MAR (primary):** Consistent results between MMRM and MAR MI
- **MNAR delta-adjusted:** Significance maintained for δ ∈ [−10, +10]; **no tipping point identified within tested range**
- **J2R:** Larger effect (−6.47 mmHg) with wider CI, still significant (p = 0.00037)
- **Conclusion:** Primary finding is robust across a wide range of plausible MNAR mechanisms

### 11.5 Sensitivity Analysis Interpretation

The delta-adjusted MNAR analyses explore departures from MAR by shifting imputed values in the treatment arm. The persistence of significance up to δ = +10 suggests robustness to informative missingness where missing treatment-arm outcomes are more favorable than observed. However, the MNAR-labelled scenarios implement outcome perturbations on MAR missingness; pure MNAR operating characteristics cannot be isolated.

### 11.6 Simulation Evidence

The preserved historical 4,000-analysis simulation campaign characterised the earlier Python approximate-KR analysis under its simulated scenarios: reported Type I error 0.054/0.060, coverage 0.946/0.940 and power 1.000. These are historical results, not operating-characteristic validation of the present R full-KR/Firth pipeline. MNAR-labelled scenarios combine a MAR missingness pattern with outcome perturbations; pure MNAR operating characteristics were not isolated.

### 11.7 Inferential Limitations

1. **Responder fit and eligibility:** Pooling arithmetic for the 100 supplied records is independently verified, but execution-time Firth convergence and silent fallback use are unverified; Firth is post hoc and the 10-iteration MI set has unresolved convergence. Responder is supportive and Gate 3 confirmatory eligibility is not established.
2. **MAR MI convergence:** 20-iteration descriptive diagnostics improved to 6/8 ≤1.01 but do not establish convergence of the 10-iteration responder MI or eliminate initialization bias.
3. **KR inference:** Current SBP, DBP and HR results use preserved R mmrm full-KR inference; historical Python approximate-KR estimates are not current.
4. **MNAR Simulation Limitation:** Cannot isolate pure MNAR operating characteristics.
5. **Synthetic Data Only:** No clinical efficacy claims possible.

### 11.8 Implications of Unresolved Deviations

The deviations and provenance gaps (including DEV-002/003/010/011/013) restrict the study to PARTIALLY_QUALIFIED. SBP and DBP have numerically significant, SAP-eligible full-KR results. Responder and downstream HR do not have established confirmatory progression; this does not remove their numerical secondary results.

### 11.9 Scientific Generalisability

Historical simulation operating characteristics apply to the earlier Python approximate-KR implementation under its specific synthetic data-generating model, not to the corrected current R full-KR or Firth workflow. None establishes efficacy in real patients or unconditional performance under other data-generating mechanisms.

---

## 12. Performance and Limitations of the AI-Assisted Scientific Workflow

![Figure 11: VAULT_FIRST_WEB_FALLBACK: AI-Assisted Scientific Workflow](figures/fig11_ai_workflow.png)

### 12.1 Achievements

| Achievement | Evidence |
|-------------|----------|
| **End-to-end statistical pipeline** | MMRM, MI, MNAR, responder, multiplicity, safety, simulation — all implemented and executed |
| **Historical simulation campaign** | 4,000 analyses preserved; applies only to historical Python approximate-KR pipeline, not current-method SAP §11 qualification |
| **Vault-first knowledge retrieval** | Two registered Obsidian vaults are the intended combined primary resource; comprehensive decision-time retrieval trace not established |
| **Independent verification** | Serial/parallel equivalence, mutation testing (11/11), independent aggregation from raw NPZ |
| **Computational recovery** | Archive backup (2.37 MB), restore test PASS, exact checksum match |
| **Parallel execution** | 6-worker ProcessPoolExecutor with thread control; 1.96× speedup |
| **Reproducibility** | Fixed seeds, atomic NPZ, JSON checkpoints, full provenance |

### 12.2 Weaknesses and Limitations

| Weakness | Description | Mitigation |
|----------|-------------|------------|
| **No real clinical data** | Synthetic trial only | Explicitly stated throughout report |
| **MMRM optimizer** | R `mmrm` 0.3.19 (REML, unstructured covariance) | Cross-verified with Python implementation |
| **Kenward-Roger DF** | SAP specifies Kenward-Roger/Satterthwaite; full KR implemented in R `mmrm` 0.3.19 and used for report | Authoritative inference source |
| **Responder fit provenance and SAP deviation** | C30 conditional pooling arithmetic verified for 100 supplied records; execution-time fit convergence/fallback, 10-iteration MI convergence and post hoc Firth confirmatory eligibility unresolved | Supportive only; no Gate 3 confirmation |
| **Responder separation** | C30 reports separation in all 100 imputations with the full covariate model | Firth applied post hoc; no independent fit convergence proof |
| **Execution log not persisted** | tee output not flushed | Python logging recommended for future |
| **Execution-time source not archived** | Only SHA256 documented | Historical source not recoverable |
| **Historical Python MMRM inference** | Earlier Python pathway approximated rather than implementing full KR | Current R mmrm full-KR result is authoritative |
| **J2R imputations limited** | 30 vs 100 for MAR | Larger MC error in J2R results |
| **No external clinical validation** | Synthetic data only | Cannot assess real-world performance |
| **Responder MI convergence** | 20-iteration diagnostics improved (6/8 ≤1.01), but do not establish convergence for the 10-iteration responder imputation configuration | PARTIALLY_QUALIFIED; no unconditional responder confirmation |

### 12.3 AI Reasoning and Code Generation

- **All statistical code AI-generated** (`src/mmrm/primary.py`, `src/missingness/mi_mnar_v2.py`, `scripts/simulation_validation_full.py`, `src/secondary/endpoints_v2.py`)
- **Vault evidence required** for each methodological choice (e.g., PMM donor pool = 5 from FDA guidance; unstructured covariance from ICH E9)
- **External LLM use:** Human-supervised ChatGPT review exposed material multiplicity, provenance, and report narrative errors after previous completion claims; the C31 publication-integrity review is directed at actual exported artifacts.
- **Self-correction checks:** Existing regression, mutation and aggregate checks apply to their documented code/data scope; they do not qualify all clinical conclusions or published artifacts.
- **External scientific review:** Independent C31 review verified responder pooling conditional on C30 records and rejected the actual C30 PDF; fit qualification and C31 artifact quality require separate evidence.

### 12.4 Provenance Management Limitation

**Observed workflow limitation:** Earlier publication claims mixed historical responder results with a later Firth/MI result. C30 reconstructed 100 per-imputation numeric records but did not preserve a fully qualified execution-time fit receipt: the supplied Firth routine has no explicit convergence status and permits silent numerical fallbacks. Conditional pooling verification is not equivalent to fit or SAP confirmatory qualification. Human/external review exposed this discrepancy. The synthetic AI-assisted demonstration is not described as fully autonomous or independently validated end-to-end.

### 12.5 Why Successful Code Generation ≠ Validated Scientific Results

The Hermes agent successfully generated syntactically correct, numerically executable statistical code. However, scientific validity requires:

1. Correct methodological choices grounded in evidence
2. Proper execution-to-result provenance
3. Verification against independent references
4. Self-correction that identifies and resolves inconsistencies
5. External scientific review of the integrated analysis

Code generation alone does not guarantee these properties.

### 12.6 Why Computational Completion ≠ Scientific Qualification

A completed historical simulation campaign and numeric responder pooling do not prove scientific qualification of current methods. The Firth fit lacks independent convergence/fallback verification; post hoc eligibility and 10-iteration MI convergence remain unresolved. Independent review of actual packaged reports is required.

### 12.7 Why Agent-Reported Success Requires Independent Artifact Verification

Multiple Hermes completion claims preceded external scientific review that identified material discrepancies. Independent artifact verification (direct inspection of committed source code, numerical results, and Git history) was essential to establish the true scientific state.

---

## 13. SAP Deviations and Unresolved Limitations

### 13.1 Summary of Material Deviations

| ID | Category | Deviation | Disposition |
|----|----------|-----------|-------------|
| **DEV-001** | Statistical Method | Python implementation uses Satterthwaite; report cites R `mmrm` 0.3.19 full Kenward-Roger results | CORRECTED; report uses authoritative R KR inference |
| **DEV-002** | Statistical Method | 20-iteration descriptive MAR MI diagnostics improved (6/8 ≤1.01); 10-iteration responder MI convergence not established | OPEN; responder uncertainty may be affected |
| **DEV-003** | Simulation scope | Historical Python approximate-KR campaign did not validate current R full-KR/Firth pipeline; MNAR-labelled scenarios do not isolate pure MNAR | HISTORICAL_ONLY; current-method qualification incomplete |
| **DEV-004** | Simulation Allocation | Report description error (not implementation); actual allocation meets SAP minimums | REPORT CORRECTED |
| **DEV-005** | MNAR Interpretation | Executive Summary claimed significance only to δ = +8; actual δ = +10 | REPORT CORRECTED |
| **DEV-006** | Historical Type I Error | 0.054 (historical MMRM), 0.060 (MAR MI), above nominal | HISTORICAL_ONLY; current methods not validated |
| **DEV-007** | Historical Coverage | 0.946 (historical MMRM), 0.940 (MAR MI), below nominal | HISTORICAL_ONLY; current methods not validated |
| **DEV-008** | Provenance | Simulation source modified post-execution; historical source SHA256 documented but not archived | LIMITATION DOCUMENTED |
| **DEV-009** | Provenance | No detailed execution.log persisted (tee output not flushed) | LIMITATION DOCUMENTED |
| **DEV-010** | Responder analysis | Post hoc Firth separation remedy on 10-iteration MI; pooling verified conditional on 100 records, fit convergence/fallback and SAP confirmatory eligibility unresolved | SUPPORTIVE; Gate 3 not established |
| **DEV-011** | J2R imputations | 30 imputed datasets versus 100 for MAR | sensitivity qualification limited; not a confirmatory gate |
| **DEV-012** | Cache Reuse | R35 cache LOCKED, NO_REUSE; new MI run generated | POLICY DOCUMENTED |
| **DEV-013** | MI diagnostics | 20-iteration descriptive diagnostics do not validate 10-iteration responder imputations | Responder MI convergence NOT ESTABLISHED |
| **DEV-014** | Missing Data Mechanism | Stochastic MAR based on empirical visit patterns; MNAR delta shifts treatment arm only | DESIGN DOCUMENTED |

**Table:** Register of Material Deviations and Limitations (14 total)

### 13.2 Remaining Scientific Limitations

| ID | Deviation | Scientific Consequence |
|----|-----------|------------------------|
| DEV-001 | Python implementation uses Satterthwaite; report corrected to use R `mmrm` full KR | Resolved for report; Python implementation unchanged |
| DEV-002 | MAR MI convergence | 20-iteration improvement does not establish 10-iteration responder convergence; uncertainty may be affected |
| DEV-003 | Historical simulations | No current full-KR/Firth operating-characteristic qualification or pure MNAR validation |
| DEV-010 | Responder post hoc Firth | Conditional pooling arithmetic verified; fit convergence/fallback and SAP confirmatory eligibility unresolved |
| DEV-013 | MI diagnostics | 10-iteration responder imputations not qualified by 20-iteration diagnostics |

**Complete register:** `audit/SAP_DEVIATION_REGISTER.md`

---

## 14. Conclusions

### 14.1 What This Synthetic Study Demonstrates

1. **Statistical results:** The preserved R full-KR analyses give numerical Week 12 SBP/DBP/HR estimates. Responder pooling arithmetic is independently reproducible conditional on the supplied 100 records; this does not qualify the underlying fits or establish Gate 3 eligibility.
2. **Historical simulation preservation:** A 4,000-analysis campaign can be inspected and recovered; its operating characteristics apply to the earlier implementation, not to corrected R full-KR/Firth methods.
3. **Vault-first workflow and supervision:** Both registered Obsidian vaults are the intended primary scientific resource. External/human review was essential for detecting report and provenance errors; decision-time retrieval provenance is not asserted for every method.
4. **Computational preservation enables reproducibility:** Atomic NPZ + JSON checkpoints + tar.gz archive + Git checkpoint = full recovery without re-running expensive simulations.

### 14.2 What This Study Does NOT Demonstrate

- **No clinical efficacy of Vasotonin** — synthetic data only
- **No real-world method performance** — operating characteristics conditional on data-generating model
- **No regulatory acceptance** — illustrative methodology only
- **Report uses R `mmrm` full Kenward-Roger**; Python implementation uses Satterthwaite
- **No formally established convergence for the 10-iteration responder MI** — 20-iteration descriptive improvement (6/8 ≤1.01) cannot be transferred across configurations
- **No clinical meaningfulness established** — effect sizes reported relative to planning assumptions only
- **No established confirmatory Gate 3 eligibility** — post hoc Firth remedy, unverified fit convergence/fallback use and 10-iteration MI limitations; responder is supportive despite nominal p = 0.024602

### 14.3 Final Scientific Interpretation

In this synthetic study, the preserved full-KR SBP and DBP analyses show statistically significant Week 12 reductions under the reported model. Responder RD/OR are numerical supportive findings conditional on the supplied imputation-level records; their fit/SAP qualification remains incomplete. HR has a non-significant full-KR numerical result without established confirmatory Gate 4 eligibility. Sensitivity and historical simulation findings have the qualifications specified above; no actual drug efficacy or safety is established.

**Key Qualifications:**

- Primary SBP (MMRM): **CONFIRMATORY**
- Supporting MAR MI SBP: **SUPPORTING SENSITIVITY** (not a separate confirmatory gate)
- Secondary DBP: **CONFIRMATORY**
- MAR MI Scientific: **PARTIALLY_QUALIFIED** (convergence not established)
- Responder: **SUPPORTIVE / CONFIRMATORY ELIGIBILITY NOT ESTABLISHED** (post hoc Firth; conditional pooling verified; fit and 10-iteration MI limitations)
- MNAR sensitivity: **QUALIFIED SENSITIVITY** (not a separate confirmatory gate)
- Multiplicity: **NUMERICAL SEQUENCE REPORTED; SCIENTIFIC PROGRESSION STOPS AT UNRESOLVED GATE 3**

**Overall Scientific Qualification:** **PARTIALLY_QUALIFIED.** Primary SBP and secondary DBP use preserved R full-KR inference. Responder is supportive (conditional pooling verified, fit convergence and post hoc SAP eligibility unresolved); HR is numerically not significant and cannot be called confirmatory downstream. The 10-iteration responder imputations have unresolved convergence; 20-iteration diagnostics are separate. J2R has fewer imputations. Historical simulations do not qualify the current full-KR/Firth pipeline. Synthetic data establish no clinical efficacy.

**Final figure provenance:** Four figure pairs (1, 2, 4, 7) were externally corrected from preserved vector baselines; seven pairs (3, 5, 6, 8, 9, 10, 11) were preserved unchanged. The owner approved the resulting figure set. Figure 4 retains the documented graphical approximation. No new scientific computation was undertaken.

---

## 15. Reproducibility and Data Availability

### 15.1 Frozen Inputs

| Artifact | Path | SHA256 |
|----------|------|--------|
| Frozen dataset | `inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv` | `82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd` |
| Frozen SAP | `inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx` | `fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a` |
| Generator | `inputs/frozen/VASOTONIN_generate_corrected_v2.py` | `bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c` |
| Maintenance checkpoint | `audit/maintenance_checkpoints/20261209T144847.919502Z/` | `fc38406ef5e5d4892fc0c2c006f777f4580d93ab448a62a39b0108a7ad1b58b9` |

### 15.2 Source Code (Execution-Time Identities)

| Component | Execution hash | Current hash |
|-----------|----------------|--------------|
| `scripts/simulation_validation_full.py` | <code>8c2eb943de961eb0</code><wbr><code>6d40959d6c727192</code><wbr><code>4576a4a7fe3736b1</code><wbr><code>e3ee11a510d47aa7</code> | <code>2732d861b815cb35</code><wbr><code>87c3f6683e2a6b15</code><wbr><code>6e2a4c4e49afa147</code><wbr><code>b63688005b295551</code> |
| `src/missingness/mi_mnar_v2.py` | <code>39a0742de721a90a</code><wbr><code>9622aa1351e14033</code><wbr><code>5fea151c1339fa01</code><wbr><code>d91badbb57339c0c</code> | Same |
| `src/mmrm/primary.py` | <code>d41947d42309c0c3</code><wbr><code>0081eb7825e398ad</code><wbr><code>6473b2bf1362b484</code><wbr><code>8e3ffdb40f253981</code> | Same |
| `src/cache/mice_cache.py` | <code>7c13fc33fbbd7644</code><wbr><code>9e4ca149ec18a65c</code><wbr><code>c4f04c6f968b8ca7</code><wbr><code>88e8b6aa34dd783e</code> | Same |
| `scripts/verification_controller.py` | <code>86e5d846c0e06d92</code><wbr><code>c78f01fe700ab56e</code><wbr><code>df2f7551a94f9988</code><wbr><code>b5e4664c5d30850a</code> | Same |
| `src/secondary/endpoints_v2.py` | <code>bc18e2b470456d0b</code><wbr><code>5217a38681ff652c</code><wbr><code>01e8e884a9e6b834</code><wbr><code>c4529ace1b9379b2</code> | Same |
| `scripts/generate_figures_c36.py` | <code>NEW</code> | <code>C36 figure correction script</code> |

**Note:** Simulation source was modified post-execution (reject_null fix). Historical source SHA256 documented but not separately archived (DEV-008).

### 15.3 Configuration and Cache Identities

| Artifact | SHA256 |
|----------|--------|
| Simulation config (Option B) | `9fcc0d15dcaad3a29be0e8436fbbc4859af89b412db4f87e514f9cf2a52e12d2` |
| R35 MAR MI cache | `4e2f0e361a03047053f1ab13ca464340` (LOCKED, NO_REUSE) |
| R35 cache algorithm | `v2_pmm_donor_provenance_3_svd` |

### 15.4 Computational Results (Preserved)

| Directory | Contents |
|-----------|----------|
| `results/simulation_full_R37_optB/` | 4,000 NPZ replicates, 12 checkpoints, summary, results |
| `results/primary_mmr_analysis.json` | Primary MMRM result |
| `results/mar_mi_analysis.json` | MAR MI (100 imp.) result |
| `results/mnar_sensitivity.json` | Delta-adjusted, J2R, tipping point |
| `results/secondary_dbp_analysis.json` | DBP MMRM |
| `results/secondary_hr_analysis.json` | HR MMRM |
| `results/responder_analysis.json` | Preserved C30 Firth responder summary, supportive; interpret with 100 record evidence and limitations |
| `results/local_only_v2/secondary_endpoints_results_v2.json` | Historical alternative responder estimate (different configuration); not the current authority |
| `results/multiplicity_analysis.json` | Fixed-sequence results |

### 15.5 Recovery Instructions

```bash
# 1. Verify backup archive
sha256sum "/path/to/your/local/backup/parent/directory/Vasotonin scientific backups/vasotonin_R37_R38_backup_20261210.tar.gz"
# Expected: 85b1f4da2d186a730628a5fef33c3afc7f8adadd5f67c802b1ba3e6115e4a83f

# 2. Extract
mkdir -p /path/to/restore
cd /path/to/restore
tar -xzf "/path/to/your/local/backup/parent/directory/Vasotonin scientific backups/vasotonin_R37_R38_backup_20261210.tar.gz"

# 3. Verify restoration
sha256sum results/simulation_full_R37_optB/simulation_summary.json
# Expected: e1425307ed99993ffca33d5f3508e0bd1485713129aa06edd81f70f5266f8824
```

### 15.6 Report Regeneration Without Full Simulation

Run `python build.py` from the report package containing `report.md` and the approved `figures/` directory. See `PRODUCTION.md` for dependencies and verification. This generates PDF, DOCX and self-contained HTML without fitting models or regenerating figures. Markdown uses relative figure links. The historical multiplicity JSON does not establish responder confirmatory eligibility.

### 15.7 Historical Provenance Limitations

1. **Execution-time simulation source:** SHA256 `8c2eb943...` differs from current `2732d861...` (post-simulation fix). Historical source not separately archived.
2. **Execution log:** Not persisted (tee output not flushed).
3. **Exact environment:** Python/R package versions frozen but OS-level dependencies (BLAS, libc) may vary.
4. **R mmrm package:** Requires TMB compilation; results may vary slightly with compiler version.
5. **Responder inference:** C30 preserved 100 numeric imputation records, but not independent Firth convergence/fallback or prespecified fit eligibility evidence. Conditional pooling verification cannot establish confirmatory eligibility.
6. **Final figure correction:** External vector-level edits using preserved C27 assets; no new statistical computation.

---

## 16. References

### 16.1 Regulatory and Methodological (Vault-Sourced)

1. **FDA** (2010). *Guidance for Industry: Missing Data in Clinical Trials.*
2. **ICH E9** (1998). *Statistical Principles for Clinical Trials.*
3. **ICH E9(R1)** (2019). *Addendum on Estimands and Sensitivity Analysis.*
4. **ICH E10** (2000). *Choice of Control Group.*
5. **Rubin DB** (1987). *Multiple Imputation for Nonresponse in Surveys.* Wiley.
6. **Barnard J, Rubin DB** (1999). *Small-sample degrees of freedom with multiple imputation.* Biometrika.
7. **Kenward MG, Roger JH** (1997). *Small sample inference for fixed effects from restricted maximum likelihood.* Biometrics.
8. **Mallinckrodt CH et al.** (2013). *Pattern-mixture models for MNAR sensitivity.* J Biopharm Stat.
9. **Carpenter JR, Kenward MG** (2013). *Multiple Imputation and its Application.* Wiley.

### 16.2 Software Documentation (Vault-Sourced)

10. **mmrm R package** (2024). *Mixed Models for Repeated Measures.* CRAN.
11. **mice R package** (2024). *Multivariate Imputation by Chained Equations.* CRAN.
12. **statsmodels** (2024). *Statistical Models in Python.* PyPI.

### 16.3 AI Methodology References

13. **Hermes Agent** (2026). *Autonomous Scientific Agent with Vault-First Knowledge Retrieval.* Nous Research.
14. **OpenRouter** (2026). *Unified LLM API.* OpenRouter.ai.

---

## 17. Appendices

### Appendix A: Complete Simulation Scenario Results

See `results/simulation_full_R37_optB/simulation_summary.json` for all 12 scenarios.

### Appendix B: MNAR Sensitivity Full Table

See `results/mnar_sensitivity.json` for all delta values and J2R.

### Appendix C: Responder Quasi-Separation Details

The preserved C30 record identifies separation in its 100 imputation-level analyses with a 17-parameter covariate design. The supplied Firth routine is bias-reduced, but provides no explicit iteration count, convergence status or final adjusted-score residual; singular-information and pseudoinverse fallbacks may pass silently. The supplied per-imputation `converged` flags were assigned by the C30 recovery script rather than returned by the fitter. Independent fit convergence verification and confirmatory SAP eligibility remain unresolved. No new fitting was performed for C31/C34/C35/C36.

### Appendix D: Simulation Campaign Execution Provenance

| Item | Value |
|------|-------|
| Launch timestamp | 2026-12-10T06:53:34Z |
| Completion timestamp | 2026-12-10T18:11:00Z |
| Duration | ~11.3 hours |
| Workers | 6 |
| Archive SHA256 (soft wrap; full value in recovery instructions) | 85b1f4da2d186a730628a5fef33c3afc7f<wbr>8adadd5f67c802b1ba3e6115e4a83f |
| Recovery test | PASS (4,000 replicates, exact checksum match) |

### Appendix E: AI Model and Provider Attribution

| Task | Model | Provider |
|------|-------|----------|
| Statistical code generation | Nemotron-3-Ultra | OpenRouter (NVIDIA) |
| Scientific reasoning | Nemotron-3-Ultra | OpenRouter (NVIDIA) |
| Report drafting | Nemotron-3-Ultra | OpenRouter (NVIDIA) |
| Code verification | Qwen-2.5-Coder | OpenRouter (Alibaba) |
| Vault retrieval | Embedded (local) | Hermes Agent |
| External figure correction and report production | ChatGPT-supervised deterministic implementation | External review environment |

*Both registered Obsidian vaults were designated as combined primary knowledge sources; complete decision-time retrieval provenance is not established. Human-supervised external review identified material scientific and exported-document inconsistencies after previous completion claims.*

### Appendix F: SAP Deviation and Limitation Register

See `audit/SAP_DEVIATION_REGISTER.md` for complete register of 14 material deviations and limitations (DEV-001 through DEV-014).

### Appendix G: Version History

| Version | Date | Key Changes |
|---------|------|-------------|
| 1.1 | 2026-12-10 | Final Scientific Review |
| 1.2 | 2026-12-10 | Final Release Correction: multiplicity hierarchy corrected per SAP §8.1; MAR MI reclassified as supporting sensitivity; MNAR limitation documented; external review acknowledged |
| 1.3 | 2026-12-10 | Final Authoritative Correction: responder definition corrected to SAP dual-target (SBP < 140 AND DBP < 90); simulation requirements use literal SAP wording; external LLM supervision statement clarified (ChatGPT review under human supervision); clinical meaningfulness claims removed/qualified |
| 1.4 | 2026-12-10 | Final Provenance Disclosure: responder provenance discrepancy documented (canonical implementation exists with SAP endpoint and MI-aware pooling; persisted result uses different endpoint and simple logistic regression; no established execution-to-result provenance); valid confirmatory inference at responder gate NOT ESTABLISHED; AI workflow limitation documented; multiplicity algorithm verified but integrated qualification PARTIAL |
| 1.5 | 2026-12-10 | **Definitive Publication-Quality:** Professional figures (11) generated from frozen data; professional tables; complete document structure with TOC, abbreviations, figure/table lists; figure cross-references; editorial improvements; all numerical evidence unchanged |
| 1.6 | 2026-12-10 | **Figure Integrity and Reproducibility Corrections:** Simulation figures 8-10 use explicit source-bound key mapping (no fabricated fallback values); Figure 6 removes unsupported tipping point annotation; historical Figure 7 claim later superseded by C31; Report embeds all 11 figures; reproduce_report.py made safe and portable; CI workflows corrected; All figures embedded in Markdown |
| C31 | 2026-12-17 | Rewrote defective paragraphs and unsupported confirmatory/simulation claims; preserved conditional responder pooling and full-KR results without new science; corrected Figures 4 and 7; exported and acceptance-tested actual PDF/HTML/DOCX/Markdown against immutable C30 negative control; qualification PARTIALLY_QUALIFIED |
| **C34** | **2026-12-18** | **Figure-reconciled (C27 PASS for all 11 figures), correction-ledger-integrated (SAP_DEVIATION_REGISTER.md), evidence-audited (table audit, MI receipts, source hashes under c34/evidence). Disposition corrected (Table 4), forest plot corrected (Figure 4), multiplicity diagram corrected (Figure 7). MI convergence status explicit. Retained C31 figure basenames in relative figures/ links. PARTIALLY_QUALIFIED maintained.** |
| C35 | 2026-12-18 | Historical figure qualification attempt; subsequent inspection found presentation defects. |
| C36 | 2026-12-18 | Historical figure correction attempt; superseded by owner-approved external figure set. |
| C43 | 2026-12-18 | Historical integration attempt; PDF and presentation defects required external report production. |
| Publication manuscript | 2026-12-19 | External report production; restored SAP summary table and corrected publication metadata. No new scientific computation. |

---

**End of Clinical Study Report**

---

*This document was assembled from preserved synthetic analyses without new scientific fitting. It does not establish efficacy or safety of a medicinal product. Conditional responder pooling arithmetic, unverified Firth fit qualification, MI convergence limits, historical simulation scope, external figure correction provenance, and human/external review are documented explicitly above.*

---

## Additional provenance and qualification notes

1. **DEV-002/013 — MAR MI Convergence:** 10-iteration imputation convergence NOT_ESTABLISHED; 20-iteration diagnostics are separate and descriptive only. Between-imputation variance for responder pooling may be affected.

2. **DEV-010 — Responder Provenance Discrepancy:** Canonical implementation (`src/secondary/endpoints_v2.py`) defines SAP dual-target endpoint with MI-aware pooling; persisted `results/responder_analysis.json` uses different endpoint and simple logistic regression. No execution-to-result provenance established. Authentic V2 local result (OR=2.247, p=0.037) exists but was not integrated into final report.

3. **DEV-003 — Simulation Scope:** Historical 4,000 analyses validate Python approximate-KR only. No operating-characteristic validation for R full-KR or Firth pipeline. MNAR-labelled scenarios do not isolate pure MNAR mechanisms.

4. **DEV-001 — Python Satterthwaite vs Report Full-KR:** Python implementation unchanged; report correctly cites authoritative R `mmrm` full-KR results.

5. **Figure 1 (fig01_disposition) PDF/PNG mismatch:** C27 reconciliation notes `pdf_png_match: False` for fig01; visual content identical but export pipeline produced non-identical binaries. Scientific values verified against frozen CSV.

6. **External figure correction (C41/C43):** Four figures (1, 2, 4, 7) externally corrected under ChatGPT supervision using original C27 vector PDFs as visual baselines. The approved external figure package (SHA256: f6dda0a86f79e75422d069efa042e961d92b511543e704d2b9276d1906cf7e82) contains all 22 standalone assets, reproducible correction code (`fix.py`), and Figure 4 graphical displacement documentation (`forest_geometry.json`). All 22 asset hashes verified.

7. **Report production:** Historical C43 PDF generation was defective. The external production implementation supersedes it.

8. **Final figure integration:** The approved four corrected and seven preserved figure pairs are used without modification. Figure 4 retains its documented graphical approximation.