# VASOTONIN Study - Assumptions and Limitations

**Document Version:** 1.0
**Date:** 2026-11-23
**SAP Version:** 2.0 (SHA256: fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a)

---

## Core Assumptions

### A1: Synthetic Data Nature
- **Assumption**: All data are software-generated; no human participants, no informed consent, no ethics review, no regulatory oversight.
- **Implication**: No clinical conclusions about VASOTONIN efficacy or safety can be drawn. Results characterize the simulation only.
- **Source**: SAP Section 1, 3.1

### A2: Treatment-Policy Estimand Interpretation
- **Assumption**: The primary estimand follows ICH E9(R1) treatment-policy strategy: intercurrent events (treatment discontinuation, rescue medication) do not alter the estimand; observed post-event data are included.
- **Identification Assumption**: Conditional on the MMRM mean/covariance model, missing outcomes are MAR. This cannot be verified from observed data.
- **Source**: SAP Section 5, 6.2, 7.1

### A3: Covariance Structure
- **Assumption**: Unstructured within-subject covariance across 4 visits (Week 2, 4, 8, 12) is identifiable and converges.
- **Fallback**: If unstructured fails, heterogeneous AR(1) with visit-specific variances is the prespecified alternative.
- **Risk**: With 272 participants and 4 timepoints, unstructured (10 parameters) may have convergence issues, especially with missing data.
- **Source**: SAP Section 6.2, 6.3

### A4: Degrees of Freedom
- **Assumption**: Kenward-Roger (preferred) or Satterthwaite df approximation for the Week 12 contrast.
- **Implementation**: Must use the same df method consistently across primary and sensitivity analyses.
- **Source**: SAP Section 6.2

### A5: Missing Data Mechanism
- **Assumption**: Primary MMRM valid under MAR conditional on observed history, treatment, baseline covariates, site, strata.
- **Limitation**: MAR is untestable. MNAR sensitivity analyses (delta-adjusted, reference-based) explore departures.
- **Source**: SAP Section 7.1, 7.3

### A6: Responder Definition
- **Assumption**: Responder = observed Week 12 SBP < 140 **AND** DBP < 90 mmHg.
- **Critical**: Missing SBP or DBP → missing responder (NOT non-responder). This is implemented in the generator and must be preserved in analysis.
- **Source**: SAP Section 3.2, 8.3

### A7: Multiplicity Control
- **Assumption**: Fixed-sequence testing at two-sided α=0.05: (1) SBP primary → (2) DBP → (3) Responder → (4) HR.
- **Implication**: If any test fails (p ≥ 0.05), all subsequent tests are descriptive only, regardless of nominal p-values.
- **Source**: SAP Section 8.1

### A8: Safety Denominator
- **Assumption**: All 136 randomized per arm are "exposed" (denominator for safety).
- **Implication**: No separate safety population; randomized = exposed in this simulation.
- **Source**: SAP Section 9

### A9: Subgroup Analyses
- **Assumption**: All subgroup analyses are exploratory. No formal claims supported by small synthetic subgroups.
- **Interaction Test**: Joint HC3 Wald test per factor (including all race levels).
- **Source**: SAP Section 10

---

## Known Limitations

### L1: Simulation vs. Reality
- The data-generating mechanism includes a time-dependent pharmacodynamic effect (`tr_effect(w) = -5.8*w/(2.5+w)`) that produces a true treatment effect in the simulation.
- The true Week 12 effect in the generator is approximately -5.8 × 12/(2.5+12) ≈ -4.8 mmHg (active) vs placebo effect -2.4 × 12/(2+12) ≈ -2.1 mmHg → net ≈ -2.7 mmHg.
- **However**: This is a feature of the generator, not evidence of real drug effect.

### L2: Missing Data Patterns
- Missingness depends on: treatment, post-discontinuation status, post-rescue status, prior SBP response, visit number, study withdrawal.
- This creates MNAR mechanisms by design (missingness depends on unobserved outcomes through prior response).
- MAR assumption for primary MMRM is known to be violated in the generator.

### L3: Covariance Identifiability
- 4 visits → 10 covariance parameters (unstructured).
- With ~15-20% missing at Week 12, effective N for later visits is reduced.
- Convergence failures are expected and must be handled per SAP fallback.

### L4: Small Subgroup Sizes
- 12 sites × 2 arms → ~11 per site-arm
- Race categories: White (~65%), Black (~18%), Asian (~10%), Other (~7%) → ~19, 5, 3, 2 per arm
- Subgroup interaction tests will be underpowered.

### L5: Software Dependencies
- **R mmrm package**: Required for primary analysis (Kenward-Roger df, unstructured covariance).
- **Fallback**: If mmrm unavailable, must implement equivalent in nlme/lme4 with manual KR/Satterthwaite or document deviation.
- **Python**: For data processing, MI, MNAR, safety, reporting.

### L6: Single Dataset
- Only one simulated dataset (SEED=20261123). No replication for operating characteristics.
- Power/type-I error cannot be estimated from single realization.

### L7: Generator as Ground Truth
- The generator defines the "truth" for this simulation.
- Independent verification should confirm the generator reproduces the exact CSV (bit-for-bit).

### L8: No Blinding in Analysis
- The analyst knows the treatment coding (0/1) and generator mechanism.
- This is unavoidable for a synthetic study but noted as limitation.

### L9: Laboratory Values at Week 12
- Week 12 labs (creatinine, potassium, ALT) only generated if Week 12 SBP observed.
- This creates additional missingness dependent on the primary outcome.

### L10: Adherence Post-Discontinuation
- Adherence set to 0 after treatment discontinuation.
- Post-discontinuation SBP still generated with attenuated effect (20% of full effect).
- This is consistent with treatment-policy but creates informative missingness for adherence.

---

## Deviations from SAP (to be documented as they occur)

| Deviation ID | Date | Section | Description | Reason | Impact Assessment |
|--------------|------|---------|-------------|--------|-------------------|
| DEV-001 | TBD | TBD | TBD | TBD | TBD |

*No deviations recorded yet.*

---

## Evidence Mode Assumptions

### LOCAL_ONLY Mode
- Methodological justifications sourced **only** from:
  - hermes-second-brain vault (clinical-statistics, clinical-trials, biotech-cgt, regulations-policy, digital-twins domains)
  - Mathematical/software necessity (explicitly declared)
- No web search, no external APIs
- Evidence gaps flagged as `EVIDENCE_GAP_LOCAL_ONLY`

### WEB_OPEN Mode
- Methodological justifications sourced **only** from:
  - Peer-reviewed publications (verified via DOI)
  - Regulatory guidance (FDA, EMA, ICH official documents)
  - Official software documentation (R packages, SAS procedures)
  - Reproducible mathematics
- No access to hermes-second-brain or hermes-wiki vaults
- Web material treated as potentially unreliable; cross-checked

### BOTH Mode Comparison
- Identical frozen inputs (CSV, SAP, generator, hashes)
- Separate work directories, evidence manifests, result directories
- Pre-declared shared requirements (endpoints, alpha, data freeze, acceptance tests)
- No cross-contamination of methodological choices

---

*Last updated: 2026-11-23*
*Next review: After data validation and primary model implementation*