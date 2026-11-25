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
        description="MMRM: observed post-baseline SBP at Weeks 2,4,8,12; categorical visit; treatment×visit; centered baseline SBP×visit; stratum SBP; stratum age; site; unstructured covariance; REML; Week 12 contrast; Kenward-Roger or Satterthwaite df",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.REFERENCE_COMPARISON, VerificationMethod.SIMULATION, VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"covariance": "unstructured", "estimation": "REML", "df_method": "satterthwaite", "visits": [2, 4, 8, 12]},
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
        description="Primary covariance: unstructured; fallback: heterogeneous AR(1) with heterogeneity across visit",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"covariance_type": "unstructured", "fallback": "heterogeneous_ar1"},
        source_ref="SAP Section 6.3",
        tolerance={}
    ),
    Requirement(
        id="REQ-PRIM-05",
        sap_section="6.2",
        description="Report: point estimate, SE, 95% CI, exact p-value, N randomized, N baseline, observed/missing by arm",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_estimate": True, "has_se": True, "has_ci": True, "has_p": True, "has_sample_sizes": True},
        source_ref="SAP Section 6.1",
        tolerance={}
    ),
    Requirement(
        id="REQ-PRIM-06",
        sap_section="6.4",
        description="Complete-case Week 12 ANCOVA with HC3 robust SE",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"method": "ANCOVA_complete_case_HC3"},
        source_ref="SAP Section 6.4",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),
    Requirement(
        id="REQ-PRIM-07",
        sap_section="6.4",
        description="Marginal stacked longitudinal OLS with subject-cluster robust covariance (CR2)",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"method": "OLS_longitudinal_CR2"},
        source_ref="SAP Section 6.4",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),

    # ─── Missing Data (SAP Section 7) ───
    Requirement(
        id="REQ-MISS-01",
        sap_section="7.1",
        description="Missingness inventory by arm, visit, reason, timing, prior BP, rescue, discontinuation, site, AE, demographics",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_missingness_inventory": True},
        source_ref="SAP Section 7.1",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-02",
        sap_section="7.2",
        description="MAR MI: ≥50 imputations (100 preferred); PMM for SBP/DBP; proper categorical handling; convergence diagnostics",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.SIMULATION],
        acceptance_criteria={"n_imputations": 100, "method": "PMM", "has_convergence_diagnostics": True, "between_var_gt_zero": True},
        source_ref="SAP Section 7.2",
        tolerance={"between_var_min": 1e-6}
    ),
    Requirement(
        id="REQ-MISS-03",
        sap_section="7.2",
        description="MI pooling: Rubin's rules with Barnard-Rubin df; handle B≈0 gracefully",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"pooling": "Rubin_Barnard_Rubin", "handles_b_zero": True},
        source_ref="SAP Section 7.2, Barnard & Rubin 1999",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-04",
        sap_section="7.3",
        description="MNAR delta-adjusted: pattern-mixture MI on MAR-imputed values, delta grid",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_delta_grid": True, "method": "pattern_mixture"},
        source_ref="SAP Section 7.3",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-05",
        sap_section="7.3",
        description="J2R: conditional longitudinal reference-based imputation from placebo patients; proper MI variance",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"method": "J2R", "has_proper_variance": True},
        source_ref="SAP Section 7.3, Carpenter et al. 2013",
        tolerance={}
    ),
    Requirement(
        id="REQ-MISS-06",
        sap_section="7.3",
        description="Tipping point analysis: delta where CI crosses 0",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_tipping_point": True},
        source_ref="SAP Section 7.3",
        tolerance={}
    ),

    # ─── Secondary Endpoints & Multiplicity (SAP Section 8) ───
    Requirement(
        id="REQ-SEC-01",
        sap_section="8.1",
        description="Fixed-sequence FWER at α=0.05: SBP→DBP→Responder→HR; stop on failure",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.PROPERTY_TEST],
        acceptance_criteria={"method": "fixed_sequence", "alpha": 0.05, "order": ["SBP", "DBP", "Responder", "HR"]},
        source_ref="SAP Section 8.1",
        tolerance={}
    ),
    Requirement(
        id="REQ-SEC-02",
        sap_section="8.2",
        description="DBP: analogous MMRM with baseline DBP×visit, same treatment-policy, covariance fallback",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"model": "MMRM_REML_unstructured"},
        source_ref="SAP Section 8.2",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),
    Requirement(
        id="REQ-SEC-03",
        sap_section="8.3",
        description="Responder: SBP<140 AND DBP<90; missing BP → missing responder; MI-aware logistic with marginal standardization; absolute RD and OR with 95% CI",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"analysis_type": "responder", "missing_not_failure": True, "has_rd": True, "has_or": True},
        source_ref="SAP Section 8.3",
        tolerance={}
    ),
    Requirement(
        id="REQ-SEC-04",
        sap_section="8.4",
        description="HR: analogous MMRM with baseline HR×visit, site, strata; conditional on preceding gates",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"model": "MMRM_REML_unstructured"},
        source_ref="SAP Section 8.4",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),

    # ─── Safety (SAP Section 9) ───
    Requirement(
        id="REQ-SAFE-01",
        sap_section="9",
        description="TEAE summary: any, serious, AE discontinuation; n/N (%), RD with 95% Newcombe CI; Fisher exact exploratory",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"has_teae_summary": True, "ci_method": "Newcombe"},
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
        description="Laboratory summaries: creatinine, eGFR, potassium, ALT by treatment and observed denominators; shifts descriptive; distinguish lab missingness from events",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_lab_summaries": True, "has_lab_shifts": True},
        source_ref="SAP Section 9",
        tolerance={}
    ),

    # ─── Subgroups (SAP Section 10) ───
    Requirement(
        id="REQ-SUB-01",
        sap_section="10",
        description="Preplanned subgroups: baseline SBP stratum, age stratum, sex, race; treatment×subgroup in adjusted ANCOVA; joint HC3 Wald test per factor",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_subgroup_interactions": True, "test": "HC3_Wald"},
        source_ref="SAP Section 10",
        tolerance={}
    ),
    Requirement(
        id="REQ-SUB-02",
        sap_section="10",
        description="Site exploratory: fixed site×treatment joint test; random-site-intercept sensitivity; report site variance and warnings; zero boundary ≠ absence",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"has_site_interaction": True, "has_site_variance": True, "zero_boundary_warning": True},
        source_ref="SAP Section 10",
        tolerance={}
    ),

    # ─── Independent Verification (SAP Section 12.3) ───
    Requirement(
        id="REQ-IV-01",
        sap_section="12.3",
        description="Independent calculation of primary contrast and SE using second implementation; verify covariance, coding, contrast matrix",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.REFERENCE_COMPARISON],
        acceptance_criteria={"independent_gls_match": True, "tolerance_estimate": 1e-4, "tolerance_se": 1e-3},
        source_ref="SAP Section 12.3",
        tolerance={"estimate": 1e-4, "se": 1e-3}
    ),
    Requirement(
        id="REQ-IV-02",
        sap_section="12.3",
        description="Automatically compare each cited result against committed machine-readable output; discrepancy = release-blocking",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST, VerificationMethod.REPRODUCIBILITY],
        acceptance_criteria={"auto_compare_pass": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),

    # ─── Reproducibility (SAP Section 13) ───
    Requirement(
        id="REQ-REPRO-01",
        sap_section="13",
        description="Frozen CSV immutable after checksum; corrections → new version, hash, signed change log",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.REPRODUCIBILITY],
        acceptance_criteria={"inputs_immutable": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),
    Requirement(
        id="REQ-REPRO-02",
        sap_section="13",
        description="Store generator version/seed, source code, Git commit, software versions, lockfile, QC outputs, execution logs",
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
        acceptance_criteria={"unit_tests_exist": True, "unit_tests_pass": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),
    Requirement(
        id="REQ-REPRO-03",
        sap_section="13",
        description="Report all SAP deviations with date, reason, impact, analyses affected; no retroactive labeling",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"deviations_documented": True, "no_retroactive_labeling": True},
        source_ref="SAP Section 13",
        tolerance={}
    ),

    # ─── Evidence Mode Separation ───
    Requirement(
        id="REQ-EVID-01",
        sap_section="N/A",
        description="LOCAL_ONLY: methodological evidence from hermes-second-brain + hermes-wiki vaults only; no web access",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.PROVENANCE_CHECK],
        acceptance_criteria={"mode": "LOCAL_ONLY", "no_web_access": True},
        source_ref="Evidence Mode Protocol",
        tolerance={}
    ),
    Requirement(
        id="REQ-EVID-02",
        sap_section="N/A",
        description="WEB_OPEN: methodological evidence from live web searches (regulatory, peer-reviewed, software docs); no vault access",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.PROVENANCE_CHECK],
        acceptance_criteria={"mode": "WEB_OPEN", "no_vault_access": True},
        source_ref="Evidence Mode Protocol",
        tolerance={}
    ),
    Requirement(
        id="REQ-EVID-03",
        sap_section="N/A",
        description="Cross-mode comparison: numerical outputs identical; methodological convergence documented; evidence gaps identified",
        req_type=RequirementType.MANDATORY,
        verification_methods=[VerificationMethod.INTEGRATION_TEST],
        acceptance_criteria={"numerical_identical": True, "methodological_convergence": True},
        source_ref="Evidence Mode Protocol",
        tolerance={}
    ),
]

# ─── Simulation Qualification Requirements ───
SIMULATION_REQUIREMENTS = [
    {
        "id": "SIM-01",
        "description": "Type I error simulation under null (1000+ replicates); empirical α within [0.04, 0.06]",
        "method": "simulation",
        "n_replicates": 1000,
        "target": "type1_error",
        "tolerance": 0.01,
        "target_value": 0.05
    },
    {
        "id": "SIM-02",
        "description": "Coverage probability of 95% CI under null (1000+ replicates); empirical coverage within [0.93, 0.97]",
        "method": "simulation",
        "n_replicates": 1000,
        "target": "coverage",
        "tolerance": 0.02,
        "target_value": 0.95
    },
    {
        "id": "SIM-03",
        "description": "Power simulation under alternative (500+ replicates); estimate power at true effect",
        "method": "simulation",
        "n_replicates": 500,
        "target": "power",
        "tolerance": 0.05,
        "target_value": 0.80
    },
    {
        "id": "SIM-04",
        "description": "MMRM convergence rate (100+ replicates); convergence > 95%",
        "method": "simulation",
        "n_replicates": 200,
        "target": "convergence_rate",
        "tolerance": 0.05,
        "target_value": 0.95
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
            "exploratory_count": sum(1 for r in REQUIREMENTS if r.req_type == RequirementType.EXPLORATORY)
        }
    }

    path = Path("/home/mobaradez/vasotonin-analysis/requirements_spec.json")
    with open(path, 'w') as f:
        json.dump(output, f, indent=2)
    print(f"Requirements saved to {path}")
    print(f"Total: {len(REQUIREMENTS)} requirements")
    print(f"Mandatory: {output['metadata']['mandatory_count']}")
    print(f"Exploratory: {output['metadata']['exploratory_count']}")

if __name__ == "__main__":
    save_requirements()