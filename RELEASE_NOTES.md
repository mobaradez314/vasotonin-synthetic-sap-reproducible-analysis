# VASOTONIN V2 — Release Notes

## C31 Accepted Baseline (Local — Not Yet Published)

**Report:** C31 (document integrity correction; no scientific refitting)  
**Date:** 2026-12-17  
**Commit:** `2fe58fd7e4f5b36157ccc48627afcbf2d1746b6c`  
**Branch:** `science/v2-sap-conformant-mi`  
**Scientific Qualification:** `PARTIALLY_QUALIFIED` (unchanged)  
**Current SAP Compliance:** `PARTIAL`

**This is a local C31 checkpoint. No public release has been created. The proposed `v2.2.0-c31-reproducible-demo` tag does not exist on GitHub.**

### C31 Technical Acceptance Summary
- C31 report (`reports/VASOTONIN_Clinical_Study_Report.md`) corrected all C30 PDF defects:
  - Page 5: Resolved contradictory "Three endpoints" / "Two endpoints" statements
  - Page 16: Fixed duplicated `bias-reduced` phrase
  - Page 26: Fixed malformed `samples)).ory (p = 0.0246)`
- Four-format exports (MD, HTML, DOCX, PDF) verified against actual content and figure embeddings
- C31 publication integrity verifier accepts actual C31 archive; same verifier rejects immutable C30 archive (exit 1, `REJECT`)
- 16 scientific source identities hash-verified; frozen SAP and dataset unchanged
- Figure 4 (forest plot) and Figure 7 (multiplicity) re-rendered from preserved values; other 9 figure pairs retained
- Zero new scientific computation: `NEW_SCIENTIFIC_COMPUTATION_SECONDS = 0`
- Responder results: supportive only; confirmatory Gate 3 and Gate 4 eligibility `NOT_ESTABLISHED`
- MAR MI convergence `NOT_ESTABLISHED` at 10 iterations
- Historical simulation `HISTORICAL_ONLY` — does not validate corrected full-KR/Firth pipeline
- AI methodology and knowledge provenance explicitly documented with limits

---

## Historical Public Release: v2.1.4-embedded-figures (2026-12-14)

**Tag:** `v2.1.4-embedded-figures` at `03cbe4720eaa5926c40e9745c98415126a126313`  
**Branch:** `science/v2-sap-conformant-mi` (historical HEAD)  
**Report Version:** 1.5 → updated to 1.7 in branch docs  
**This is the current public release. It does NOT contain the C31 accepted report.**

### Key Historical Corrections (v1.1 → v1.2 → v1.3 → v1.4 → v1.5)
1. **Fixed-sequence multiplicity hierarchy corrected** to SAP §8.1 order (SBP → DBP → Responder → HR)
2. **Simulation interpretation limitations** documented (MNAR-labelled scenarios = outcome perturbations on MAR)
3. **External scientific review acknowledged** (identified issues after earlier Hermes PASS claims)
4. **Responder definition corrected** to SAP dual-target (SBP<140 & DBP<90)
5. **Simulation requirements use literal SAP wording** (§11), not derived "per method" criterion
6. **External LLM supervision statement clarified** (ChatGPT-assisted review under human supervision)
7. **Clinical meaningfulness claims removed/qualified**
8. **Responder provenance discrepancy documented** (canonical implementation exists; persisted result not linked)
9. **Multiplicity algorithm verified PASS; integrated qualification PARTIAL**
10. **AI workflow limitation documented** (result selection, provenance management, autonomous qualification)
11. **Definitive publication-quality report v1.5** with 11 figures, 18 tables, 42-page PDF

### Historical Scientific Qualification (from v1.5)
| Component | Status |
|-----------|--------|
| Simulation Harness | ✅ QUALIFIED |
| Simulation (SAP §11) | ✅ QUALIFIED (within MCSE) |
| MAR MI Computational | ✅ QUALIFIED |
| MAR MI Scientific | ⚠️ PARTIALLY_QUALIFIED (convergence NOT_ESTABLISHED) |
| MNAR Components | ✅ QUALIFIED |
| Primary SBP (MMRM) | ✅ CONFIRMATORY |
| Supporting MAR MI SBP | ✅ SUPPORTING SENSITIVITY |
| Secondary DBP | ✅ CONFIRMATORY |
| Secondary Responder | ⚠️ PROVENANCE_DISCREPANCY |
| Secondary HR | ❌ NOT TESTED |
| Multiplicity Algorithm | ✅ PASS |
| Integrated SAP Multiplicity | ⚠️ PARTIAL |
| Integrated V2 | ⚠️ PARTIALLY_QUALIFIED |

### Unresolved SAP Deviations (5 of 14 total)
| ID | Deviation |
|----|-----------|
| DEV-001 | Kenward-Roger DF not implemented (SAP specifies Kenward-Roger/Satterthwaite) |
| DEV-002 | MAR MI convergence NOT_ESTABLISHED |
| DEV-003 | UNPAIRED simulation design |
| DEV-010 | Responder provenance discrepancy |
| DEV-013 | Convergence diagnostics not exercised at required scale |

Full register: `audit/SAP_DEVIATION_REGISTER.md` (14 deviations)

---

## C32 Release Preparation (This Work — Not Yet Published)

**Proposed Version:** `v2.2.0-c31-reproducible-demo`  
**Proposed Target Commit:** `[PUBLIC_RELEASE_COMMIT - to be set at publication]` (C32: C31 baseline + C32/C33 documentation)  
**C31 Scientific Baseline:** `2fe58fd7e4f5b36157ccc48627afcbf2d1746b6c`  
**Proposed Tag:** New annotated tag `v2.2.0-c31-reproducible-demo` (not moving `v2.1.4-embedded-figures`)  
**Release Readiness:** `READY_FOR_FINAL_USER_APPROVAL` (no material blockers except disclosure review)  
**Public Release Created:** NO — requires explicit user approval

### C32 Documentation Additions
- `README.md` — C31-qualified overview with four reproducibility levels
- `docs/AI_METHODOLOGY.md` — AI agent role, model attribution, human/external supervision
- `docs/study-limitations.md` — Current limitations table with real-study impact assessment
- `docs/REPRODUCIBILITY.md` — Clean-checkout assessment (A/B/C levels, NOT_ESTABLISHED boundaries)
- `CHANGELOG.md` — This file, with C31/C32 entries
- `CITATION.cff` — Updated to C31 commit, correct version, scientific scope
- `docs/report-requirements.txt` — Isolated report-only Python dependencies
- `docs/C31_ACCEPTED_ARTIFACTS.sha256` — Checksum list for 21 accepted artifacts
- `scripts/reproduce_report.py` — Portability fix: removed workstation-specific path lookup
- `scripts/verify_report_formats.py` — C32 portability: uses manifest `archive_path` only
- `tests/test_c31_publication_integrity.py` — C31 positive, C30 negative, mutation rejection tests
- `scientific_evidence/responder_execution_evidence.json` — Exact copy of accepted 100 records

### Verification Evidence (Local)
- C31 clean-checkout verifier: `ACCEPT` (exit 0)
- C30 immutable archive: `REJECT` (exit 1, PDF pages 5, 16, 26)
- C31 four-format local exports: `ACCEPT` (exit 0, 11 embedded figure usages, no page overflow)
- Regression tests: `python -m unittest tests/test_c31_publication_integrity.py -v` → PASS
- Report-only reproduction: clean isolated environment, byte-identity checks passed

### Proposed Release Assets
| Asset | Source | Purpose |
|-------|--------|---------|
| `VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.zip` | C31 accepted archive | Complete review package with 16 source hashes |
| `VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.acceptance.json` | C31 archive-bound receipt | Hash-bound final acceptance evidence |
| `VASOTONIN_Clinical_Study_Report.{md,html,docx,pdf}` | C31 accepted exports | Four-format report |
| `reports/figures/*.{png,pdf}` | C31 reviewed figures | 11 figures × 2 formats |
| `inputs/frozen/*.{docx,csv,py}` | Frozen inputs | SAP, dataset, generator |
| `results/*.json` | Preserved results | Numerical evidence |
| `docs/*.md` | C31+C32 documentation | Limitations, methodology, reproducibility |
| `scripts/*.py` | Verification/reproduction | Content verifier, report reproducer, test |
| `CITATION.cff` | Updated | Correct version/commit |
| `CHANGELOG.md` | New | Full history |
| `LICENSE` | MIT | Licence |

---

## Known Provenance Limitations (All Releases)

1. **Execution-time simulation source:** SHA256 differs from current (post-simulation fix). Historical source not separately archived.
2. **Execution log:** Not persisted (tee output not flushed).
3. **Exact environment:** Python/R package versions frozen but OS-level dependencies may vary.
4. **R mmrm package:** Requires TMB compilation; results may vary with compiler version.
5. **Responder provenance discrepancy:** Canonical implementation exists with SAP endpoint and MI-aware pooling; persisted result uses different endpoint and simple logistic regression; no established execution-to-result provenance.
6. **Private vault content in Git history:** Historical vault passages and path inventories tracked; owner review required before public release; history rewriting not authorised.
7. **~2 GB tracked MI cache:** Not covered by cache ignore rules; Docker build context would include them.

---

## License

MIT License — see [LICENSE](LICENSE)

---

## Citation (Proposed for C31)

```bibtex
@software{vasotonin_v2_2026,
  author       = {Marc-Olivier Baradez},
  title        = {VASOTONIN V2: Knowledge-Augmented AI and a Synthetic Clinical Trial Demonstration},
  version      = {v2.2.0-c31-reproducible-demo},
  year         = {2026},
  url          = {https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis},
  note         = {Synthetic clinical trial with AI-agent statistical analysis, external review, and artifact-level acceptance; SCIENTIFIC_QUALIFICATION=PARTIALLY_QUALIFIED}
}
```

---

## Contact

Marc-Olivier Baradez (mobaradez314 on GitHub)
