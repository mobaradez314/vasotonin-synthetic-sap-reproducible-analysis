# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-11-23

### Added
- Complete reproducible analysis pipeline for synthetic VASOTONIN hypertension study (VST-301)
- Data validation with comprehensive QC checks (272 rows × 102 columns, 136 per arm, 12 sites)
- Primary MMRM analysis with unstructured covariance (REML) for Week 12 SBP
- Supporting analyses: complete-case ANCOVA (HC3), marginal longitudinal OLS (clustered CR2)
- Secondary endpoints: Week 12 DBP (MMRM), Responder (logistic), Heart Rate (MMRM)
- Fixed-sequence multiplicity control (α=0.05): SBP → DBP → Responder → HR
- MAR Multiple Imputation (100 imputations, PMM) with Rubin's rules pooling
- MNAR sensitivity: delta-adjusted (δ ∈ [-10, +10]), jump-to-reference, tipping point
- Safety analyses: TEAE summaries, named AE categories with Newcombe CI, lab shifts
- Subgroup analyses: SBP stratum, age stratum, sex, race (joint HC3 Wald tests)
- Site exploratory analysis: fixed site×treatment interaction, site variance
- Independent verification: exact numerical agreement with GLS using primary covariance
- Protocol deviations log (7 deviations, 0 critical/major)
- Comprehensive study limitations documentation
- Evidence ledger for LOCAL_ONLY mode (hermes-second-brain + hermes-wiki)
- Full reproducibility: frozen inputs with SHA256, deterministic generator, single-command execution

### Fixed
- N/A (initial release)

### Changed
- N/A (initial release)

### Removed
- N/A (initial release)

### Security
- No real participant data, credentials, or sensitive information
- Frozen inputs verified by SHA256 checksums
- All dependencies from public PyPI

### Known Limitations
- Entirely synthetic data (no clinical conclusions possible)
- Single simulation realization (no operating characteristics)
- Kenward-Roger df not implemented (residual df approximation used)
- MAR MI simplified (PMM, Week 12 only; not full chained equations)
- Responder MI not implemented (complete-case only)
- WEB_OPEN mode not executed (no cross-mode comparison)
- Subgroup age stratum interaction numerically unstable (collinearity)
- GitHub remote repository not created (local only)

---

## Unreleased

### Planned
- WEB_OPEN mode execution and comparative report
- GitHub Actions CI workflow for reproducibility verification
- PDF report generation via pandoc/LaTeX
- Full MICE chained equations implementation
- Responder analysis with MI (logistic regression pooling)
- Kenward-Roger df implementation in Python
- Power simulation (≥2000 replicates) for operating characteristics
- GitHub repository publication (private initially)