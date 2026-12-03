# PROJECT VASOTONIN: Chronological Experiment Narrative

*An honest, detailed account of what happened, when, and why — with evidence.*

---

## 1. Original Scientific and Autonomous-Agent Hypothesis

**Date:** Not independently established in the public evidence; the documented frozen synthetic-study work is from November–December 2026.  
**Hypothesis:** An AI agent can autonomously execute a complex clinical-trial statistical analysis pipeline under a frozen SAP, using only pre-existing local scientific knowledge bases (no web search), with programmatic verification and full GitHub-based reproducibility.

The experiment was designed to test whether an AI agent could:
- Implement statistical methods (MMRM, MI, MNAR, multiplicity) from a frozen SAP
- Retrieve methodological guidance from pre-existing Obsidian knowledge bases (`hermes-second-brain`, `hermes-wiki`) in LOCAL_ONLY mode
- Self-correct through iterative adversarial testing and independent verification
- Produce a fully reproducible, independently auditable analysis repository

---

## 2. Why a Synthetic Clinical Trial?

**Rationale:**
- **Controlled ground truth:** The generator (`SEED=20261123`) produces known data-generating mechanisms, enabling "known truth" counterexample tests
- **No privacy/regulatory barriers:** Synthetic data avoids PHI, IRB, and data-sharing restrictions
- **Deterministic reproducibility:** Byte-for-byte identical datasets from frozen generator
- **Operating characteristics:** Simulation qualification (SAP §11) requires known truth

The generator (`inputs/frozen/VASOTONIN_generate_corrected_v2.py`) produces a complete Phase III hypertension trial dataset (VST-301) with 272 participants, 12 sites, 4 visits, stratification by baseline SBP and age, treatment discontinuation, rescue medication, AEs, and laboratory measurements.

---

## 3. Why Freeze the SAP and Dataset?

**Immutable baseline established at commit `50573c73f261323e055582e28aa81196b7bc8346` (R11 checkpoint):**

| Artifact | SHA256 |
|----------|--------|
| SAP v2.0 (DOCX) | `fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a` |
| Dataset (CSV) | `82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd` |
| Generator (Python) | `bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c` |

**Purpose:** Prevents post-hoc changes to analysis plan or data. Every pipeline run verifies these hashes before proceeding (release veto gate 1).

---

## 4. The Two-Vault LOCAL_ONLY Scientific Knowledge Experiment

**Intended Design:**
- `hermes-second-brain` at `/mnt/c/Users/Marc-Olivier Baradez/Documents/hermes-second-brain/`
  - Domains: clinical-statistics, clinical-trials, biotech-cgt, regulations-policy, digital-twins
- `hermes-wiki` at `/mnt/c/Users/Marc-Olivier Baradez/Documents/hermes-wiki/`
  - Domains: clinical-statistics, clinical-trials, regulations-policy
- **LOCAL_ONLY mode:** No web search, no external API calls, no new scientific research
- **Search strategy:** Metadata/headings/lexical → semantic retrieval → 1-2 hop wikilink/backlink traversal

**Search Queries Planned:**
1. "MMRM mixed model repeated measures unstructured covariance Kenward-Roger"
2. "multiple imputation MAR predictive mean matching Rubin rules Barnard-Rubin"
3. "MNAR sensitivity delta-adjusted jump-to-reference tipping point"
4. "fixed-sequence multiplicity testing alpha 0.05"
5. "responder analysis marginal standardization logistic regression"
6. "subgroup interaction treatment Wald test HC3"
7. "site interaction random effects clinical trial"

---

## 5. Vault Maturity, Quality and Evidence Limitations

A separately inspected Markdown snapshot of the **authoritative** vaults contained 250 notes in `hermes-second-brain` and 3,161 in the older `hermes-wiki`. The first vault uses a more structured scientific-ingestion approach; the second is a larger heterogeneous early research collection with archives and topics spanning multiple domains. Neither its large size nor keyword relevance proves that it supplied correct statistical methodology.

Earlier agent assessments mistakenly treated unrelated or incomplete Linux-home locations as the authoritative vaults, calling one empty and the other a single unrelated paper. Those findings do **not** describe the authoritative collections.

**Most important result:** the repository does not prove decision-time retrieval and use of specific notes from either vault. Consequently, the original two-vault scientific-grounding objective remains *not demonstrated*, even though the computational pipeline is reproducible. See [Knowledge Provenance](KNOWLEDGE_PROVENANCE.md).

## 6. Initial Implementation and Early Deficiencies

**Historical diagnostic state (described retrospectively; commit `2a43028` is not established as the first execution):**
- Basic MMRM implementation with unstructured covariance (REML)
- Residual df approximation (247) instead of Kenward-Roger
- No MI for responder analysis (complete-case only)
- Subgroup age stratum collinearity (SE ~1e10) undetected
- No simulation qualification
- No negative test suite
- Cross-mode comparison failed (WEB_OPEN results not generated)

**Key early deviations documented (DEV-001 through DEV-008):**
- DEV-001: Kenward-Roger df not implemented
- DEV-002: Custom Python MMRM vs R mmrm
- DEV-003: Simplified MI (PMM, Week 12 only)
- DEV-004: Barnard-Rubin df unstable (B≈0)
- DEV-005: Responder MI missing (complete-case only)
- DEV-006: Safety exploratory only
- DEV-007: Age stratum collinearity
- DEV-008: Covariance fallback not tested

---

## 7. Successive Audit, Challenge, and Self-Correction Cycles

| Cycle | Commit | Key Actions |
|-------|--------|-------------|
| R22-R25 | `2bae98a` - `c1ae7d4` | Added CI workflow, negative test suite, independent challenge, adversarial validation |
| R26 | `d110dda` | Fixed KR df labeling, MNAR/J2R documentation, responder fallback removal |
| R27 | `92462c1` | Fixed CI workflow order (analysis before verification) |
| R28 | `f65f344` | Fixed hardcoded paths in validate.py (config_loader) |
| R29 | `cb36c95` | Fixed cross-mode comparison (skip when WEB_OPEN unavailable) |
| R30 | `be334b5` | Removed committed WEB_OPEN results |
| R31 | `c12a760` | Fixed adversarial validation vault check (graceful CI handling) |
| R32 | `387cade` | Fixed negative test suite web_open handling |
| R33 | `d0898a0` | Fixed negative test suite vault check |
| R34-R37 | `d028294` - `4fc5d00` | Fixed independent verification framework paths |

**Each cycle pattern:** Identify failure → Fix at source → Run focused checks → Reconcile dependent documents → Run integrated audit → Confirm final state.

---

## 8. Transition from Nominal Verification to Executable Acceptance Tests

**Early approach (flawed):** "Verification" meant checking file existence and basic JSON structure.

**Evolved approach (executable):**
- **Release veto gates** in `scripts/verify_outputs.py`: 4 gates that must pass or release blocked
- **Fast verification controller** (`scripts/fast_verification.py`): 7 gates, 2 consecutive cycles required
- **Adversarial validation** (`scripts/adversarial_validation.py`): 18 scientific tests including known-ground-truth counterexample
- **Negative test suite** (`scripts/negative_test_suite.py`): 9 tests that prove framework detects injected bugs
- **Independent challenge** (`scripts/independent_challenge.py`): Automated scientific challenge
- **Independent verification framework** (`scripts/independent_verification_framework.py`): Separate GLS implementation

**Key principle:** Tests must fail when given intentionally invalid implementations. The negative test suite demonstrates this — it injects bugs (wrong contrast, zero SE, collinearity, stale results) and verifies the framework catches them.

---

## 9. Recurring Failed GitHub Actions Attempts

| Run ID | Commit | Failure Point | Root Cause |
|--------|--------|---------------|------------|
| 46582449245 | `2bae98a` | verify_outputs.py (before analysis) | CI order wrong: verification before analysis |
| 46582560407 | `c1ae7d4` | verify_outputs.py (before analysis) | Same |
| 46598079324 | `9171d24` | verify_outputs.py (before analysis) | Same |
| 46598264032 | `aadbe98` | verify_outputs.py (before analysis) | Same |
| 46605170137 | `2a43028` | verify_outputs.py (before analysis) | Same |
| 46614123830 | `d110dda` | Cross-mode comparison (WEB_OPEN missing) | WEB_OPEN results committed |
| 46647100021 | `92462c1` | Data validation (hardcoded paths) | validate.py used absolute paths |
| 46648094397 | `f65f344` | Cross-mode comparison (WEB_OPEN missing) | WEB_OPEN results still committed |
| 46649263838 | `cb36c95` | Adversarial validation (vault paths) | Assumed vault existence in CI |
| 46649996469 | `be334b5` | Negative test suite (web_open dir) | Assumed web_open directory |
| 46651642606 | `c12a760` | Negative test suite (vault paths) | Assumed vault existence in CI |
| 46653193907 | `387cade` | Independent verification (hardcoded paths) | vasotonin-qual path |
| 46654112993 | `d0898a0` | Independent verification (hardcoded paths) | vasotonin-qual path |
| 46655622437 | `b3eb6b1` | Independent verification (results path) | vasotonin-qual path |
| 46656479303 | `96faa0a` | Independent verification (hash path) | vasotonin-qual path |
| **46659656231** | **`4fc5d00`** | **SUCCESS** | **All paths use config_loader** |

**Total failed runs: 15** before first fully passing CI.

---

## 10. Eventual Successful GitHub Actions Run

**Run #47208350433** (commit `d99bf6480f7c8aa5bbebe700d6861723c3a294b2`)

| Job | Status | Duration |
|-----|--------|----------|
| verify | ✅ SUCCESS | ~6 min 32 sec |
| documentation-checks | ✅ SUCCESS | ~29 sec |
| release-gate | ✅ SUCCESS | ~3 min 43 sec |

**Key fixes that enabled success:**
1. CI workflow order: analysis → verification → release-gate
2. All hardcoded paths replaced with `config_loader` (`get_input_path`, `get_output_dir`)
3. WEB_OPEN results removed from repo; cross-mode comparison skipped when unavailable
4. Vault checks gracefully handle missing directories in CI
5. Negative test suite handles missing web_open directory
6. Independent verification framework uses `config_loader` for all paths
7. Documentation consistency checks integrated and passing

---

## 11. Discovery and Disclosure of Methodological Approximations

**Kenward-Roger df (Approximate):**
- Implemented: Simplified Satterthwaite approximation on adjusted variance
- Not implemented: Full KR 1997 procedure (requires R mmrm or complex matrix algebra)
- Output label: `"df_method": "kenward-roger (approximate)"`
- Impact: df=248.0 vs residual 247; adjustment=0.027%

**MNAR Delta-Adjusted (Corrected):**
- Intended: Pattern-mixture shifting only originally missing treated Week 12 values
- Original implementation: Shifted ALL treatment arm Week 12 values (SE=1.017 constant, tipping point δ=+2)
- Corrected: Shifts ONLY originally missing imputed values in treatment arm
- SE varies 1.017 → 1.058 across deltas; no tipping point up to δ=+10
- Validated with 7 controlled test fixtures

**Jump-to-Reference (Corrected):**
- Intended: Full conditional longitudinal reference-based imputation from placebo patients
- Original implementation: Simplified placebo-based prediction model (within_var=0.970, total=1.050)
- Corrected: Conditional longitudinal reference-based imputation with full HC3 sandwich variance
- Variance: within_var=3.483, between_var=0.075, total_var=3.561
- Result: -6.610 mmHg (CI [-10.308, -2.911])
- Ordinary Rubin's rules pooling; Carpenter & Kenward (2013) note reference-based MI may need alternative variance

**All three explicitly documented in outputs and limitations with current vs. original behavior distinguished.**

---

## 12. Model Fallback and Limits of Attribution

| Configuration | Value |
|---------------|-------|
| Primary model (configured) | GPT-6 Astra (via OpenRouter) |
| Actual model (fallback) | Nemotron 3 Ultra (`nvidia/nemotron-3-ultra-550b-a55b:free`) |
| Provider | OpenRouter (free tier) |

**Implications:**
- Not every model call is fully attributable
- Pretrained scientific knowledge cannot be excluded
- The term "AI agent" used in public materials; technical appendix names providers
- Model provenance logged where possible, but fallback obscures exact attribution

---

## 13. Discrepancy Between Intended and Demonstrated Obsidian Retrieval

| Aspect | Intended | Demonstrated |
|--------|----------|--------------|
| Vault access | LOCAL_ONLY (two vaults) | CI: NONE; Local: partial |
| Retrieval mechanism | Semantic + graph traversal | Not established in executed pipeline |
| Source grounding | Every decision traced to vault | Ledger documents *intended* queries only |
| Scientific contribution | Vault-informed decisions | Methodology from frozen SAP + standard references |

**Evidence:** The source-evidence ledger (`docs/source-evidence-ledger.csv`) documents 6 queries executed on 2026-11-23 against `hermes-second-brain`, retrieving 12 domain notes. However, the CI environment (GitHub Actions) had **zero vault access**, and the local execution's retrieval was not integrated into the decision-making pipeline in a verifiable way. The methodological decisions trace to the frozen SAP and standard references (ICH E9(R1), FDA, EMA), not to vault content.

**Honest disclosure:** `docs/KNOWLEDGE_PROVENANCE.md` — "Authentic methodological retrieval from the authoritative vaults was not established in the executed pipeline."

---

## 14. What the Experiment Actually Demonstrates

✅ **Autonomous engineering capabilities:**
- Implements complex statistical pipeline from frozen SAP
- Writes, tests, debugs, and self-corrects code
- Integrates with GitHub Actions for CI/CD
- Produces fully reproducible, byte-identical results

✅ **Verified computational reproducibility:**
- Clean-clone reproduction succeeds (byte-identical)
- Frozen inputs SHA256-verified on every run
- Generator deterministic (SEED=20261123)

✅ **Scientific correctness with adversarial evidence:**
- Independent GLS verification (diff < 1e-9)
- 2500-replicate simulation meets SAP §11 targets
- 18 adversarial tests pass (known-ground-truth, covariance validity, etc.)
- 9/9 negative tests pass (framework detects injected bugs)

✅ **Transparent limitations:**
- Three methodological approximations explicitly documented
- Knowledge-grounding objective not demonstrated
- Model fallback disclosed
- Synthetic data limitation acknowledged

---

## 15. What It Does Not Establish

❌ **Knowledge-grounded reasoning:** No evidence that vault retrieval informed decisions
❌ **Full KR df validation:** Approximation not benchmarked against R mmrm/SAS
❌ **Clinical deployment readiness:** Synthetic data only; no GxP, no real-world validation
❌ **Cross-platform bitwise identity:** Tested on Ubuntu (CI) and WSL (local) only
❌ **Complete MI for responder:** Complete-case only; MI-aware implemented for continuous endpoints only
❌ **WEB_OPEN mode execution:** Not run; cross-mode equivalence only verified locally where both modes exist

---

## 16. Future Work

| Area | Description |
|------|-------------|
| **KR df benchmark** | Validate approximate df against R mmrm/SAS when available |
| **J2R implementation** | Full conditional longitudinal imputation with placebo trajectories |
| **MNAR delta** | True pattern-mixture (shift only originally missing) |
| **Responder MI** | MI-aware logistic regression with full Rubin/Barnard-Rubin pooling |
| **Vault integration** | Demonstrate retrieval-informed decisions in pipeline |
| **Model attribution** | Structured logging of every model call with provenance |
| **WEB_OPEN mode** | Full cross-mode equivalence on CI |
| **Cross-platform** | Test on Windows, macOS, ARM64 |
| **Dependency locking** | Full transitive dependency lock file |

---

## 17. Key Evidence References

| Artifact | Location |
|----------|----------|
| Frozen SAP v2.0 | `inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx` |
| Generator | `inputs/frozen/VASOTONIN_generate_corrected_v2.py` |
| Dataset | `inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv` |
| Primary Results | `results/local_only/primary_mmrM_results.json` |
| Secondary Results | `results/local_only/secondary_endpoints_results.json` |
| Missing Data | `results/local_only/missing_data_results.json` |
| Independent Verification | `results/local_only/independent_verification.json` |
| Simulation Qualification | `results/simulation/simulation_qualification_full.json` |
| Adversarial Validation | `scripts/adversarial_validation.py` |
| Negative Test Suite | `scripts/negative_test_suite.py` |
| Independent Challenge | `scripts/independent_challenge.py` |
| Fast Verification | `scripts/fast_verification.py` |
| Release Veto Gates | `scripts/verify_outputs.py` |
| CI Workflow | `.github/workflows/ci.yml` |
| Source Evidence Ledger | `docs/source-evidence-ledger.csv` |
| Knowledge Provenance | `docs/KNOWLEDGE_PROVENANCE.md` |
| Architecture | `docs/ARCHITECTURE.md` |
| Autonomy & Models | `docs/AUTONOMY_AND_MODELS.md` |
| Reproducibility | `docs/REPRODUCIBILITY.md` |
| Scientific Methods | `docs/SCIENTIFIC_METHODS.md` |

---

*This narrative is compiled from git history, CI run logs, audit artifacts, and executable evidence. All commit SHAs, CI run IDs, and file paths are verifiable in the repository.*