# VASOTONIN Synthetic Clinical Trial Analysis

**Owner-accepted clinical study report:** [PDF](reports/report.pdf) · [Word](reports/report.docx) · [HTML](reports/report.html) · [Markdown](reports/report.md). [Acceptance record and exact hashes](docs/OWNER_ACCEPTANCE.md).

Vasotonin is hypothetical. This synthetic trial illustrates what a supervised AI agent can implement and what independent review still has to establish. No real patients were treated. The results are not evidence of clinical efficacy or safety.

## 2. What Scientific Question Was Investigated?

**Primary Question:** In a hypothetical parallel-group, randomized, double-blind, placebo-controlled trial of 272 adults with uncontrolled hypertension (SBP 140–180 mmHg), does Vasotonin 10 mg once daily demonstrate superiority over placebo in reducing seated systolic blood pressure (SBP) at Week 12?

**Secondary Questions:** Effects on diastolic BP (DBP), heart rate (HR), and BP control responder rate (SBP <140 AND DBP <90 mmHg at Week 12), with missing-data sensitivity analyses (MAR, MNAR) and historical operating-characteristic simulations.

---

## 3. What Did Hermes Accomplish?

The Hermes AI agent (Nous Research) executed a clinical trial statistical analysis pipeline under human and external-LLM supervision:

| Accomplishment | Evidence |
|----------------|----------|
| **Frozen SAP implementation** | Design specification: SAP v2.0 (SHA256: `fcc0fe23...`) |
| **Synthetic dataset generation** | Deterministic generator (SEED=20261123), frozen CSV (SHA256: `82abced9...`) |
| **Primary analysis** | R `mmrm` 0.3.19 full Kenward–Roger MMRM: **−3.39 mmHg** (95% CI: −5.35, −1.43; p=0.0008) |
| **Supporting MAR MI** | 100 imputations, 10 iterations: **−3.33 mmHg** (95% CI: −5.32, −1.33; p=0.0012) |
| **Secondary DBP** | Full KR MMRM: **−2.51 mmHg** (95% CI: −3.71, −1.31; p=0.00005) |
| **Secondary HR** | Full KR MMRM: **+1.01 bpm** (95% CI: −0.166, +2.177; p=0.0922) |
| **Responder endpoint** | Post hoc Firth/MI pooled: RD 0.106 (95% CI: 0.014, 0.198; p=0.024602) |
| **MNAR sensitivity** | Delta-adjusted (δ∈[−10,+10]): significance maintained; J2R: −6.47 mmHg (p=0.00037) |
| **Multiplicity control** | Fixed-sequence: Gates 1 (SBP) & 2 (DBP) confirmatory; Gate 3 (Responder) NOT_ESTABLISHED; Gate 4 (HR) not eligible |
| **Historical simulation** | 4,000 analyses preserved (Python approximate-KR pipeline only) |
| **Figure integrity** | 11 figures (4 externally corrected, 7 preserved byte-for-byte from C27 owner-approved baseline) |
| **Report production** | Four accepted exports; production and subsequent path sanitisation documented separately |

---

## 4. How Were the Two Knowledge Vaults Used?

The workflow employed a **vault-first design** combining two registered Obsidian vaults as the intended primary knowledge resource:

| Vault | Scope | Role |
|-------|-------|------|
| **hermes-second-brain** | FDA/ICH guidelines, statistical methodology, clinical trial design principles | Primary source for methodological decisions (covariance structure, MI specification, multiplicity, estimands) |
| **hermes-wiki** | Technical documentation (mmrm, mice, statsmodels), implementation patterns | Primary source for implementation decisions (function signatures, parameters, convergence criteria) |

**Limitation:** Complete decision-time retrieval provenance is not established for every methodological assertion. Targeted external retrieval supplemented documented gaps (historical retrieval receipts are not a public decision-by-decision audit trail).

---

## 5. What Were the Principal Findings?

| Endpoint | Result | Classification |
|----------|--------|----------------|
| **Primary SBP (MMRM full KR)** | −3.39 mmHg (95% CI: −5.35, −1.43; p=0.0008) | **CONFIRMATORY** |
| **Supporting MAR MI SBP** | −3.33 mmHg (95% CI: −5.32, −1.33; p=0.0012) | Supporting sensitivity |
| **Secondary DBP (MMRM full KR)** | −2.51 mmHg (95% CI: −3.71, −1.31; p=0.00005) | **CONFIRMATORY** |
| **Secondary HR (MMRM full KR)** | +1.01 bpm (95% CI: −0.166, +2.177; p=0.0922) | Descriptive only |
| **Responder (Firth/MI pooled)** | RD 0.106 (95% CI: 0.014, 0.198; p=0.024602) | Supportive / Confirmatory NOT_ESTABLISHED |
| **MNAR delta-adjusted** | Significance maintained δ∈[−10,+10]; no tipping point | Qualified sensitivity |
| **J2R** | −6.47 mmHg (95% CI: −9.99, −2.94; p=0.00037) | Sensitivity only |

**Key Qualification:** The SBP treatment effect (−3.39 mmHg) is smaller than the original 6 mmHg planning assumption. No clinical efficacy claim is made.

---

## 6. What Scientific Qualifications Remain?

| Issue | Status | Implication |
|-------|--------|-------------|
| **Overall Scientific Qualification** | PARTIALLY_QUALIFIED | Transparent limitation disclosure; does not prevent publication |
| **SAP Compliance** | PARTIAL | Primary/secondary MMRM compliant; responder, MI convergence, simulation scope have deviations |
| **Responder Confirmatory Eligibility** | NOT_ESTABLISHED | Post hoc Firth; fit convergence unverified; 10-iter MI convergence unresolved; SAP eligibility not established |
| **HR Interpretation** | DESCRIPTIVE_ONLY | No confirmatory Gate 4 eligibility downstream of unresolved Gate 3 |
| **MI Convergence** | NOT_ESTABLISHED (10-iter) | R-hat >1.01 for multiple variables; 20-iter diagnostics separate and descriptive |
| **Historical Simulations** | HISTORICAL_ONLY | Validate Python approximate-KR only; NOT current R full-KR/Firth pipeline |
| **MNAR Scenarios** | DESIGN LIMITATION | Perturb outcomes on MAR missingness; pure MNAR not isolated |
| **Execution Provenance** | INCOMPLETE | Post-execution source modification; no persisted execution log |
| **Knowledge Retrieval Provenance** | INCOMPLETE | Decision-time trace not established for every assertion |
| **Figure 4** | GRAPHICAL APPROXIMATION | ~0.182 PDF points displacement documented in `reports/figure_provenance/forest_geometry.json` |
| **External Intervention** | REQUIRED | 4 figures externally corrected; final report production externally implemented |

**See the [scientific qualification](docs/SCIENTIFIC_QUALIFICATION.md) for the evidence behind these limits.** A scientifically imperfect but accurately reported study is publishable; a misleadingly reported study is not.

---

## 7. What External Supervision Was Required?

| Supervision Type | Role | Impact |
|------------------|------|--------|
| **Human Owner** | Strategic direction; SAP approval; dataset approval; figure approval; publication authorization | Defined objectives; accepted all frozen artifacts |
| **External ChatGPT (Human-Supervised)** | Scientific review of report narratives, methods, figures | Identified material discrepancies after autonomous completion claims: multiplicity hierarchy, responder definition, simulation requirements, clinical meaningfulness, provenance discrepancies, AI workflow limitations, figure integrity |
| **External Deterministic Figure Correction** | Vector-level correction of Figures 1, 2, 4, 7 using C27 baselines | Four figures corrected under ChatGPT supervision; 7 figures preserved unchanged |
| **External Deterministic Report Production** | PDF/DOCX/HTML/MD generation from canonical source | External production implementation, followed by the documented path sanitisation |

**The workflow is accurately described as: supervised, knowledge-grounded, agent-assisted — not fully autonomous.**

---

## Read, verify and cite

- [Traceability](docs/TRACEABILITY.md) connects the SAP, frozen dataset and historical numerical records to the report tables and [approved figures](reports/figures/). Historical source paths identify evidence, not a promise that every record is distributed here.
- [Scientific qualification](docs/SCIENTIFIC_QUALIFICATION.md) and the [SAP deviation register](audit/SAP_DEVIATION_REGISTER.md) explain the boundary between numerical results and confirmatory conclusions.
- [AI methodology](docs/AI_METHODOLOGY.md) describes Hermes, the two private knowledge resources, external review and the limits of decision-time attribution.
- [Reproducibility A–E](docs/REPRODUCIBILITY.md) distinguishes inspecting frozen results, regenerating the report, rerunning the analysis, repeating simulation and replaying the private agent process. The [production notes](reports/PRODUCTION.md) and [production script](reports/build.py) apply only to report rendering. Use a disposable copy.
- Scientific materials: [frozen SAP](inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx), [synthetic dataset](inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv), [generator](inputs/frozen/VASOTONIN_generate_corrected_v2.py), [Python analysis](src/), [R full-KR validation](scripts/r_validation_mmrM.R), [numerical results](results/), [responder execution evidence](scientific_evidence/responder_execution_evidence.json), and [historical simulation summary](results/simulation_full_R37_optB/simulation_summary.json).
- For exact file membership use the [release manifest](release-manifest.json) and the [read-only verifier](verification/verify_manifest.py). The [publication closure register](audit/FINAL_PUBLICATION_CLOSURE.json) distinguishes manuscript acceptance from release verification.

**Citation:** Marc-Olivier Baradez, *VASOTONIN Synthetic Clinical Trial: Statistical Analysis with AI-Assisted Workflow*, publication version `v2.3.0-final-publication`. See [CITATION.cff](CITATION.cff) and the [MIT license](LICENSE).
