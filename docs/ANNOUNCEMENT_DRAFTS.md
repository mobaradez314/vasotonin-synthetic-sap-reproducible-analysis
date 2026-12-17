# Unpublished LinkedIn and Release Announcement Drafts

**These are draft communications for review. DO NOT PUBLISH without explicit approval.**

---

## Short LinkedIn Post (≈300 words)

VASOTONIN V2: A knowledge-augmented AI demonstration of synthetic clinical trial analysis — now with artifact-level acceptance after external review.

**What this is:** A fully synthetic hypertension trial (272 simulated participants) analysed by an AI agent (Hermes) using two private Obsidian knowledge vaults as its primary scientific resource, with targeted external retrieval, Python/R execution, iterative self-correction, and multiple rounds of external LLM/human scientific review.

**What was delivered:** A complete statistical pipeline — MMRM with full Kenward–Roger inference (R mmrm), MAR multiple imputation, MNAR delta/J2R sensitivity, fixed-sequence multiplicity, dual-target responder analysis with post hoc Firth penalisation, and a 4,000-analysis historical simulation campaign — frozen, verified and documented.

**What the external review found:** The immutable C30 publication package contained contradictory PDF narrative (page 5: "Three endpoints" vs "Two endpoints"; pages 16/26: malformed text). The corrected C31 package was independently checked: same executable verifier rejects C30 (exit 1) and accepts C31 (exit 0), with CRC, source hashes, figure embeddings, page geometry and narrative all verified.

**Scientific qualification: PARTIALLY_QUALIFIED.** Primary SBP and DBP are confirmatory eligible. The responder result is supportive only; its underlying Firth fits and confirmatory gate eligibility are NOT ESTABLISHED. MAR MI convergence is not established. The simulation assessed an earlier pipeline (HISTORICAL_ONLY). No clinical efficacy/safety claim is made — Vasotonin is fictional.

**AI methodology transparency:** The agent wrote all code, tests and documentation; self-corrected 15 CI failures; but repeated PASS declarations missed defects. External ChatGPT-assisted review under human supervision identified material multiplicity, simulation and responder provenance issues. Specific vault-note-to-method influence is NOT DEMONSTRATED. The process is not described as fully autonomous.

**Reproducibility:** Four levels distinguished — artifact verification (hashes, ZIP), report reproduction (no models), numerical re-execution (NOT ESTABLISHED from clean checkout), and agent reasoning (private vaults, not replayable). The accepted C31 baseline is local; a public release requires separate approval.

**Repository:** https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis

#SyntheticClinicalTrial #AIinScience #ReproducibleResearch #ClinicalTrialStatistics #MMRM #MultipleImputation #KnowledgeAugmentedAI

---

## Long Technical LinkedIn Post (≈800 words)

### VASOTONIN V2: When an AI Agent Runs a Synthetic Clinical Trial — and External Review Catches What It Missed

I'm sharing the completion of a methodological demonstration: a synthetic Phase 3 hypertension trial analysed end-to-end by a knowledge-augmented AI agent, with full external scientific/technical review and artifact-level publication integrity acceptance.

**The setup**
- Fictional medicine "Vasotonin" vs placebo, 272 simulated participants, 12 sites, 12 weeks
- Frozen SAP v2.0 and synthetic dataset (SEED=20261123) — no real patient data
- Two private Obsidian vaults (`hermes-second-brain`, `hermes-wiki`) as combined primary knowledge resource
- Hermes Agent (Nemotron 3 Ultra via OpenRouter) for implementation, testing, verification, documentation
- Human supervisor: study objective, SAP approval, release authority
- External review: ChatGPT-assisted scientific/technical challenge under human supervision

**The statistical pipeline (prespecified SAP, then deviations documented)**
1. **Primary:** MMRM REML, unstructured covariance, full Kenward–Roger inference via R `mmrm` 0.3.19 (SBP: −3.389 mmHg, p=0.00076; DBP: −2.513 mmHg, p=5.3e-05)
2. **Supporting:** MAR MI (100 imputations, simplified PMM, Week 12 only) — convergence NOT_ESTABLISHED at 10 iterations
3. **MNAR sensitivity:** Delta-adjusted (−10 to +10, all nominally significant); J2R (30 imputations, HC3 variance)
4. **Multiplicity:** Fixed-sequence SBP → DBP → Responder → HR at α=0.05
5. **Responder:** Dual-target (SBP<140 & DBP<90), MI-aware logistic regression, Barnard–Rubin pooling. Post hoc Firth penalisation for quasi-complete separation. Pooling arithmetic independently verified **conditional on supplied 100 records** (RD +0.106, p=0.0246; OR 2.030, p=0.0277). Underlying fits and Gate 3 eligibility: NOT ESTABLISHED.
6. **HR:** +1.006 bpm, p=0.092 — descriptive, not tested (hierarchy stops at unresolved responder gate)
7. **Simulation:** 4,000 historical analyses (12 scenarios). Qualified within MCSE for the **earlier** pipeline. HISTORICAL_ONLY for corrected full-KR/Firth methods.

**What the external review caught**
The C30 "publication-ready" package had been through multiple agent PASS declarations. External review found:
- PDF page 5: both "Three endpoints met multiplicity-controlled confirmatory criteria" AND "Two endpoints met..."
- Page 16: "bias-reduced, bias-reduced (not guaranteed unbiased in finite samples).)."
- Page 26: "samples)).ory (p = 0.0246)"
- Stale simple-logistic responder OR 2.088/p=0.058 propagated as current result
- Simulation "QUALIFIED" claim for corrected methods
- Missing provenance links between canonical code and persisted results

**The C31 fix**
- Complete report narrative rewrite (17 sections, 19 tables, 11 figures preserved)
- Figures 4 and 7 re-rendered from preserved values; Figure 7 shows unresolved Gate 3/4
- Same executable verifier: rejects immutable C30 (exit 1), accepts actual C31 (exit 0)
- Zero new scientific computation
- PARTIALLY_QUALIFIED preserved; no status upgrade

**AI methodology boundaries (explicitly documented)**
- Agent: all code, tests, docs, CI, self-correction (15 CI failures → fixes)
- Human: objective, frozen inputs, approval, supervision
- External LLM: scientific challenge identifying material defects agent missed
- Vault grounding: intended two-vault design; specific note-to-method influence NOT DEMONSTRATED
- Model attribution: Nemotron 3 Ultra fallback; GPT-6 Astra configured; pretrained knowledge not isolated
- Not fully autonomous — external correction and human decisions were essential

**Reproducibility: four distinct levels**
A. Artifact verification: hashes, ZIP CRC, 16 source identities — VERIFIED locally
B. Report reproduction: one Markdown, preserved figures, Pandoc/WeasyPrint — TESTED in isolated env
C. Numerical re-execution: frozen inputs + code exist; clean-checkout equivalence NOT ESTABLISHED
D. Agent reasoning replay: private vaults + decision-time logs not public — NOT DEMONSTRATED

**The repository** (C31 baseline local, proposed `v2.2.0-c31-reproducible-demo` tag pending approval):  
https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis

**Key files to review**
- `reports/VASOTONIN_Clinical_Study_Report.md` — accepted C31 report
- `reports/C31_scientific_source_manifest.json` — 16 hash-bound source identities
- `scripts/verify_report_formats.py` — fail-closed verifier (rejects C30, accepts C31)
- `docs/AI_METHODOLOGY.md` — roles, boundaries, correction history
- `docs/study-limitations.md` — per-limitation table with real-study impact
- `docs/REPRODUCIBILITY.md` — clean-checkout assessment with NOT_ESTABLISHED boundaries
- `tests/test_c31_publication_integrity.py` — C31 PASS, C30 REJECT, mutation tests

This is a methodological demonstration of AI-assisted scientific analysis with transparent limitations, not a clinical development programme. No efficacy, safety, regulatory or clinical claim is made for Vasotonin.

#AIinClinicalResearch #ReproducibleScience #SyntheticData #StatisticalProgramming #MMRM #MultipleImputation #ExternalReview #ResearchTransparency

---

## Short GitHub Release Announcement (for release body)

### VASOTONIN V2 — C31 Accepted Clinical Report & C32 Release Preparation

**This is a local release candidate. No public release has been published. The `v2.2.0-c31-reproducible-demo` tag does not yet exist.**

**Accepted C31 baseline (commit `2fe58fd7e4f5b36157ccc48627afcbf2d1746b6c`):**
- Complete clinical study report with all C30 PDF defects corrected
- Four-format exports verified (Markdown, HTML, DOCX, PDF)
- 16 scientific source identities hash-bound in `C31_scientific_source_manifest.json`
- Publication integrity verifier accepts actual C31 archive; rejects immutable C30 archive
- Zero new scientific computation (`NEW_SCIENTIFIC_COMPUTATION_SECONDS = 0`)
- Scientific qualification: `PARTIALLY_QUALIFIED`
- Responder: supportive only; confirmatory eligibility `NOT_ESTABLISHED`
- MAR MI convergence: `NOT_ESTABLISHED`
- Simulation: `HISTORICAL_ONLY` for corrected pipeline

**C32 documentation additions (this branch):**
- `README.md` — C31-qualified overview with 4 reproducibility levels
- `docs/AI_METHODOLOGY.md` — AI agent role, model attribution, human/external supervision
- `docs/study-limitations.md` — Per-limitation table with real-study impact
- `docs/REPRODUCIBILITY.md` — Clean-checkout assessment (A/B/C levels)
- `CHANGELOG.md` — Complete history
- `CITATION.cff` — Updated to C31 commit and scope
- `scripts/verify_report_formats.py` — C32 portability (relative archive paths only)
- `scripts/reproduce_report.py` — Portability fix (no workstation-specific paths)
- `tests/test_c31_publication_integrity.py` — C31 PASS, C30 REJECT, mutation tests
- `docs/C31_ACCEPTED_ARTIFACTS.sha256` — 21 artifact checksums
- `scientific_evidence/responder_execution_evidence.json` — 100 accepted records

**Proposed release assets:**
- `VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.zip` + `.acceptance.json`
- Four-format report + 22 figure files
- Frozen inputs, preserved results, documentation, verification tools

**Outstanding before publication:**
- Owner review of private vault content in Git history (no history rewrite authorised)
- Remote branch reconciliation (local C31 diverges from public default branch)
- CI evidence bound to exact approved target commit
- Explicit user approval for tag creation and release publish

**Do not check out `v2.1.4-embedded-figures` (tag `03cbe472...`) for C31 — it is a historical release.**
