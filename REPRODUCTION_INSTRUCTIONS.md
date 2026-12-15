# VASOTONIN V2 — Reproduction Instructions

**Report Version:** 1.7 (Complete Figure Integration and Visual Integrity)  
**Repository:** https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis  
**Moving Branch:** `science/v2-sap-conformant-mi`  
**Release Tag:** `v2.1.4-embedded-figures`  
**Release Tag Target:** `03cbe4720eaa5926c40e9745c98415126a126313`

## Release provenance

- **Immutable release:** [v2.1.4-embedded-figures](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases/tag/v2.1.4-embedded-figures); **release tag target:** `03cbe4720eaa5926c40e9745c98415126a126313`.
- **Scientific evidence commit for this maintenance:** `03cbe4720eaa5926c40e9745c98415126a126313` (the preserved v2.1.4 evidence snapshot, not a new scientific freeze or qualification).
- **Historical v2.1.3 release:** `v2.1.3-final-publication` at `b14cbf7539b16a60e206d6c6f9248fef6f678d99`; not the v2.1.4 target.
- **Historical documentation/reproduction milestone:** `c5a5b86d705bd6158af77bc52894affcad8f2be1` added the report-reproduction script and documentation/CI corrections; it is not the v1.7 report publication source.
- **Moving branch:** `science/v2-sap-conformant-mi` may advance for documentation maintenance. Its HEAD is not the immutable release identity.
- **Report version:** 1.7 — Complete Figure Integration and Visual Integrity. **Scientific qualification:** `PARTIALLY_QUALIFIED` (unchanged).

The tag tree and all five downloadable release assets remain unchanged historical snapshots, including their embedded stale provenance text. Metadata corrections apply to the maintained branch documents and GitHub release description only; they do not alter the published report binaries. Use the immutable tag for reproduction and these maintained instructions for corrected checkout identity. The later documentation-maintenance SHA is recorded in an external closure receipt, not self-referenced here.

---

## Two Reproducibility Pathways

This repository provides two distinct pathways for independent verification.

---

## Pathway A — Reproduce Published Report (Default)

**Use this pathway to verify the published clinical study report without re-running the full simulation.**

### Prerequisites

- Python 3.12+ with standard scientific stack (NumPy, SciPy, pandas)
- No R, no simulation execution required
- ~50 MB disk space for repository clone

### Steps

```bash
# 1. Clone repository
git clone https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis.git
cd vasotonin-synthetic-sap-reproducible-analysis

# Checkout and verify the immutable release (not the moving branch)
git checkout --detach v2.1.4-embedded-figures
git rev-parse HEAD
# Expected: 03cbe4720eaa5926c40e9745c98415126a126313
test "$(git rev-parse HEAD)" = "03cbe4720eaa5926c40e9745c98415126a126313"
test "$(git rev-parse 'v2.1.4-embedded-figures^{commit}')" = "03cbe4720eaa5926c40e9745c98415126a126313"

# 3. Verify key result files exist
ls results/*.json

# 4. Regenerate key report tables from preserved JSON
# Primary MMRM
python -c "
import json
d=json.load(open('results/primary_mmr_analysis.json'))
print(f'MMRM: {d[\"estimate\"]:.2f} mmHg (95% CI: {d[\"ci_95\"][0]:.2f}, {d[\"ci_95\"][1]:.2f}), p={d[\"p_value\"]:.6f}')
"

# MAR MI
python -c "
import json
d=json.load(open('results/mar_mi_analysis.json'))
print(f'MAR MI: {d[\"pooled_estimate_sbp\"]:.2f} mmHg (95% CI: {d[\"pooled_ci_95_sbp\"][0]:.2f}, {d[\"pooled_ci_95_sbp\"][1]:.2f}), p={d[\"p_value\"]:.6f})'
"

# DBP
python -c "
import json
d=json.load(open('results/secondary_dbp_analysis.json'))
print(f'DBP: {d[\"estimate\"]:.2f} mmHg (95% CI: {d[\"ci_95\"][0]:.2f}, {d[\"ci_95\"][1]:.2f}), p={d[\"p_value\"]:.6f})'
"

# HR
python -c "
import json
d=json.load(open('results/secondary_hr_analysis.json'))
print(f'HR: {d[\"estimate\"]:.2f} bpm (95% CI: {d[\"ci_95\"][0]:.2f}, {d[\"ci_95\"][1]:.2f}), p={d[\"p_value\"]:.6f})'
"

# Responder
python -c "
import json
d=json.load(open('results/responder_analysis.json'))
print(f'Responder OR: {d[\"odds_ratio\"]:.2f} (95% CI: {d[\"ci_95_or\"][0]:.2f}, {d[\"ci_95_or\"][1]:.2f}), p={d[\"p_value\"]:.6f}')
"

# Multiplicity
python -c "
import json
d=json.load(open('results/multiplicity_analysis.json'))
import json as json_mod
print(json_mod.dumps(d['final_inference'], indent=2))
"

# MNAR Sensitivity
python -c "
import json
d=json.load(open('results/mnar_sensitivity.json'))
for delta in [-10, -8, -6, -4, -2, 0, 2, 4, 6, 8, 10]:
    dd = d['delta_adjusted'][str(delta)]
    print(f'δ={delta:+3d}: {dd[\"treatment_effect\"]:.2f} mmHg (95% CI: {dd[\"ci_95\"][0]:.2f}, {dd[\"ci_95\"][1]:.2f}), p={dd[\"p_value\"]:.6f}')
"

# J2R
python -c "
import json
d=json.load(open('results/mnar_sensitivity.json'))
j2r = d['jump_to_reference']
print(f'J2R: {j2r[\"mean_treatment_effect\"]:.2f} mmHg (95% CI: {j2r[\"ci_95\"][0]:.2f}, {j2r[\"ci_95\"][1]:.2f}), p={j2r[\"p_value\"]:.6f})'
"
```

### Expected Outputs

All numerical values must match the published report (v1.7) exactly within rounding.

### Verification Checklist

- [ ] Primary MMRM: -3.39 mmHg, CI (-5.36, -1.42), p=0.0008
- [ ] MAR MI: -3.33 mmHg, CI (-5.32, -1.33), p=0.0012
- [ ] DBP: -2.51 mmHg, CI (-3.72, -1.30), p=0.00006
- [ ] HR: +1.01 bpm, CI (-0.17, +2.19), p=0.095
- [ ] Responder: OR 2.09, CI (0.98, 4.47), p=0.058
- [ ] Multiplicity: 2 confirmatory (Primary SBP MMRM, DBP), 1 not confirmatory (Responder), 1 not tested (HR)
- [ ] MNAR δ=+10: -2.19 mmHg, p=0.038 (significant)
- [ ] J2R: -6.47 mmHg, p=0.00037

---

## Pathway C — Regenerate Full Report (All Formats + Figures)

**Use this pathway to regenerate the complete clinical study report (Markdown, HTML, DOCX, PDF) and all 11 figures from the authoritative source.**

### Prerequisites

- Python 3.12+ with standard scientific stack (NumPy, SciPy, pandas, matplotlib)
- Pandoc with weasyprint (for PDF generation)
- ~100 MB disk space for output

### Steps

```bash
# 1. Clone repository (or use existing)
git clone https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis.git
cd vasotonin-synthetic-sap-reproducible-analysis

# Checkout and verify the immutable release (not the moving branch)
git checkout --detach v2.1.4-embedded-figures
git rev-parse HEAD
# Expected: 03cbe4720eaa5926c40e9745c98415126a126313
test "$(git rev-parse HEAD)" = "03cbe4720eaa5926c40e9745c98415126a126313"
test "$(git rev-parse 'v2.1.4-embedded-figures^{commit}')" = "03cbe4720eaa5926c40e9745c98415126a126313"

# 3. Run report reproduction script
# This generates all 11 figures + Markdown, HTML, DOCX, PDF reports
python scripts/reproduce_report.py --output reproduction_output

# 4. Verify outputs
ls reproduction_output/
# Should contain: VASOTONIN_Clinical_Study_Report.md/.html/.docx/.pdf + figures/
```

The `reproduce_report.py` script uses only the frozen dataset, preserved numerical evidence, and authoritative scientific text. It does not fit statistical models, execute simulations, or perform imputations.

**Use this pathway only if you explicitly want to regenerate all statistical analyses and/or the full simulation campaign.**

### Prerequisites

#### System Requirements

- Linux (WSL on Windows supported) or macOS
- 16 GB RAM recommended (8 GB minimum)
- 12+ CPU cores recommended for parallel simulation
- 50 GB free disk space for simulation outputs

#### Python Environment

```bash
# Use the established venv path or create equivalent
python -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install numpy scipy pandas statsmodels scikit-learn pyyaml pypandoc weasyprint
```

#### R Environment (Required for MMRM cross-validation)

```bash
# R 4.3+ with packages in /home/mobaradez/R/library (or equivalent)
# Required: mmrm (via TMB), mice, sandwich, emmeans, jsonlite, numDeriv
# Installation may require TMB compilation (C++ toolchain needed)
```

### Reproduce Frozen-Data Analyses

```bash
# 1. Primary MMRM
cd /home/mobaradez/vasotonin-analysis
python -c "
from src.mmrm.primary import MMRMModel, prepare_long_data
from ingest_validate.validate import load_data, convert_types
df = convert_types(load_data())
long_df = prepare_long_data(df)
model = MMRMModel(long_df)
result = model.fit(method='Nelder-Mead', maxiter=2000)
contrast = model.week12_contrast(result)
print(f'Estimate: {contrast[\"estimate\"]:.4f}')
print(f'SE: {contrast[\"se\"]:.4f}')
print(f'DF: {model._satterthwaite_df(result, contrast[\"contrast_vector\"]):.2f}')
"

# 2. MAR MI (uses existing cache 4e2f0e36)
python -c "
from src.missingness.mi_mnar_v2 import run_mar_mi_v2_json_result
from ingest_validate.validate import load_data, convert_types
df = convert_types(load_data())
result = run_mar_mi_v2_json_result(df, n_imputations=100, cache_mode='auto')
print(f'Pooled: {result[\"pooled_estimate_sbp\"]:.4f}')
print(f'SE: {result[\"pooled_se_sbp\"]:.4f}')
print(f'CI: {result[\"pooled_ci_95_sbp\"]}')
print(f'p: {result[\"p_value\"]:.6f}')
"

# 3. MNAR Sensitivity
python -c "
from src.missingness.mi_mnar_v2 import run_mnar_sensitivity_v2, run_mar_mi_v2_datasets
from ingest_validate.validate import load_data, convert_types
import json, numpy as np
df = convert_types(load_data())
mar_datasets = run_mar_mi_v2_datasets(df, n_imputations=100, cache_mode='auto')
mnar = run_mnar_sensitivity_v2(df, mar_datasets=mar_datasets)
# Save with numpy conversion
def convert(obj):
    if isinstance(obj, (np.integer, np.floating)): return float(obj)
    if isinstance(obj, np.ndarray): return obj.tolist()
    if isinstance(obj, dict): return {str(k): convert(v) for k,v in obj.items()}
    if isinstance(obj, list): return [convert(v) for v in obj]
    return obj
with open('results/mnar_sensitivity_reproduced.json', 'w') as f:
    json.dump(convert(mnar), f, indent=2)
"
```

### Reproduce Full Simulation Campaign (R37)

**⚠️ This requires ~11 hours on 6 workers. Only run if independently necessary.**

```bash
# 1. Verify configuration
cat audit/rounds/R37/simulation_config_option_b.json | jq '.scenarios | length'
# Expected: 12

# 2. Launch simulation (uses established environment)
cd /home/mobaradez/vasotonin-analysis
tmux new-session -d -s vasotonin_sim_repro '
python scripts/simulation_validation_full.py \
  --full --config option_b --workers 6 \
  --output results/simulation_full_R37_optB_repro
'

# 3. Monitor progress
tmux attach -t vasotonin_sim_repro

# 4. After completion, verify
python -c "
import json
with open('results/simulation_full_R37_optB_repro/simulation_summary.json') as f:
    d = json.load(f)
print(f'Total replicates: {d[\"total_replicates\"]}')
print(f'Convergence: {all(p[\"convergence_rate\"]==1.0 for p in d[\"performance\"].values())}')
"
```

### Environment Specifications (Frozen)

| Component | Version | Location |
|-----------|---------|----------|
| Python | 3.12.3 | `python` |
| NumPy | 2.4.6 | venv |
| SciPy | 1.17.1 | venv |
| pandas | 2.2.2 | venv |
| statsmodels | 0.14.2 | venv |
| R | 4.3.3 | system |
| R mmrm | 0.3.19 | `/home/mobaradez/R/library` |
| R mice | 3.20.0 | `/home/mobaradez/R/library` |
| R sandwich | 3.1.3 | `/home/mobaradez/R/library` |

### Random Seeds and Configuration

| Item | Value |
|------|-------|
| Simulation Config | `audit/rounds/R37/simulation_config_option_b.json` (SHA256: `9fcc0d15...`) |
| Base Seeds | 100000, 200000, 300000, ... (12 ranges × 100,000 offset) |
| MAR MI Cache | `4e2f0e361a03047053f1ab13ca464340` (LOCKED, NO_REUSE) |
| MAR MI Seed | 20261123 |
| MAR MI Imputations | 100 |
| MAR MI Iterations | 10 |

### Worker Settings

- **Workers:** 6 (validated optimal)
- **Thread Control:** `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1` per worker
- **Memory:** ~250 MB peak aggregate
- **Checkpoint:** Every 5 replicates per scenario (atomic, fcntl-locked)

### Known Provenance Limitations

1. **Execution-Time Source:** Simulation source SHA256 `8c2eb943...` differs from current `2732d861...` (post-simulation reject_null fix). Historical source not separately archived.
2. **Execution Log:** No detailed `execution.log` persisted (tee output not flushed).
3. **Exact Environment:** Python/R package versions frozen but OS-level dependencies (BLAS, libc) may vary.
4. **R mmrm Package:** Requires TMB compilation; results may vary slightly with compiler version.
5. **Responder Provenance Discrepancy:** Canonical implementation exists with SAP endpoint and MI-aware pooling; persisted result uses different endpoint and simple logistic regression; no established execution-to-result provenance.

---

## Verification of Reproduction

### Pathway A Verification (Completed)

```bash
# From restored final archive - all checks PASS
cd /tmp/vasotonin_final_restore_test
python -c "
import json
for f, expected in [
    ('results/primary_mmr_analysis.json', -3.388999),
    ('results/mar_mi_analysis.json', -3.327887),
    ('results/secondary_dbp_analysis.json', -2.512735),
]:
    d = json.load(open(f))
    key = 'estimate' if 'estimate' in d else 'pooled_estimate_sbp'
    print(f'{f}: {d[key]:.6f} (expected ~{expected:.6f})')
"
```

### Pathway B Verification

Not performed during final review (user-authorized only). If executed, compare:
- Simulation summary statistics (Type I, coverage, power, bias)
- All 12 scenario performance measures
- Convergence rates (must be 100%)

---

## Support

For issues with reproduction:

1. Check Python/R versions match specifications
2. Verify frozen dataset SHA256: `82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd`
3. Ensure cache `4e2f0e36` is accessible for MAR MI
4. For simulation: verify 6 workers with thread limits

**Note:** An exact historical re-execution is not guaranteed where the original execution-time source or environment cannot be fully recovered. The preserved numerical evidence (Pathway A) is the definitive reference.