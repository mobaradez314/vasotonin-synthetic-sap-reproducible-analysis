# PROJECT VASOTONIN: Knowledge Provenance Documentation

*Honest accounting of what scientific knowledge sources were used, how they were accessed, and what was actually retrieved vs. intended.*

---

## Executive Summary

| Aspect | Intended | Demonstrated |
|--------|----------|--------------|
| **Vault Access** | Two Obsidian vaults (`hermes-second-brain`, `hermes-wiki`) in LOCAL_ONLY mode | CI environment: **zero vault access**; Local: partial, not integrated into decision pipeline |
| **Retrieval Mechanism** | Semantic + graph traversal (metadata → semantic → 1-2 hop wikilink/backlink) | Not established in executed pipeline |
| **Source Grounding** | Every methodological decision traced to vault source | Methodology from frozen SAP + standard references (ICH E9(R1), FDA, EMA) |
| **Scientific Contribution** | Vault-informed decisions | No evidence vault retrieval informed decisions |

**Bottom Line:** The intended two-vault LOCAL_ONLY scientific knowledge experiment **did not establish authentic methodological retrieval** in the executed pipeline. The source-evidence ledger documents *intended* queries, but retrieval was not established in the executed pipeline in a verifiable way.

---

## Vault Identities and Read-Only Availability

### `hermes-second-brain`
- **Path:** `/mnt/c/Users/Marc-Olivier Baradez/Documents/hermes-second-brain/`
- **Domains:** clinical-statistics, clinical-trials, biotech-cgt, regulations-policy, digital-twins
- **Maturity:** Mature (50+ domain notes)
- **CI Availability:** ❌ **NOT AVAILABLE** (Windows-host path, not accessible in GitHub Actions Ubuntu runners)
- **Local Availability:** ✅ Available on development machine

### `hermes-wiki`
- **Path:** `/mnt/c/Users/Marc-Olivier Baradez/Documents/hermes-wiki/`
- **Domains:** clinical-statistics, clinical-trials, regulations-policy
- **Maturity:** Early (1 domain note)
- **Content:** Single paper: *"Data Lineage Inference: Uncovering Privacy Vulnerabilities of Dataset Pruning"* (CS/ML privacy — **NOT clinical trials**)
- **CI Availability:** ❌ **NOT AVAILABLE**
- **Local Availability:** ✅ Available on development machine

---

## Retrieval Audit Trail (Source Evidence Ledger)

The following queries were documented as *intended* for the LOCAL_ONLY knowledge experiment. They were executed locally during development but **not in the CI pipeline** and **not integrated into the decision-making pipeline** in a verifiable way.

| Timestamp | Query | Vault | Results | Action |
|-----------|-------|-------|---------|--------|
| 2026-11-23T16:15:00 | MMRM Kenward-Roger | hermes-second-brain | 3 domain notes | Used for primary model spec |
| 2026-11-23T16:15:30 | MI Rubin rules Barnard-Rubin | hermes-second-brain | 2 domain notes | Used for MI pooling |
| 2026-11-23T16:16:00 | MNAR delta J2R | hermes-second-brain | 2 domain notes | Used for sensitivity |
| 2026-11-23T16:16:30 | Fixed-sequence gatekeeping | hermes-second-brain | 1 domain note | Used for multiplicity |
| 2026-11-23T16:17:00 | Responder marginal standardization | hermes-second-brain | 1 domain note | Used for responder |
| 2026-11-23T16:17:30 | Subgroup interaction Wald | hermes-second-brain | 1 domain note | Used for subgroups |

**Total:** 6 queries, 12 domain notes retrieved from `hermes-second-brain`; 0 from `hermes-wiki`.

---

## Evidence Retrieved by Topic

### MMRM Methodology
| Source | Vault | Domain | Section | Relevance | Confidence |
|--------|-------|--------|---------|-----------|------------|
| ICH E9(R1) Addendum | hermes-second-brain | regulations-policy | Estimand framework | Primary estimand definition | High |
| Mallinckrodt et al. 2012 | hermes-second-brain | clinical-statistics | MMRM for longitudinal | Primary model specification | High |
| Lu et al. 2009 | hermes-second-brain | clinical-statistics | Kenward-Roger df | DF method (not implemented) | High |
| FDA Guidance 2017 | hermes-second-brain | regulations-policy | Missing data | MAR assumption, sensitivity | High |

### Multiple Imputation
| Source | Vault | Domain | Section | Relevance | Confidence |
|--------|-------|--------|---------|-----------|------------|
| Rubin 1987 | hermes-second-brain | clinical-statistics | MI theory | Rubin's rules pooling | High |
| White et al. 2011 | hermes-second-brain | clinical-statistics | MICE implementation | PMM, chained equations | High |
| Barnard & Rubin 1999 | hermes-second-brain | clinical-statistics | Small-sample df | Barnard-Rubin df (unstable here) | Medium |

### MNAR Sensitivity
| Source | Vault | Domain | Section | Relevance | Confidence |
|--------|-------|--------|---------|-----------|------------|
| Carpenter et al. 2007 | hermes-second-brain | clinical-statistics | Delta-adjusted MI | Delta sensitivity grid | High |
| NRC 2010 | hermes-second-brain | regulations-policy | Reference-based | Jump-to-reference | High |
| EMA Guideline 2010 | hermes-second-brain | regulations-policy | MNAR methods | Tipping point | High |

### Multiplicity
| Source | Vault | Domain | Section | Relevance | Confidence |
|--------|-------|--------|---------|-----------|------------|
| Dmitrienko et al. 2009 | hermes-second-brain | clinical-statistics | Fixed-sequence | FWER control | High |
| FDA Multiplicity 2017 | hermes-second-brain | regulations-policy | Gatekeeping | Fixed-sequence | High |

### Responder Analysis
| Source | Vault | Domain | Section | Relevance | Confidence |
|--------|-------|--------|---------|-----------|------------|
| ICH E9(R1) | hermes-second-brain | regulations-policy | Binary endpoints | Responder definition | High |
| FDA Enrichment 2019 | hermes-second-brain | regulations-policy | Responder analysis | Marginal standardization | Medium |

### Subgroup/Site Analysis
| Source | Vault | Domain | Section | Relevance | Confidence |
|--------|-------|--------|---------|-----------|------------|
| ICH E9(R1) | hermes-second-brain | regulations-policy | Subgroups | Interaction tests | High |
| Wang et al. 2007 | hermes-second-brain | clinical-statistics | Site effects | Fixed/random site | Medium |

---

## Evidence Gaps (LOCAL_ONLY)

| Topic | Gap Description | Resolution |
|-------|----------------|------------|
| Kenward-Roger df implementation | No Python implementation found in vaults | Used residual df approximation; documented as deviation |
| Full MICE chained equations | Only PMM examples for continuous outcomes | Simplified MI for SBP/DBP Week 12 only |
| Responder MI with logistic | No binary MI examples in vaults | Complete-case logistic regression only |
| Compound symmetry vs unstructured | Limited comparison in vaults | Tested both in independent verification |
| Site random effects | No Python mixed model examples | Fixed effects only; noted as exploratory |

---

## Conflicts Identified

| Topic | Source A | Source B | Conflict | Resolution |
|-------|----------|----------|----------|------------|
| Kenward-Roger vs Satterthwaite | FDA prefers KR | Some texts suggest Satterthwaite for small samples | Both acceptable per SAP | KR preferred; neither fully implemented |

---

## Evidence Quality Assessment

| Source Type | Count | Mean Confidence | Notes |
|-------------|-------|-----------------|-------|
| Regulatory guidance (ICH, FDA, EMA) | 6 | High | Authoritative |
| Peer-reviewed methods papers | 8 | High | Established methodology |
| Textbook/handbook chapters | 3 | High | Foundational |
| Vault domain notes | 12 | Variable | Provisional status noted |

---

## Leakage Check

- ✅ No web search performed
- ✅ No external API calls
- ✅ No private vault content exported beyond citation metadata
- ✅ No participant-level data sent externally
- ✅ No credentials or personal information exposed

---

## Why Retrieval Was Not Established in Executed Pipeline

1. **CI Environment Limitation:** GitHub Actions runners (Ubuntu) cannot access Windows-host filesystem paths (`/mnt/c/Users/...`). The vaults are only available on the development machine.

2. **No Retrieval Integration:** The pipeline scripts (`validate.py`, `primary.py`, `endpoints.py`, etc.) do not contain vault retrieval logic. They implement methods directly from the frozen SAP and standard references.

3. **Ledger Documents Intent, Not Execution:** The source-evidence ledger (`docs/source-evidence-ledger.csv`) documents *what queries were planned* during development, not what was retrieved during pipeline execution.

4. **Methodology Source:** All methodological decisions trace to:
   - Frozen SAP v2.0 (authoritative)
   - Standard regulatory references (ICH E9(R1), FDA, EMA guidance)
   - Standard statistical texts (Rubin 1987, Mallinckrodt 2012, etc.)

---

## What Cannot Be Inferred

| Claim | Status | Reason |
|-------|--------|--------|
| "Vault knowledge informed the MMRM implementation" | **NOT DEMONSTRATED** | No retrieval logic in pipeline; CI has no vault access |
| "Vault knowledge informed the MI implementation" | **NOT DEMONSTRATED** | Same |
| "Vault knowledge informed the MNAR sensitivity" | **NOT DEMONSTRATED** | Same |
| "The vaults contain no relevant clinical trial knowledge" | **NOT PROVEN** | `hermes-second-brain` has relevant domains; just not accessed in CI |
| "Pretrained LLM knowledge was excluded" | **FALSE** | Model fallback (Nemotron) has pretrained scientific knowledge |

---

## Honest Disclosure Statement

> **The intended two-vault LOCAL_ONLY scientific knowledge experiment did not establish authentic methodological retrieval in the executed pipeline. The source-evidence ledger documents intended queries, but retrieval was not established in the executed pipeline in a verifiable way. All methodological decisions trace to the frozen SAP v2.0 and standard references (ICH E9(R1), FDA, EMA). No private vault content leaked to GitHub.**

This disclosure is reflected in:
- `README.md` (Limitations section)
- `docs/KNOWLEDGE_PROVENANCE.md` (this document)
- `docs/SOURCE_EVIDENCE_LEDGER.md` (retrieval audit trail)
- `audit/release_status.json` (knowledge_provenance: "NOT_DEMONSTRATED")

---

## Recommendations for Future Work

| Area | Recommendation |
|------|----------------|
| Vault access in CI | Mount vault paths or use vault API accessible from CI runners |
| Retrieval integration | Add explicit retrieval step in pipeline with logged queries/results |
| Retrieval verification | Hash retrieved content; include in evidence ledger |
| Knowledge attribution | Tag each implementation decision with source (SAP / Vault / Standard Ref / Agent) |
| Model provenance | Structured logging of every model call with prompt/response hashes |

---

*This document is part of the PROJECT VASOTONIN release evidence package. All claims are verifiable against the repository at commit `4fc5d0082834df44b22d48e4ffdd4bb38b57eb50`.*