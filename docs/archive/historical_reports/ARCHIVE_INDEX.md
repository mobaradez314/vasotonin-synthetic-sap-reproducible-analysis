# Historical Reports Archive

This directory contains superseded qualification and audit reports from earlier development phases. These are preserved for historical evidence but do not represent the current scientific or release status.

## Archive Index

| File | Original Purpose | Source Commit | Status | Superseded By |
|------|------------------|---------------|--------|---------------|
| `ARCHITECTURAL_ASSESSMENT.md` | Early architecture review | ~2026-11 | OBSOLETE_DUPLICATE | `docs/ARCHITECTURE.md` |
| `CHANGELOG.md` | Development changelog | ~2026-11 | OBSOLETE_DUPLICATE | Git history + `docs/PROJECT_STORY.md` |
| `EXECUTIVE_SUMMARY.md` | Early executive summary | ~2026-11 | OBSOLETE_DUPLICATE | `README.md` + `audit/release_status.json` |
| `FINAL_AUDIT_REPORT.md` | Internal audit report | ~2026-11 | HISTORICAL_EVIDENCE | `audit/INDEPENDENT_PUBLICATION_REVIEW.md` |
| `FINAL_QUALIFICATION_REPORT.md` | Self-declared qualification | ~2026-11 | OBSOLETE_DUPLICATE | `audit/release_status.json` |
| `QUALIFICATION_REPORT.md` | Early qualification draft | ~2026-11 | OBSOLETE_DUPLICATE | `audit/release_status.json` |
| `QUALIFICATION_REPORT_FINAL.md` | Later qualification draft | ~2026-11 | OBSOLETE_DUPLICATE | `audit/release_status.json` |
| `QUALIFICATION_REPORT_FINAL_AUTONOMOUS.md` | Autonomous qualification | ~2026-11 | OBSOLETE_DUPLICATE | `audit/release_status.json` |

## Current Authoritative Documents

- **Scientific qualification:** `audit/release_status.json`
- **Scientific methods:** `docs/SCIENTIFIC_METHODS.md`
- **Project narrative:** `docs/PROJECT_STORY.md`
- **Architecture:** `docs/ARCHITECTURE.md`
- **Knowledge provenance:** `docs/KNOWLEDGE_PROVENANCE.md`
- **Autonomy & models:** `docs/AUTONOMY_AND_MODELS.md`
- **Reproducibility:** `docs/REPRODUCIBILITY.md`
- **Source evidence ledger:** `docs/SOURCE_EVIDENCE_LEDGER.md`
- **Protocol deviations:** `docs/protocol-deviations.md`
- **Study limitations:** `docs/study-limitations.md`
- **Publication audit:** `audit/INDEPENDENT_PUBLICATION_REVIEW.md`
- **Requirements matrix:** `audit/requirements_matrix.json`
- **Claim-evidence matrix:** `audit/claim_evidence_matrix.csv`
- **Scientific freeze manifest:** `audit/scientific_freeze_manifest.json`
- **Release candidate manifest:** `audit/release_candidate_manifest.json`

## Notes

- Historical reports may contain outdated numerical results, stale commit references, and superseded qualification claims.
- They are retained to preserve the development history and evidence of the correction process.
- Do not cite historical reports as current evidence.
- The single current authoritative qualification statement is in `audit/release_status.json`.

*Archived on 2026-12-03 as part of final release preparation (commit `2f0fa9c4b35872248cad42c1f24ff20c3e9f081f`).*