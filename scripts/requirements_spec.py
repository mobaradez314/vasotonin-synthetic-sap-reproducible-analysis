#!/usr/bin/env python3
"""
VASOTONIN SAP Requirements Specification
Machine-readable requirements derived from SAP v2.0
"""

from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from enum import Enum
from pathlib import Path


class RequirementType(Enum):
    MANDATORY = "mandatory"
    EXPLORATORY = "exploratory"
    DOCUMENTED_DEVIATION = "documented_deviation"


class VerificationMethod(Enum):
    UNIT_TEST = "unit_test"
    REFERENCE_COMPARISON = "reference_comparison"
    SIMULATION = "simulation"
    PROPERTY_TEST = "property_test"
    INTEGRATION_TEST = "integration_test"
    REPRODUCIBILITY = "reproducibility"
    PROVENANCE_CHECK = "provenance_check"


@dataclass
class Requirement:
    id: str
    sap_section: str
    description: str
    req_type: RequirementType
    verification_methods: List[VerificationMethod]
    acceptance_criteria: Dict[str, Any]
    source_ref: str
    tolerance: Optional[Dict[str, float]] = None


# ─── Requirements Specification ───
REQUIREMENTS = [
    # ─── Data Integrity (SAP Section 3.3) ───
    Requirement(
        id="REQ-DATA-01",
        sap_section="3.3",
        description="CSV has 272 rows × 102 columns, 136 per arm, 12 sites, visits at 2/4/8/12",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST, VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"n_rows": 272, "n_cols": 102, "n_per_arm": {0: 136, 1: 136}, "n_sites": 12, "visits": [2, 4, 8, 12]},
        source_ref="SAP Section 3.1, 3.3",
        tolerance={"n_rows": 0, "n_cols": 0}
    ),
    Requirement(
        id="REQ-DATA-02",
        sap_section="3.2",
        description="Missing values encoded as empty CSV fields; alcohol_use='None' preserved as literal",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST],
        acceptance_criteria={"has_literal_none": True, "no_sentinels": True},
        source_ref="SAP Section 3.2",
        tolerance={}
    ),
    Requirement(
        id="REQ-DATA-03",
        sap_section="3.2",
        description="Responder/BP-control flags missing when required BP values absent (never imputed as nonresponse)",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST],
        acceptance_criteria={"responder_missing_matches": True, "sbp_controlled_missing_matches": True, "dbp_controlled_missing_matches": True},
        source_ref="SAP Section 3.2, 8.3",
        tolerance={}
    ),
    Requirement(
        id="REQ-DATA-04",
        sap_section="3.2",
        description="AE hierarchy: any_teae >= max(specific AEs, serious_ae); ae_discontinuation <=> reason='Adverse event'",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST],
        acceptance_criteria={"any_teae_ge_specific": True, "any_teae_ge_serious": True, "ae_disc_matches_reason": True},
        source_ref="SAP Section 3.2",
        tolerance={}
    ),
    Requirement(
        id="REQ-DATA-05",
        sap_section="3.2",
        description="Visit attendance consistency: missed visits have no outcomes; attended visits have day/date/outcomes",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST],
        acceptance_criteria={"visit_consistency": True},
        source_ref="SAP Section 3.2",
        tolerance={}
    ),
    Requirement(
        id="REQ-DATA-06",
        sap_section="3.2",
        description="eGFR computed by 2021 CKD-EPI creatinine equation; eGFR >= 45 by design",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST],
        acceptance_criteria={"egfr_all_ge_45": True, "creatinine_gt_30_unique": True},
        source_ref="SAP Section 3.2",
        tolerance={}
    ),
    Requirement(
        id="REQ-DATA-07",
        sap_section="3.3",
        description="Generator reproduces exact CSV (SHA256 match)",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.REPRODUCIBILITY],
        acceptance_criteria={"generator_sha256_match": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),
    Requirement(
        id="REQ-DATA-08",
        sap_section="3.3",
        description="Randomized permuted-block allocation balanced within strata",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST],
        acceptance_criteria={"strata_balanced": True},
        source_ref="SAP Section 3.1",
        tolerance={}
    ),

    # ─── Analysis Populations (SAP Section 4) ───
    Requirement(
        id="REQ-POP-01",
        sap_section="4",
        description="Randomized/ITT population: all 272 randomized participants classified by randomized assignment; primary estimand and secondary efficacy",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"population": "ITT", "n_total": 272, "n_per_arm": 136},
        source_ref="SAP Section 4",
        tolerance={}
    ),
    Requirement(
        id="REQ-POP-02",
        sap_section="4",
        description="Safety population: all randomized subjects assumed exposed to at least one dose; descriptive AE summaries",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"population": "safety", "n_per_arm": 136},
        source_ref="SAP Section 4",
        tolerance={}
    ),
    Requirement(
        id="REQ-POP-03",
        sap_section="4",
        description="Observed Week 12 population: randomized participants with recorded Week 12 endpoint; descriptive denominator and complete-case sensitivity",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"population": "observed_wk12"},
        source_ref="SAP Section 4",
        tolerance={}
    ),
    Requirement(
        id="REQ-POP-04",
        sap_section="4",
        description="Per-protocol exploratory: participants without major deviations and >=80% average measured pre-discontinuation adherence; report denominator and selection; noncausal descriptive sensitivity only",
        req_type=RequirementType.EXPLORATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"population": "per_protocol", "adherence_threshold": 0.80},
        source_ref="SAP Section 4",
        tolerance={}
    ),

    # ─── Primary Estimand (SAP Section 5) ───
    Requirement(
        id="REQ-ESTIMAND-01",
        sap_section="5",
        description="Primary estimand per ICH E9(R1): treatment conditions (Vasotonin 10mg vs placebo), target population (all randomized eligible), variable (seated SBP at Week 12, lower better), intercurrent-event strategy (treatment-policy for discontinuation and rescue), population summary (difference between treatment-specific marginal means at Week 12, active minus placebo, mmHg)",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"estimand_defined": True, "intercurrent_strategy": "treatment_policy", "summary_measure": "marginal_mean_difference"},
        source_ref="SAP Section 5",
        tolerance={}
    ),

    # ─── Primary Analysis (SAP Section 6) ───
    Requirement(
        id="REQ-PRIM-01",
        sap_section="6.1",
        description="Primary hypothesis: H0: Δ12 = 0 vs H1: Δ12 ≠ 0, two-sided α=0.05",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"two_sided": True, "alpha": 0.05},
        source_ref="SAP Section 6.1",
        tolerance={}
    ),
    Requirement(
        id="REQ-PRIM-02",
        sap_section="6.2",
        description="MMRM: observed post-baseline SBP at Weeks 2,4,8,12; categorical visit; treatment×visit; centered baseline SBP×visit; stratum SBP; stratum age; site; unstructured covariance; REML; Week 12 contrast at baseline covariate reference distribution; Kenward-Roger (preferred) or Satterthwaite df, prespecified and reported consistently",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.REFERENCE_COMPARISON, VerificationMethod.SIMULATION, VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"covariance": "unstructured", "estimation": "REML", "df_method": "kenward_roger_or_satterthwaite", "visits": [2, 4, 8, 12]},
        source_ref="SAP Section 6.2, 6.3",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),
    Requirement(
        id="REQ-PRIM-03",
        sap_section="6.2",
        description="Include observed post-discontinuation and post-rescue measurements (treatment-policy)",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"include_post_discontinuation": True, "include_post_rescue": True},
        source_ref="SAP Section 6.2",
        tolerance={}
    ),
    Requirement(
        id="REQ-PRIM-04",
        sap_section="6.3",
        description="Primary covariance: unstructured; fallback: heterogeneous AR(1) with heterogeneity across visit; flag fallback as changed analysis condition; present both any valid primary fit and robust marginal sensitivity model; do not silently accept singular covariance estimates or suppress warnings",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"covariance_type": "unstructured", "fallback": "heterogeneous_ar1", "fallback_flagged": True},
        source_ref="SAP Section 6.3",
        tolerance={}
    ),
    Requirement(
        id="REQ-PRIM-05",
        sap_section="6.1",
        description="Report: point estimate, SE, 95% CI, exact p-value, N randomized, N baseline, observed/missing by arm",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_estimate": True, "has_se": True, "has_ci": True, "has_p": True, "has_sample_sizes": True, "has_missing_by_arm": True},
        source_ref="SAP Section 6.1",
        tolerance={}
    ),
    Requirement(
        id="REQ-PRIM-06",
        sap_section="6.4",
        description="Complete-case Week 12 ANCOVA adjusted for baseline SBP, the two randomization strata and site, with HC3 robust SE and explicit normal-reference or small-sample inference convention",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"method": "ANCOVA_complete_case_HC3"},
        source_ref="SAP Section 6.4",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),
    Requirement(
        id="REQ-PRIM-07",
        sap_section="6.4",
        description="Marginal stacked longitudinal OLS with subject-cluster robust covariance (CR2) as estimator-comparison sensitivity, not as named likelihood MMRM",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"method": "OLS_longitudinal_CR2"},
        source_ref="SAP Section 6.4",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),
    Requirement(
        id="REQ-PRIM-08",
        sap_section="6.4",
        description="Residual, fitted-value, time-specific distribution and influence diagnostics; inspect subject-level unusual trajectories, covariance stability, positivity of standard errors and treatment×visit pattern",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_diagnostics": True},
        source_ref="SAP Section 6.4",
        tolerance={}
    ),

    # ─── Missing Data (SAP Section 7) ───
    Requirement(
        id="REQ-MISS-01",
        sap_section="7.1",
        description="Missingness inventory by arm, visit, reason, timing, prior BP, rescue, discontinuation, site, AE, demographics; graph missingness vs previously observed BP, baseline covariates, randomized assignment, AE and rescue",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_missingness_inventory": True},
        source_ref="SAP Section 7.1",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-02",
        sap_section="7.2",
        description="MAR MI: >=50 imputations (100 preferred for this simulation), with burn-in/convergence diagnostics; impute continuous SBP and DBP using appropriate conditional regression or PMM with recorded donors; handle categorical variables with proper logistic/multinomial models or fixed predictors; include treatment, visit history, baseline SBP/DBP, demographics, strata, site, discontinuation, AE and rescue indicators; do not treat arbitrary categorical codes as ordered continuous predictor",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.SIMULATION],
        acceptance_criteria={"n_imputations": 100, "method": "PMM", "has_convergence_diagnostics": True, "between_var_gt_zero": True, "categorical_handling": "proper"},
        source_ref="SAP Section 7.2",
        tolerance={"between_var_min": 1e-6}
    ),
    Requirement(
        id="REQ-MISS-03",
        sap_section="7.2",
        description="MI pooling: Rubin's rules with Barnard-Rubin small-sample degrees of freedom; handle B≈0 gracefully; differing estimator clearly labelled, not presented as exact replication of MMRM; inspect distributions of observed and imputed values by treatment/visit, trace plots and Monte Carlo error; failed imputations must halt or be clearly logged",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"pooling": "Rubin_Barnard_Rubin", "handles_b_zero": True, "estimator_labelled": True, "trace_plots": True, "monte_carlo_error": True},
        source_ref="SAP Section 7.2, Barnard & Rubin 1999",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-04",
        sap_section="7.3",
        description="MNAR delta-adjusted pattern-mixture MI on MAR-imputed values: shift imputed missing Week 12 active-arm SBP upward by +2, +4 and +6 mmHg relative to MAR (worse active outcome); separate placebo shifts assessed as necessary; refit and repool correctly",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_delta_grid": True, "method": "pattern_mixture", "deltas": [2, 4, 6], "placebo_shifts_assessed": True},
        source_ref="SAP Section 7.3",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-05",
        sap_section="7.3",
        description="J2R: conditional longitudinal reference-based imputation from placebo patients with correct variance handling; keep distinct from observed post-event outcomes; use documented reference-based post-event imputation model",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"method": "J2R", "has_proper_variance": True, "placebo_reference": True, "distinct_from_observed": True},
        source_ref="SAP Section 7.3, Carpenter et al. 2013",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-06",
        sap_section="7.3",
        description="Tipping point analysis: vary active minus placebo departures until the two-sided CI includes zero; report tipping values and their plausibility",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_tipping_point": True, "plausibility_reported": True},
        source_ref="SAP Section 7.3",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-07",
        sap_section="7.3",
        description="Available-case and robust OLS as diagnostic comparator only; not substitute for main estimand",
        req_type=RequirementType.EXPLORATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"available_case_ols": True},
        source_ref="SAP Section 7.3",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-08",
        sap_section="7.3",
        description="If patterns motivate it, consider selection/pattern-mixture models with explicit assumptions and sensitivity parameters",
        req_type=RequirementType.EXPLORATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"selection_pattern_mixture_considered": True},
        source_ref="SAP Section 7.3",
        tolerance={}
    ),

    # ─── Secondary Endpoints & Multiplicity (SAP Section 8) ───
    Requirement(
        id="REQ-SEC-01",
        sap_section="8.1",
        description="Fixed-sequence FWER at α=0.05: SBP→DBP→Responder→HR; stop on failure; once a test fails, subsequent outcomes are descriptive/exploratory only regardless of nominal p-values; safety outcomes descriptive and not part of superiority-testing sequence",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.PROPERTY_TEST],
        acceptance_criteria={"method": "fixed_sequence", "alpha": 0.05, "order": ["SBP", "DBP", "Responder", "HR"], "stop_on_failure": True, "safety_excluded": True},
        source_ref="SAP Section 8.1",
        tolerance={}
    ),
    Requirement(
        id="REQ-SEC-02",
        sap_section="8.2",
        description="DBP: analogous MMRM with baseline DBP×visit, same treatment-policy, covariance fallback rules as SBP; report adjusted difference, 95% CI and p-value",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"model": "MMRM_REML_unstructured", "covariance_fallback": "heterogeneous_ar1"},
        source_ref="SAP Section 8.2",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),
    Requirement(
        id="REQ-SEC-03",
        sap_section="8.3",
        description="Responder: SBP<140 AND DBP<90; missing BP → missing responder (not negative responder); MI-aware logistic regression with marginal standardization from multiply imputed Week 12 BP and covariates; define both absolute risk difference and odds ratio with 95% CIs; derive responder flags within each completed imputed dataset and pool appropriately; assess sparse events and convergence; risk difference primary for clinical interpretation, OR supportive; do not mix standardized RD with safety-event RD variables",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"analysis_type": "responder", "missing_not_failure": True, "has_rd": True, "has_or": True, "mi_aware_logistic": True, "marginal_standardization": True, "rd_primary": True},
        source_ref="SAP Section 8.3",
        tolerance={}
    ),
    Requirement(
        id="REQ-SEC-04",
        sap_section="8.4",
        description="HR: analogous MMRM with baseline HR×visit, site and strata; conditional on preceding gates; report between-arm difference, 95% CI, p-value and observed counts",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"model": "MMRM_REML_unstructured", "conditional_on_gates": True},
        source_ref="SAP Section 8.4",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),

    # ─── Safety (SAP Section 9) ───
    Requirement(
        id="REQ-SAFE-01",
        sap_section="9",
        description="TEAE summary: any, serious, AE discontinuation; n/N (%), RD with 95% Newcombe CI; Fisher exact p-values exploratory, never as evidence of equivalent safety when nonsignificant",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"has_teae_summary": True, "ci_method": "Newcombe", "fisher_exact_exploratory": True},
        source_ref="SAP Section 9",
        tolerance={}
    ),
    Requirement(
        id="REQ-SAFE-02",
        sap_section="9",
        description="Named AE categories: dizziness, hypotension, hyperkalemia, cough, headache, fatigue, other",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_named_ae_categories": True, "categories": ["dizziness", "hypotension", "hyperkalemia", "cough", "headache", "fatigue", "other"]},
        source_ref="SAP Section 9",
        tolerance={}
    ),
    Requirement(
        id="REQ-SAFE-03",
        sap_section="9",
        description="Laboratory summaries: creatinine, eGFR where available/derived, potassium, ALT by treatment and observed laboratory denominators; analyze meaningful shifts as descriptive; distinguish laboratory measurement missingness from events",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_lab_summaries": True, "has_lab_shifts": True, "lab_missingness_distinguished": True},
        source_ref="SAP Section 9",
        tolerance={}
    ),

    # ─── Subgroups (SAP Section 10) ───
    Requirement(
        id="REQ-SUB-01",
        sap_section="10",
        description="Preplanned exploratory subgroups: baseline SBP stratum, age stratum, sex and race (categories as present in synthetic sample); fit treatment×subgroup interactions in adjusted Week 12 ANCOVA; use single joint HC3 Wald test per factor, including all levels for race; report subgroup contrasts and 95% CIs, sample sizes and forest plot; do not infer group differences from one significant subgroup and another nonsignificant subgroup",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_subgroup_interactions": True, "test": "HC3_Wald", "forest_plot": True, "sample_sizes_reported": True},
        source_ref="SAP Section 10",
        tolerance={}
    ),
    Requirement(
        id="REQ-SUB-02",
        sap_section="10",
        description="Site exploratory: fixed site×treatment joint test and separately random-site-intercept sensitivity if identifiable; report site variance and estimation warnings; zero boundary estimate does not prove absence of site effects; no formal claims about specific races or sites supported by small synthetic subgroups",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_site_interaction": True, "has_site_variance": True, "zero_boundary_warning": True, "random_site_intercept": True},
        source_ref="SAP Section 10",
        tolerance={}
    ),

    # ─── Independent Verification (SAP Section 12.3) ───
    Requirement(
        id="REQ-IV-01",
        sap_section="12.3",
        description="Independent calculation of primary contrast and SE using second implementation; verify covariance assumption, treatment/visit coding, and contrast matrix",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"independent_gls_match": True, "covariance_verified": True, "coding_verified": True, "contrast_matrix_verified": True},
        source_ref="SAP Section 12.3",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),
    Requirement(
        id="REQ-IV-02",
        sap_section="12.3",
        description="Automatically compare each cited result against committed machine-readable output; discrepancy is release-blocking",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REPRODUCIBILITY],
        acceptance_criteria={"auto_compare_pass": True, "release_blocking_on_discrepancy": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),

    # ─── Simulation Operating Characteristics (SAP Section 11) ───
    Requirement(
        id="REQ-SIM-01",
        sap_section="11",
        description="Type I error simulation under null: >=2000 independent simulation replicates for null and non-null scenarios combined; evaluate rejection rates, effect bias, coverage, convergence and Type-I error under MAR and MNAR conditions; empirical α within [0.04, 0.06]",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.SIMULATION],
        acceptance_criteria={"type1_error": True, "mar_mnar_conditions": True, "total_replicates_ge_2000": True},
        source_ref="SAP Section 11",
        tolerance={"type1_error": 0.01}
    ),
    Requirement(
        id="REQ-SIM-02",
        sap_section="11",
        description="Coverage probability of 95% CI under null: empirical coverage within [0.93, 0.97]",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.SIMULATION],
        acceptance_criteria={"coverage": True},
        source_ref="SAP Section 11",
        tolerance={"coverage": 0.02}
    ),
    Requirement(
        id="REQ-SIM-03",
        sap_section="11",
        description="Effect bias and power simulation under alternative: estimate power at true effect; evaluate effect bias",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.SIMULATION],
        acceptance_criteria={"power": True, "effect_bias": True},
        source_ref="SAP Section 11",
        tolerance={"power": 0.05}
    ),
    Requirement(
        id="REQ-SIM-04",
        sap_section="11",
        description="MMRM convergence rate: convergence > 95%",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.SIMULATION],
        acceptance_criteria={"convergence_rate": True},
        source_ref="SAP Section 11",
        tolerance={"convergence_rate": 0.05}
    ),

    # ─── Planned Tables, Listings and Figures (SAP Section 12) ───
    Requirement(
        id="REQ-TABLE-01",
        sap_section="12",
        description="Table 1: Baseline summaries by randomized arm; mean±SD and median[IQR], n/% and conventional standardized mean differences with correct binary variance normalization",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"table_1_baseline": True, "correct_smd": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),
    Requirement(
        id="REQ-TABLE-02",
        sap_section="12",
        description="Table 2: Participant disposition, treatment discontinuation, withdrawal, rescue and observed/missing endpoint counts by visit/arm",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"table_2_disposition": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),
    Requirement(
        id="REQ-TABLE-03",
        sap_section="12",
        description="Table 3: Primary SBP MMRM estimand, adjusted means, contrast, CI, df, p-value, covariance fit and warnings",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"table_3_primary_mmrM": True, "covariance_fit_reported": True, "warnings_reported": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),
    Requirement(
        id="REQ-TABLE-04",
        sap_section="12",
        description="Table 4: Sequential secondary efficacy effects with gate status and absolute responder probabilities",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"table_4_secondary": True, "gate_status": True, "responder_probabilities": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),
    Requirement(
        id="REQ-TABLE-05",
        sap_section="12",
        description="Table 5: Safety AE/SAE and lab shifts with correct denominators and CIs",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"table_5_safety": True, "correct_denominators": True, "cis_reported": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),
    Requirement(
        id="REQ-TABLE-06",
        sap_section="12",
        description="Table 6: MAR/MNAR sensitivity comparison, parameter grid, tipping points and target estimand",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"table_6_sensitivity": True, "parameter_grid": True, "tipping_points": True, "target_estimand": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),
    Requirement(
        id="REQ-FIG-01",
        sap_section="12",
        description="Figure 1: CONSORT-style disposition from observed simulated records only; no fabricated screened counts",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"figure_1_consort": True, "no_fabricated_counts": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),
    Requirement(
        id="REQ-FIG-02",
        sap_section="12",
        description="Figure 2: Observed SBP trajectories and counts at risk, with uncertainty and missingness",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"figure_2_trajectories": True, "counts_at_risk": True, "uncertainty_missingness": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),
    Requirement(
        id="REQ-FIG-03",
        sap_section="12",
        description="Figure 3: Adjusted marginal SBP and DBP time-course plots by treatment",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"figure_3_timecourse": True, "sbp_dbp_by_treatment": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),
    Requirement(
        id="REQ-FIG-04",
        sap_section="12",
        description="Figure 4: Model diagnostics, imputation checks and exploratory subgroup forest plot",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"figure_4_diagnostics": True, "imputation_checks": True, "subgroup_forest": True},
        source_ref="SAP Section 12",
        tolerance={}
    ),

    # ─── Reproducibility (SAP Section 13) ───
    Requirement(
        id="REQ-REPRO-01",
        sap_section="13",
        description="Frozen CSV immutable after checksum; corrections → new version, new hash, signed change log",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.REPRODUCIBILITY],
        acceptance_criteria={"inputs_immutable": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),
    Requirement(
        id="REQ-REPRO-02",
        sap_section="13",
        description="Store generator version/seed, analysis source code and Git commit, software versions and lockfile, QC outputs and complete execution logs",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.REPRODUCIBILITY],
        acceptance_criteria={"has_manifest": True, "has_lockfile": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),
    Requirement(
        id="REQ-REPRO-03",
        sap_section="13",
        description="Unit tests: missing responder propagation, AE hierarchy, randomization, dates, physiologic consistency, incomplete records, deterministic generator round trips",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST],
        acceptance_criteria={"unit_tests_exist": True, "unit_tests_pass": True, "missing_responder_propagation": True, "ae_hierarchy": True, "randomization": True, "dates": True, "physiologic_consistency": True, "incomplete_records": True, "generator_round_trips": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),
    Requirement(
        id="REQ-REPRO-04",
        sap_section="13",
        description="Report all material SAP deviations with date, reason, impact, analyses affected; no retroactive labeling",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"deviations_documented": True, "no_retroactive_labeling": True, "date_reason_impact": True, "analyses_affected": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),
    Requirement(
        id="REQ-REPRO-05",
        sap_section="13",
        description="Independently calculate primary contrast and standard errors in a second model implementation; verify the covariance assumption, treatment/visit coding and contrast matrix",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"independent_gls_match": True, "covariance_verified": True, "coding_verified": True, "contrast_matrix_verified": True},
        source_ref="SAP Section 12.3, 13",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),
    Requirement(
        id="REQ-REPRO-06",
        sap_section="13",
        description="Automatically compare each cited result against committed machine-readable output; discrepancy is release-blocking",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REPRODUCIBILITY],
        acceptance_criteria={"auto_compare_pass": True, "release_blocking_on_discrepancy": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),

    # ─── Dataset-Specific Metadata (SAP Section 14) ───
    Requirement(
        id="REQ-META-01",
        sap_section="14",
        description="Dataset metadata matches SAP Table: 272 participants, 102 variables, 136/136 per arm, Week 12 SBP observed 119/121, missing 17/15, randomized medication discontinued 12/18, CSV SHA-256 82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST],
        acceptance_criteria={"n_participants": 272, "n_variables": 102, "n_per_arm": [136, 136], "wk12_sbp_obs": [119, 121], "wk12_sbp_miss": [17, 15], "disc_med": [12, 18], "csv_sha256": "82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd"},
        source_ref="SAP Section 14",
        tolerance={}
    ),

    # ─── Variable Dictionary (SAP Section 15) ───
    Requirement(
        id="REQ-DICT-01",
        sap_section="15",
        description="Variable-group dictionary includes: identification/assignment, baseline demographic, baseline physiologic, baseline labs/comorbidity, treatment/follow-up events, safety, each visit (2,4,8,12), follow-up/derived outcomes, Week 12 laboratory",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.UNIT_TEST],
        acceptance_criteria={"variable_groups_complete": True},
        source_ref="SAP Section 15",
        tolerance={}
    ),

    # ─── Scientific References (SAP Section 16) ───
    Requirement(
        id="REQ-REF-01",
        sap_section="16",
        description="SAP references ICH E9(R1), EMA Missing Data Guideline, CONSORT 2025, White et al. 2011 (MICE), Barnard & Rubin 1999 (df), Inker et al. 2021 (CKD-EPI)",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.PROVENANCE_CHECK],
        acceptance_criteria={"references_present": True},
        source_ref="SAP Section 16",
        tolerance={}
    ),

    # ─── Evidence Mode: LOCAL_ONLY (current instruction) ───
    Requirement(
        id="REQ-EVID-01",
        sap_section="N/A",
        description="LOCAL_ONLY: methodological evidence from hermes-second-brain + hermes-wiki vaults only; no web access; verify actual registered paths and accessible contents; perform genuine scientific evidence retrieval and methodological grounding; record actual retrieved evidence, source identities, relevance and scientific implications; do not modify either vault",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.PROVENANCE_CHECK],
        acceptance_criteria={"mode": "LOCAL_ONLY", "no_web_access": True, "both_vaults_accessed": True, "retrieval_receipts": True},
        source_ref="Evidence Mode Protocol",
        tolerance={}
    ),
]


# ─── Simulation Qualification Requirements (SAP Section 11) ───
SIMULATION_REQUIREMENTS = [
    {
        "id": "SIM-01",
        "description": "Type I error simulation under null (>=2000 independent replicates combined null/non-null, MAR/MNAR); empirical α within [0.04, 0.06]",
        "method": "simulation",
        "n_replicates": 2000,
        "target": "type1_error",
        "tolerance": 0.01,
        "target_value": 0.05,
        "conditions": ["null", "mar", "mnar"]
    },
    {
        "id": "SIM-02",
        "description": "Coverage probability of 95% CI under null (>=2000 replicates combined); empirical coverage within [0.93, 0.97]",
        "method": "simulation",
        "n_replicates": 2000,
        "target": "coverage",
        "tolerance": 0.02,
        "target_value": 0.95,
        "conditions": ["null", "mar", "mnar"]
    },
    {
        "id": "SIM-03",
        "description": "Effect bias and power simulation under alternative; estimate power at true effect",
        "method": "simulation",
        "n_replicates": 1000,
        "target": "power",
        "tolerance": 0.05,
        "target_value": 0.80,
        "conditions": ["alternative", "mar", "mnar"]
    },
    {
        "id": "SIM-04",
        "description": "MMRM convergence rate; convergence > 95%",
        "method": "simulation",
        "n_replicates": 500,
        "target": "convergence_rate",
        "tolerance": 0.05,
        "target_value": 0.95,
        "conditions": ["null", "alternative", "mar", "mnar"]
    },
]


def save_requirements():
    """Save requirements to JSON for machine processing."""
    output = {
        "requirements": [
            {
                "id": r.id,
                "sap_section": r.sap_section,
                "description": r.description,
                "type": r.req_type.value,
                "verification_methods": [m.value for m in r.verification_methods],
                "acceptance_criteria": r.acceptance_criteria,
                "source_ref": r.source_ref,
                "tolerance": r.tolerance
            }
            for r in REQUIREMENTS
        ],
        "simulation_requirements": SIMULATION_REQUIREMENTS,
        "metadata": {
            "sap_version": "2.0",
            "sap_sha256": "fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a",
            "total_requirements": len(REQUIREMENTS),
            "mandatory_count": sum(1 for r in REQUIREMENTS if r.req_type == RequirementType.MANDATORY),
            "exploratory_count": sum(1 for r in REQUIREMENTS if r.req_type == RequirementType.EXPLORATORY),
            "documented_deviation_count": sum(1 for r in REQUIREMENTS if r.req_type == RequirementType.DOCUMENTED_DEVIATION)
        }
    }

    path = Path(__file__).parent.parent / "requirements_spec.json"
    with open(path, 'w') as f:
        json.dump(output, f, indent=2)
    print(f"Requirements saved to {path}")
    print(f"Total: {len(REQUIREMENTS)} requirements")
    print(f"Mandatory: {output['metadata']['mandatory_count']}")
    print(f"Exploratory: {output['metadata']['exploratory_count']}")
    print(f"Documented deviations: {output['metadata']['documented_deviation_count']}")


if __name__ == "__main__":
    save_requirements()
