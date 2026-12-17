# Changelog — C31, C32, and C33

All notable changes to this project. The format follows Keep a Changelog.

## [v2.2.0-c31-reproducible-demo] — 2026-12-17 (C33 final publication clearance)

### Added (C31/C32)
- C31 accepted clinical study report at `reports/VASOTONIN_Clinical_Study_Report.md` (authoritative C31 source)
- C31 scientific source manifest at `reports/C31_scientific_source_manifest.json` with 16 source identities
- C31 publication integrity verifier at `scripts/verify_report_formats.py` (actual artifact inspection, fail-closed)
- C31 report reproduction script at `scripts/reproduce_report.py` (copies reviewed figures, no science rerun)
- C31 accepted review archive `VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.zip` and hash-bound `.acceptance.json` receipt
- C30 immutable negative control archive `VASOTONIN_V2_C30_FAIL_CLOSED_PUBLICATION_REVIEW.zip` with known defects
- C31 verification regression test at `tests/test_c31_publication_integrity.py`
- C32 documentation: `README.md` (C31-qualified), `docs/AI_METHODOLOGY.md`, `docs/study-limitations.md`, `docs/REPRODUCIBILITY.md`
- C32 portability fix: verifier uses manifest `archive_path` instead of non-portable historical absolute `path`
- C32 report-only dependency list at `docs/report-requirements.txt`
- Exact 100-record responder execution evidence copied to `scientific_evidence/responder_execution_evidence.json`
- Clean detached C31 worktree and isolated report-only verification environment established locally

### Added (C33)
- C33 privacy and publication-rights inventory (`docs/PRIVACY_INVENTORY_C33.md`)
- C33 remote reconciliation plan (`docs/REMOTE_RECONCILIATION_PLAN.md`)
- Regression test portability: C30 archive path and scratch directory now configurable via environment variables
- C31/C32 archive integrity verified with independent SHA256 calculation
- C31 local verifier ACCEPT, C30 negative control REJECT, mutation test REJECT — all bound to exact C32 commit
- Report reproduction verified on exact C32 commit (HTML/DOCX PASS; PDF blocked by WeasyPrint 62.1 bug)
- Privacy inventory: 4 high-sensitivity vault history files identified for removal from release tree
- Sanitized release strategy documented (Option B: separate release branch)

### Changed (C31/C32)
- **Scientific qualification:** Explicit `PARTIALLY_QUALIFIED` with per-endpoint status and limits
- **Responder analysis:** Reclassified as supportive; confirmatory gate 3 and 4 eligibility `NOT_ESTABLISHED`
- **MAR MI convergence:** `NOT_ESTABLISHED` at 10 iterations; 20-iteration diagnostics are distinct
- **Simulation qualification:** `HISTORICAL_ONLY` — does not validate corrected full-KR/Firth pipeline
- **Firth penalisation:** Disclosed as post hoc separation remedy, not SAP-prespecified
- **Overall SAP compliance:** `PARTIAL`; unresolved deviations documented
- **Knowledge provenance:** Explicit that specific vault-note-to-method influence is `NOT_DEMONSTRATED`
- **External supervision:** External LLM review and human decisions recorded; not autonomous completion
- **Release asset identity:** Proposed new `v2.2.0-c31-reproducible-demo` tag; old `v2.1.4-embedded-figures` points to `03cbe472...` (not C31)

### Changed (C33)
- CITATION.cff updated to C32 release-preparation commit (`a856b62`), date-released omitted per pre-release convention
- RELEASE_NOTES.md clarified exact C32 target commit and C31 scientific baseline
- Regression tests made portable: `C30_ARCHIVE_PATH` and `C31_TEST_SCRATCH_DIR` environment variables
- C31 scientific baseline commit (`2fe58fd7`) and C32 release commit (`a856b62`) clearly distinguished

### Fixed (C31/C32)
- C31 report contradictions (C30 PDF page 5 endpoint count, page 16 `bias-reduced` duplication, page 26 malformed phrase)
- Report reproduction script removed workstation-specific executable path lookup
- Verifier C32 path resolution: portable relative `archive_path` only, no private-machine paths required
- README claims: removed stale "publication-quality complete" footer, old responder p=0.058, simulation "QUALIFIED", old hashes
- CITATION.cff updated to C31 commit, correct version and scientific scope

### Fixed (C33)
- C32 incorrect conversational SHA256 discrepancy documented and corrected
- Test portability: removed hardcoded Windows/Linux paths from `tests/test_c31_publication_integrity.py`
- Verifier path resolution confirmed portable (relative `archive_path` only)

### Security and disclosure (C31/C32)
- Private vault passages and path inventories remain in Git history; owner review required before public release
- No credential/private key found in tracked text; Gitleaks/TruffleHog unavailable for deep scan
- Bundled `pandoc-3.14-1-amd64.deb` is GPL-2.0-or-later; MIT notice retained for source archives
- ~2 GB of tracked MI cache files; not covered by cache ignore rules; Docker build context includes them

### Security and disclosure (C33)
- Privacy inventory completed: 4 vault history files must be removed from release tree
- No credentials/secrets found in tracked text
- Third-party copyright: Pandoc GPL-2.0+ binary noted
- Sanitized release strategy (Option B) recommended

---

## [v2.1.4-embedded-figures] — 2026-12-14 (Historical public release, NOT C31)

Tag `v2.1.4-embedded-figures` at `03cbe4720eaa5926c40e9745c98415126a126313`. Released before C31 technical acceptance. Contains:
- Report v1.5 with earlier responder/simulation/multiplicity claims
- Documentation corrections in release description only; report binaries unchanged
- Five release assets (PDF, DOCX, etc.) with embedded historical provenance

---

## [v2.1.3-final-publication] — 2026-12-10

Tag `v2.1.3-final-publication` at `b14cbf7539b16a60e206d6c6f9248fef6f678d99`. Earlier public release.

---

## [v2.1.2-report-integrity] — 2026-12-07

Tag `v2.1.2-report-integrity` at `fd3dd5da1bab52c35228178f5e7d45feb9a33008`.

---

## [v2.1-maintenance-final] — 2026-12-04

Tag `v2.1-maintenance-final` at `191dd053d40e30c2df531831cfe4642b7a9fd6fc`.

---

## [v2.1-maintenance] — 2026-12-03

Tag `v2.1-maintenance` at `c5a5b86d705bd6158af77bc52894affcad8f2be1`.

---

## [v2.1-final-review] — 2026-12-03

Tag `v2.1-final-review` at `fbd10f02586ab485fe3ec2b1cd0f70ea296040a7`.

---

## [v1.0.0] — 2026-11-25

Tag `v1.0.0` at `821b50533d1127643af5b3aa9b99742552068783`. Initial historical release.
