# Historical source-retrieval ledger — evidence qualification

This document records the *claims* in historical source-evidence ledgers. It is **not** an independently verified retrieval audit.

## Public interpretation

The agent previously reported that six local searches, dated 23 November 2026, returned twelve scientific notes from `hermes-second-brain` and none from `hermes-wiki`. The published material does not provide original read-only search execution receipts, exact canonical note identifiers, note content hashes, query-to-result links, or time-bound evidence that retrieved content was used in the resulting scientific decisions. The reported counts, timestamps and bibliographic associations are consequently **UNVERIFIED**.

The CSV `docs/source-evidence-ledger.csv` is retained as an original historical self-report, not as verified provenance. Its rows should be read as claimed/planned retrievals rather than as established results or source-based scientific justification.

| Historical topic | Claimed retrieval | Independently demonstrated |
| --- | --- | --- |
| MMRM / small-sample inference | Domain notes allegedly retrieved | No decision-time source evidence |
| Multiple imputation and pooling | Domain notes allegedly retrieved | No decision-time source evidence |
| MNAR / jump-to-reference | Domain notes allegedly retrieved | No decision-time source evidence |
| Multiplicity | Domain note allegedly retrieved | No decision-time source evidence |
| Responder analysis | Domain note allegedly retrieved | No decision-time source evidence |
| Subgroups and sites | Domain note allegedly retrieved | No decision-time source evidence |

The **authoritative Obsidian collections contain relevant scientific material** (see [Knowledge Provenance](KNOWLEDGE_PROVENANCE.md)); earlier reports that treated unrelated directories as empty vaults were incorrect.

The reproducible CI pipeline runs without private vaults, which verifies *analysis reproducibility*, not historic agent research or knowledge sourcing.

For a detailed account of the limits of the original LOCAL_ONLY hypothesis, see [Knowledge Provenance](KNOWLEDGE_PROVENANCE.md). For methods and their limitations, see [Scientific Methods](SCIENTIFIC_METHODS.md).

## What verified retrieval would require

A qualified future retrieval ledger would capture the canonical vault ID, source path and SHA256, query, timestamp, returned note IDs, source sections, relevance and quality assessment, precise decision supported, original event receipts, and an independently replayable fail-closed attribution check. Such evidence must be collected prospectively; it cannot be inferred from retrospective prose.
