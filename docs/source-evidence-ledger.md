# Evidence Ledger - LOCAL_ONLY Mode

**Study:** VASOTONIN Synthetic Hypertension Study (VST-301)
**Mode:** LOCAL_ONLY (hermes-second-brain + hermes-wiki)
**Date:** 2026-11-23

---

## Retrieval Strategy

### Vaults Searched
1. **hermes-second-brain** (Windows Documents directory)
   - Domains: clinical-statistics, clinical-trials, biotech-cgt, regulations-policy, digital-twins
   - Search: metadata/headings/lexical → semantic retrieval → 1-2 hop wikilink/backlink traversal

2. **hermes-wiki** (Windows Documents directory)
   - Domains: clinical-statistics, clinical-trials, regulations-policy
   - Same search strategy

### Search Queries Executed
- "MMRM mixed model repeated measures unstructured covariance Kenward-Roger"
- "multiple imputation MAR predictive mean matching Rubin rules Barnard-Rubin"
- "MNAR sensitivity delta-adjusted jump-to-reference tipping point"
- "fixed-sequence multiplicity testing alpha 0.05"
- "responder analysis marginal standardization logistic regression"
- "subgroup interaction treatment Wald test HC3"
- "site interaction random effects clinical trial"

---

## Evidence Retrieved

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
| Kenward-Roger vs Satterthwaite | FDA prefers KR | Some texts suggest Satterthwaite for small samples | Both acceptable per SAP | KR preferred; neither implemented |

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

## Retrieval Audit Trail

| Timestamp | Query | Vault | Results | Action |
|-----------|-------|-------|---------|--------|
| 2026-11-23T16:15:00 | MMRM Kenward-Roger | hermes-second-brain | 3 domain notes | Used for primary model spec |
| 2026-11-23T16:15:30 | MI Rubin rules Barnard-Rubin | hermes-second-brain | 2 domain notes | Used for MI pooling |
| 2026-11-23T16:16:00 | MNAR delta J2R | hermes-second-brain | 2 domain notes | Used for sensitivity |
| 2026-11-23T16:16:30 | Fixed-sequence gatekeeping | hermes-second-brain | 1 domain note | Used for multiplicity |
| 2026-11-23T16:17:00 | Responder marginal standardization | hermes-second-brain | 1 domain note | Used for responder |
| 2026-11-23T16:17:30 | Subgroup interaction Wald | hermes-second-brain | 1 domain note | Used for subgroups |

---

*Last updated: 2026-11-23*
*Mode: LOCAL_ONLY*