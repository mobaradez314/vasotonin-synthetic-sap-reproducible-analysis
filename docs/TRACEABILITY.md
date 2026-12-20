# VASOTONIN Synthetic Clinical Trial — Traceability Chain

**Publication:** Owner-accepted, path-sanitised manuscript (`v2.3.0-final-publication`). [Acceptance and artifact hashes](OWNER_ACCEPTANCE.md). Historical paths and result identities below describe the scientific development record. They are not download links or evidence of a new execution. See [reproducibility A–E](REPRODUCIBILITY.md) for public scope.

## 1. Dataset Provenance

| Stage | Artifact | Path | SHA256 | Notes |
|-------|----------|------|--------|-------|
| Generator | `VASOTONIN_generate_corrected_v2.py` | `inputs/frozen/` | `bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c` | Deterministic generator, SEED=20261123 |
| Frozen Dataset | `VASOTONIN_synthetic_corrected_v2.csv` | `inputs/frozen/` | `82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd` | 272 participants, 102 variables, immutable |
| Statistical Analysis Input | Same as frozen dataset | — | — | Direct use, no transformation |
| Preserved Numerical Results | Multiple JSON files | `results/` | See Section 3 | Authoritative numerical outputs |

**Dataset Integrity:** The frozen CSV is the single source of truth for all analyses. The generator and seed identify the intended generation procedure; generation was not repeated for this publication.

---

## 2. SAP Provenance

| SAP Requirement | SAP Section | Implemented Method | Execution Evidence | Numerical Result | Reported Conclusion | Deviation/Qualification |
|-----------------|-------------|-------------------|-------------------|------------------|---------------------|-------------------------|
| Primary MMRM | §6.2 | R `mmrm` 0.3.19 REML, unstructured covariance, full KR | `results/local_only/r_mmrm_validation.json` (SHA256: `a47a9a22e08f58c5cef43229a112add42eab188b573ecebbe0ebb34dc980bf83`) | −3.39 mmHg (95% CI: −5.35, −1.43; p=0.0008) | CONFIRMATORY | DEV-001: Python implementation uses Satterthwaite; report uses authoritative R full-KR |
| MAR MI (Supporting) | §7.2 | MICE PMM, donor=5, 10 iter, 100 imp, Rubin+Barnard-Rubin | `results/mar_mi_analysis.json` (SHA256: `036ff356aba2b50a04ad810bbaa7365f44000257236cafa86315364690d5a02d`) | −3.33 mmHg (95% CI: −5.32, −1.33; p=0.0012) | SUPPORTING SENSITIVITY | DEV-002/013: 10-iter MI convergence NOT_ESTABLISHED (R-hat >1.01); 20-iter diagnostics separate |
| MNAR Delta-Adjusted | §9 | Pattern-mixture, δ∈[−10,+10] | `results/mnar_sensitivity.json` (SHA256: `d48cd00b7ee1f7c3e4f07d490a37621a3c256ed6caf2c3f6bbbe82fbcf38944a`) | Significance maintained to δ=+10 (p=0.038); no tipping point | QUALIFIED SENSITIVITY | MNAR scenarios perturb outcomes on MAR missingness; pure MNAR not isolated |
| J2R | §9 | Reference-based, 30 imputations | `results/mnar_sensitivity.json` | −6.47 mmHg (95% CI: −9.99, −2.94; p=0.00037) | SENSITIVITY ONLY | DEV-011: 30 vs 100 imputations; larger MC error |
| Secondary DBP | §8.2 | R `mmrm` full KR (same model as primary) | `results/local_only/r_mmrm_dbp_validation.json` (SHA256: `000ef113333b833ad7ad9dcddefb8e1ab99a2e4713fc714a802f5c8460fcbb18`) | −2.51 mmHg (95% CI: −3.71, −1.31; p=0.00005) | CONFIRMATORY | None |
| Secondary HR | §8.4 | R `mmrm` full KR | `results/local_only/r_mmrm_hr_validation.json` (SHA256: `9dbe549d073f613db9136108dccf191687b9484a94535aaba7e41dc9cbe076be`) | +1.01 bpm (95% CI: −0.166, +2.177; p=0.0922) | DESCRIPTIVE ONLY | No confirmatory Gate 4 eligibility |
| Responder | §8.3 | Post hoc Firth bias-reduced logistic, marginal standardisation, Barnard-Rubin pooling | C30 preserved 100 imputation-level records; `results/responder_analysis.json` (SHA256: `42b71ade83f310abdaf5f725ab5e4b6263713eda1e6df7b947e0a1cd9a52a616`) | Marginal RD 0.106 (95% CI: 0.014, 0.198; p=0.024602); OR 2.030 (95% CI: 1.082, 3.810; log-OR p=0.027652) | SUPPORTIVE / CONFIRMATORY NOT_ESTABLISHED | DEV-010: Firth post hoc; fit convergence/fallback unverified; 10-iter MI convergence unresolved; SAP eligibility not established |
| Multiplicity | §8.1 | Fixed-sequence: SBP→DBP→Responder→HR | `results/multiplicity_analysis.json` (SHA256: `71ed70c0e176778c147f32ab660d75f2a08840c32a1169cab77d87a7bcc96165`) | Gates 1,2 pass; Gate 3 nominal p=0.0246 but NOT_ESTABLISHED; Gate 4 not eligible | NUMERICAL SEQUENCE; SCIENTIFIC PROGRESSION STOPS AT GATE 3 | Gate 3 confirmatory eligibility unresolved |
| Simulation | §11 | 4,000 analyses, 12 scenarios, unpaired | `results/simulation_full_R37_optB/simulation_summary.json` (SHA256: `e1425307ed99993ffca33d5f3508e0bd1485713129aa06edd81f70f5266f8824`) | Type I error 0.054/0.060; Coverage 0.946/0.940; Power 1.000 | HISTORICAL_ONLY | DEV-003: Validates Python approximate-KR only; NOT current R full-KR/Firth pipeline |

---

## 3. Numerical Provenance

### 3.1 Primary Week 12 SBP (MMRM Full Kenward–Roger)
- **Endpoint:** Week 12 change from baseline in seated SBP
- **Analysis Method:** R `mmrm` 0.3.19 REML, unstructured covariance, full Kenward–Roger DF
- **Authoritative Result File:** `results/local_only/r_mmrm_validation.json` (SHA256: `a47a9a22e08f58c5cef43229a112add42eab188b573ecebbe0ebb34dc980bf83`)
- **Relevant Code:** `src/mmrm/primary.py` (SHA256: `d41947d42309c0c30081eb7825e398ad6473b2bf1362b4848e3ffdb40f253981`)
- **Execution Evidence:** Independent R validation; cross-checked with Python implementation
- **Preserved Numerical Result:** −3.3890 mmHg (SE 0.988, DF 258.4, 95% CI: −5.35, −1.43, p=0.00076)
- **Reported Rounded Value:** −3.39 mmHg (Table 7)
- **Report Table/Figure:** Table 7, Figure 2, Figure 4
- **Scientific Qualification:** CONFIRMATORY

### 3.2 Supporting MAR MI (100 Imputations, 10 Iterations)
- **Endpoint:** Week 12 SBP (same estimand)
- **Analysis Method:** MICE PMM (donor=5), 10 iterations, 100 imputations, Rubin+Barnard-Rubin pooling
- **Authoritative Result File:** `results/mar_mi_analysis.json` (SHA256: `036ff356aba2b50a04ad810bbaa7365f44000257236cafa86315364690d5a02d`)
- **Relevant Code:** `src/missingness/mi_mnar_v2.py` (SHA256: `39a0742de721a90a9622aa1351e140335fea151c1339fa01d91badbb57339c0c`)
- **Execution Evidence:** Cache key `4e2f0e361a03047053f1ab13ca464340` (LOCKED, NO_REUSE, algorithm `v2_pmm_donor_provenance_3_svd`, RNG `PCG64_seed_plus_chain_times_10000`)
- **Preserved Numerical Result:** −3.33 mmHg (SE 1.01, DF 182.4, 95% CI: −5.32, −1.33, p=0.0012; FMI=0.083)
- **Reported Rounded Value:** −3.33 mmHg (Table 8)
- **Report Table/Figure:** Table 8, Figure 4
- **Scientific Qualification:** SUPPORTING SENSITIVITY (10-iter convergence NOT_ESTABLISHED; R-hat >1.01 for multiple variables; DEV-002/013)

### 3.3 Secondary Week 12 DBP (MMRM Full Kenward–Roger)
- **Endpoint:** Week 12 change from baseline in seated DBP
- **Analysis Method:** R `mmrm` 0.3.19 REML, unstructured covariance, full Kenward–Roger DF
- **Authoritative Result File:** `results/local_only/r_mmrm_dbp_validation.json` (SHA256: `000ef113333b833ad7ad9dcddefb8e1ab99a2e4713fc714a802f5c8460fcbb18`)
- **Relevant Code:** `src/mmrm/primary.py` (same as primary)
- **Execution Evidence:** Independent R validation
- **Preserved Numerical Result:** −2.5127 mmHg (SE 0.609, DF 240.6, 95% CI: −3.71, −1.31, p=0.000053)
- **Reported Rounded Value:** −2.51 mmHg (Table 9)
- **Report Table/Figure:** Table 9, Figure 3, Figure 4
- **Scientific Qualification:** CONFIRMATORY

### 3.4 Secondary Week 12 HR (MMRM Full Kenward–Roger)
- **Endpoint:** Week 12 change from baseline in heart rate
- **Analysis Method:** R `mmrm` 0.3.19 REML, unstructured covariance, full Kenward–Roger DF
- **Authoritative Result File:** `results/local_only/r_mmrm_hr_validation.json` (SHA256: `9dbe549d073f613db9136108dccf191687b9484a94535aaba7e41dc9cbe076be`)
- **Relevant Code:** `src/mmrm/primary.py` (same as primary)
- **Execution Evidence:** Independent R validation
- **Preserved Numerical Result:** +1.005 bpm (SE 0.595, DF 235.5, 95% CI: −0.166, +2.177, p=0.0922)
- **Reported Rounded Value:** +1.01 bpm (Table 10)
- **Report Table/Figure:** Table 10
- **Scientific Qualification:** DESCRIPTIVE ONLY (no confirmatory Gate 4 eligibility)

### 3.5 Responder Endpoint (SAP Dual-Target: SBP<140 AND DBP<90)
- **Endpoint:** Week 12 BP control responder
- **Analysis Method:** Post hoc Firth bias-reduced logistic regression, marginal standardisation, Barnard-Rubin pooling (df_complete=255)
- **Historical evidence:** C30 preserved 100 imputation-level records; identify the actual responder record by content, not filename alone: `results/responder_analysis.json` (SHA256: `42b71ade83f310abdaf5f725ab5e4b6263713eda1e6df7b947e0a1cd9a52a616`)
- **Relevant Code:** `src/secondary/endpoints_v2.py` (SHA256: `bc18e2b470456d0b5217a38681ff652c01e8e884a9e6b834c4529ace1b9379b2`)
- **Execution Evidence:** Independent pooling arithmetic verification conditional on supplied 100 records; finite-sample pooling reproduced RD p=0.024602, log-OR p=0.027652
- **Preserved Numerical Result:** Marginal RD 0.105777 (95% CI: 0.013659–0.197896); Marginal OR 2.030156 (95% CI: 1.081752–3.810055)
- **Reported Rounded Value:** RD 0.106 (95% CI: 0.014, 0.198; p=0.024602); OR 2.030 (95% CI: 1.082, 3.810; log-OR p=0.027652) (Table 11)
- **Report Table/Figure:** Table 11, Table 12, Figure 7
- **Scientific Qualification:** SUPPORTIVE / CONFIRMATORY ELIGIBILITY NOT_ESTABLISHED (DEV-010: Firth post hoc; fit convergence/fallback unverified; 10-iter MI convergence unresolved; SAP eligibility not established)

### 3.6 MNAR Delta-Adjusted Sensitivity
- **Endpoint:** Week 12 SBP under delta shifts
- **Analysis Method:** Pattern-mixture, δ∈[−10, +10] mmHg shifts on treatment-arm imputations
- **Authoritative Result File:** `results/mnar_sensitivity.json` (SHA256: `d48cd00b7ee1f7c3e4f07d490a37621a3c256ed6caf2c3f6bbbe82fbcf38944a`)
- **Relevant Code:** `src/missingness/mi_mnar_v2.py`
- **Execution Evidence:** All 11 delta values verified against preserved results
- **Preserved Numerical Result:** Significance maintained throughout δ∈[−10, +10]; δ=+10: −2.19 mmHg (p=0.038)
- **Reported Values:** Table 13 (full grid)
- **Report Table/Figure:** Table 13, Figure 6
- **Scientific Qualification:** QUALIFIED SENSITIVITY (no tipping point in tested range; MNAR scenarios perturb outcomes on MAR missingness; pure MNAR not isolated)

### 3.7 Jump-to-Reference (J2R)
- **Endpoint:** Week 12 SBP under reference-based imputation
- **Analysis Method:** Reference-based conditional longitudinal imputation, 30 imputations
- **Authoritative Result File:** `results/mnar_sensitivity.json` (same as MNAR)
- **Relevant Code:** `src/missingness/mi_mnar_v2.py`
- **Preserved Numerical Result:** −6.47 mmHg (SE 1.79, DF 241.1, 95% CI: −9.99, −2.94, p=0.00037)
- **Reported Value:** Table 14
- **Report Table/Figure:** Table 14
- **Scientific Qualification:** SENSITIVITY ONLY (DEV-011: 30 vs 100 imputations; larger MC error)

### 3.8 Historical Simulation Results (R37 Campaign)
- **Endpoint:** Operating characteristics of Python approximate-KR MMRM and MAR MI
- **Analysis Method:** 4,000 analyses (2,000 MMRM + 2,000 MAR MI), 12 scenarios, unpaired design
- **Authoritative Result File:** `results/simulation_full_R37_optB/simulation_summary.json` (SHA256: `e1425307ed99993ffca33d5f3508e0bd1485713129aa06edd81f70f5266f8824`)
- **Relevant Code:** `scripts/simulation_validation_full.py` (execution SHA256: `8c2eb943de961eb06d40959d6c7271924576a4a7fe3736b1e3ee11a510d47aa7`; current SHA256: `2732d861b815cb3587c3f6683e2a6b156e2a4c4e49afa147b63688005b295551`)
- **Execution Evidence:** 6-worker parallel; 100% convergence; checkpoint recovery validated; serial vs parallel equivalence verified
- **Preserved Numerical Results:** Type I error 0.054/0.060; Coverage 0.946/0.940; Power 1.000 (historical Python approximate-KR only)
- **Reported Values:** Table 15, Table 16, Figures 8–10
- **Scientific Qualification:** HISTORICAL_ONLY (DEV-003: does NOT validate current R full-KR or Firth pipeline; MNAR-labelled scenarios do not isolate pure MNAR)

### 3.9 Participant Disposition
- **Source:** Frozen CSV direct counts
- **Values:** Randomized 136/136; Week 12 SBP available 119/121 (87.5%/89.0%); Discontinued 12/18 (8.8%/13.2%); Rescue 15/12 (11.0%/8.8%); Withdrawn 9/6 (6.6%/4.4%)
- **Report Table/Figure:** Table 4, Figure 1
- **Correction:** C27 reconciliation corrected C31 values (C31 used "Completed Week 12" 104/136 both arms; correct is "Week 12 SBP available" 119/121 and 121/136)

### 3.10 Safety Summaries
- **TEAEs:** Any TEAE 58/70 (42.6%/51.5%); SAE 3/5 (2.2%/3.7%); Common TEAEs ≥2% verified
- **Labs:** Creatinine ↑≥0.3 mg/dL 2/3; K>5.5 mmol/L 1/2; ALT/AST>3×ULN 0/0
- **Report Tables:** Table 18, Table 19
- **Qualification:** Descriptive only; synthetic data cannot establish drug safety

---

## 4. Graphical Provenance

| Figure | Title | Numerical/Methodological Inputs | Historical Generation Provenance | Owner-Approved PNG SHA256 | Owner-Approved PDF SHA256 | External Correction Status | Report Figure # | Known Limitations |
|--------|-------|--------------------------------|----------------------------------|---------------------------|---------------------------|---------------------------|-----------------|-------------------|
| 1 | Participant Disposition (CONSORT) | Frozen CSV disposition counts | C27 owner-accepted baseline | `53f8b6aabef089ece670219a2bd15df4e13f669b3aa12facc933e40b6ddc70eb` | `bcce1e540b7c4ec9bd9f4550df53ae8858363b79100ad13906f83fe6f6448265` | **Externally corrected** (ChatGPT supervision, C27 vector baseline) | 1 | Separate vector and raster formats |
| 2 | Longitudinal SBP Profiles | Observed SBP trajectories, counts at risk | C27 owner-accepted baseline | `c3cd356804d39ba16004b7e05011e963c3ec10dd341fda8fda20cc592ee7c27b` | `785c0ae51cd858e6e70d3512f1b3b66814cb039a3792958dbdba8846d1866943` | **Externally corrected** (ChatGPT supervision, C27 vector baseline) | 2 | Annotation +3.4 mmHg outside plotting area |
| 3 | Longitudinal DBP Profiles | Observed DBP trajectories | C27 owner-accepted baseline | `2c25ad5128044c5d92bdbe449408c0c55756e2435da6dc40dc70817a2ed571fb` | `c3cfab88a94a22017e558f18e31544f9b56dc58b8ef995e16a5214e96d7c5315` | **Preserved byte-for-byte from C27** | 3 | None |
| 4 | Treatment Effect Forest Plot | Primary SBP MMRM (−3.39), Supporting MAR MI (−3.33), Secondary DBP MMRM (−2.51) | C27 owner-accepted baseline; C34 reconciliation corrected values | `fa061be2f7d6779679cb2fbefc5a97d8411ec291edd403fe0c2061d7770210bc` | `7632dcf0cb141014bd1b84dfebd1142465031ea44bd009f110df3c556a18aa55` | **Externally corrected** (ChatGPT supervision, C27 vector baseline) | 4 | **3-row BP only** (no responder row); graphical endpoint displacement ~0.182 PDF points (≈0.76 px at 300 DPI) documented in [forest geometry](../reports/figure_provenance/forest_geometry.json) |
| 5 | Missing Data by Visit | Per-arm missingness by visit | C27 owner-accepted baseline | `1561b2b4d2befeadd1fa10aaa9a6a5969847b8bafb6de3ca2d7b171f57110c7d` | `a200a05fa4b762e1beff67ac27d17d86a0469d7124df48d210b69a47297c3ed2` | **Preserved byte-for-byte from C27** | 5 | Table 6 shows combined-arm; Figure 5 shows per-arm (both correct at respective aggregation) |
| 6 | MNAR Delta-Adjusted | Delta grid δ∈[−10,+10] results | C27 owner-accepted baseline | `32b156251af6f9d662c429929b41e0c3921a83202e628fe324cf7075836e70b8` | `a1a117b5834f8702c1e775f23efd8985b81a6ba23d72c3b3e7e73d412456c049` | **Preserved byte-for-byte from C27** | 6 | Unsupported tipping point annotation removed in C34+ |
| 7 | Fixed-Sequence Multiplicity | Gate p-values and status | C27 owner-accepted baseline; C34 reconciliation corrected | `66f1544056abc29e0a8d981b8ce52986add71a7c13845e2427b4ae824be2ab09` | `2d45f0d22af4feb7790ecc49a4f7a0adc3bd10bb103bad2fb6c7a581c289fffc` | **Externally corrected** (ChatGPT supervision, C27 vector baseline) | 7 | Gate 3 dashed arrow, NOT_ESTABLISHED label; historical p-values (0.058, 0.037) removed |
| 8 | Simulation Effect Bias | 12 scenarios × 2 methods bias | Historical R37 campaign | `36635437087fc544e85fef89b0362b7b8365f339088772d7e01f4205f26db611` | `77d76845c0a38ee6a45b21ce712763f7a7866aaf6b66709820497a3490d161d0` | **Preserved byte-for-byte from C27** | 8 | Applies to historical Python approximate-KR only |
| 9 | Simulation CI Coverage | 12 scenarios × 2 methods coverage | Historical R37 campaign | `acce661dc646f0d7004ced1788f26fb622fc60ab1aad37a5fa3d341e409010a8` | `f6697a70c5c80f0e492d3227e1c4d3c80ff44d045c42af5364ac9c2a12aa1eac` | **Preserved byte-for-byte from C27** | 9 | Applies to historical Python approximate-KR only |
| 10 | Simulation Rejection Rates | 12 scenarios × 2 methods rejection | Historical R37 campaign | `e8bba94d1b099beaf81e81b6b5d1b47ca0a3814e49f87f027caec1eeee19c4a4` | `66b36e1861faa1e96fe3adfa309bf37096bada5d7a189b02cd8aaa65ea90b4c0` | **Preserved byte-for-byte from C27** | 10 | Applies to historical Python approximate-KR only |
| 11 | AI-Assisted Workflow | VAULT_FIRST_WEB_FALLBACK architecture | C27 owner-accepted baseline | `d371939eb8b1f71858cede3aea0dd909dbbfd66e2b7dc58f45310c12d75585b8` | `d10e43ee16fefcbe10df88264a1061fbeb9818bbcc70fc6315e4a22a660ae3fa` | **Preserved byte-for-byte from C27** | 11 | Conceptual diagram only |

**Historical source package for the 22 standalone assets (11 PNG + 11 PDF), SHA256: `f6dda0a86f79e75422d069efa042e961d92b511543e704d2b9276d1906cf7e82`.**

---

## 5. Knowledge provenance

The intended vault-first workflow combined regulatory/methodological and implementation knowledge, supplemented by targeted external retrieval. Registration or later retrieval does not prove which passage informed a specific decision. Private vault passages, configurations and transcripts are not part of this publication. See [AI methodology](AI_METHODOLOGY.md).

## 6. From historical manuscript to accepted files

C43 Markdown (`d90e11d054801ca99f7cd2261c308b3283f5af07673f754a7f2abff05d1fd3e5`) is a historical source, not the accepted report. External production restored Table 3 from SAP excerpts, rather than claiming recovery of its original rendering. The owner accepted the resulting manuscript; its path-sanitised successor changes two backup path prefixes in §15.5. See the [review record](../reports/REVIEW_STATUS.md), [correction ledger](../reports/CORRECTION_LEDGER.md) and superseding [owner acceptance](OWNER_ACCEPTANCE.md).

The approved ZIP SHA256 is `e945d9ea6ebe61ac661ee281f544cd3d377de956e8d9b990aa134414a218e58a`. Its [member manifest](../reports/manifest.json) binds the four reports and the [figure manifest](../reports/figure_provenance/manifest.json); standalone figures live in [reports/figures](../reports/figures/). The publication-wide inventory is `release-manifest.json`, separate from the manuscript inventory. A file hash establishes identity, not fit convergence, generation history, or a release on a remote host.
