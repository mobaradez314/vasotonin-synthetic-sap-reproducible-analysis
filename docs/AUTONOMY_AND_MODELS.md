# PROJECT VASOTONIN: AI Agent Autonomy and Model Attribution

*Transparent documentation of the AI agent's role, model providers, and attribution limits.*

---

## AI Agent Role in the Experiment

The AI agent (referred to as "**AI agent**" in public materials; technically the Hermes Agent system) performed the following roles autonomously:

### Implementation
- Wrote all statistical analysis modules from scratch based on frozen SAP v2.0
- Implemented MMRM (REML, unstructured covariance), MI (PMM), MNAR (delta-adjusted, J2R), multiplicity, safety, subgroups
- Designed data validation, type conversion, and schema preservation logic

### Software Engineering
- Structured repository with modular `src/`, `scripts/`, `config/`, `docs/`, `audit/`, `evidence/`
- Implemented configuration management via `config_loader.py` (YAML-based)
- Wrote comprehensive test suites (adversarial, negative, independent verification)
- Integrated with GitHub Actions for CI/CD

### Testing and Self-Correction
- Designed and implemented adversarial validation (18 scientific tests)
- Designed and implemented negative test suite (8 bug-detection tests)
- Implemented independent verification framework (separate GLS + simulation)
- Iteratively fixed bugs discovered by own tests (15 failed CI runs before success)

### GitHub Activity
- Created commits, pushed branches, monitored CI runs
- Fixed CI failures by diagnosing logs and correcting root causes
- Managed branch strategy (verification/fixes-50573c7, release-prep)

### Documentation
- Wrote all technical documentation (README, ARCHITECTURE, PROJECT_STORY, etc.)
- Created evidence matrices, audit artifacts, release status reports
- Maintained source-evidence ledger and knowledge provenance documentation

---

## Human Instructions and Constraints

The AI agent operated under the following human-provided constraints:

| Constraint | Source |
|------------|--------|
| Frozen SAP v2.0 as authoritative specification | Human-provided document |
| Frozen synthetic dataset (SEED=20261123) | Human-provided generator + output |
| LOCAL_ONLY mode (no web search) | Human instruction |
| Two-vault knowledge grounding objective | Human instruction |
| Release veto gates design | Human instruction |
| GitHub Actions CI setup | Human instruction |
| Final release approval authority | Human (explicit) |

**The human did NOT:**
- Write statistical implementation code
- Debug individual CI failures (agent diagnosed and fixed autonomously)
- Design statistical methods (agent implemented from SAP)
- Write test cases for adversarial/negative suites (agent designed them)

---

## Model Configuration and Fallback

| Parameter | Value |
|-----------|-------|
| **Configured Primary Model** | GPT-6 Astra (via OpenRouter) |
| **Actual Model (Fallback)** | Nemotron 3 Ultra (`nvidia/nemotron-3-ultra-550b-a55b:free`) |
| **Provider** | OpenRouter (free tier) |
| **Fallback Reason** | Primary model unavailable/unresponsive |
| **Fallback Disclosure** | Explicit in `README.md`, `docs/AUTONOMY_AND_MODELS.md`, `docs/PROJECT_STORY.md` |

---

## Model Attribution Limits

| Aspect | Status | Detail |
|--------|--------|--------|
| **Every model call attributable** | ❌ NO | Fallback obscures exact call sequence |
| **Pretrained scientific knowledge excluded** | ❌ NO | Nemotron has extensive pretrained scientific knowledge |
| **Model calls logged with provenance** | ⚠️ PARTIAL | Some calls logged via Hermes; fallback gaps |
| **Prompt/response hashes recorded** | ❌ NO | Not implemented |
| **Single model identity** | ❌ NO | Primary + fallback = two models |

**Implication:** The scientific outputs cannot be attributed to a single, fully traceable model. The term "**AI agent**" is used in public-facing materials to abstract the underlying model complexity. Technical appendix (`docs/AUTONOMY_AND_MODELS.md`) accurately names the underlying software (Hermes Agent) and model providers (OpenRouter, NVIDIA Nemotron) where necessary.

---

## Autonomous vs. Human-Directed Actions

| Action | Autonomous? | Human Role |
|--------|-------------|------------|
| Statistical method design | ✅ YES | Provided SAP only |
| Code implementation | ✅ YES | None |
| Test suite design | ✅ YES | Required veto gates, negative tests |
| CI failure diagnosis | ✅ YES | None (agent read logs, fixed root causes) |
| Documentation writing | ✅ YES | Review/approval only |
| Release authorization | ❌ NO | **Explicit human approval required** |
| Repository visibility changes | ❌ NO | Human only |
| Branch protection changes | ❌ NO | Human only |

---

## Model Provenance in This Experiment

| Artifact | Model Involvement | Attribution Confidence |
|----------|-------------------|------------------------|
| Statistical implementations (`src/`) | Primary (Nemotron) | High (agent authored) |
| Test suites (`scripts/`) | Primary (Nemotron) | High (agent authored) |
| Documentation (`docs/`) | Primary (Nemotron) | High (agent authored) |
| CI workflow (`.github/`) | Primary (Nemotron) | High (agent authored) |
| Configuration (`config/`) | Primary (Nemotron) | High (agent authored) |
| SAP interpretation | Primary (Nemotron) | High (from frozen SAP) |
| Scientific knowledge retrieval | Mixed (Vault + Pretrained) | **LOW — not traceable** |
| Mathematical derivations | Primary (Nemotron) | Medium (pretrained knowledge) |

---

## Public-Facing Terminology

| Public Term | Technical Reality |
|-------------|-------------------|
| "AI agent" | Hermes Agent system with Nemotron 3 Ultra fallback |
| "Autonomous implementation" | Agent wrote all code without human coding |
| "Independent verification" | Separate GLS implementation by same agent |
| "Adversarial testing" | Agent-designed tests that inject and detect bugs |
| "Knowledge grounding" | Intended two-vault LOCAL_ONLY; **not demonstrated** |

---

## Limits of This Experiment as Evidence for Autonomy

| Claim | Supported? | Evidence |
|-------|------------|----------|
| "AI agent can implement complex statistical pipeline" | ✅ YES | All `src/` modules written by agent |
| "AI agent can self-correct through testing" | ✅ YES | 15 CI failures → fixes → eventual pass |
| "AI agent can design adversarial tests" | ✅ YES | 18 adversarial + 8 negative tests designed by agent |
| "AI agent can manage GitHub CI/CD" | ✅ YES | Agent fixed 15 CI failures, achieved pass |
| "AI agent reasons from private knowledge bases" | ❌ NO | Vault retrieval not demonstrated in pipeline |
| "AI agent excludes pretrained knowledge" | ❌ NO | Model fallback + pretrained knowledge present |
| "Every model call is attributable" | ❌ NO | Fallback + no structured logging |
| "Results are attributable to single model" | ❌ NO | Primary + fallback = two models |

---

## Technical Transparency Appendix

### Software Stack
| Component | Version/Provider |
|-----------|------------------|
| Agent Framework | Hermes Agent (local TUI) |
| Primary Model (Configured) | GPT-6 Astra via OpenRouter |
| Fallback Model (Actual) | Nemotron 3 Ultra (NVIDIA) via OpenRouter |
| Model Access | OpenRouter API (free tier) |
| Execution Environment | WSL2 (Ubuntu) on Windows 11 |
| Python | 3.12+ |
|| Git | GitHub (private repo → release preparation) |

### Model Call Logging
- **Structured logging:** Not implemented
- **Prompt hashing:** Not implemented
- **Response hashing:** Not implemented
- **Cost tracking:** Not implemented (free tier)
- **Latency tracking:** Not implemented

### Attribution Chain
```
Human: Frozen SAP + Synthetic Data + Constraints
    ↓
AI Agent (Hermes): Implementation, Testing, Self-Correction, Documentation
    ↓
Models: GPT-6 Astra (configured) → Nemotron 3 Ultra (fallback, actual)
    ↓
Outputs: Code, Tests, Docs, CI, Evidence
    ↓
Human: Final Release Authorization
```

---

## Disclosure Statement

> **This experiment used a configured primary model (GPT-6 Astra) that fell back to Nemotron 3 Ultra for actual execution. Not every model call is fully attributable, and pretrained scientific knowledge cannot be excluded. The term "AI agent" is used in public-facing materials to abstract the underlying model complexity. This technical appendix accurately names the underlying software (Hermes Agent) and model providers (OpenRouter, NVIDIA) where necessary.**

---

*This document is part of the PROJECT VASOTONIN release evidence package. All claims are verifiable against the repository at commit `ffea1450402059815c02b76c5d493baf15eef213` (verified publication candidate) with scientific freeze at `4e0dac71b967b2b82967bddeeb255b486216b084`.*