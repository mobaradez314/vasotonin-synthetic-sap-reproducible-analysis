# AI methodology, supervision and evidence boundaries

## Objective and scope

VASOTONIN V2 is an AI-agent-assisted **synthetic** clinical analysis demonstration, not a clinical development program. A human supplied the study objective, frozen synthetic data and SAP, challenged scientific claims, authorised bounded tasks and retained release authority. Hermes Agent used existing code, Python/R execution and scientific records to implement, verify and assemble analysis. The user-designated combined primary knowledge resource comprises two private Obsidian vaults, `hermes-second-brain` and `hermes-wiki`. Targeted external scientific retrieval could address documented gaps. The project was **not** completed autonomously without external correction or human decisions.

**Evidence boundary:** The repositories and [knowledge-provenance assessment](KNOWLEDGE_PROVENANCE.md) do not establish a complete decision-time, note-by-note vault retrieval trail. Historical self-reported [source ledgers](source-evidence-ledger.md) are not independently validated retrieval receipts. Treat the *intended vault-first design* separately from *demonstrated influence of particular notes*. Do not disclose private vault content. Pretrained model knowledge cannot be excluded as an influence simply by instruction. The final numerical code can be assessed without vault access; replay of the original agent reasoning cannot.

```mermaid
flowchart TD
    H["Human: study objective, frozen SAP and approval"] --> A["Hermes Agent: interpretation and implementation"]
    V1["Private vault: hermes-second-brain"] -. "intended knowledge retrieval; exact note-to-decision trail incomplete" .-> A
    V2["Private vault: hermes-wiki"] -. "combined primary knowledge resource" .-> A
    X["Targeted external scientific retrieval"] -. "documented gaps where supported" .-> A
    A --> C["Analysis code and configuration"]
    C --> E["Python/R execution environment"]
    E --> R["Preserved results, caches and execution evidence"]
    R --> I["Internal verification and corrective iterations"]
    I --> A
    I --> L["External LLM scientific/technical review"]
    L --> H
    H --> A
    R --> G["Frozen report source and reviewed figures"]
    G --> F["Markdown, HTML, DOCX and PDF"]
    F --> P["Actual-artifact publication integrity acceptance"]
    P --> H
    H --> U["Explicit release decision: not yet given"]
```

## Roles, agency and source provenance

| Activity | What is supported | Boundary |
| --- | --- | --- |
| Objective and SAP | Human specified synthetic study aims and froze [SAP](../inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx) and [dataset](../inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv) | SAP interpretation and deviations required human/external review |
| Knowledge retrieval | Two named, non-public vaults were maintained and designated primary; targeted external retrieval was permitted for documented gaps | [Knowledge provenance](KNOWLEDGE_PROVENANCE.md) does **not** prove specific retrieved notes caused specific choices; no full retrieval transcript is public |
| Analysis design and code | Agent-assisted analysis code, R full-KR validation and Python modules exist under [src](../src/) and [scripts](../scripts/) | Implementation existence does not independently qualify an endpoint, model fit or SAP conformity |
| Execution | Frozen [result artifacts](../results/) and C31 [source manifest](../reports/C31_scientific_source_manifest.json) bind key output bytes | Some historical caches and execution-time sources are not fully portable; numerical pipeline was not rerun in C32 |
| Internal correction | Audit rounds, [historical deviation register](../audit/SAP_DEVIATION_REGISTER.md) and frozen C31 report show iterative revisions | Repeated internal PASS declarations were not reliable acceptance by themselves |
| External review | Repository [release history](../RELEASE_NOTES.md), [knowledge-provenance record](KNOWLEDGE_PROVENANCE.md) and C31 acceptance evidence document human-supervised external LLM challenge; ChatGPT-assisted review is explicitly recorded in historical materials | An LLM review is not independent statistical model refitting, a peer-reviewed trial or human approval |
| Human supervision | User constrained computation, demanded source-bound corrections, rejected malformed exports and required approval before publication | Human approval is a governance decision, not independent scientific validation |
| Final C31 acceptance | The [actual-artifact verifier](../scripts/verify_report_formats.py) rejected the immutable defective C30 ZIP and accepted the corrected C31 ZIP; the external reviewer independently checked archive and source identities | Technical artifact acceptance does not upgrade `PARTIALLY_QUALIFIED` science |

## Representative correction history (not a claim of formal convergence)

1. **Degrees of freedom and endpoint models.** Historical approximate/Satterthwaite claims were reconciled with preserved R `mmrm` full Kenward–Roger SBP/DBP/HR outputs in C31. Earlier source documents and [historical register](../audit/SAP_DEVIATION_REGISTER.md) retain past interpretations and are not the current authority.
2. **Imputation and responder analysis.** The MAR MI chain convergence threshold remained unresolved. Separate 20-iteration diagnostics did not establish strict convergence for the original 10-iteration responder imputations. Underlying Firth fits after post hoc separation handling lack independent qualification. The independent Barnard–Rubin arithmetic check is **conditional on supplied per-imputation records**; low p-values do not establish responder confirmatory eligibility.
3. **Multiplicity and stale result propagation.** An older simple-logistic responder OR/p-value belonged to another endpoint and was erroneously propagated into active narrative. C31 distinguishes it from supportive dual-target results and stops unconditional confirmatory progression at Gate 3. Figures 4 and 7 were corrected using preserved values; the other nine accepted figure pairs were retained.
4. **Historical simulation and provenance.** The 4,000-analysis campaign evaluated an earlier pipeline and is `HISTORICAL_ONLY` for the corrected full-KR/Firth implementation. Earlier provenance records included stale or placeholder identity claims; C31 binds 16 actual sources by hash instead of treating a narrative PASS as proof.
5. **Report and archive defects.** The actual C30 PDF contained conflicting endpoint counts on page 5 and malformed phrases on pages 16 and 26. The C31 full-report edit and four-format export inspection addressed these. The *same executable verifier* rejects the immutable C30 archive and accepts the actual C31 archive, including CRC, source identities, figure embeddings and page geometry. Source-file existence or manually asserted PASS was insufficient.

These are selected, documented examples; the historical record is not a complete event-by-event autonomous reasoning log. The corrections do not constitute mathematical proof of scientific or process convergence. See [current limitations](study-limitations.md), [accepted report](../reports/VASOTONIN_Clinical_Study_Report.md) and [reproducibility assessment](REPRODUCIBILITY.md).

## Independent replication boundaries

- **Artifact identity** can be checked against hashes and the complete accepted review archive.
- **Report reproduction** uses one Markdown authority and preserved figures. Rendering equivalence is not the same as a binary-identical PDF/DOCX.
- **Numerical re-execution** is a separate, expensive task. Public code and frozen inputs support some analyses; the accepted C31 outputs were not freshly recreated from scratch in this publication-preparation campaign.
- **Agent knowledge grounding** cannot be replayed without private vaults and decision-time retrieval records. No LOCAL_ONLY versus WEB_OPEN comparison is asserted or required for this final demonstration.
- **Scientific qualification** remains `PARTIALLY_QUALIFIED`; SAP compliance is partial, responder fits/eligibility and strict MAR MI convergence are not established, and historical simulation is not current-method qualification. No conclusion about a real product is warranted.
