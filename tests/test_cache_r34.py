"""R34 cache implementation correctness tests (read-only)."""
import collections
import datetime
import hashlib
import json
import os
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from src.cache.mice_cache import CacheIdentity, CacheReceipt, MICECache
from src.missingness.mi_mnar_v2 import ConvergenceDiagnostics


def _make_fixture():
    np.random.seed(42)
    n = 40
    df = pd.DataFrame({
        'subject_id': [f'VST-{i:04d}' for i in range(n)],
        'treatment_arm': np.random.choice([0, 1], n),
        'sbp_baseline': np.random.normal(140, 15, n),
        'sbp_wk2': np.random.normal(135, 12, n),
        'sbp_wk4': np.random.normal(130, 12, n),
        'sbp_wk8': np.random.normal(125, 12, n),
        'sbp_wk12': np.random.normal(120, 12, n),
    })
    for col in ['sbp_wk2', 'sbp_wk4', 'sbp_wk8', 'sbp_wk12']:
        mask = np.random.random(n) < 0.15
        df.loc[mask, col] = np.nan
    return df, ['sbp_wk2', 'sbp_wk4', 'sbp_wk8', 'sbp_wk12']


def _mock_mice(df, target_cols, n_imputations=5, n_iterations=3, **kwargs):
    datasets = []
    for i in range(n_imputations):
        ds = df.copy()
        for col in target_cols:
            mask = ds[col].isna()
            ds.loc[mask, col] = np.random.normal(120, 10, mask.sum())
        datasets.append(ds)
    diag = ConvergenceDiagnostics(
        trace_means={c: [[120.0]*n_iterations]*n_imputations for c in target_cols},
        trace_vars={c: [[1.0]*n_iterations]*n_imputations for c in target_cols},
        r_hat={c: 1.01 for c in target_cols},
        monte_carlo_error={c: 0.01 for c in target_cols},
        between_chain_var={c: 0.1 for c in target_cols},
        within_chain_var={c: 1.0 for c in target_cols},
        donor_records=[],
        conditional_model_failures=[],
        burnin_iterations=n_iterations//2,
        max_relative_change={c: 0.001 for c in target_cols},
        converged={c: True for c in target_cols},
    )
    return datasets, diag


def test_readonly_save_rejected():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir), read_only=True)
        df, target_cols = _make_fixture()
        ident = cache.build_identity(
            frozen_dataset_sha256='test', imputation_source_path=Path(__file__),
            predictor_matrix={}, categorical_encoding='test', pmm_method='test',
            donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={},
            algorithm_version='v2_pmm_donor_provenance_3_svd',
            statistical_config='barnard_rubin_df_t_distribution',
            df=df, target_cols=target_cols)
        datasets, diag = _mock_mice(df, target_cols, n_imputations=5, n_iterations=3)
        with pytest.raises(PermissionError):
            cache.save(ident, datasets, target_cols, mode='recompute', diagnostics=diag)


def test_readonly_verify_only_works():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache_rw = MICECache(Path(tmpdir))
        df, target_cols = _make_fixture()
        datasets, diag = _mock_mice(df, target_cols, n_imputations=5, n_iterations=3)
        ident = cache_rw.build_identity(
            frozen_dataset_sha256='test', imputation_source_path=Path(__file__),
            predictor_matrix={}, categorical_encoding='test', pmm_method='test',
            donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={},
            algorithm_version='v2_pmm_donor_provenance_3_svd',
            statistical_config='barnard_rubin_df_t_distribution',
            df=df, target_cols=target_cols)
        cache_rw.save(ident, datasets, target_cols, mode='recompute', diagnostics=diag)

        cache_ro = MICECache(Path(tmpdir), read_only=True)
        loaded = cache_ro.load(ident.cache_key(), mode='verify-only')
        assert loaded is not None
        assert loaded['identity'] == ident
        assert loaded['datasets'] is None
        assert 'burnin_iterations' in loaded['diagnostics']


def test_double_check_uses_dict():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        df, target_cols = _make_fixture()
        ident = cache.build_identity(
            frozen_dataset_sha256='test', imputation_source_path=Path(__file__),
            predictor_matrix={}, categorical_encoding='test', pmm_method='test',
            donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={},
            algorithm_version='v2_pmm_donor_provenance_3_svd',
            statistical_config='barnard_rubin_df_t_distribution',
            df=df, target_cols=target_cols)
        datasets, diag = _mock_mice(df, target_cols, n_imputations=5, n_iterations=3)
        cache.save(ident, datasets, target_cols, mode='recompute', diagnostics=diag)

        # Simulate key collision with different identity by tampering with receipt
        receipt_path = cache.receipts_dir / f'{ident.cache_key()}.json'
        receipt = json.loads(receipt_path.read_text())
        receipt['identity']['imputation_source_hash'] = 'different'
        receipt_path.write_text(json.dumps(receipt, indent=2))

        with pytest.raises(RuntimeError, match='Cache key collision with different identity'):
            cache.save(ident, datasets, target_cols, mode='recompute', diagnostics=diag)


def test_new_algorithm_imputed_hash_is_completed_targets():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        df, target_cols = _make_fixture()
        ident = cache.build_identity(
            frozen_dataset_sha256='test', imputation_source_path=Path(__file__),
            predictor_matrix={}, categorical_encoding='test', pmm_method='test',
            donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={},
            algorithm_version='v2_pmm_donor_provenance_3_svd',
            statistical_config='barnard_rubin_df_t_distribution',
            df=df, target_cols=target_cols)
        datasets, diag = _mock_mice(df, target_cols, n_imputations=5, n_iterations=3)
        receipt = cache.save(ident, datasets, target_cols, mode='recompute', diagnostics=diag)

        # imputed_values_hash must be full SHA256 of completed target columns
        expected = hashlib.sha256()
        for ds in datasets:
            expected.update(np.ascontiguousarray(ds[target_cols].to_numpy(dtype=np.float64)).tobytes())
        assert receipt.imputed_values_hash == expected.hexdigest()

        # Reload and confirm integrity
        loaded = cache.load(ident.cache_key(), mode='reuse')
        assert loaded is not None
        assert len(loaded['datasets']) == 5


def test_legacy_algorithm_imputed_hash_preserved():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        df, target_cols = _make_fixture()
        ident = cache.build_identity(
            frozen_dataset_sha256='test', imputation_source_path=Path(__file__),
            predictor_matrix={}, categorical_encoding='test', pmm_method='test',
            donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={},
            algorithm_version='v2_pmm_donor_provenance_2_failhalt',
            statistical_config='barnard_rubin_df_t_distribution',
            df=df, target_cols=target_cols)
        datasets, diag = _mock_mice(df, target_cols, n_imputations=5, n_iterations=3)
        receipt = cache.save(ident, datasets, target_cols, mode='recompute', diagnostics=diag)

        # Legacy algorithm uses original NaN-hashing; value is whatever it computes.
        # Just verify load validates and returns the same receipt.
        loaded = cache.load(ident.cache_key(), mode='reuse')
        assert loaded is not None
        assert loaded['receipt'].imputed_values_hash == receipt.imputed_values_hash


def test_cache_identity_binds_mice_cache_source():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        df, target_cols = _make_fixture()
        ident = cache.build_identity(
            frozen_dataset_sha256='test', imputation_source_path=Path(__file__),
            predictor_matrix={}, categorical_encoding='test', pmm_method='test',
            donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={},
            algorithm_version='v2_pmm_donor_provenance_3_svd',
            statistical_config='barnard_rubin_df_t_distribution',
            df=df, target_cols=target_cols)

        assert 'mice_cache_source_sha256' in ident.dependency_versions
        assert ident.dependency_versions['mice_cache_source_sha256'] == hashlib.sha256(
            Path('src/cache/mice_cache.py').read_bytes()).hexdigest()


def test_new_algorithm_stores_cache_target_columns():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        df, target_cols = _make_fixture()
        ident = cache.build_identity(
            frozen_dataset_sha256='test', imputation_source_path=Path(__file__),
            predictor_matrix={}, categorical_encoding='test', pmm_method='test',
            donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={},
            algorithm_version='v2_pmm_donor_provenance_3_svd',
            statistical_config='barnard_rubin_df_t_distribution',
            df=df, target_cols=target_cols)

        assert 'cache_target_columns' in ident.dependency_versions
        assert json.loads(ident.dependency_versions['cache_target_columns']) == target_cols


def test_load_restores_all_convergence_fields():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        df, target_cols = _make_fixture()
        ident = cache.build_identity(
            frozen_dataset_sha256='test', imputation_source_path=Path(__file__),
            predictor_matrix={}, categorical_encoding='test', pmm_method='test',
            donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={},
            algorithm_version='v2_pmm_donor_provenance_3_svd',
            statistical_config='barnard_rubin_df_t_distribution',
            df=df, target_cols=target_cols)
        datasets, diag = _mock_mice(df, target_cols, n_imputations=5, n_iterations=3)
        cache.save(ident, datasets, target_cols, mode='recompute', diagnostics=diag)

        loaded = cache.load(ident.cache_key(), mode='reuse')
        diagnostics = loaded['diagnostics']

        # All fields from ConvergenceDataclass must be present
        for f in ConvergenceDiagnostics.__dataclass_fields__.values():
            assert hasattr(diagnostics, f.name), f'Missing field: {f.name}'
            assert getattr(diagnostics, f.name) == getattr(diag, f.name)


def test_legacy_receipts_still_load():
    """Historical caches (algorithm_version without new suffix) must load."""
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        df, target_cols = _make_fixture()
        # Legacy identity (no cache_target_columns, legacy imputed hash)
        legacy_identity = CacheIdentity(
            frozen_dataset_sha256='test',
            imputation_source_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            predictor_matrix_spec=hashlib.sha256(json.dumps({}).encode()).hexdigest(),
            categorical_encoding='test', pmm_method='test', donor_pool_size=5,
            n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={'numpy': '2.4.6'},
            missingness_mask_hash='abcd', subject_order_hash='efgh',
            statistical_config='barnard_rubin_df_t_distribution',
            algorithm_version='v2_pmm_donor_provenance_2_failhalt')

        datasets, diag = _mock_mice(df, target_cols, n_imputations=5, n_iterations=3)
        receipt = cache.save(legacy_identity, datasets, target_cols, mode='recompute', diagnostics=diag)

        # Reload using same cache (legacy algorithm)
        loaded = cache.load(legacy_identity.cache_key(), mode='reuse')
        assert loaded is not None
        assert loaded['receipt'].cache_key == receipt.cache_key


def test_no_lock_created_on_readonly():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir), read_only=True)
        df, target_cols = _make_fixture()
        ident = cache.build_identity(
            frozen_dataset_sha256='test', imputation_source_path=Path(__file__),
            predictor_matrix={}, categorical_encoding='test', pmm_method='test',
            donor_pool_size=5, n_imputations=5, n_iterations=3, random_seed=42,
            rng_config='numpy_default', dependency_versions={},
            algorithm_version='v2_pmm_donor_provenance_3_svd',
            statistical_config='barnard_rubin_df_t_distribution',
            df=df, target_cols=target_cols)
        # load with verify-only must not create lock files
        result = cache.load(ident.cache_key(), mode='verify-only')
        assert result is None  # no cache exists yet
        assert not cache.lock_dir.exists() or not any(cache.lock_dir.iterdir()), 'Lock directory must remain empty on read-only verify-only'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
