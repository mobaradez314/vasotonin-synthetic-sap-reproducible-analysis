#!/usr/bin/env python3
"""
Integration test to prove cache hit causes ZERO MICE calls.
Uses a spy/failing MICE function to demonstrate cache reuse.
"""

import sys
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, '.')

from src.cache.mice_cache import MICECache, run_mice_with_cache
from src.missingness.mi_mnar_v2 import ConvergenceDiagnostics, ImputationConfig, run_mice_imputation

def create_test_fixture():
    """Create a small test dataset."""
    np.random.seed(42)
    n = 50
    df = pd.DataFrame({
        'subject_id': range(n),
        'treatment_arm': np.random.randint(0, 2, n),
        'sbp_baseline': np.random.normal(140, 15, n),
        'sbp_wk2': np.random.normal(135, 15, n),
        'sbp_wk4': np.random.normal(130, 15, n),
        'sbp_wk8': np.random.normal(125, 15, n),
        'sbp_wk12': np.random.normal(120, 15, n),
        'site_id': np.random.randint(1, 6, n),
    })
    # Add some missing values
    for col in ['sbp_wk2', 'sbp_wk4', 'sbp_wk8', 'sbp_wk12']:
        mask = np.random.random(n) < 0.1
        df.loc[mask, col] = np.nan
    return df

def test_cache_hit_zero_mice_calls():
    """Prove that cache hit causes zero MICE calls."""
    print("=" * 60)
    print("INTEGRATION TEST: Cache Hit = Zero MICE Calls")
    print("=" * 60)
    
    df = create_test_fixture()
    target_cols = ['sbp_wk2', 'sbp_wk4', 'sbp_wk8', 'sbp_wk12']
    
    # Create a MICE function that WILL FAIL if called
    # This proves cache hit doesn't invoke it
    call_count = {'count': 0}
    
    def failing_mice(df, target_cols, n_imputations=5, n_iterations=3, **kwargs):
        call_count['count'] += 1
        if call_count['count'] > 1:
            raise RuntimeError(f"MICE called {call_count['count']} times! Cache hit should prevent this.")
        # First call succeeds and returns dummy data
        datasets = []
        for i in range(n_imputations):
            ds = df.copy()
            for col in target_cols:
                mask = ds[col].isna()
                ds.loc[mask, col] = 120.0
            datasets.append(ds)
        diagnostics = ConvergenceDiagnostics(
            trace_means={c: [[120.0]*n_iterations]*n_imputations for c in target_cols},
            trace_vars={c: [[1.0]*n_iterations]*n_imputations for c in target_cols},
            r_hat={c: 1.0 for c in target_cols},
            monte_carlo_error={c: 0.0 for c in target_cols},
            between_chain_var={c: 0.0 for c in target_cols},
            within_chain_var={c: 1.0 for c in target_cols}
        )
        return datasets, diagnostics
    
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        
        # First call: should compute and cache
        print("\n1. First call (recompute mode) - should invoke MICE once")
        imputed1, receipt1, used1, diag1 = run_mice_with_cache(
            df, target_cols, cache, mode="recompute",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=failing_mice
        )
        print(f"   MICE calls: {call_count['count']}")
        print(f"   Cache used: {used1}")
        assert call_count['count'] == 1, f"Expected 1 call, got {call_count['count']}"
        assert not used1, "Should not use cache on recompute"
        print("   PASS")
        
        # Second call: should reuse cache, ZERO MICE calls
        print("\n2. Second call (reuse mode) - should cause ZERO MICE calls")
        call_count['count'] = 0  # Reset counter to prove zero calls
        imputed2, receipt2, used2, diag2 = run_mice_with_cache(
            df, target_cols, cache, mode="reuse",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=failing_mice
        )
        print(f"   MICE calls: {call_count['count']}")
        print(f"   Cache used: {used2}")
        assert call_count['count'] == 0, f"Expected 0 calls on cache hit, got {call_count['count']}"
        assert used2, "Should reuse cache"
        assert receipt1.cache_key == receipt2.cache_key, "Cache keys should match"
        print("   PASS")
        
        # Third call: auto mode should also reuse
        print("\n3. Third call (auto mode) - should reuse cache")
        call_count['count'] = 0
        imputed3, receipt3, used3, diag3 = run_mice_with_cache(
            df, target_cols, cache, mode="auto",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=failing_mice
        )
        print(f"   MICE calls: {call_count['count']}")
        print(f"   Cache used: {used3}")
        assert call_count['count'] == 0, f"Expected 0 calls on cache hit, got {call_count['count']}"
        assert used3, "Should reuse cache"
        print("   PASS")
        
        # Verify diagnostics are returned from cache
        print("\n4. Verify diagnostics restored from cache")
        assert diag2 is not None, "Diagnostics should be restored from cache"
        assert diag3 is not None, "Diagnostics should be restored from cache"
        assert 'sbp_wk12' in diag2.r_hat, "R-hat should be present"
        print(f"   R-hat (sbp_wk12): {diag2.r_hat.get('sbp_wk12')}")
        print("   PASS")
        
        # Verify cache miss fails closed
        print("\n5. Cache miss in reuse mode fails closed")
        cache2 = MICECache(Path(tmpdir + "2"))
        try:
            run_mice_with_cache(
                df, target_cols, cache2, mode="reuse",
                frozen_dataset_sha256='test123',
                n_imputations=5, n_iterations=3,
                mice_fn=failing_mice
            )
            print("   FAIL: Should have raised FileNotFoundError")
        except FileNotFoundError:
            print("   PASS: Cache miss correctly fails closed")
        
        # Verify verify-only mode is read-only
        print("\n6. Verify-only mode is read-only")
        call_count['count'] = 0
        _, receipt, _, diag = run_mice_with_cache(
            df, target_cols, cache, mode="verify-only",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=failing_mice
        )
        assert call_count['count'] == 0, f"Verify-only should not call MICE, got {call_count['count']}"
        assert receipt is not None, "Receipt should be returned"
        assert diag is not None, "Diagnostics should be returned"
        print("   PASS")
        
        # Verify recompute explicitly recomputes
        print("\n7. Recompute mode explicitly recomputes")
        call_count['count'] = 0
        imputed4, receipt4, used4, diag4 = run_mice_with_cache(
            df, target_cols, cache, mode="recompute",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=failing_mice
        )
        assert call_count['count'] == 1, f"Recompute should call MICE once, got {call_count['count']}"
        assert not used4, "Recompute should not report cache used"
        print("   PASS")
        
        print("\n" + "=" * 60)
        print("ALL INTEGRATION TESTS PASSED")
        print("Cache hit = ZERO MICE calls verified!")
        print("=" * 60)
        return True


def test_mar_and_responder_share_cache():
    """Verify MAR and responder analyses can share compatible cached imputations."""
    print("\n" + "=" * 60)
    print("TEST: MAR and Responder Share Compatible Cache")
    print("=" * 60)
    
    df = create_test_fixture()
    target_cols = ['sbp_wk2', 'sbp_wk4', 'sbp_wk8', 'sbp_wk12']
    
    call_count = {'count': 0}
    
    def counting_mice(df, target_cols, n_imputations=5, n_iterations=3, **kwargs):
        call_count['count'] += 1
        datasets = []
        for i in range(n_imputations):
            ds = df.copy()
            for col in target_cols:
                mask = ds[col].isna()
                ds.loc[mask, col] = 120.0
            datasets.append(ds)
        diagnostics = ConvergenceDiagnostics(
            trace_means={c: [[120.0]*n_iterations]*n_imputations for c in target_cols},
            trace_vars={c: [[1.0]*n_iterations]*n_imputations for c in target_cols},
            r_hat={c: 1.0 for c in target_cols},
            monte_carlo_error={c: 0.0 for c in target_cols},
            between_chain_var={c: 0.0 for c in target_cols},
            within_chain_var={c: 1.0 for c in target_cols}
        )
        return datasets, diagnostics
    
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        
        # First call: MAR analysis computes
        print("\n1. MAR analysis computes (first call)")
        imputed_mar, receipt_mar, used_mar, _ = run_mice_with_cache(
            df, target_cols, cache, mode="recompute",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=counting_mice
        )
        mar_calls = call_count['count']
        print(f"   MICE calls: {mar_calls}")
        
        # Second call: Responder analysis should reuse same cache
        print("\n2. Responder analysis reuses cache (second call)")
        call_count['count'] = 0
        imputed_resp, receipt_resp, used_resp, _ = run_mice_with_cache(
            df, target_cols, cache, mode="reuse",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=counting_mice
        )
        resp_calls = call_count['count']
        print(f"   MICE calls: {resp_calls}")
        
        assert resp_calls == 0, f"Responder should reuse MAR cache, got {resp_calls} calls"
        assert used_resp, "Responder should reuse cache"
        assert receipt_mar.cache_key == receipt_resp.cache_key, "Cache keys must match"
        print("   PASS: MAR and Responder share cache with ZERO additional MICE calls")
        
        return True


if __name__ == "__main__":
    test_cache_hit_zero_mice_calls()
    test_mar_and_responder_share_cache()
    print("\n" + "=" * 60)
    print("ALL TESTS PASSED")
    print("=" * 60)