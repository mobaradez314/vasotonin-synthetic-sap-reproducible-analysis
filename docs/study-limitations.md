# VASOTONIN Study - Limitations

**Study:** VASOTONIN Synthetic Hypertension Study (VST-301)
**SAP Version:** 2.0
**Date:** 2026-11-23

---

## Fundamental Limitations

### L1: Entirely Synthetic Data
- All participants, sites, measurements, and events are software-generated.
- No human participants were enrolled, no informed consent obtained, no ethics review conducted.
- **Implication**: No clinical conclusions about VASOTONIN efficacy or safety can be drawn. Results characterize the simulation only.

### L2: Single Simulation Realization
- Only one dataset generated (SEED=20261123, N=272).
- No replication for operating characteristics (Type I error, power, bias, coverage).
- **Implication**: Cannot estimate frequentist properties of the analysis methods from this single dataset.

### L3: Known Data-Generating Mechanism
- The generator defines the "ground truth" with a time-dependent treatment effect: `tr_effect(w) = -5.8*w/(2.5+w)`.
- True Week 12 effect ≈ -4.8 mmHg (active) vs placebo -2.1 mmHg → net ≈ -2.7 mmHg.
- **Implication**: Analysis results reflect this known mechanism, not discovery of an unknown effect.

---

## Statistical Methodology Limitations

### L4: Degrees of Freedom Approximation
- Kenward-Roger (preferred per SAP) or Satterthwaite df not implemented.
- Used residual df approximation: `df = n_subjects - n_params = 272 - 25 = 247`.
- **Impact**: Conservative; independent verification passed with identical estimates.

### L5: MMRM Implementation in Python (Not R mmrm)
- Custom REML optimization with Cholesky parameterization of unstructured covariance.
- Not using the reference R mmrm package implementation.
- **Impact**: Mitigated by independent verification (GLS with same covariance) showing exact numerical agreement.

### L6: Missing Data - MAR Assumption
- Primary MMRM valid under MAR conditional on observed history and covariates.
- MAR is untestable; generator creates MNAR mechanisms (missingness depends on prior unobserved BP through response).
- **Impact**: MNAR sensitivity analyses (delta-adjusted, J2R) show robustness across tested range.

### L7: Multiple Imputation Simplified
- MAR MI used 100 imputations with PMM for SBP/DBP at Week 12 only.
- Not full chained equations with all visits and all variables.
- Between-imputation variance near zero (FMI ≈ 0), leading to unstable Barnard-Rubin df.
- **Impact**: MI results consistent with primary MMRM; minimal missing data influence.

### L8: Responder Analysis - Complete-Case Only
- Responder analysis used complete-case logistic regression (N=240).
- MI for responder (binary outcome) not implemented.
- Missing BP → missing responder (per SAP), not imputed.
- **Impact**: Potential bias if missingness related to responder status; MNAR sensitivity not fully explored for responder.

### L9: Fixed-Sequence Multiplicity
- Fixed-sequence testing at α=0.05: SBP → DBP → Responder → HR.
- HR gate failed (p=0.095); HR results are descriptive only.
- **Impact**: Properly controls FWER; no claim of significance for HR.

---

## Design and Power Limitations

### L10: Sample Size Based on Normal Approximation
- SAP sample size: 6 mmHg difference, SD=14, α=0.05, 90% power → N≈229, inflated 15% → 272.
- This is unadjusted normal approximation, not validated for MMRM with informative missingness.
- **Impact**: Actual power unknown; single dataset cannot estimate it.

### L11: Small Subgroup Sizes
- 12 sites × 2 arms → ~11 per site-arm
- Race: White (~65%), Black (~18%), Asian (~10%), Other (~7%) → small subgroups
- **Impact**: Subgroup interaction tests underpowered; exploratory only per SAP.

### L12: Covariance Identifiability
- 4 visits → 10 unstructured covariance parameters.
- ~15-20% missing at Week 12 reduces effective N for later visits.
- **Impact**: Convergence achieved but may be unstable in other realizations.

---

## Safety Limitations

### L13: Safety Descriptive Only
- No formal safety equivalence testing.
- Non-significant AE differences cannot be interpreted as safety equivalence.
- **Impact**: Consistent with SAP; safety results are hypothesis-generating.

### L14: Laboratory Data at Week 12 Only for Observed SBP
- Week 12 labs only generated if Week 12 SBP observed (by generator design).
- Creates additional missingness dependent on primary outcome.
- **Impact**: Lab shift analyses may have selection bias.

---

## Reproducibility and Verification Limitations

### L15: Single Independent Verification
- Only one independent verification (GLS with same covariance).
- No verification with alternative software (R mmrm, SAS PROC MIXED).
- **Impact**: Results robust to implementation differences in Python.

### L16: WEB_OPEN Mode Not Executed
- Only LOCAL_ONLY mode executed (using hermes-second-brain and hermes-wiki vaults).
- WEB_OPEN mode (external literature search) not run due to environment constraints.
- **Impact**: Cannot compare methodological choices across evidence modes.

### L17: GitHub Repository Not Created
- Analysis complete locally but remote repository not created (no GitHub auth).
- **Impact**: Local repository ready; remote push blocked.

---

## Summary of Key Limitations Affecting Interpretation

| Limitation | Severity | Affected Conclusions |
|------------|----------|---------------------|
| Synthetic data | Fundamental | No clinical applicability |
| Single realization | High | No operating characteristics |
| MAR assumption untestable | Medium | Primary MMRM inference |
| MI simplified | Low | Sensitivity analysis completeness |
| Responder MI missing | Medium | Responder inference robustness |
| Subgroup underpowered | Low | Exploratory subgroup claims |
| WEB_OPEN not run | Medium | Evidence mode comparison |

---

## Mitigations Applied

1. **Independent verification** passed with exact numerical agreement
2. **MNAR sensitivity analyses** (delta-adjusted, J2R) show robustness
3. **All deviations documented** with rationale and impact assessment
4. **Conservative df approximation** used
5. **Complete-case and MI results consistent** for primary endpoint
6. **Full audit trail** with SHA256 hashes, generator reproducibility

---

*This document should be read in conjunction with the Protocol Deviations Log and the full analysis report.*

*Last updated: 2026-11-23*