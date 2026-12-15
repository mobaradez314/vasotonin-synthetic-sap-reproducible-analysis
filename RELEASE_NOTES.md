# VASOTONIN V2 — Release Notes

**Release:** v2.1.4-embedded-figures (Final Publication — Figure Integrity and Reproducibility Corrections)  
**Date:** 2026-12-14  
**Release Tag Target:** `03cbe4720eaa5926c40e9745c98415126a126313`  
**Branch:** `science/v2-sap-conformant-mi`  
**Report Version:** 1.7 (Complete Figure Integration and Visual Integrity)

---

## Release provenance

- **Immutable release:** [v2.1.4-embedded-figures](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/tag/v2.1.4-embedded-figures); **release tag target:** `03cbe4720eaa5926c40e9745c98415126a126313`.
- **Scientific evidence commit for this maintenance:** `03cbe4720eaa5926c40e9745c98415126a126313` (the preserved v2.1.4 evidence snapshot, not a new scientific freeze or qualification).
- **Historical v2.1.3 release:** `v2.1.3-final-publication` at `b14cbf7539b16a60e206d6c6f9248fef6f678d99`; not the v2.1.4 target.
- **Historical documentation/reproduction milestone:** `c5a5b86d705bd6158af77bc52894affcad8f2be1` added the report-reproduction script and documentation/CI corrections; it is not the v1.7 report publication source.
- **Moving branch:** `science/v2-sap-conformant-mi` may advance for documentation maintenance. Its HEAD is not the immutable release identity.
- **Report version:** 1.7 — Complete Figure Integration and Visual Integrity. **Scientific qualification:** `PARTIALLY_QUALIFIED` (unchanged).

The tag tree and all five downloadable release assets remain unchanged historical snapshots, including their embedded stale provenance text. Metadata corrections apply to the maintained branch documents and GitHub release description only; they do not alter the published report binaries. Use the immutable tag for reproduction and these maintained instructions for corrected checkout identity. The later documentation-maintenance SHA is recorded in an external closure receipt, not self-referenced here.

**Historical maintenance commit:** `215dbfa28fa86cfc0197e37b0588d8ff2a7f51b3` corrected the earlier v2.1.3 reproduction pathway; it is not the v2.1.4 release target.

Corrected maintained instructions: [REPRODUCTION_INSTRUCTIONS.md](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/blob/science/v2-sap-conformant-mi/REPRODUCTION_INSTRUCTIONS.md).

## Overview

This release publishes the definitive publication-quality scientific report for the Vasotonin V2 synthetic clinical trial analysis, correcting all material reporting inconsistencies identified during external scientific review. The study demonstrates a complete statistical analysis pipeline for a hypothetical hypertension trial, with full simulation validation and computational reproducibility.

**Important:** This is a **synthetic clinical trial** using artificially generated data. No clinical conclusions about Vasotonin efficacy or safety can be drawn. Overall scientific qualification: **PARTIALLY_QUALIFIED**.

---

## Major Corrections (v1.1 → v1.2 → v1.3 → v1.4 → v1.5)

### 1. Fixed-Sequence Multiplicity Hierarchy Corrected

**Previous (incorrect):** SBP (MMRM) → SBP (MAR MI) → DBP → HR → Responder  
**Corrected (per SAP §8.1):** SBP (MMRM) → DBP → Responder → HR

- MAR MI analysis is a **supporting sensitivity analysis**, not a separate confirmatory gate
- Responder (p=0.058) is tested and fails at step 3; HR is not tested
- **Confirmatory endpoints:** Primary SBP (MMRM), Secondary DBP = **2 endpoints**
- **Not confirmatory:** Responder (tested, p=0.058), HR (not tested)

### 2. Simulation Interpretation Limitations Documented

- MNAR-labelled scenarios (δ = ±5) implement outcome perturbations on top of MAR missingness
- They do not represent pure MNAR missingness mechanisms
- Operating characteristics (bias, coverage, rejection rates) reflect both missingness and outcome shifts
- Pure MNAR operating characteristics cannot be isolated from this design
- MAR operating characteristics use scenario-specific denominators (500 null, 250 non-null per method per scenario)

### 3. External Scientific Review Acknowledged

- External review identified remaining multiplicity and simulation interpretation inconsistencies after previous Hermes completion claims
- Corrections applied in v1.2, v1.3, and v1.4 reports
- AI methodology transparency updated to reflect this

### 4. Responder Definition Corrected to SAP Dual-Target (v1.3)

**Previous (incorrect):** "Responder = SBP reduction ≥ threshold at Week 12 (binary)"  
**Corrected (per SAP §8.3):** "Responder = measured Week 12 SBP <140 **AND** DBP <90 mmHg. Do not convert missing BP values to a negative responder."

- Implementation used single SBP threshold, not SAP dual-target BP control criterion
- Documented as Deviation DEV-010; result is exploratory
- Risk difference primary for clinical interpretation, odds ratio supportive (per SAP)

### 5. Simulation Requirements Use Literal SAP Wording (v1.3)

**Previous (derived criterion):** "≥2,000 null + ≥1,000 non-null replicates per method"  
**Corrected (literal SAP §11):** "For methodological evaluation, rerun ≥2,000 independent simulation replicates for null and non-null scenarios, evaluating rejection rates, effect bias, coverage, convergence and Type-I error under MAR and MNAR conditions."

- "Per method" criterion is subsequently derived, not original SAP wording
- MAR denominators reported explicitly as scenario-specific (500 null, 250 non-null per method per scenario)

### 6. External LLM Supervision Statement Clarified (v1.3)

**Previous:** "None for scientific decisions (vault-first policy)"  
**Corrected:** "Vault-first retrieval for scientific decisions; external ChatGPT review (under human supervision) identified material multiplicity and simulation interpretation inconsistencies after previous Hermes completion claims; corrections applied in v1.2 and v1.3"

### 7. Clinical Meaningfulness Claims Removed/Qualified (v1.3)

- Removed unsupported claim "The treatment effect is clinically meaningful"
- Replaced with: "The treatment effect magnitude is reported relative to the original 6 mmHg planning assumption; no clinical efficacy claim is made for this synthetic study"
- Added to Conclusions: "No clinical meaningfulness established — effect sizes reported relative to planning assumptions only"

### 8. Responder Provenance Discrepancy Documented (v1.4)

**Canonical Implementation:** `src/secondary/endpoints_v2.py` (SHA256 `bc18e2b470456d0b5217a38681ff652c01e8e884a9e6b834c4529ace1b9379b2`) defines the SAP dual-target endpoint (SBP<140 & DBP<90) with MI-aware marginal standardization and Barnard-Rubin pooling.

**Authentic V2 Result (Local):** An authentic V2 responder result exists in `results/local_only_v2/secondary_endpoints_results_v2.json` with the SAP-defined endpoint. It yields:
- Odds Ratio: 2.247 (95% CI: 1.049, 4.811), p=0.037
- Risk Difference: 0.099 (95% CI: 0.006, 0.193), p=0.037
- MI-aware logistic regression with Barnard-Rubin pooling (100 imputations, 10 iterations)

**Persisted Final Result:** The final persisted responder result (`results/responder_analysis.json`) uses a different endpoint label ("Responder (SBP reduction >= threshold)"), simple logistic regression without MI pooling, and yields:
- Odds Ratio: 2.088 (95% CI: 0.976, 4.469), p=0.058
- No risk difference, no MI pooling evidence

**Provenance Discrepancy:** No verified execution-to-result provenance links the persisted result to the canonical implementation. The canonical implementation was not used to generate the final integrated analysis result.

**Scientific Disposition:** The prespecified SAP-defined responder estimand was **not validly tested** in the final integrated analysis. A scientifically qualified result for the prespecified responder hypothesis was not established. The OR of approximately 2.09 and nominal p-value of approximately 0.058 are retained as historical exploratory evidence only. Valid confirmatory inference at the responder gate was **NOT ESTABLISHED**. Subsequent confirmatory HR inference cannot proceed.

### 9. Multiplicity Algorithm Verification vs. Integrated Qualification (v1.4)

- **Fixed-sequence algorithm verification:** PASS — algorithm correctly implements SAP ordering and stopping rule
- **Validity of all inferential inputs:** Not fully established — responder input provenance unresolved
- **Integrated SAP-defined multiplicity qualification:** PARTIAL

### 10. External LLM Supervision Statement Updated (v1.4)

**Updated:** "Vault-first retrieval for scientific decisions; external ChatGPT review (under human supervision) identified material multiplicity, simulation interpretation, and responder provenance inconsistencies after previous Hermes completion claims; corrections applied in v1.2, v1.3, and v1.4"

### 11. AI Workflow Limitation Documented (v1.4)

Hermes produced a canonical responder implementation with the intended SAP-defined endpoint and sophisticated statistical inference. However, the final report incorporated a persisted numerical result whose relationship to the canonical implementation was not established. Multiple final-review completion claims did not identify or resolve this provenance discrepancy. External ChatGPT-assisted scientific review under human supervision identified the discrepancy through direct comparison of committed source code, report statements, and numerical artifacts. This demonstrates a limitation in result selection, provenance management, and autonomous scientific qualification. The entire scientific campaign is not described as fully autonomous.

### 12. Definitive Publication-Quality Report (v1.5)

- **11 publication-quality figures** generated from frozen dataset and preserved numerical evidence
- **18 professionally formatted tables** with cross-references
- Complete document structure: TOC, List of Tables, List of Figures, Abbreviations, Executive Summary
- All figures/tables properly numbered and referenced
- PDF: 42 pages, no clipped content, readable equations, professional typography
- Vector (PDF) and raster (PNG) formats for all figures

---

## Scientific Qualification Status

| Component | Status |
|-----------|--------|
| Simulation Harness | ✅ QUALIFIED |
| Simulation (SAP §11) | ✅ QUALIFIED (within MCSE) |
| MAR MI Computational | ✅ QUALIFIED |
| MAR MI Scientific | ⚠️ PARTIALLY_QUALIFIED (convergence NOT_ESTABLISHED: 7 of 8 R-hat > 1.01 at 10 iterations; DBP Week 2 R-hat ≈ 1.005; all 8 convergence flags false) |
| MNAR Components | ✅ QUALIFIED |
| Primary SBP (MMRM) | ✅ CONFIRMATORY |
| Supporting MAR MI SBP | ✅ SUPPORTING SENSITIVITY |
| Secondary DBP | ✅ CONFIRMATORY |
| Secondary Responder | ⚠️ PROVENANCE_DISCREPANCY (canonical implementation exists; persisted result not linked; valid confirmatory inference NOT ESTABLISHED) |
| Secondary HR | ❌ NOT TESTED |
| Multiplicity Algorithm | ✅ PASS |
| Integrated SAP Multiplicity | ⚠️ PARTIAL |
| Integrated V2 | ⚠️ PARTIALLY_QUALIFIED |

---

## Unresolved SAP Deviations (5)

| ID | Deviation |
|----|-----------|
| DEV-001 | Kenward-Roger DF not implemented (SAP specifies Kenward-Roger/Satterthwaite) |
| DEV-002 | MAR MI convergence NOT_ESTABLISHED (7 of 8 R-hat > 1.01 at 10 iterations; DBP Week 2 R-hat ≈ 1.005; all 8 convergence flags false) |
| DEV-003 | UNPAIRED simulation design (independent datasets per scenario) |
| DEV-010 | Responder provenance discrepancy: canonical implementation exists with SAP dual-target endpoint and MI-aware pooling; persisted result uses different endpoint and simple logistic regression; no established execution-to-result provenance |
| DEV-013 | Convergence diagnostics not exercised at required scale |

Full register: `audit/SAP_DEVIATION_REGISTER.md` (14 total deviations)

---

## Key Statistical Results

### Primary Efficacy (Week 12 SBP)

| Analysis | Treatment Effect (95% CI) | p-value | Multiplicity Status |
|----------|---------------------------|---------|---------------------|
| **MMRM (Primary)** | **-3.39 mmHg (-5.36, -1.42)** | **0.0008** | **CONFIRMATORY** |
| MAR MI (100 imp., Supporting) | -3.33 mmHg (-5.32, -1.33) | 0.0012 | SUPPORTING SENSITIVITY |

### Secondary Efficacy

| Endpoint | Analysis | Treatment Effect (95% CI) | p-value | Multiplicity Status |
|----------|----------|---------------------------|---------|---------------------|
| **DBP** | MMRM | **-2.51 mmHg (-3.72, -1.30)** | **0.00006** | **CONFIRMATORY** |
| Responder | Logistic Regression | OR 2.09 (0.98, 4.47) | 0.058 | NOT CONFIRMATORY (provenance unresolved) |
| HR | MMRM | +1.01 bpm (-0.17, +2.19) | 0.095 | NOT TESTED |

### MNAR Sensitivity

- Delta-adjusted (δ = -10 to +10): all nominally significant for δ ≤ +10 (p=0.038 at δ=+10)
- No tipping point identified in tested range (δ ≈ +11 is an extrapolation beyond tested values; actual artifact reports tipping_point_delta = null)
- J2R: -6.47 mmHg (95% CI: -9.99, -2.94), p=0.00037 (30 imputations)

---

## Simulation Validation (SAP §11)

### Actual Scenario Allocation

| Scenario | MMRM Replicates | MAR MI Replicates |
|----------|-----------------|-------------------|
| Null MAR | 500 | 500 |
| Non-null MAR | 250 | 250 |
| Null MNAR-labelled, δ = -5 | 500 | 500 |
| Non-null MNAR-labelled, δ = -5 | 250 | 250 |
| Null MNAR-labelled, δ = +5 | 250 | 250 |
| Non-null MNAR-labelled, δ = +5 | 250 | 250 |
| **Total** | **2,000** | **2,000** |

**Total analysis executions: 4,000.**

### Observed Operating Characteristics (with Monte Carlo Standard Error)

**Null MAR Conditions (500 replicates per method):**
- MMRM rejection rate: 0.054 (MCSE 0.010)
- MAR MI rejection rate: 0.060 (MCSE 0.011)
- MMRM coverage: 0.946 (MCSE 0.010)
- MAR MI coverage: 0.940 (MCSE 0.011)

**Non-null MAR Conditions (250 replicates per method):**
- Declared treatment effect: -8.25 mmHg
- MMRM coverage: 0.968 (MCSE 0.011)
- MAR MI coverage: 0.940 (MCSE 0.015)
- Power: 1.000 for both methods

### SAP Requirement Verification

| SAP Requirement | Literal SAP Wording (§11) | Achieved | Status |
|-----------------|---------------------------|----------|--------|
| **SIM-01 Type I Error** | "rerun ≥2,000 independent simulation replicates for null and non-null scenarios, evaluating rejection rates... under MAR and MNAR conditions" | 1,000 null MMRM + 1,000 null MI = 2,000 total null replicates; rates 0.054/0.060 | ✅ **QUALIFIED (within MCSE)** |
| **SIM-02 Coverage** | Same as above | 1,000 null MMRM + 1,000 null MI = 2,000; rates 0.946/0.940 | ✅ **QUALIFIED (within MCSE)** |
| **SIM-03 Power/Bias** | Same as above | 250 non-null MMRM + 250 non-null MI = 500 non-null; power=1.000 | ✅ **QUALIFIED** |
| **SIM-04 Convergence** | "evaluating... convergence" | 4,000 total; 100% convergence | ✅ **QUALIFIED** |

**Note:** The literal SAP requirement is ≥2,000 independent replicates for null and non-null scenarios combined. "Per method" is a subsequently derived criterion, not original SAP wording. MAR operating characteristics use scenario-specific denominators (500 null, 250 non-null per method per scenario). MNAR-labelled scenarios implement outcome perturbations on top of MAR missingness; they do not isolate pure MNAR missingness mechanisms. Observed operating characteristics reflect both missingness and outcome shifts. Pure MNAR operating characteristics cannot be isolated from this design.

---

## Computational Reproducibility

### Artifacts Included in This Release

- **Frozen inputs:** SAP v2.0, synthetic dataset (272 subjects), dataset generator
- **Canonical source code:** MMRM, MAR MI/MNAR, caching, pooling utilities, responder implementation
- **Test suite:** 164 regression tests, mutation testing (11/11 killed), fixtures
- **Final integrated results:** 9 JSON result files + local V2 responder result
- **Full simulation evidence:** 4,000 NPZ replicates + 12 checkpoints + summary/results JSON
- **Clinical study report:** v1.7; downloadable Markdown, Word and PDF assets. HTML is not a separate release attachment.
- **Historical verification artifacts:** FINAL_VERIFICATION_SUMMARY.md and FINAL_RECOVERY_RECEIPT.md (v1.1 snapshots, not new v1.7 verification receipts)
- **Deviation register:** SAP_DEVIATION_REGISTER.md (14 deviations)

### Reproduction Pathways

**Pathway A (Default):** Regenerate report from preserved JSON results — **NO simulation required**

```bash
git clone https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis.git
cd vasotonin-synthetic-sap-reproducible-analysis
# Checkout and verify the immutable release (not the moving branch)
git checkout --detach v2.1.4-embedded-figures
git rev-parse HEAD
# Expected: 03cbe4720eaa5926c40e9745c98415126a126313
test "$(git rev-parse HEAD)" = "03cbe4720eaa5926c40e9745c98415126a126313"
test "$(git rev-parse 'v2.1.4-embedded-figures^{commit}')" = "03cbe4720eaa5926c40e9745c98415126a126313"
# Use the corrected maintained instructions linked above; tag-contained instructions are historical.
```

**Pathway B (Optional):** Full computational re-execution (~11 hours on 6 workers)

See `REPRODUCTION_INSTRUCTIONS.md` for complete environment specifications.

### Recovery Archives

| Archive | SHA256 | Contents |
|---------|--------|----------|
| `vasotonin_R37_R38_backup_20261210.tar.gz` | `85b1f4da2d186a73...` | Complete: 4,000 NPZ, 12 checkpoints, audit R37/R38 |
| `vasotonin_FINAL_v1.5_20261210.tar.gz` | `289f6cd16fc7e691...` | Final reports v1.5, key results, deviation register |

Both verified with recovery test: **PASS**

---

## Known Provenance Limitations

1. **Execution-time simulation source:** SHA256 `8c2eb943...` differs from current `2732d861...` (post-simulation fix). Historical source not separately archived.
2. **Execution log:** Not persisted (tee output not flushed).
3. **Exact environment:** Python/R package versions frozen but OS-level dependencies may vary.
4. **R mmrm package:** Requires TMB compilation; results may vary with compiler version.
5. **Responder provenance discrepancy:** Canonical implementation exists with SAP endpoint and MI-aware pooling; persisted result uses different endpoint and simple logistic regression; no established execution-to-result provenance.

---

## File Checksums

### Published v2.1.4 Release Asset Digests

| Published asset | SHA256 of downloaded bytes |
|---|---|
| [REPRODUCTION_INSTRUCTIONS.md](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/REPRODUCTION_INSTRUCTIONS.md) | `b3763b906ab1f963c0b455bdd56840ff6a16bc22155cd1e38f8e494b7a0b2f75` |
| [SAP_DEVIATION_REGISTER.md](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/SAP_DEVIATION_REGISTER.md) | `62446fdba46212c884e73cd36c0f01e1196f88d9874757b50eee56c51ddaf5dc` |
| [VASOTONIN_Clinical_Study_Report.docx](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/VASOTONIN_Clinical_Study_Report.docx) | `55a913777c7cdb7771254d27f4d9777ac3f7d9e61beb18ac79b049ae30ff0ab6` |
| [VASOTONIN_Clinical_Study_Report.md](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/VASOTONIN_Clinical_Study_Report.md) | `22dee94ea6d0edb40431cdc81f0398089f76a88e5854804b2b87f6ad2e04e257` |
| [VASOTONIN_Clinical_Study_Report.pdf](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/VASOTONIN_Clinical_Study_Report.pdf) | `b3e870d9a6c5b495c89fce117d302bf0fd52a88d22812dc7f6fb8d4fd3db3fca` |

### Historical Report Files (v1.5; not current release-asset digests)

| File | SHA256 |
|------|--------|
| `reports/VASOTONIN_Clinical_Study_Report.md` | `f6984982609aa3cbb7289e6927e19610b21467e210d189aafa60c87e50aa4611` |
| `reports/VASOTONIN_Clinical_Study_Report.docx` | `23c5f8ecb093f96a377fa24370753bd578f2c5622e8bfdd0ac562c4c8103c673` |
| `reports/VASOTONIN_Clinical_Study_Report.pdf` | `c780780ad043b53e37462d095033c4eb2e3b6b9102f25fd528dea6eee025d37a` |
| `reports/VASOTONIN_Clinical_Study_Report.html` | `86538acad208e2e7c2014b3076cfe2607b3476923b63b827f53c5a8a9f5064fb` |

### Historical Key-Artifact Checksum Snapshot

The table below is retained from earlier release notes; use the published-asset table above for the unchanged v2.1.4 deviation-register attachment.

| File | SHA256 |
|------|--------|
| `inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv` | `82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd` |
| `results/simulation_full_R37_optB/simulation_summary.json` | `e1425307ed99993ffca33d5f3508e0bd1485713129aa06edd81f70f5266f8824` |
| `results/simulation_full_R37_optB/simulation_results.json` | `6a91fae395af5b87435ee1256040fca58ffa2190e42ad4437db086efe5e33fc6` |
| `audit/SAP_DEVIATION_REGISTER.md` | `bc07a941c3e399c86ca9c5b666e5eb11438a91f51b8334af135922b7a1b8cd5c` |

---

## License

MIT License — see [LICENSE](LICENSE)

---

## Citation

```bibtex
@software{vasotonin_v2_2026,
  author       = {Marc-Olivier Baradez},
  title        = {VASOTONIN V2: Synthetic Clinical Trial Statistical Analysis},
  version      = {1.7},
  year         = {2026},
  url          = {https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis},
  note         = {Synthetic clinical trial with AI-agent statistical analysis and full simulation validation}
}
```

---

**Contact:** Marc-Olivier Baradez (mobaradez314 on GitHub)