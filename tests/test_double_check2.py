import json
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from src.cache.mice_cache import MICECache
from src.missingness.mi_mnar_v2 import ConvergenceDiagnostics

np.random.seed(42)
n = 40
df = pd.DataFrame({
    "subject_id": [f"VST-{i:04d}" for i in range(n)],
    "treatment_arm": np.random.choice([0, 1], n),
    "sbp_baseline": np.random.normal(140, 15, n),
    "sbp_wk2": np.random.normal(135, 12, n),
    "sbp_wk4": np.random.normal(130, 12, n),
    "sbp_wk8": np.random.normal(125, 12, n),
    "sbp_wk12": np.random.normal(120, 12, n)
})
for col in ["sbp_wk2", "sbp_wk4", "sbp_wk8", "sbp_wk12"]:
    mask = np.random.random(n) < 0.15
    df.loc[mask, col] = np.nan
target_cols = ["sbp_wk2", "sbp_wk4", "sbp_wk8", "sbp_wk12"]

with tempfile.TemporaryDirectory() as tmpdir:
    cache = MICECache(Path(tmpdir))
    ident = cache.build_identity(
        frozen_dataset_sha256="test", imputation_source_path=Path("src/cache/mice_cache.py"),
        predictor_matrix={}, categorical_encoding="test", pmm_method="test",
        donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
        rng_config="numpy_default", dependency_versions={},
        algorithm_version="v2_pmm_donor_provenance_3_svd",
        statistical_config="barnard_rubin_df_t_distribution",
        df=df, target_cols=target_cols)
    datasets, diag = [], ConvergenceDiagnostics(
        trace_means={c: [[120.0]*3]*5 for c in target_cols},
        trace_vars={c: [[1.0]*3]*5 for c in target_cols},
        r_hat={c: 1.01 for c in target_cols},
        monte_carlo_error={c: 0.01 for c in target_cols},
        between_chain_var={c: 0.1 for c in target_cols},
        within_chain_var={c: 1.0 for c in target_cols},
        donor_records=[], conditional_model_failures=[],
        burnin_iterations=1,
        max_relative_change={c: 0.001 for c in target_cols},
        converged={c: True for c in target_cols})
    for i in range(5):
        ds = df.copy()
        for col in target_cols:
            mask = ds[col].isna()
            ds.loc[mask, col] = np.random.normal(120, 10, mask.sum())
        datasets.append(ds)
    cache.save(ident, datasets, target_cols, mode="recompute", diagnostics=diag)
    print("Initial save done. Cache key:", ident.cache_key())

    # Tamper receipt
    receipt_path = cache.receipts_dir / f"{ident.cache_key()}.json"
    receipt = json.loads(receipt_path.read_text())
    receipt["identity"]["imputation_source_hash"] = "different"
    receipt_path.write_text(json.dumps(receipt, indent=2))
    print("Tampered receipt")

    # Now call load directly with verify-only
    loaded = cache.load(ident.cache_key(), mode="verify-only")
    print("Load result:", loaded is not None)
    if loaded:
        print("Loaded identity source hash:", loaded['identity'].imputation_source_hash)
        print("Original ident source hash:", ident.imputation_source_hash)
        print("Are they equal?", loaded['identity'] == ident)

    # Check what save does
    try:
        result = cache.save(ident, datasets, target_cols, mode="recompute", diagnostics=diag)
        print("NO ERROR RAISED, returned:", result)
    except Exception as e:
        print(f"RAISED: {type(e).__name__}: {e}")
