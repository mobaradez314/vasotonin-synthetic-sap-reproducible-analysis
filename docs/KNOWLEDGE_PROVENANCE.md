# Knowledge provenance: intended versus demonstrated

## Finding

The original LOCAL_ONLY experiment intended that the AI agent would make scientific-method decisions informed by two existing, read-only Obsidian vaults. **The available repository evidence does not establish that the agent retrieved and used specific vault notes when making those decisions.** This is a material limitation, not evidence that the vaults lack scientific content.

The statistical pipeline can be executed in GitHub Actions without either private vault. That proves software reproducibility in that environment; it **does not prove** that the agent used the vaults during the earlier development process, nor does the absence of a retrieval step in `run_all.py` rule out unrecorded research during development.

## Vault identity and corpus

The authoritative user-maintained vaults are `hermes-second-brain` and `hermes-wiki`, stored in the user's Windows Documents directory. Private absolute paths are intentionally omitted from this public document.

A separately inspected, Markdown-only snapshot contained **250 Markdown notes** in `hermes-second-brain` and **3,161 Markdown notes** in `hermes-wiki` (3,411 total). These inventory numbers describe that snapshot, not an independently verified live filesystem census. Both collections include material related to statistics or clinical research; incidental keyword matches must not be mistaken for validated methodological evidence. The primary vault has a more structured and curated scientific ingestion history; the older wiki is more heterogeneous and includes extensive archival material.

Previous agent reports described an empty Linux-home `hermes-second-brain` directory and a single unrelated document in `hermes-wiki`. Those inspected paths were not demonstrated to identify the two authoritative Windows-hosted vaults. **Those reports cannot support a conclusion that the actual vaults contain zero clinical-trial knowledge.**

## What can and cannot be claimed

| Assertion | Evidence status |
| --- | --- |
| Frozen SAP and synthetic dataset were available | Supported by tracked input files and SHA256 checks |
| The analysis runs in CI without private vaults | Supported by GitHub Actions execution |
| The author maintained two existing Obsidian knowledge collections | Supported by the independently inspected snapshot |
| Particular vault notes informed specific algorithm decisions | **NOT DEMONSTRATED** |
| Six historical queries retrieved twelve notes and informed implementation | **UNVERIFIED historical ledger claims**; no source-bound retrieval receipts, exact note paths/hashes and decision-time linkage established |
| The vaults were scientifically empty | **CONTRADICTED** by the independent snapshot |
| The AI model relied exclusively on the SAP and vault content | **NOT DEMONSTRABLE**; pretrained knowledge cannot be isolated by instruction alone |
| No private notes are exposed by the release | Must be checked through a Git history and artifact privacy audit, not inferred from CI success |

## Interpretation of the historical source ledger

The files `docs/source-evidence-ledger.csv` and `docs/SOURCE_EVIDENCE_LEDGER.md` are **historical self-reported records**, not independently validated scientific retrieval receipts. In particular, publication-like titles and retrieval timestamps must not be treated as proof that named material was retrieved from a particular vault at that time. The files are retained to show what the agent reported and what the experiment failed to substantiate, not as proof of scientific source attribution.

Similarly, citing standards or named papers within the SAP does not prove those works were independently consulted or that the source texts were in the allowed vaults.

## Model and autonomy qualification

The configured primary model was GPT-6 Astra through `openai-codex`; a Nemotron 550B fallback was reported for scientific work. Complete per-call model attribution has not been demonstrated. The software and AI-agent autonomy claims must distinguish logged events, agent self-report and externally verified repository outcomes.

## Reproducibility boundary

An external reviewer can rerun the **frozen computational analysis** without private vaults. The reviewer cannot independently replay or confirm the historic knowledge-retrieval decisions from the published repo. This is a meaningful gap in the original scientific-knowledge-grounding hypothesis.

## Appropriate public description

> PROJECT VASOTONIN demonstrates an AI-agent-assisted, reproducible software and statistical-analysis workflow using a fully synthetic clinical-trial dataset. Its original LOCAL_ONLY knowledge-grounding objective was **not conclusively demonstrated**. The underlying vaults were not empty, but the repository does not supply sufficient decision-time provenance to prove which vault information influenced the implementation. The statistical methodology also contains disclosed approximations. The project is not validated for clinical deployment.

## Future controlled experiment

A later study could freeze the two vaults with source hashes, record retrieval and reasoning events before each implementation decision, preserve exact note identities and section-level excerpts or hashes, separately label SAP versus vault support, and independently test performance against an agent without vault access. Such a study must not rewrite the historic VASOTONIN evidence.
