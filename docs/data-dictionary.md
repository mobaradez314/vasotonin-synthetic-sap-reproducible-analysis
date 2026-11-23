# VASOTONIN Synthetic Study - Data Dictionary

**Source:** VASOTONIN_synthetic_corrected_v2.csv (SHA256: 82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd)
**Generator:** VASOTONIN_generate_corrected_v2.py (SEED=20261123, N=272)

---

## Variable Groups

### 1. Identification & Randomization (7 variables)

| Variable | Type | Description | Values/Range |
|----------|------|-------------|--------------|
| subject_id | string | Unique participant identifier | VST-0001 to VST-0272 |
| site_id | string | Study site identifier | SITE-01 to SITE-12 |
| randomization_stratum_sbp | string | Baseline SBP stratification | "low" (<150), "high" (≥150) |
| randomization_stratum_age | string | Age stratification | "young" (<60), "old" (≥60) |
| treatment_arm | integer | Randomized treatment | 0=Placebo, 1=Vasotonin 10mg |
| treatment_label | string | Treatment label | "Placebo", "Vasotonin 10 mg" |
| randomization_sequence_in_stratum | integer | Sequence position within stratum block | 1-4 |

### 2. Baseline Demographics (6 variables)

| Variable | Type | Description | Values/Range |
|----------|------|-------------|--------------|
| age | integer | Age at randomization | 22-80 |
| sex | string | Sex | "Female", "Male" |
| race | string | Race category | "White", "Black", "Asian", "Other" |
| ethnicity | string | Ethnicity | "Not Hispanic or Latino", "Hispanic or Latino" |
| height_cm | float | Height in centimeters | ~151-197 |
| weight_kg | float | Weight in kilograms | ~50-120 |

### 3. Baseline Anthropometric & Lifestyle (4 variables)

| Variable | Type | Description | Values/Range |
|----------|------|-------------|--------------|
| bmi | float | Body mass index (derived) | 18.5-34.9 |
| smoking_status | string | Smoking status | "Never", "Former", "Current" |
| alcohol_use | string | Alcohol consumption | "None", "Light", "Moderate", "Heavy" |
| **Note**: "None" is a literal category value, not missing |

### 4. Baseline Vital Signs (3 variables)

| Variable | Type | Description | Values/Range |
|----------|------|-------------|--------------|
| sbp_baseline | float | Seated SBP (mmHg) | 140-159 |
| dbp_baseline | float | Seated DBP (mmHg) | 90-99 |
| hr_baseline | integer | Heart rate (bpm) | 50-100 |

### 5. Baseline Laboratory & Comorbidities (14 variables)

| Variable | Type | Description | Values/Range |
|----------|------|-------------|--------------|
| egfr_ml_min_1_73m2 | float | eGFR (CKD-EPI 2021 creatinine) | ≥45 (by design) |
| creatinine_baseline_mg_dl | float | Serum creatinine (mg/dL) | ~0.53-1.75 |
| potassium_baseline_mmol_l | float | Serum potassium (mmol/L) | 3.4-5.5 |
| alt_baseline_u_l | float | ALT (U/L) | 8-72 |
| ast_baseline_u_l | float | AST (U/L) | 8-65 |
| hba1c_pct | float | HbA1c (%) | 4.4-8.4 |
| total_cholesterol_mg_dl | float | Total cholesterol (mg/dL) | 115-305 |
| ldl_cholesterol_mg_dl | float | LDL cholesterol (mg/dL) | 50-215 |
| diabetes | integer | Diabetes mellitus | 0/1 |
| ckd | integer | Chronic kidney disease (eGFR<60) | 0/1 |
| statin_use | integer | Statin use at baseline | 0/1 |
| aspirin_use | integer | Aspirin use at baseline | 0/1 |
| nsaid_use | integer | NSAID use at baseline | 0/1 |

### 6. Intercurrent Events (8 variables)

| Variable | Type | Description | Values/Range |
|----------|------|-------------|--------------|
| treatment_discontinued | integer | Discontinued randomized treatment | 0/1 |
| treatment_discontinuation_day | integer/empty | Study day of discontinuation | 22-76 or empty |
| treatment_discontinuation_reason | string | Reason for discontinuation | "Adverse event", "Lack of efficacy", "Participant decision", "Other", "Not discontinued" |
| ae_discontinuation | integer | Discontinuation due to AE | 0/1 |
| study_withdrawn | integer | Withdrawn from study follow-up | 0/1 |
| study_withdrawal_day | integer/empty | Study day of withdrawal | 40-79 or empty |
| study_withdrawal_reason | string | Reason for withdrawal | "Consent withdrawn", "Not withdrawn" |
| rescue_antihypertensive | integer | Initiated rescue antihypertensive | 0/1 |
| rescue_start_day | integer/empty | Study day rescue started | 39-78 or empty |

### 7. Adverse Events (11 variables)

| Variable | Type | Description | Values/Range |
|----------|------|-------------|--------------|
| any_teae | integer | Any treatment-emergent AE | 0/1 |
| teae_count | integer | Count of TE events | ≥0 |
| serious_ae | integer | Any serious AE | 0/1 |
| dizziness_ae | integer | Dizziness event | 0/1 |
| hypotension_ae | integer | Hypotension event | 0/1 |
| hyperkalemia_ae | integer | Hyperkalemia event | 0/1 |
| cough_ae | integer | Cough event | 0/1 |
| headache_ae | integer | Headache event | 0/1 |
| fatigue_ae | integer | Fatigue event | 0/1 |
| other_ae | integer | Other event | 0/1 |

**Hierarchy Rule**: `any_teae=1` if any specific AE=1 or serious_ae=1. `ae_discontinuation=1` ⇔ `treatment_discontinuation_reason="Adverse event"`.

### 8. Visit Schedule & Attendance (4 visits × 6 variables = 24 variables)

For each visit week w ∈ {2, 4, 8, 12}:

| Variable | Type | Description |
|----------|------|-------------|
| visit_target_day_wk{w} | integer | Nominal visit day (w×7) |
| visit_day_wk{w} | integer/empty | Actual visit day (1-90) or empty if missed |
| visit_date_wk{w} | string/empty | Actual visit date (ISO) or empty if missed |
| missed_wk{w} | integer | Visit missed (0/1) |
| post_discontinuation_wk{w} | integer | Visit after treatment discontinuation (0/1) |
| post_rescue_wk{w} | integer | Visit after rescue initiation (0/1) |

**Rule**: Only attended visits (missed=0) have visit_day, visit_date, and outcome values.

### 9. Visit Outcomes (4 visits × 4 variables = 16 variables)

For each visit week w ∈ {2, 4, 8, 12}:

| Variable | Type | Description | Values/Range |
|----------|------|-------------|--------------|
| sbp_wk{w} | float/empty | Seated SBP (mmHg) | 94-184 or empty |
| dbp_wk{w} | float/empty | Seated DBP (mmHg) | 55-110 or empty |
| hr_wk{w} | integer/empty | Heart rate (bpm) | 48-113 or empty |
| adherence_wk{w} | float/empty | Adherence proportion | 0.45-1.0 or empty (0 if post-discontinuation) |

### 10. Study Completion & Derived Variables (12 variables)

| Variable | Type | Description | Values/Range |
|----------|------|-------------|--------------|
| completed_study_followup | integer | Completed study follow-up | 0/1 |
| completed_randomized_treatment | integer | Completed randomized treatment | 0/1 |
| sbp_change_wk12 | float/empty | SBP change from baseline to Week 12 | or empty |
| dbp_change_wk12 | float/empty | DBP change from baseline to Week 12 | or empty |
| hr_change_wk12 | integer/empty | HR change from baseline to Week 12 | or empty |
| responder_wk12 | integer/empty | BP control responder (SBP<140 AND DBP<90) | 0/1/empty |
| sbp_controlled_wk12 | integer/empty | SBP<140 at Week 12 | 0/1/empty |
| dbp_controlled_wk12 | integer/empty | DBP<90 at Week 12 | 0/1/empty |
| creatinine_wk12_mg_dl | float/empty | Week 12 creatinine | or empty |
| potassium_wk12_mmol_l | float/empty | Week 12 potassium | or empty |
| alt_wk12_u_l | float/empty | Week 12 ALT | or empty |

**Critical Rule**: `responder_wk12`, `sbp_controlled_wk12`, `dbp_controlled_wk12` are **empty (missing)** whenever `sbp_wk12` OR `dbp_wk12` is missing. They are **never** imputed as 0/non-responder automatically.

---

## Missing Data Encoding

- **Numeric**: Empty string `""` in CSV → `NaN` in pandas (with `keep_default_na=False, na_filter=False`)
- **Categorical**: Empty string `""` → `NaN` or explicit "Not discontinued"/"Not withdrawn"
- **Literal "None"**: `alcohol_use="None"` is a valid category, NOT missing

---

## Verification Checks (from Generator Assertions)

1. N=272, exactly 136 per arm
2. 272 unique subject_id
3. >30 unique baseline creatinine values (no fixed value)
4. `any_teae ≥ max(all specific AE flags, serious_ae)` for all participants
5. `ae_discontinuation=1` ⇔ `treatment_discontinuation_reason="Adverse event"`
6. `responder_wk12 is None` ⇔ `sbp_wk12 is None or dbp_wk12 is None`
7. If `sbp_wk12` not None, `responder_wk12 == int(sbp_wk12<140 and dbp_wk12<90)`
8. If `sbp_wk12` not None, `visit_date_wk12` not None
9. All `egfr_ml_min_1_73m2 ≥ 44.95`

---

*Generated: 2026-11-23*
*Source: VASOTONIN_generate_corrected_v2.py lines 1-212*