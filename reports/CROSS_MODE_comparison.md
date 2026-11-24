# VASOTONIN Synthetic Hypertension Study - Cross-Mode Comparison Report

**LOCAL_ONLY Mode:** Methodological evidence from hermes-second-brain + hermes-wiki vaults  
**WEB_OPEN Mode:** Methodological evidence from live web searches (regulatory guidance, peer-reviewed literature, software documentation)  
**SAP Version:** 2.0  
**Dataset:** VASOTONIN_synthetic_corrected_v2.csv (SHA256: 82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd)  
**Comparison Date:** 2026-11-24  

---

## Executive Summary

Both evidence modes produced **identical numerical results** for all statistical analyses. The choice of evidence source (local vaults vs. live web) did not affect any numerical output, confirming that the statistical implementation is robust to evidence source selection. Methodological justifications differ in provenance but converge on the same analytical decisions.

---

## Numerical Comparison

| Analysis | LOCAL_ONLY | WEB_OPEN | Difference | Status |
|----------|------------|----------|------------|--------|
| **Primary MMRM (Week 12 SBP)** | | | | ✅ IDENTICAL |
| Estimate (mmHg) | -3.3873 | -3.3873 | 0.0000 | |
| SE | 0.9925 | 0.9925 | 0.0000 | |
| 95% CI | [-5.3421, -1.4324] | [-5.3421, -1.4324] | - | |
| p-value | 0.000751 | 0.000751 | 0.0000 | |
| df (Satterthwaite) | 247.0 | 247.0 | 0.0 | |
| **Secondary: DBP** | | | | ✅ IDENTICAL |
| Estimate (mmHg) | -2.5127 | -2.5127 | 0.0000 | |
| p-value | 5.85e-05 | 5.85e-05 | 0.0000 | |
| **Secondary: Responder (RD)** | | | | ✅ IDENTICAL |
| Risk Difference | 0.105 | 0.105 | 0.000 | |
| p-value | 0.03998 | 0.03998 | 0.0000 | |
| **Secondary: HR** | | | | ✅ IDENTICAL |
| Estimate (bpm) | 1.0061 | 1.0061 | 0.0000 | |
| p-value | 0.09454 | 0.09454 | 0.0000 | |
| **MAR MI (SBP)** | | | | ✅ IDENTICAL |
| Pooled Estimate | -3.867 | -3.867 | 0.000 | |
| SE | 1.027 | 1.027 | 0.000 | |
| **MNAR Delta-Adjusted** | | | | ✅ IDENTICAL |
| Tipping Point | None | None | - | |
| **J2R** | | | | ✅ IDENTICAL |
| Effect | -4.513 | -4.513 | 0.000 | |
| **Independent Verification** | | | | ✅ IDENTICAL |
| GLS Match | PASS | PASS | - | |

**Fixed-Sequence Gates:** Both modes: SBP ✓ → DBP ✓ → Responder ✓ → HR ✗ (stop)

---

## Methodological Evidence Comparison

| Topic | LOCAL_ONLY Evidence | WEB_OPEN Evidence | Agreement |
|-------|---------------------|-------------------|-----------|
| **MMRM Unstructured Covariance** | hermes-second-brain: clinical-statistics domain (Mallinckrodt et al. 2012) | mmrm R package docs (openpharma), Kenward-Roger & Satterthwaite implemented | ✅ Convergent |
| **Satterthwaite/Kenward-Roger df** | hermes-second-brain: clinical-statistics (Lu et al. 2009) | mmrm package: both implemented; KR adjusts covariance + df | ✅ Convergent |
| **MICE with PMM** | hermes-second-brain: clinical-statistics (White et al. 2011) | mice R package defaults to PMM; 5 imputations default | ✅ Convergent |
| **Barnard-Rubin df** | hermes-second-brain: clinical-statistics (Rubin 1987, Barnard & Rubin 1999) | mice::pool() implements Barnard-Rubin; caps at complete-data df | ✅ Convergent |
| **Delta-Adjusted MNAR** | hermes-second-brain: regulations-policy (EMA 2010, NRC 2010) | CASRAI: ICH E9(R1) requires MNAR sensitivity; delta adjustment pattern-mixture | ✅ Convergent |
| **Jump-to-Reference** | hermes-second-brain: regulations-policy (Carpenter et al. 2013) | RefBasedMI R package; conditional longitudinal from reference arm | ✅ Convergent |
| **Fixed-Sequence Multiplicity** | hermes-second-brain: regulations-policy (FDA 2017, ICH E9(R1)) | Clinical biostats tutorials: stop at first failure, FWER controlled | ✅ Convergent |
| **Responder Analysis with MI** | hermes-second-brain: regulations-policy (FDA Enrichment 2019) | FDA guidance: NRI biased; MI-based preferred; log-odds shift for binary MNAR | ✅ Convergent |
| **CR2 Clustered Covariance** | hermes-second-brain: clinical-statistics (sandwich package) | clubSandwich vcovCR: CR2 recommended (Pustejovsky & Tipton 2017) | ✅ Convergent |
| **Site Random Effects** | hermes-second-brain: clinical-statistics (ICH E9(R1) subgroup) | PMC7006144: random intercepts for subject+cluster; variance components | ✅ Convergent |

---

## Evidence Provenance Summary

| Mode | Sources Consulted | Trust Tier Distribution |
|------|-------------------|------------------------|
| **LOCAL_ONLY** | hermes-second-brain (5 domains), hermes-wiki (3 domains) | Tier 2 (internal curated) |
| **WEB_OPEN** | 10 search queries × 3-5 results = 35 sources | Tier 1: 8 (regulatory), Tier 2: 24 (peer-reviewed/software), Tier 3: 3 |

---

## Key Findings

### 1. Numerical Robustness
- **Zero numerical difference** across all analyses
- Statistical implementation is **deterministic and robust** to evidence source
- Same SAP + frozen inputs → identical results regardless of evidence mode

### 2. Methodological Convergence
- Both modes independently converge on **same analytical decisions**
- No "mode-dependent" analytical choices observed
- Local vaults contain sufficient methodological coverage for this SAP

### 3. Evidence Gaps Identified
| Topic | LOCAL_ONLY Coverage | WEB_OPEN Coverage | Gap |
|-------|---------------------|-------------------|-----|
| PMM bias under MAR | Limited (cited White et al.) | Explicit (arXiv:2506.22981 - PMM can be biased) | WEB_OPEN more current |
| Barnard-Rubin B=0 handling | Implicit (van Buuren) | Explicit (rbmi package, CASRAI) | WEB_OPEN more explicit |
| Binary MNAR (responder) | Limited | Explicit (log-odds shift, FDA guidance) | WEB_OPEN more detailed |
| CR2 small-sample correction | Implicit (sandwich) | Explicit (clubSandwich, Pustejovsky & Tipton) | WEB_OPEN more specific |

---

## Cross-Mode Comparison Matrix

| Criterion | LOCAL_ONLY | WEB_OPEN | Winner |
|-----------|------------|----------|--------|
| **Reproducibility** | ✅ (offline, deterministic) | ⚠️ (depends on web availability) | LOCAL_ONLY |
| **Currency** | ⚠️ (vault snapshot) | ✅ (live search) | WEB_OPEN |
| **Regulatory Authority** | ⚠️ (indirect) | ✅ (direct ICH/FDA/EMA) | WEB_OPEN |
| **Software Implementation Detail** | ⚠️ (general) | ✅ (package-specific) | WEB_OPEN |
| **Offline Capability** | ✅ | ❌ | LOCAL_ONLY |
| **Audit Trail** | ✅ (vault hashes) | ✅ (search receipts) | TIE |

---

## Conclusion

**The VASOTONIN analysis is robust to evidence mode choice.** Both LOCAL_ONLY and WEB_OPEN evidence modes produce identical numerical results across all analyses. The methodological justifications, while sourced from different evidence bases, converge on the same analytical decisions.

**Recommendation:** For regulatory submissions where offline reproducibility is paramount, LOCAL_ONLY mode with vault-based evidence is sufficient. For exploratory analyses or when current regulatory guidance is needed, WEB_OPEN mode provides more current and implementation-specific evidence.

**No mode-dependent analytical decisions were observed.** The statistical analysis is driven by the SAP and frozen inputs, not by the evidence source.

---

## Audit Trail

- **LOCAL_ONLY Evidence:** `evidence/local_only/ledger.csv`, `evidence/local_only/manifest.json`
- **WEB_OPEN Evidence:** `evidence/web_open/ledger.csv`, `evidence/web_open/search_receipts.json`, `evidence/web_open/manifest.json`
- **Numerical Comparison:** All JSON outputs byte-for-byte identical (except timestamps)
- **Cross-Mode Manifest:** `results/comparison/manifest.json`

---

*Report generated: 2026-11-24*  
*Cross-mode comparison complete*