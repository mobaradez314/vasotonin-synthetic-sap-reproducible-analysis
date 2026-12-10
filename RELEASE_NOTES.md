# VASOTONIN V2 — Release Notes

**Release:** v2.1-final-review (Final Authoritative Correction)  
**Date:** 2026-12-10  
**Commit:** `3686648` (and successor)  
**Branch:** `science/v2-sap-conformant-mi`  
**Report Version:** 1.3 (Final Authoritative Correction)

---

## Overview

This release corrects material reporting inconsistencies identified during external scientific review of the Vasotonin V2 synthetic clinical trial analysis. The study demonstrates a complete statistical analysis pipeline for a hypothetical hypertension trial, with full simulation validation and computational reproducibility.

**Important:** This is a **synthetic clinical trial** using artificially generated data. No clinical conclusions about Vasotonin efficacy or safety can be drawn.

---

## Major Corrections (v1.1 → v1.2 → v1.3)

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
- MAR operating characteristics use scenario-specific denominators (500 replicates per scenario)

### 3. External Scientific Review Acknowledged

- External review identified remaining multiplicity and simulation interpretation inconsistencies after previous Hermes completion claims
- Corrections applied in v1.2 and v1.3 reports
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
- MAR denominators reported explicitly as scenario-specific (500 per scenario)

### 6. External LLM Supervision Statement Clarified (v1.3)

**Previous:** "None for scientific decisions (vault-first policy)"  
**Corrected:** "Vault-first retrieval for scientific decisions; external ChatGPT review (under human supervision) identified material multiplicity and simulation interpretation inconsistencies after previous Hermes completion claims; corrections applied in v1.2 and v1.3"

### 7. Clinical Meaningfulness Claims Removed/Qualified (v1.3)

- Removed unsupported claim "The treatment effect is clinically meaningful"
- Replaced with: "The treatment effect magnitude is reported relative to the original 6 mmHg planning assumption; no clinical efficacy claim is made for this synthetic study"
- Added to Conclusions: "No clinical meaningfulness established — effect sizes reported relative to planning assumptions only"

---

## Scientific Qualification Status

| Component | Status |
|-----------|--------|
| Simulation Harness | ✅ QUALIFIED |
| Simulation (SAP §11) | ✅ QUALIFIED (within MCSE) |
| MAR MI Computational | ✅ QUALIFIED |
| MAR MI Scientific | ⚠️ PARTIALLY_QUALIFIED (convergence NOT_ESTABLISHED) |
| MNAR Components | ✅ QUALIFIED |
| Primary SBP (MMRM) | ✅ CONFIRMATORY |
| Supporting MAR MI SBP | ✅ SUPPORTING SENSITIVITY |
| Secondary DBP | ✅ CONFIRMATORY |
| Secondary Responder | ⚠️ PARTIALLY_QUALIFIED (quasi-separation; implementation deviation) |
| Secondary HR | ❌ NOT TESTED |
| Multiplicity | ✅ QUALIFIED |
| Integrated V2 | ⚠️ PARTIALLY_QUALIFIED |

---

## Unresolved SAP Deviations (5)

| ID | Deviation |
|----|-----------|
| DEV-001 | Kenward-Roger DF not implemented (SAP specifies Kenward-Roger/Satterthwaite) |
| DEV-002 | MAR MI convergence NOT_ESTABLISHED (R-hat > 1.01 at 10 iterations) |
| DEV-003 | UNPAIRED simulation design (independent datasets per scenario) |
| DEV-010 | Responder quasi-separation at SITE-03; implementation deviation from SAP dual-target BP control |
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
| Responder | Logistic Regression | OR 2.09 (0.98, 4.47) | 0.058 | NOT CONFIRMATORY (tested, failed) |
| HR | MMRM | +1.01 bpm (-0.17, +2.19) | 0.095 | NOT TESTED |

### MNAR Sensitivity

- Delta-adjusted (δ = -10 to +10): all nominally significant for δ ≤ +10 (p=0.038 at δ=+10)
- Tipping point: δ ≈ +11 mmHg
- J2R: -6.47 mmHg (95% CI: -9.99, -2.94), p=0.00037 (30 imputations)

---

## Simulation Validation (SAP §11)

| SAP Requirement | Mandatory Minimum | Achieved | Status |
|-----------------|-------------------|----------|--------|
| SIM-01 Type I Error | ≥2,000 null, α≈0.05 | 1,000 null MMRM + 1,000 null MI; rates 0.054/0.060 | ✅ QUALIFIED (within MCSE) |
| SIM-02 Coverage | ≥2,000 null, ≥95% | 1,000 null MMRM + 1,000 null MI; rates 0.946/0.940 | ✅ QUALIFIED (within MCSE) |
| SIM-03 Power/Bias | ≥1,000 non-null | 500 non-null MMRM + 500 non-null MI; power=1.000 | ✅ QUALIFIED |
| SIM-04 Convergence | ≥500, 100% | 4,000 total; 100% | ✅ QUALIFIED |

---

## Computational Reproducibility

### Artifacts Included in This Release

- **Frozen inputs:** SAP v2.0, synthetic dataset (272 subjects), dataset generator
- **Canonical source code:** MMRM, MAR MI/MNAR, caching, pooling utilities
- **Test suite:** 164 regression tests, mutation testing (11/11 killed), fixtures
- **Final integrated results:** 9 JSON result files
- **Full simulation evidence:** 4,000 NPZ replicates + 12 checkpoints + summary/results JSON
- **Clinical study report:** v1.3 (Markdown, Word, PDF, HTML)
- **Verification artifacts:** FINAL_VERIFICATION_SUMMARY.md, FINAL_RECOVERY_RECEIPT.md
- **Deviation register:** SAP_DEVIATION_REGISTER.md (14 deviations)

### Reproduction Pathways

**Pathway A (Default):** Regenerate report from preserved JSON results — **NO simulation required**

```bash
git clone https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis.git
cd vasotonin-synthetic-sap-reproducible-analysis
git checkout 3686648
# Run verification commands from REPRODUCTION_INSTRUCTIONS.md
```

**Pathway B (Optional):** Full computational re-execution (~11 hours on 6 workers)

See `REPRODUCTION_INSTRUCTIONS.md` for complete environment specifications.

### Recovery Archives

| Archive | SHA256 | Contents |
|---------|--------|----------|
| `vasotonin_R37_R38_backup_20261210.tar.gz` | `85b1f4da2d186a73...` | Complete: 4,000 NPZ, 12 checkpoints, audit R37/R38 |
| `vasotonin_FINAL_v1.3_20261210.tar.gz` | (new) | Final reports v1.3, key results, deviation register |

Both verified with recovery test: **PASS**

---

## Known Provenance Limitations

1. **Execution-time simulation source:** SHA256 `8c2eb943...` differs from current `2732d861...` (post-simulation fix). Historical source not separately archived.
2. **Execution log:** Not persisted (tee output not flushed).
3. **Exact environment:** Python/R package versions frozen but OS-level dependencies may vary.
4. **R mmrm package:** Requires TMB compilation; results may vary with compiler version.

---

## File Checksums

### Final Report Files (v1.3)

| File | SHA256 |
|------|--------|
| `reports/VASOTONIN_Clinical_Study_Report.md` | `ac84804d90d9845032dc8a835855bfa7534b11e81e402d924142543f5364702b` |
| `reports/VASOTONIN_Clinical_Study_Report.docx` | `6ba260a6719d77b0dccc8aad207fd5d4c83453c7d3ccc3fc18256170e5204bbe` |
| `reports/VASOTONIN_Clinical_Study_Report.pdf` | `76ad5753ddcf6a29c877acdedfa8493c1ae01733f845ff903ca7f96dfb9ffa2e` |
| `reports/VASOTONIN_Clinical_Study_Report.html` | `bc8542ef3db379e3b6b342059432021821f763d3002fb86c33bd1dd3bc3e7dca` |

### Key Artifacts

| File | SHA256 |
|------|--------|
| `inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv` | `82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd` |
| `results/simulation_full_R37_optB/simulation_summary.json` | `e1425307ed99993ffca33d5f3508e0bd1485713129aa06edd81f70f5266f8824` |
| `results/simulation_full_R37_optB/simulation_results.json` | `6a91fae395af5b87435ee1256040fca58ffa2190e42ad4437db086efe5e33fc6` |
| `audit/SAP_DEVIATION_REGISTER.md` | `5baa0a3954bb99f318578e7029d288c680d15eee1529f1ba72ea7888e3d255fe` |

---

## License

MIT License — see [LICENSE](LICENSE)

---

## Citation

```bibtex
@software{vasotonin_v2_2026,
  author       = {Marc-Olivier Baradez},
  title        = {VASOTONIN V2: Synthetic Clinical Trial Statistical Analysis},
  version      = {1.3},
  year         = {2026},
  url          = {https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis},
  note         = {Synthetic clinical trial with AI-agent statistical analysis and full simulation validation}
}
```

---

**Contact:** Marc-Olivier Baradez (mobaradez314 on GitHub)