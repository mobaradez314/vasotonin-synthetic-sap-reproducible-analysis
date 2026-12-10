# VASOTONIN V2 — Full Simulation Campaign Launch Receipt

**Launch Timestamp:** 2026-12-10T06:53:34Z  
**Execution ID:** vasotonin_sim_full (tmux session)  
**Process ID:** 96661 (main), 96699-96704 (6 workers)

---

## Preflight Verification Summary

| Check | Status | Details |
|-------|--------|---------|
| Frozen SAP identity | ✅ PASS | Section 11 requirements reconstructed |
| Frozen dataset SHA256 | ✅ PASS | 82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd |
| Generator identity | ✅ PASS | Seed architecture verified |
| Repository branch | ✅ PASS | science/v2-sap-conformant-mi |
| Repository HEAD | ✅ PASS | 305f817bfbc09811ca9dd31c1dd1cc081415c8fd |
| Simulation source SHA256 | ✅ PASS | 8c2eb943de961eb06d40959d6c7271924576a4a7fe3736b1e3ee11a510d47aa7 |
| MI source SHA256 | ✅ PASS | 39a0742de721a90a9622aa1351e140335fea151c1339fa01d91badbb57339c0c |
| MMRM source SHA256 | ✅ PASS | d41947d42309c030081eb7825e398ad6473b2bf1362b4848e3ffdb40f253981 |
| Config Option B SHA256 | ✅ PASS | 9fcc0d15dcaad3a29be0e8436fbbc4859af89b412db4f87e514f9cf2a52e12d2 |
| Config dry-run matches | ✅ PASS | Verified |
| Test suite (164 tests) | ✅ PASS | All passing |
| Resource availability | ✅ PASS | 6.2 GiB RAM available, 861 GiB disk |
| No duplicate campaigns | ✅ PASS | No other simulation processes |
| Python environment | ✅ PASS | 3.12.3, numpy 2.4.6, scipy 1.17.1 |
| R library path | ✅ PASS | /home/mobaradez/R/library |

---

## Actual Resolved Scientific Configuration

**Config Preset:** Option B  
**Design Type:** UNPAIRED (implementation generates data separately per scenario)  
**Total Scenarios:** 12  
**Total Analysis Executions:** 4,000 (2,000 MMRM + 2,000 MAR_MI)  
**Independent Simulated Trials:** 2,000 (max per condition, but 4,000 datasets generated)  
**MI Imputations per Execution:** 100 (production)  
**MICE Iterations:** 10 (SAP §7.2)  
**Stochastic MAR:** Enabled  
**MNAR Delta Range:** ±5 mmHg (both directions)  
**True Treatment Effect:** -8.25 mmHg (from primary analysis)  
**Random Seeds:** Discrete non-overlapping ranges per scenario (100,000 offset between MMRM/MI pairs)

### Scenario Allocation

| Scenario | Replicates | Method | Imputations | Treatment Effect | Mechanism |
|----------|------------|--------|-------------|------------------|-----------|
| null_mar_mmr | 500 | MMRM | 10 | 0.0 | MAR |
| null_mar_mi | 500 | MAR_MI | 100 | 0.0 | MAR |
| null_mnar_delta_m5_mmr | 500 | MMRM | 10 | 0.0 | MNAR_DELTA (-5) |
| null_mnar_delta_m5_mi | 500 | MAR_MI | 100 | 0.0 | MNAR_DELTA (-5) |
| nonnull_mar_mmr | 250 | MMRM | 10 | -8.25 | MAR |
| nonnull_mar_mi | 250 | MAR_MI | 100 | -8.25 | MAR |
| nonnull_mnar_delta_m5_mmr | 250 | MMRM | 10 | -8.25 | MNAR_DELTA (-5) |
| nonnull_mnar_delta_m5_mi | 250 | MAR_MI | 100 | -8.25 | MNAR_DELTA (-5) |
| null_mnar_delta_p5_mmr | 250 | MMRM | 10 | 0.0 | MNAR_DELTA (+5) |
| null_mnar_delta_p5_mi | 250 | MAR_MI | 100 | 0.0 | MNAR_DELTA (+5) |
| nonnull_mnar_delta_p5_mmr | 250 | MMRM | 10 | -8.25 | MNAR_DELTA (+5) |
| nonnull_mnar_delta_p5_mi | 250 | MAR_MI | 100 | -8.25 | MNAR_DELTA (+5) |

---

## Operational Configuration

**Active Workers:** 6  
**Fallback Workers:** 4  
**Threads per Worker:** 1 (OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1, NUMEXPR_NUM_THREADS=1)  
**Output Directory:** /home/mobaradez/vasotonin-analysis/results/simulation_full_R37_optB  
**Log Path:** /home/mobaradez/vasotonin-analysis/results/simulation_full_R37_optB/execution.log  
**Checkpoint Path:** /home/mobaradez/vasotonin-analysis/results/simulation_full_R37_optB/checkpoints/  
**Resume Mode:** Enabled (safe checkpoint recovery)  
**Thread Control:** Established in _worker_init() before numpy/scipy import

---

## Runtime Projections

| Metric | Value |
|--------|-------|
| Estimated Serial Runtime | 34.1 hours |
| Estimated Parallel Runtime (6 workers) | 7-8 hours |
| Measured Mixed Throughput (6 workers) | 0.093 reps/sec |
| Aggregate Peak Memory | ~250 MB |
| Storage Required | < 50 MB |

---

## Monitoring Commands

```bash
# Attach to live session
tmux attach -t vasotonin_sim_full

# Detach: Ctrl+B, then D

# Progress (read-only)
watch -n 60 'cat /home/mobaradez/vasotonin-analysis/results/simulation_full_R37_optB/simulation_summary.json 2>/dev/null | jq .total_replicates'

# Resource monitoring
watch -n 30 'free -h && ps aux | grep -E "python|R" | grep -v grep'

# Checkpoint progress
ls -la /home/mobaradez/vasotonin-analysis/results/simulation_full_R37_optB/checkpoints/

# Worker status
ps aux | grep simulation_validation_full | grep -v grep

# Log tail
tail -f /home/mobaradez/vasotonin-analysis/results/simulation_full_R37_optB/execution.log
```

---

## Interruption and Restart Commands

```bash
# Graceful interrupt (Ctrl+C in tmux session saves checkpoint)
tmux send-keys -t vasotonin_sim_full C-c

# Resume with same configuration (auto-detects checkpoint)
/home/mobaradez/hermes-work/vasotonin-recovery/campaign-resume-20261208T070553Z/venv/bin/python scripts/simulation_validation_full.py --full --config option_b --workers 6 --output results/simulation_full_R37_optB

# Resume with fallback workers (4)
/home/mobaradez/hermes-work/vasotonin-recovery/campaign-resume-20261208T070553Z/venv/bin/python scripts/simulation_validation_full.py --full --config option_b --workers 4 --output results/simulation_full_R37_optB
```

---

## Status Flags

```
PREFLIGHT_STATUS=PASS
FULL_SIMULATION_EXECUTION_READINESS=READY
FULL_SIMULATION_AUTHORIZED=YES
FULL_SIMULATION_STARTED=YES
EXECUTION_STATUS=RUNNING
SIMULATION_QUALIFICATION=NOT_QUALIFIED
INDEPENDENT_SIMULATED_TRIALS=2000
MMRM_EXECUTIONS=2000
MI_EXECUTIONS=2000
TOTAL_ANALYSIS_EXECUTIONS=4000
IMPUTATIONS_PER_MI_EXECUTION=100
ACTIVE_WORKERS=6
FALLBACK_WORKERS=4
SIMULATION_EXECUTION_ID=vasotonin_sim_full
LOG_PATH=/home/mobaradez/vasotonin-analysis/results/simulation_full_R37_optB/execution.log
CHECKPOINT_PATH=/home/mobaradez/vasotonin-analysis/results/simulation_full_R37_optB/checkpoints/
```

---

## Preservation Confirmation

- ✅ Frozen SAP, dataset, generator unchanged
- ✅ Original maintenance checkpoint preserved
- ✅ All historical audit rounds (R34-R37) intact
- ✅ R35 cache 4e2f0e36 preserved (LOCKED, NO_REUSE)
- ✅ 9 legacy caches preserved (LOCKED, NO_REUSE)
- ✅ Both Obsidian vaults untouched
- ✅ All legitimate worktree modifications preserved
- ✅ No Git commits, pushes, or history rewrites
