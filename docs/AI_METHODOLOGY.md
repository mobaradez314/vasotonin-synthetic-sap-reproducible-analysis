# VASOTONIN Synthetic Clinical Trial — AI Methodology

**Publication:** Owner-accepted, path-sanitised manuscript (`v2.3.0-final-publication`). [Acceptance and artifact hashes](OWNER_ACCEPTANCE.md). Historical paths and result identities below describe the scientific development record. They are not download links or evidence of a new execution. See [reproducibility A–E](REPRODUCIBILITY.md) for public scope.

**Overall Workflow Characterisation:** Supervised, knowledge-grounded, agent-assisted synthetic clinical research workflow with transparent scientific assurance and documented limitations.

---

## 1. Workflow Overview

The Vasotonin synthetic clinical trial study was executed as a comprehensive demonstration of an AI-assisted clinical research workflow. The Hermes agent (Nous Research) performed statistical implementation, computational execution, verification, and report generation under human and external-LLM supervision. The study is entirely synthetic — no real patients, drug, or clinical data were involved.

---

## 2. Workflow Stages and Responsibilities

| Stage | Owner-Defined Objectives | Hermes Role | Human/External Role |
|-------|-------------------------|-------------|---------------------|
| **SAP Development & Approval** | Define all analysis decisions prospectively | Implement machine-readable SAP requirements; extract specifications | Owner froze SAP v2.0 (`inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx`, SHA256: `fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a`) |
| **Synthetic Dataset Preparation** | Generate frozen, reproducible dataset | Execute deterministic generator (SEED=20261123); verify integrity checks | Owner approved frozen CSV (SHA256: `82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd`) |
| **Knowledge Retrieval** | Ground methodological decisions in evidence | Vault-first retrieval from two registered Obsidian vaults; targeted external retrieval for gaps | Human-supervised external ChatGPT review for identified gaps |
| **Statistical Implementation** | Implement all SAP-specified analyses | Generate all statistical code (MMRM, MI, MNAR, responder, multiplicity, safety, simulation) | External review of implemented methods vs SAP |
| **Computational Execution** | Run all analyses on frozen data | Execute MMRM, MI, MNAR, responder, multiplicity, simulation (4,000 analyses) | Monitor execution; verify completion |
| **Autonomous Verification** | Self-check results against requirements | Historical regression and mutation test receipts; independent aggregation from raw NPZ; cross-check with R `mmrm` | Independent verification of critical results (responder pooling, MMRM) |
| **Iterative Correction** | Fix identified defects | Multiple correction cycles (C31→C34→C35→C36→C43) | External review identified material discrepancies after completion claims |
| **Human Supervision** | Strategic direction, acceptance | Execute assigned tasks | Define objectives; approve SAP, dataset, figures; authorize publication |
| **External ChatGPT Scientific Review** | Independent scientific critique | Receive and implement corrections | Human-supervised; identified: multiplicity hierarchy, responder definition, simulation requirements, clinical meaningfulness, provenance discrepancies, AI workflow limitations, figure integrity |
| **External Deterministic Figure Correction** | Fix figure presentation defects | Generate initial figures | ChatGPT-supervised vector-level corrections for Figures 1, 2, 4, 7 using C27 baselines |
| **External Deterministic Report Production** | Produce final report formats | Provide canonical Markdown and approved figures | External implementation of PDF/DOCX/HTML/MD from canonical source |
| **Final Owner Acceptance** | Authorize publication | Prepare publication deliverables | Explicit approval of final manuscript |

---

## 3. Two-Vault Knowledge Architecture

### 3.1 hermes-second-brain (Regulatory/Methodological Vault)
- **Scope:** FDA/ICH guidelines, statistical methodology references, clinical trial design principles
- **Content:** ~1,900+ documents including ICH E9(R1), FDA Missing Data Guidance, EMA guidelines, Rubin's MI theory, Kenward–Roger papers, Barnard–Rubin DF, CONSORT 2025
- **Role:** Primary source for methodological decisions (covariance structure, MI specification, multiplicity control, estimand framework)
- **Access:** Embedded local retrieval via Hermes vault-first design

### 3.2 hermes-wiki (Technical/Implementation Vault)
- **Scope:** Technical documentation, implementation patterns, software references
- **Content:** mmrm R package documentation, mice R package, statsmodels Python, MICE algorithms, PMM donor pools, simulation patterns
- **Role:** Primary source for implementation decisions (function signatures, parameter defaults, convergence criteria, cache keys)
- **Access:** Embedded local retrieval via Hermes vault-first design

### 3.3 Combined Vault-First Design
- Both vaults registered as combined primary knowledge resource
- Retrieval attempted from vaults first; external web search only for documented gaps
- **Limitation:** Complete decision-time retrieval provenance not established for every methodological assertion
- Historical source records reference `evidence/web_open/search_receipts.json`

---

## 4. Targeted External Retrieval for Knowledge Gaps

External retrieval was used reactively for specific documented gaps:

| Gap Identified | External Source | Retrieval Receipt |
|----------------|-----------------|-------------------|
| FDA Missing Data Guidance details | FDA.gov | `evidence/web_open/search_receipts.json` |
| ICH E9(R1) estimand wording | ICH database | `evidence/web_open/search_receipts.json` |
| mmrm R package KR implementation | CRAN/mmrm docs | `evidence/web_open/search_receipts.json` |
| Barnard–Rubin DF formula | Biometrika 1999 | `evidence/web_open/search_receipts.json` |
| Firth logistic regression details | Statistical literature | `evidence/web_open/search_receipts.json` |

**Limitation:** External retrieval was not exhaustive; used only for identified gaps. No claim of comprehensive literature coverage.

---

## 5. Verification Approach

### 5.1 Machine-Readable Requirements
- SAP requirements extracted to `requirements_spec.json` (20,714 bytes, SHA256 in audit)
- Each requirement mapped to implementation and test
- Enables automated compliance checking

### 5.2 Regression Test Suite (164 Tests)
- Coverage: MMRM covariance, MI pooling, MNAR delta, responder quasi-separation, multiplicity, safety
- Historical test counts do not certify the final manuscript and were not rerun here
- Tests verify numerical correctness against preserved authoritative results

### 5.3 Historical mutation testing
- Mutations: MMRM covariance structure, MI pooling method, MNAR delta sign, responder quasi-separation handling
- The historical campaign reported 11/11 kills; that count does not distinguish scientific assertion failures from setup failures
- No candidate-bound mutation suite was run for this documentation integration

### 5.4 Independent Aggregation from Raw NPZ
- Simulation: 4,000 NPZ replicates independently aggregated
- No reliance on intermediate summary files
- Serial vs. 4-worker parallel equivalence verified (bias diff=0.0, coverage diff=0.0)

### 5.5 Cross-Check with R `mmrm` Package
- Primary, DBP, HR MMRM results independently computed in R
- Python approximate-KR results preserved separately for historical comparison
- Authoritative report results use R full-KR

### 5.6 Checkpoint/Recovery Validation
- Simulation: 12 checkpoints, restart safety validated (10/10 replicates, no duplicates)
- MI: Version-aware cache with LOCKED, NO_REUSE policy
- Archive backup (2.37 MB) restore test PASS, exact checksum match

---

## 6. Critical Limitations of Autonomous Verification

### 6.1 Autonomous Verification Did Not Detect Every Material Defect
Multiple Hermes completion claims preceded external scientific review that identified material discrepancies:
- C31: Multiplicity hierarchy incorrect (tested sequence vs SAP sequence)
- C31: Responder definition incorrect (SBP reduction threshold vs SAP dual-target)
- C31: Simulation requirements misrepresented (derived criteria vs literal SAP wording)
- C31: Clinical meaningfulness claims unsupported
- C31: Responder provenance discrepancy (canonical vs persisted implementation)
- C31: AI workflow limitations understated
- C34: Figure integrity issues (C27 reconciliation needed)
- C35: Simulation denominator errors

### 6.2 Some Completion Assessments Were False Positives
- Autonomous "all tests pass" did not equate to scientific correctness
- Report narrative defects not caught by numerical tests
- Figure presentation regressions not detected by numerical verification

### 6.3 External Review Identified Consequential Problems
Human-supervised ChatGPT review was essential for:
- Correcting the fixed-sequence multiplicity hierarchy to match SAP §8.1 exactly
- Correcting responder definition to SAP dual-target (SBP<140 AND DBP<90)
- Using literal SAP wording for simulation requirements
- Removing/qualifying clinical meaningfulness claims
- Documenting responder provenance discrepancy
- Documenting AI workflow limitations transparently
- Correcting figure integrity against C27 owner-approved baseline

### 6.4 Four Final Figure Pairs Required Externally Controlled Corrections
- Figures 1, 2, 4, 7: Externally corrected under ChatGPT supervision using original C27 vector PDFs as visual baselines and authoritative numerical results
- Correction code (`fix.py`) and displacement documentation (`forest_geometry.json`) preserved in external figure package
- All 22 asset hashes verified

### 6.5 Final Report Production Required Externally Controlled Implementation
- C43 Markdown was an intermediate scientific manuscript
- External production assembled the manuscript formats with the approved figures; Table 3 was restored from supplied SAP excerpts
- The [production implementation](../reports/build.py) and [dependency notes](../reports/PRODUCTION.md) accompany the [accepted exports](OWNER_ACCEPTANCE.md); the later sanitisation is recorded separately

### 6.6 Seven Figure Pairs Preserved Unchanged
- Figures 3, 5, 6, 8, 9, 10, 11: Preserved byte-for-byte from owner-accepted C27 assets
- No corrections needed; visual design and numerical content verified

---

## 7. Demonstrated vs. Unestablished Capabilities

| Capability | Demonstrated | Unestablished |
|------------|--------------|---------------|
| End-to-end statistical pipeline implementation | ✓ MMRM, MI, MNAR, responder, multiplicity, safety, simulation | — |
| Vault-first knowledge retrieval | ✓ Two registered vaults as primary resource | Complete decision-time retrieval trace |
| Independent numerical verification | ✓ Serial/parallel equivalence, mutation testing, raw NPZ aggregation | — |
| Computational preservation & recovery | ✓ Atomic NPZ + JSON checkpoints + tar.gz archive + Git checkpoint | — |
| Parallel execution | ✓ 6-worker ProcessPoolExecutor, 1.96× speedup | — |
| Reproducibility infrastructure | ✓ Fixed seeds, atomic NPZ, JSON checkpoints, documented provenance gaps | — |
| Autonomous scientific self-correction | ✗ Multiple false completion claims; external review essential | — |
| Figure presentation quality | ✗ Autonomous generation had regressions; external correction needed | Autonomous figure QC |
| End-to-end report production | ✗ External implementation required for final formats | Autonomous PDF/DOCX/HTML generation |
| Confirmatory responder analysis | ✗ Post hoc Firth; fit convergence unverified; MI convergence unresolved; SAP eligibility not established | — |
| Current-method simulation validation | ✗ Historical campaign only (Python approximate-KR) | R full-KR/Firth pipeline validation |
| Pure MNAR operating characteristics | ✗ MNAR scenarios perturb outcomes on MAR missingness | Pure MNAR isolation |

---

## 8. Historical AI model and provider attribution

The following are project attributions, not independently verified per-call execution receipts. The external reviewer was human-supervised; its exact routing is not established here.

| Task | Model | Provider |
|------|-------|----------|
| Statistical code generation | Nemotron-3-Ultra | OpenRouter (NVIDIA) |
| Scientific reasoning | Nemotron-3-Ultra | OpenRouter (NVIDIA) |
| Report drafting | Nemotron-3-Ultra | OpenRouter (NVIDIA) |
| Code verification | Qwen-2.5-Coder | OpenRouter (Alibaba) |
| Vault retrieval | Embedded (local) | Hermes Agent |
| Figure generation (C43 integration) | Nemotron-3-Ultra | OpenRouter (NVIDIA) |
| External figure correction (4 figures) | Human-supervised ChatGPT | External review; routing not established |

---

## 9. Intended Publication Message

> **A supervised, knowledge-grounded, agent-assisted synthetic clinical research workflow, with transparent scientific assurance and documented limitations.**

This study demonstrates that an AI agent can implement a complete clinical trial statistical analysis pipeline — from frozen SAP and synthetic data through primary analysis, sensitivity analyses, multiplicity control, and simulation validation — when grounded in domain knowledge vaults and subjected to rigorous external supervision. The workflow achieved preserved, reproducible computational artifacts but required essential human and external-LLM intervention to reach publication-standard scientific integrity.

**Key differentiators from "fully autonomous" claims:**
- External scientific review identified consequential errors after autonomous completion claims
- Four figures required externally controlled vector-level corrections
- Final report production required externally controlled implementation
- Responder confirmatory eligibility remains unresolved despite numerical significance
- Historical simulations do not validate current-method pipeline
- All limitations transparently disclosed in SCIENTIFIC_QUALIFICATION.md

---

## 10. Provenance Management Limitation

**Observed workflow limitation:** Earlier publication claims mixed historical responder results with a later Firth/MI result. C30 reconstructed 100 per-imputation numeric records but did not preserve a fully qualified execution-time fit receipt: the supplied Firth routine has no explicit convergence status and permits silent numerical fallbacks. Conditional pooling verification is not equivalent to fit or SAP confirmatory qualification. Human/external review exposed this discrepancy.

The synthetic AI-assisted demonstration is not described as fully autonomous or independently validated end-to-end.

---

## 11. Why Successful Code Generation ≠ Validated Scientific Results

The Hermes agent successfully generated syntactically correct, numerically executable statistical code. However, scientific validity requires:
1. Correct methodological choices grounded in evidence
2. Proper execution-to-result provenance
3. Verification against independent references
4. Self-correction that identifies and resolves inconsistencies
5. External scientific review of the integrated analysis

Code generation alone does not guarantee these properties.

---

## 12. Why Computational Completion ≠ Scientific Qualification

A completed historical simulation campaign and numeric responder pooling do not prove scientific qualification of current methods. The Firth fit lacks independent convergence/fallback verification; post hoc eligibility and 10-iteration MI convergence remain unresolved. Independent review of actual packaged reports is required.

---

## 13. Why Agent-Reported Success Requires Independent Artifact Verification

Multiple Hermes completion claims preceded external scientific review that identified material discrepancies. Independent artifact verification (direct inspection of committed source code, numerical results, and Git history) was essential to establish the true scientific state.
