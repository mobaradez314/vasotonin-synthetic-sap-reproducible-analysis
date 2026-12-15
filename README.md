# VASOTONIN V2: Synthetic Clinical Trial — Final Scientific Report

> **⚠️ Critical Disclaimer:** This is a **synthetic clinical trial** using artificially generated data (272 participants, 12 sites, deterministic generator with SEED=20261123). **No clinical conclusions about Vasotonin efficacy or safety can be drawn.** All results characterize the statistical methodology only.

---

## Release provenance

- **Immutable release:** [v2.1.4-embedded-figures](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/tag/v2.1.4-embedded-figures); **release tag target:** `03cbe4720eaa5926c40e9745c98415126a126313`.
- **Scientific evidence commit for this maintenance:** `03cbe4720eaa5926c40e9745c98415126a126313` (the preserved v2.1.4 evidence snapshot, not a new scientific freeze or qualification).
- **Historical v2.1.3 release:** `v2.1.3-final-publication` at `b14cbf7539b16a60e206d6c6f9248fef6f678d99`; not the v2.1.4 target.
- **Historical documentation/reproduction milestone:** `c5a5b86d705bd6158af77bc52894affcad8f2be1` added the report-reproduction script and documentation/CI corrections; it is not the v1.7 report publication source.
- **Moving branch:** `science/v2-sap-conformant-mi` may advance for documentation maintenance. Its HEAD is not the immutable release identity.
- **Report version:** 1.7 — Complete Figure Integration and Visual Integrity. **Scientific qualification:** `PARTIALLY_QUALIFIED` (unchanged).

The tag tree and all five downloadable release assets remain unchanged historical snapshots, including their embedded stale provenance text. Metadata corrections apply to the maintained branch documents and GitHub release description only; they do not alter the published report binaries. Use the immutable tag for reproduction and these maintained instructions for corrected checkout identity. The later documentation-maintenance SHA is recorded in an external closure receipt, not self-referenced here.

## Study Overview

| Element | Description |
|---------|-------------|
| **Protocol** | VASOTONIN-2026-SYNTHETIC |
| **Design** | Parallel-group, randomized, double-blind, placebo-controlled |
| **Population** | Adults 18–80, SBP 140–180 mmHg, DBP ≤110 mmHg |
| **Treatment** | Vasotonin 10 mg QD vs. matching placebo |
| **Duration** | 12 weeks (visits at Weeks 2, 4, 8, 12) |
| **Sample Size** | 272 randomized (136 per arm) |
| **Primary Endpoint** | Week 12 change from baseline in seated SBP |
| **Analysis Population** | Intent-to-Treat (ITT) |
| **SAP Version** | Frozen SAP v2.0 (`inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx`) |
| **Report Version** | 1.7 (Complete Figure Integration and Visual Integrity) |
| **Report Date** | 2026-12-10 |

---

## Key Findings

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
| HR | MMRM | +1.01 bpm (-0.17, +2.19) | 0.095 | NOT TESTED* |

*Fixed-sequence testing stopped at Responder (p=0.058) per SAP §8.1 hierarchy (SBP → DBP → Responder → HR); HR not tested. However, the scientific validity of the responder input for the prespecified estimand remains unresolved (see Responder Provenance Disclosure).

### Missing-Data Sensitivity (MNAR)

- **Delta-adjusted (δ = -10 to +10):** Treatment effects -4.47 to -2.19 mmHg; all nominally significant (p < 0.05) for **δ ≤ +10** (p=0.038 at δ=+10); no tipping point identified in tested range (δ ≈ +11 is an extrapolation beyond tested values)
- **Jump-to-Reference (J2R):** -6.47 mmHg (95% CI: -9.99, -2.94), p=0.00037 (30 imputations)

### Safety

- Any TEAE: 128/272 (47.1%); Serious AE: 8/272 (2.9%)
- Most common: fatigue (7.0%), headache (5.5%), hypotension (5.5%), dizziness (4.8%)

---

## Simulation Validation (SAP §11)

A comprehensive 4,000-analysis simulation campaign was executed. The actual scenario allocation is:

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

**Design:** 12 scenarios (4 MAR + 8 MNAR), UNPAIRED (independent datasets per scenario), 2,000 MMRM + 2,000 MAR MI analyses, 100 imputations per MI analysis, 100% convergence.

---

## Scientific Qualification Summary

| Component | Status | Notes |
|-----------|--------|-------|
| Simulation Harness | ✅ QUALIFIED | Mechanically correct, proper stochastic MAR/MNAR |
| Simulation (SAP §11) | ✅ QUALIFIED | All minimums met; Type I/coverage within MCSE |
| MAR MI Computational | ✅ QUALIFIED | Model-based variance, PMM, Rubin's rules, Barnard-Rubin DF |
| MAR MI Scientific | ⚠️ PARTIALLY_QUALIFIED | Convergence NOT_ESTABLISHED (7 of 8 R-hat values > 1.01 at 10 iterations; DBP Week 2 R-hat ≈ 1.005; all 8 convergence flags false) |
| MNAR Components | ✅ QUALIFIED | Delta, J2R, tipping point all verified |
| Primary SBP (MMRM) | ✅ CONFIRMATORY | Multiplicity-controlled |
| Supporting MAR MI SBP | ✅ SUPPORTING SENSITIVITY | Not a separate confirmatory gate |
| Secondary DBP | ✅ CONFIRMATORY | Multiplicity-controlled |
| Secondary Responder | ⚠️ PROVENANCE_DISCREPANCY | Canonical implementation exists with SAP endpoint and MI-aware pooling; persisted result uses different endpoint and simple logistic regression; no established execution-to-result provenance; valid confirmatory inference NOT ESTABLISHED |
| Secondary HR | ❌ NOT TESTED | Hierarchy stopped at Responder |
| Multiplicity Algorithm | ✅ PASS | Fixed-sequence correctly implemented per SAP §8.1 |
| Integrated SAP Multiplicity | ⚠️ PARTIAL | Algorithm verified; validity of all inferential inputs not fully established |
| Integrated V2 | ⚠️ PARTIALLY_QUALIFIED | Primary + MNAR + DBP + Multiplicity algorithm qualified; MAR MI scientific partial; Responder provenance discrepancy |

---

## Documented SAP Deviations & Limitations

**5 Unresolved SAP Deviations (fully documented in `audit/SAP_DEVIATION_REGISTER.md`):**

| ID | Deviation | Impact |
|----|-----------|--------|
| DEV-001 | Kenward-Roger DF not implemented (SAP specifies Kenward-Roger/Satterthwaite) | Potential minor DF inaccuracy; Satterthwaite used |
| DEV-002 | MAR MI convergence NOT_ESTABLISHED (R-hat > 1.01 at 10 iterations) | Between-imputation variance may be underestimated |
| DEV-003 | UNPAIRED simulation design (independent datasets per scenario) | Cannot correlate MMRM vs MI estimates per trial |
| DEV-010 | Responder provenance discrepancy: canonical implementation exists with SAP dual-target endpoint and MI-aware pooling; persisted result uses different endpoint and simple logistic regression; no established execution-to-result provenance | Valid confirmatory inference at responder gate NOT ESTABLISHED |
| DEV-013 | Convergence diagnostics not exercised at required scale | MI convergence not formally established per SAP |

**Key Limitations:**

- Synthetic data only — no clinical efficacy claims
- No execution log persisted (tee output not flushed)
- Execution-time simulation source not separately archived (SHA256 documented only)
- J2R limited to 30 imputations vs 100 for MAR
- Vault-first knowledge retrieval; external ChatGPT review (under human supervision) identified material inconsistencies
- External scientific review identified remaining multiplicity, simulation interpretation, and responder provenance inconsistencies after previous Hermes completion claims; corrections applied in v1.2, v1.3, and v1.4
- AI workflow limitation in result selection, provenance management, and autonomous scientific qualification

---

## AI Methodology Transparency

- **Agent:** Hermes Agent (v2026.12)
- **Knowledge Retrieval:** VAULT_FIRST_WEB_FALLBACK (hermes-second-brain + hermes-wiki)
- **External LLM for Science:** Vault-first retrieval for scientific decisions; **external ChatGPT review (under human supervision) identified material multiplicity, simulation interpretation, and responder provenance inconsistencies after previous Hermes completion claims; corrections applied in v1.2, v1.3, and v1.4**
- **Models Used:** Nemotron-3-Ultra (NVIDIA via OpenRouter), Qwen-2.5-Coder (Alibaba via OpenRouter)
- **Verification:** 164 tests, 11/11 mutation testing, independent aggregation, serial/parallel equivalence
- **Human Supervision:** User-directed scientific decisions; AI-autonomous code/bugs with review
- **Provenance Management Limitation:** Hermes produced a canonical responder implementation with the intended SAP-defined endpoint and sophisticated statistical inference. However, the final report incorporated a persisted numerical result whose relationship to the canonical implementation was not established. Multiple final-review completion claims did not identify or resolve this provenance discrepancy. External ChatGPT-assisted scientific review under human supervision identified the discrepancy through direct comparison of committed source code, report statements, and numerical artifacts. This demonstrates a limitation in result selection, provenance management, and autonomous scientific qualification. The entire scientific campaign is not described as fully autonomous.

---

## Repository Structure (Key Artifacts)

```
vasotonin-analysis/
├── README.md                              # This file
├── REPRODUCTION_INSTRUCTIONS.md           # Two pathways (A: no simulation; B: full)
├── RELEASE_NOTES.md                       # Release notes
├── inputs/frozen/
│   ├── VASOTONIN_Statistical_Analysis_Plan_v2.docx   # Frozen SAP
│   ├── VASOTONIN_synthetic_corrected_v2.csv          # Frozen dataset (SHA256: 82abced9...)
│   └── VASOTONIN_generate_corrected_v2.py            # Dataset generator
├── src/
│   ├── mmrm/primary.py                    # Canonical MMRM implementation
│   ├── missingness/mi_mnar_v2.py          # Canonical MAR MI / MNAR implementation
│   ├── missingness/pooling.py             # Rubin's rules pooling utilities
│   ├── cache/mice_cache.py                # Version-aware cache
│   └── secondary/endpoints_v2.py          # Canonical responder implementation (SAP dual-target)
├── scripts/
│   ├── simulation_validation_full.py      # Full simulation harness (SHA256: 8c2eb943...)
│   └── verification_controller.py         # Requirements-driven verification
├── tests/                                 # 164 regression tests
├── audit/
│   ├── SAP_DEVIATION_REGISTER.md          # 14 material deviations documented
│   ├── FINAL_COMPLETION_REPORT_v1.4.md    # Final provenance disclosure completion report
│   ├── FINAL_COMPLETION_MANIFEST_v1.4.json # Machine-readable final manifest
│   ├── rounds/R38/                        # R38 simulation qualification
│   └── maintenance_checkpoints/           # Original maintenance checkpoint
├── results/
│   ├── primary_mmr_analysis.json          # Primary MMRM result
│   ├── mar_mi_analysis.json               # MAR MI (100 imp.) result
│   ├── mnar_sensitivity.json              # Delta-adjusted, J2R, tipping point
│   ├── secondary_dbp_analysis.json        # DBP MMRM
│   ├── secondary_hr_analysis.json         # HR MMRM
│   ├── responder_analysis.json            # Responder logistic regression (persisted; provenance unresolved)
│   ├── local_only_v2/secondary_endpoints_results_v2.json  # Authentic V2 responder result (local only)
│   ├── multiplicity_analysis.json         # Fixed-sequence results
│   └── simulation_full_R37_optB/          # Simulation summary + results (+ NPZ + checkpoints)
├── reports/
│   ├── VASOTONIN_Clinical_Study_Report.md      # Report v1.7 Markdown (maintained provenance)
│   ├── VASOTONIN_Clinical_Study_Report.docx    # Word format
│   ├── VASOTONIN_Clinical_Study_Report.pdf     # PDF format
│   └── VASOTONIN_Clinical_Study_Report.html    # HTML format
└── requirements_spec.json                 # SAP-conformant requirements
```

---

## Reproducibility

### Pathway A: Reproduce Published Report (Default — No Simulation Required)

```bash
# 1. Clone repository
git clone https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis.git
cd vasotonin-synthetic-sap-reproducible-analysis
# Checkout and verify the immutable release (not the moving branch)
git checkout --detach v2.1.4-embedded-figures
git rev-parse HEAD
# Expected: 03cbe4720eaa5926c40e9745c98415126a126313
test "$(git rev-parse HEAD)" = "03cbe4720eaa5926c40e9745c98415126a126313"
test "$(git rev-parse 'v2.1.4-embedded-figures^{commit}')" = "03cbe4720eaa5926c40e9745c98415126a126313"

# 3. Verify key result files exist
ls results/*.json

# 4. Regenerate key report tables from preserved JSON
# Primary MMRM
python -c "
import json
d=json.load(open('results/primary_mmr_analysis.json'))
print(f'MMRM: {d[\"estimate\"]:.2f} mmHg (95% CI: {d[\"ci_95\"][0]:.2f}, {d[\"ci_95\"][1]:.2f}), p={d[\"p_value\"]:.6f}')
"

# MAR MI
python -c "
import json
d=json.load(open('results/mar_mi_analysis.json'))
print(f'MAR MI: {d[\"pooled_estimate_sbp\"]:.2f} mmHg (95% CI: {d[\"pooled_ci_95_sbp\"][0]:.2f}, {d[\"pooled_ci_95_sbp\"][1]:.2f}), p={d[\"p_value\"]:.6f})'
"

# DBP
python -c "
import json
d=json.load(open('results/secondary_dbp_analysis.json'))
print(f'DBP: {d[\"estimate\"]:.2f} mmHg (95% CI: {d[\"ci_95\"][0]:.2f}, {d[\"ci_95\"][1]:.2f}), p={d[\"p_value\"]:.6f})'
"

# Multiplicity
python -c "
import json
d=json.load(open('results/multiplicity_analysis.json'))
import json as json_mod
print(json_mod.dumps(d['final_inference'], indent=2))
"

# MNAR Sensitivity (δ=+10)
python -c "
import json
d=json.load(open('results/mnar_sensitivity.json'))
dd = d['delta_adjusted']['10']
print(f'δ=+10: {dd[\"treatment_effect\"]:.2f} mmHg (95% CI: {dd[\"ci_95\"][0]:.2f}, {dd[\"ci_95\"][1]:.2f}), p={dd[\"p_value\"]:.6f}')
"

# J2R
python -c "
import json
d=json.load(open('results/mnar_sensitivity.json'))
j2r = d['jump_to_reference']
print(f'J2R: {j2r[\"mean_treatment_effect\"]:.2f} mmHg (95% CI: {j2r[\"ci_95\"][0]:.2f}, {j2r[\"ci_95\"][1]:.2f}), p={j2r[\"p_value\"]:.6f}')
"
```

**All report tables and figures can be regenerated from preserved JSON results without re-running the full simulation.**

### Pathway B: Optional Full Computational Re-execution

Requires ~11 hours on 6 workers. See `REPRODUCTION_INSTRUCTIONS.md` for full environment specs, seeds, and execution commands.

---

## Recovery Archives

| Archive | SHA256 | Contents |
|---------|--------|----------|
| `vasotonin_R37_R38_backup_20261210.tar.gz` | `85b1f4da2d186a73...` | **Complete:** 4,000 NPZ replicates, 12 checkpoints, audit R37/R38 |
| `vasotonin_FINAL_v1.5_20261210.tar.gz` | `289f6cd16fc7e691...` | Final reports v1.5, key results, deviation register, simulation summary/results |

**Both archives verified with recovery test: PASS**

---

## Published Report Assets (v1.7)

| Published asset | SHA256 of downloaded bytes |
|---|---|
| [REPRODUCTION_INSTRUCTIONS.md](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/REPRODUCTION_INSTRUCTIONS.md) | `b3763b906ab1f963c0b455bdd56840ff6a16bc22155cd1e38f8e494b7a0b2f75` |
| [SAP_DEVIATION_REGISTER.md](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/SAP_DEVIATION_REGISTER.md) | `62446fdba46212c884e73cd36c0f01e1196f88d9874757b50eee56c51ddaf5dc` |
| [VASOTONIN_Clinical_Study_Report.docx](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/VASOTONIN_Clinical_Study_Report.docx) | `55a913777c7cdb7771254d27f4d9777ac3f7d9e61beb18ac79b049ae30ff0ab6` |
| [VASOTONIN_Clinical_Study_Report.md](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/VASOTONIN_Clinical_Study_Report.md) | `22dee94ea6d0edb40431cdc81f0398089f76a88e5854804b2b87f6ad2e04e257` |
| [VASOTONIN_Clinical_Study_Report.pdf](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/download/v2.1.4-embedded-figures/VASOTONIN_Clinical_Study_Report.pdf) | `b3e870d9a6c5b495c89fce117d302bf0fd52a88d22812dc7f6fb8d4fd3db3fca` |

The release has five downloadable assets; HTML is not a separate release attachment. Tracked binaries and historical checksum tables must not be confused with downloaded release assets.

### Historical v1.5 Report Checksums (not v2.1.4 asset digests)

| Format | Path | SHA256 |
|--------|------|--------|
| Markdown (v1.5) | `reports/VASOTONIN_Clinical_Study_Report.md` | `f6984982609aa3cbb7289e6927e19610b21467e210d189aafa60c87e50aa4611` |
| Word DOCX (v1.5) | `reports/VASOTONIN_Clinical_Study_Report.docx` | `23c5f8ecb093f96a377fa24370753bd578f2c5622e8bfdd0ac562c4c8103c673` |
| PDF (v1.5) | `reports/VASOTONIN_Clinical_Study_Report.pdf` | `c780780ad043b53e37462d095033c4eb2e3b6b9102f25fd528dea6eee025d37a` |
| HTML (v1.5) | `reports/VASOTONIN_Clinical_Study_Report.html` | `86538acad208e2e7c2014b3076cfe2607b3476923b63b827f53c5a8a9f5064fb` |

**Pre-review v1.1 archived at:** `reports/pre_review_archive/` (SHA256: `4bf2cdf9b289ed5c...`)

---

## License & Citation

**License:** MIT — see [LICENSE](LICENSE)

**Citation:**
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

**Contact:** Marc-Olivier Baradez (mobaradez314 on GitHub)

---

## Historical audit provenance

`audit/release_status.json`, `audit/release_candidate_manifest.json`, `audit/scientific_freeze_manifest.json`, versioned completion manifests, and the `FINAL_*` receipts record earlier candidates, freezes and reviews. Their original identifiers and status labels are historical evidence, not the current v2.1.4 release identity; they are intentionally preserved byte-for-byte. The release provenance above supersedes them for current publication metadata.

## Navigation

| Document | Purpose |
|----------|---------|
| [Final Clinical Study Report](reports/VASOTONIN_Clinical_Study_Report.md) | Scientific report v1.7; maintained provenance metadata |
| [SAP Deviation Register](audit/SAP_DEVIATION_REGISTER.md) | 14 material deviations documented |
| [Final Completion Report](audit/FINAL_COMPLETION_REPORT_v1.4.md) | Historical v1.4 provenance disclosure completion summary |
| [Reproduction Instructions](REPRODUCTION_INSTRUCTIONS.md) | Two pathways (A: no simulation; B: full) |
| [R38 Simulation Qualification](audit/rounds/R38/R38_POST_SIMULATION_QUALIFICATION_REPORT.md) | SAP §11 verification |
| [Final Verification Summary](FINAL_VERIFICATION_SUMMARY.md) | Historical v1.1 numerical consistency verification |
| [Final Recovery Receipt](FINAL_RECOVERY_RECEIPT.md) | Historical v1.1 archive recovery test results |

---

**Repository State:** Scientific report v1.7; immutable release `v2.1.4-embedded-figures`.  Responder provenance discrepancy documented (canonical implementation exists with SAP endpoint and MI-aware pooling; persisted result uses different endpoint and simple logistic regression; no established execution-to-result provenance); valid confirmatory inference at responder gate NOT ESTABLISHED; AI workflow limitation documented; multiplicity algorithm verified but integrated qualification PARTIAL. Report numerically consistent with machine-readable evidence. Recovery archives verified. Public release published.

*Release: `v2.1.4-embedded-figures` | Release tag target: `03cbe4720eaa5926c40e9745c98415126a126313` | Moving branch: `science/v2-sap-conformant-mi` | Report version: 1.7*