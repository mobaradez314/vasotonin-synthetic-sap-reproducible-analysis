# SAP deviation and limitation register

The following dispositions are from §13 of the [owner-accepted manuscript](../reports/report.md). They supersede historical dispositions for this publication; they do not change the older evidence. See [scientific qualification](../docs/SCIENTIFIC_QUALIFICATION.md) for the rationale.


| ID | Category | Deviation | Disposition |
|----|----------|-----------|-------------|
| **DEV-001** | Statistical Method | Python implementation uses Satterthwaite; report cites R `mmrm` 0.3.19 full Kenward-Roger results | CORRECTED; report uses authoritative R KR inference |
| **DEV-002** | Statistical Method | 20-iteration descriptive MAR MI diagnostics improved (6/8 ≤1.01); 10-iteration responder MI convergence not established | OPEN; responder uncertainty may be affected |
| **DEV-003** | Simulation scope | Historical Python approximate-KR campaign did not validate current R full-KR/Firth pipeline; MNAR-labelled scenarios do not isolate pure MNAR | HISTORICAL_ONLY; current-method qualification incomplete |
| **DEV-004** | Simulation Allocation | Report description error (not implementation); actual allocation meets SAP minimums | REPORT CORRECTED |
| **DEV-005** | MNAR Interpretation | Executive Summary claimed significance only to δ = +8; actual δ = +10 | REPORT CORRECTED |
| **DEV-006** | Historical Type I Error | 0.054 (historical MMRM), 0.060 (MAR MI), above nominal | HISTORICAL_ONLY; current methods not validated |
| **DEV-007** | Historical Coverage | 0.946 (historical MMRM), 0.940 (MAR MI), below nominal | HISTORICAL_ONLY; current methods not validated |
| **DEV-008** | Provenance | Simulation source modified post-execution; historical source SHA256 documented but not archived | LIMITATION DOCUMENTED |
| **DEV-009** | Provenance | No detailed execution.log persisted (tee output not flushed) | LIMITATION DOCUMENTED |
| **DEV-010** | Responder analysis | Post hoc Firth separation remedy on 10-iteration MI; pooling verified conditional on 100 records, fit convergence/fallback and SAP confirmatory eligibility unresolved | SUPPORTIVE; Gate 3 not established |
| **DEV-011** | J2R imputations | 30 imputed datasets versus 100 for MAR | sensitivity qualification limited; not a confirmatory gate |
| **DEV-012** | Cache Reuse | R35 cache LOCKED, NO_REUSE; new MI run generated | POLICY DOCUMENTED |
| **DEV-013** | MI diagnostics | 20-iteration descriptive diagnostics do not validate 10-iteration responder imputations | Responder MI convergence NOT ESTABLISHED |
| **DEV-014** | Missing Data Mechanism | Stochastic MAR based on empirical visit patterns; MNAR delta shifts treatment arm only | DESIGN DOCUMENTED |

**Table:** Register of Material Deviations and Limitations (14 total)

### 13.2 Remaining Scientific Limitations

| ID | Deviation | Scientific Consequence |
|----|-----------|------------------------|
| DEV-001 | Python implementation uses Satterthwaite; report corrected to use R `mmrm` full KR | Resolved for report; Python implementation unchanged |
| DEV-002 | MAR MI convergence | 20-iteration improvement does not establish 10-iteration responder convergence; uncertainty may be affected |
| DEV-003 | Historical simulations | No current full-KR/Firth operating-characteristic qualification or pure MNAR validation |
| DEV-010 | Responder post hoc Firth | Conditional pooling arithmetic verified; fit convergence/fallback and SAP confirmatory eligibility unresolved |
| DEV-013 | MI diagnostics | 10-iteration responder imputations not qualified by 20-iteration diagnostics |
