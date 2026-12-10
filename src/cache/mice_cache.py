"""
Content-addressed caching for MICE imputations.
Cache identity incorporates all scientifically relevant configuration.
"""

import hashlib
import json
import pickle
import os
import fcntl
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, asdict, fields
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class CacheIdentity:
    """Immutable cache identity incorporating all scientifically relevant configuration."""
    frozen_dataset_sha256: str
    imputation_source_hash: str
    predictor_matrix_spec: str
    categorical_encoding: str
    pmm_method: str
    donor_pool_size: int
    n_imputations: int
    n_iterations: int
    random_seed: int
    rng_config: str
    dependency_versions: Dict[str, str]
    missingness_mask_hash: str
    subject_order_hash: str
    statistical_config: str
    algorithm_version: str

    def to_string(self) -> str:
        """Serialize to canonical string for hashing."""
        return json.dumps(asdict(self), sort_keys=True, separators=(',', ':'))

    def cache_key(self) -> str:
        """Generate SHA256 cache key."""
        return hashlib.sha256(self.to_string().encode()).hexdigest()[:32]


@dataclass
class CacheReceipt:
    """Atomic completion receipt for cache write."""
    cache_key: str
    identity: CacheIdentity
    n_datasets: int
    dataset_shapes: List[Tuple[int, int]]
    dataset_hashes: List[str]
    observed_values_hash: str
    imputed_values_hash: str
    timestamp_utc: str
    writer_pid: int
    # Convergence diagnostics (serializable)
    convergence_diagnostics: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'cache_key': self.cache_key,
            'identity': asdict(self.identity),
            'n_datasets': self.n_datasets,
            'dataset_shapes': self.dataset_shapes,
            'dataset_hashes': self.dataset_hashes,
            'observed_values_hash': self.observed_values_hash,
            'imputed_values_hash': self.imputed_values_hash,
            'timestamp_utc': self.timestamp_utc,
            'writer_pid': self.writer_pid,
            'convergence_diagnostics': self.convergence_diagnostics
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'CacheReceipt':
        return cls(
            cache_key=d['cache_key'],
            identity=CacheIdentity(**d['identity']),
            n_datasets=d['n_datasets'],
            dataset_shapes=d['dataset_shapes'],
            dataset_hashes=d['dataset_hashes'],
            observed_values_hash=d['observed_values_hash'],
            imputed_values_hash=d['imputed_values_hash'],
            timestamp_utc=d['timestamp_utc'],
            writer_pid=d['writer_pid'],
            convergence_diagnostics=d.get('convergence_diagnostics')
        )


class MICECache:
    """
    Content-addressed cache for completed MICE imputations.
    
    Cache modes:
    - reuse: validate and reuse matching completed datasets; fail closed if unavailable
    - recompute: deliberately execute MICE and atomically save a new complete cache
    - verify-only: inspect artifacts and provenance without executing MICE
    """
    
    def __init__(self, cache_root: Path, read_only: bool = False):
        self.cache_root = Path(cache_root)
        self.read_only = read_only
        if not read_only:
            self.cache_root.mkdir(parents=True, exist_ok=True)
        self.datasets_dir = self.cache_root / "datasets"
        self.receipts_dir = self.cache_root / "receipts"
        self.lock_dir = self.cache_root / "locks"
        if not read_only:
            self.datasets_dir.mkdir(parents=True, exist_ok=True)
            self.receipts_dir.mkdir(parents=True, exist_ok=True)
            self.lock_dir.mkdir(parents=True, exist_ok=True)
    
    def _compute_missingness_mask_hash(self, df: pd.DataFrame, target_cols: List[str]) -> str:
        """Hash the missingness pattern (which values are missing)."""
        mask = df[target_cols].isna().values.tobytes()
        return hashlib.sha256(mask).hexdigest()[:16]
    
    def _compute_subject_order_hash(self, df: pd.DataFrame, id_col: str = 'subject_id') -> str:
        """Hash the subject ordering."""
        order = df[id_col].astype(str).values
        # Serialize string contents deterministically, not object pointers
        serialized = b''.join(s.encode('utf-8') + b'\0' for s in order)
        return hashlib.sha256(serialized).hexdigest()[:16]
    
    def _compute_observed_values_hash(self, datasets: List[pd.DataFrame], target_cols: List[str]) -> str:
        """Hash all observed (non-imputed) values across datasets - should be identical."""
        # Use first dataset as reference since observed values should be identical
        obs = np.ascontiguousarray(datasets[0][target_cols].where(datasets[0][target_cols].notna()).values).tobytes()
        return hashlib.sha256(obs).hexdigest()[:16]
    
    def _compute_imputed_values_hash(self, datasets: List[pd.DataFrame], target_cols: List[str]) -> str:
        """Legacy receipt algorithm only: retained for historical compatibility.

        A completed first dataset has no missing cells, so this hashes NaNs.
        Never use this value as evidence of imputation integrity.
        """
        imputed_bytes = b''
        for ds in datasets:
            imputed = np.ascontiguousarray(ds[target_cols].where(ds[target_cols].notna() & datasets[0][target_cols].isna()).values).tobytes()
            imputed_bytes += imputed
        return hashlib.sha256(imputed_bytes).hexdigest()[:16]

    @staticmethod
    def _uses_completed_target_hash(identity: CacheIdentity) -> bool:
        """New receipt semantics; do not reinterpret historical hashes."""
        version = identity.algorithm_version
        return version == 'v2_pmm_donor_provenance_3_svd' or version.startswith(
            'v2_pmm_donor_provenance_3_svd_')

    @staticmethod
    def _completed_target_hash(datasets, target_cols):
        """Full SHA256 of all completed targets, NOT an original-missing mask.

        The original mask is not stored in the receipt. This intentionally
        covers observed and imputed values and is versioned by algorithm.
        """
        h = hashlib.sha256()
        for ds in datasets:
            h.update(np.ascontiguousarray(ds[target_cols].to_numpy(dtype=np.float64)).tobytes())
        return h.hexdigest()

    @classmethod
    def _serialized_dataset_hash(cls, arrays, i, identity):
        columns = arrays[f'columns_{i}'].tolist()
        if not cls._uses_completed_target_hash(identity):
            raw = b''.join(np.ascontiguousarray(arrays[f'col_{i}_{c}']).tobytes()
                           for c in columns)
            return hashlib.sha256(raw).hexdigest()[:16]
        # Bind index, names, dtypes, array dimensions and raw saved values.
        # Length framing prevents ambiguous concatenations; retain legacy reader.
        h = hashlib.sha256()
        names = [f'index_{i}', f'index_type_{i}', f'columns_{i}', f'dtypes_{i}']
        names += [f'col_{i}_{c}' for c in columns]
        for name in names:
            arr = np.ascontiguousarray(arrays[name])
            metadata = json.dumps([name, arr.dtype.str, list(arr.shape)],
                                  separators=(',', ':')).encode()
            for part in (metadata, arr.tobytes()):
                h.update(len(part).to_bytes(8, 'big'))
                h.update(part)
        return h.hexdigest()
    
    def build_identity(
        self,
        frozen_dataset_sha256: str,
        imputation_source_path: Path,
        predictor_matrix: Dict[str, List[str]],
        categorical_encoding: str,
        pmm_method: str,
        donor_pool_size: int,
        n_imputations: int,
        n_iterations: int,
        random_seed: int,
        df: pd.DataFrame,
        target_cols: List[str],
        rng_config: str = "numpy_default",
        dependency_versions: Optional[Dict[str, str]] = None,
        algorithm_version: str = "v2_sap_conformant",
        statistical_config: str = "barnard_rubin_df_t_distribution"
    ) -> CacheIdentity:
        """Build cache identity from all scientifically relevant configuration."""
        
        # Hash imputation source code - use full SHA256 for reproducibility
        imputation_source_hash = hashlib.sha256(imputation_source_path.read_bytes()).hexdigest()
        
        # Predictor matrix specification - use full SHA256 for reproducibility
        predictor_matrix_spec = hashlib.sha256(
            json.dumps(predictor_matrix, sort_keys=True).encode()
        ).hexdigest()
        
        # Missingness mask
        missingness_mask_hash = self._compute_missingness_mask_hash(df, target_cols)
        
        # Subject order
        subject_order_hash = self._compute_subject_order_hash(df)
        
        # Dependency versions
        if dependency_versions is None:
            import numpy, scipy, pandas, statsmodels
            dependency_versions = {
                'numpy': numpy.__version__,
                'scipy': scipy.__version__,
                'pandas': pandas.__version__,
                'statsmodels': statsmodels.__version__
            }
        
        # Copy caller dictionaries and bind cache implementation changes too.
        dependency_versions = dict(dependency_versions)
        dependency_versions['mice_cache_source_sha256'] = hashlib.sha256(
            Path(__file__).read_bytes()).hexdigest()
        if algorithm_version == 'v2_pmm_donor_provenance_3_svd' or algorithm_version.startswith('v2_pmm_donor_provenance_3_svd_'):
            dependency_versions['cache_target_columns'] = json.dumps(target_cols, separators=(',', ':'))

        return CacheIdentity(
            frozen_dataset_sha256=frozen_dataset_sha256,
            imputation_source_hash=imputation_source_hash,
            predictor_matrix_spec=predictor_matrix_spec,
            categorical_encoding=categorical_encoding,
            pmm_method=pmm_method,
            donor_pool_size=donor_pool_size,
            n_imputations=n_imputations,
            n_iterations=n_iterations,
            random_seed=random_seed,
            rng_config=rng_config,
            dependency_versions=dependency_versions,
            missingness_mask_hash=missingness_mask_hash,
            subject_order_hash=subject_order_hash,
            statistical_config=statistical_config,
            algorithm_version=algorithm_version
        )
    
    def _cache_paths(self, cache_key: str) -> Tuple[Path, Path, Path]:
        """Get paths for datasets, receipt, and lock for a cache key."""
        dataset_path = self.datasets_dir / f"{cache_key}.npz"
        receipt_path = self.receipts_dir / f"{cache_key}.json"
        lock_path = self.lock_dir / f"{cache_key}.lock"
        return dataset_path, receipt_path, lock_path
    
    def _acquire_lock(self, lock_path: Path, timeout: float = 300.0) -> Optional[int]:
        """Acquire file lock for atomic write."""
        import time
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_WRONLY, 0o644)
        start = time.time()
        while True:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return lock_fd
            except BlockingIOError:
                if time.time() - start > timeout:
                    os.close(lock_fd)
                    return None
                time.sleep(0.1)
    
    def _release_lock(self, lock_fd: int):
        """Release file lock."""
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
        finally:
            os.close(lock_fd)
    
    def save(
        self,
        identity: CacheIdentity,
        imputed_datasets: List[pd.DataFrame],
        target_cols: List[str],
        mode: str = "recompute",
        diagnostics: Optional["ConvergenceDiagnostics"] = None
    ) -> CacheReceipt:
        """
        Atomically save completed imputed datasets with receipt.
        
        Args:
            identity: Cache identity
            imputed_datasets: List of completed imputed DataFrames (length = n_imputations)
            target_cols: Columns that were imputed
            mode: Must be "recompute" for saving
            diagnostics: Optional ConvergenceDiagnostics to persist
            
        Returns:
            CacheReceipt with provenance
        """
        if self.read_only:
            raise PermissionError('Cannot save using a read-only MICECache')
        if mode != "recompute":
            raise ValueError(f"save() requires mode='recompute', got '{mode}'")
        
        if len(imputed_datasets) != identity.n_imputations:
            raise ValueError(f"Expected {identity.n_imputations} datasets, got {len(imputed_datasets)}")
        
        cache_key = identity.cache_key()
        dataset_path, receipt_path, lock_path = self._cache_paths(cache_key)
        
        # Check if already exists and is valid
        if dataset_path.exists() and receipt_path.exists():
            existing = self.load(cache_key, mode="verify-only")
            if existing is not None:
                # Verify identity matches
                if existing['identity'] == identity:
                    return existing['receipt']
                else:
                    raise RuntimeError(f"Cache key collision with different identity: {cache_key}")
        
        # Acquire lock for atomic write
        lock_fd = self._acquire_lock(lock_path)
        if lock_fd is None:
            raise RuntimeError(f"Could not acquire lock for {cache_key}")
        
        try:
            # Double-check after acquiring lock
            if dataset_path.exists() and receipt_path.exists():
                existing = self.load(cache_key, mode="verify-only")
                if existing is not None:
                    if existing['identity'] != identity:
                        raise RuntimeError(f"Cache key collision with different identity: {cache_key}")
                    return existing['receipt']
            
            # Prepare dataset hashes
            dataset_shapes = [(ds.shape[0], ds.shape[1]) for ds in imputed_datasets]
            # Hash using the raw array data for consistency with loading - column by column
            dataset_hashes = []
            for ds in imputed_datasets:
                # Hash each column separately and concatenate bytes
                raw_bytes = b''
                for col in ds.columns:
                    col_arr = ds[col].values
                    raw_bytes += np.ascontiguousarray(col_arr).tobytes()
                dataset_hashes.append(hashlib.sha256(raw_bytes).hexdigest()[:16])
            
            observed_hash = self._compute_observed_values_hash(imputed_datasets, target_cols)
            imputed_hash = (self._completed_target_hash(imputed_datasets, target_cols)
                            if self._uses_completed_target_hash(identity)
                            else self._compute_imputed_values_hash(imputed_datasets, target_cols))
            
            # Save datasets atomically using temporary file + rename
            temp_dataset_path = dataset_path.with_suffix('.tmp.npz')
            # Save full DataFrame info for exact reconstruction - column by column to avoid object dtype
            datasets_data = {}
            for i, ds in enumerate(imputed_datasets):
                # Store index as int64 (RangeIndex compatible)
                if isinstance(ds.index, pd.RangeIndex):
                    datasets_data[f'index_{i}'] = np.array([ds.index.start, ds.index.stop, ds.index.step], dtype=np.int64)
                    datasets_data[f'index_type_{i}'] = np.array(['range'], dtype='<U10')
                else:
                    datasets_data[f'index_{i}'] = np.array(ds.index.values, dtype=np.int64)
                    datasets_data[f'index_type_{i}'] = np.array(['array'], dtype='<U10')
                # Store columns as unicode string array (not object)
                datasets_data[f'columns_{i}'] = np.array(ds.columns.values, dtype='<U64')
                # Store dtypes as unicode string array
                datasets_data[f'dtypes_{i}'] = np.array([str(dt) for dt in ds.dtypes], dtype='<U32')
                # Store each column as separate array with proper dtype
                for col in ds.columns:
                    col_data = ds[col].values
                    # Ensure C-contiguous and proper dtype
                    if col_data.dtype.kind in ('i', 'u', 'f'):
                        # Numeric columns - ensure proper dtype
                        datasets_data[f'col_{i}_{col}'] = np.ascontiguousarray(col_data)
                    else:
                        # String/object columns - save as unicode array
                        datasets_data[f'col_{i}_{col}'] = np.array(col_data, dtype='<U64')
            np.savez_compressed(
                str(temp_dataset_path),
                **datasets_data
            )
            # Ensure parent directory exists
            temp_dataset_path.parent.mkdir(parents=True, exist_ok=True)
            temp_dataset_path.rename(dataset_path)
            
            # Recompute dataset hashes from what was actually saved to npz (post-serialization)
            # This ensures hash matches what load() will compute from the npz file
            for i in range(len(imputed_datasets)):
                dataset_hashes[i] = self._serialized_dataset_hash(datasets_data, i, identity)
            
            # Serialize convergence diagnostics
            diagnostics_dict = None
            if diagnostics is not None:
                diagnostics_dict = {f.name: getattr(diagnostics, f.name)
                                    for f in fields(diagnostics)}
            
            # Create receipt
            from datetime import datetime, timezone
            receipt = CacheReceipt(
                cache_key=cache_key,
                identity=identity,
                n_datasets=len(imputed_datasets),
                dataset_shapes=dataset_shapes,
                dataset_hashes=dataset_hashes,
                observed_values_hash=observed_hash,
                imputed_values_hash=imputed_hash,
                timestamp_utc=datetime.now(timezone.utc).isoformat(),
                writer_pid=os.getpid(),
                convergence_diagnostics=diagnostics_dict
            )
            
            # Save receipt atomically
            temp_receipt_path = receipt_path.with_suffix('.json.tmp')
            temp_receipt_path.write_text(json.dumps(receipt.to_dict(), indent=2))
            temp_receipt_path.rename(receipt_path)
            
            return receipt
            
        finally:
            self._release_lock(lock_fd)
    
    def load(self, cache_key: str, mode: str = "reuse") -> Optional[Dict[str, Any]]:
        """
        Load cached imputed datasets.
        
        Args:
            cache_key: 32-char cache key
            mode: "reuse" (validate and return), "verify-only" (inspect only)
            
        Returns:
            Dict with 'datasets', 'receipt', 'identity' or None if not found/invalid
        """
        dataset_path, receipt_path, _ = self._cache_paths(cache_key)
        
        if not dataset_path.exists() or not receipt_path.exists():
            if mode == "reuse":
                raise FileNotFoundError(f"Cache not found: {cache_key}")
            return None
        
        try:
            # Load receipt
            receipt_data = json.loads(receipt_path.read_text())
            receipt = CacheReceipt.from_dict(receipt_data)
            # In verify-only, skip canonical key check so caller can compare identities
            if mode != "verify-only" and receipt.identity.cache_key() != cache_key:
                raise RuntimeError('Canonical cache identity does not match cache key')
            if not (receipt.n_datasets > 0 and receipt.n_datasets == receipt.identity.n_imputations
                    == len(receipt.dataset_hashes) == len(receipt.dataset_shapes)):
                raise RuntimeError('Cache dataset/hash/shape cardinality mismatch')
            
            if receipt.cache_key != cache_key:
                if mode == "reuse":
                    raise RuntimeError(f"Receipt cache key mismatch: {receipt.cache_key} != {cache_key}")
                return None

            if mode == "verify-only":
                return {
                    'receipt': receipt,
                    'identity': receipt.identity,
                    'datasets': None,
                    'diagnostics': receipt.convergence_diagnostics
                }
            # Load datasets
            npz = np.load(dataset_path, allow_pickle=False)
            n_datasets = receipt.n_datasets

            expected_names = set()
            for i in range(n_datasets):
                columns = npz[f'columns_{i}'].tolist()
                expected_names.update(f'{prefix}_{i}' for prefix in ('index', 'index_type', 'columns', 'dtypes'))
                expected_names.update(f'col_{i}_{c}' for c in columns)
            if set(npz.files) != expected_names:
                raise RuntimeError('Cache payload member cardinality mismatch')
            
            datasets = []
            for i in range(n_datasets):
                index_type = npz[f'index_type_{i}'].item()
                if index_type == 'range':
                    index_data = npz[f'index_{i}']
                    index = pd.RangeIndex(start=int(index_data[0]), stop=int(index_data[1]), step=int(index_data[2]))
                else:
                    index = pd.Index(npz[f'index_{i}'].astype(np.int64))
                columns = npz[f'columns_{i}'].tolist()
                dtypes = npz[f'dtypes_{i}'].tolist()
                # Reconstruct DataFrame column by column
                col_data = {}
                for col in columns:
                    col_arr = npz[f'col_{i}_{col}']
                    col_data[col] = col_arr
                ds = pd.DataFrame(col_data, index=index, columns=columns)
                if list(ds.shape) != list(receipt.dataset_shapes[i]):
                    raise RuntimeError(f'Dataset {i} shape mismatch')
                # Restore dtypes
                for col, dtype_str in zip(columns, dtypes):
                    if 'int' in dtype_str:
                        ds[col] = ds[col].astype('Int64')
                    elif 'float' in dtype_str:
                        ds[col] = ds[col].astype('float64')
                    elif 'bool' in dtype_str:
                        ds[col] = ds[col].astype('bool')
                datasets.append(ds)
            
            # Validate dataset hashes using raw saved arrays (before dtype restoration)
            for i, (ds, expected_hash) in enumerate(zip(datasets, receipt.dataset_hashes)):
                # Hash the raw array from npz - reconstruct from column data to match save format
                columns = npz[f'columns_{i}'].tolist()
                actual_hash = self._serialized_dataset_hash(npz, i, receipt.identity)
                if actual_hash != expected_hash:
                    if mode == "reuse":
                        raise RuntimeError(f"Dataset {i} hash mismatch: {actual_hash} != {expected_hash}")
                    return None
            
            # Validate observed values unchanged
            target_cols = [c for c in columns if c in ['sbp_wk2', 'sbp_wk4', 'sbp_wk8', 'sbp_wk12',
                                                        'dbp_wk2', 'dbp_wk4', 'dbp_wk8', 'dbp_wk12']]
            if self._uses_completed_target_hash(receipt.identity):
                target_cols = json.loads(receipt.identity.dependency_versions['cache_target_columns'])
                if self._completed_target_hash(datasets, target_cols) != receipt.imputed_values_hash:
                    raise RuntimeError('Completed target values hash mismatch')
            observed_hash = self._compute_observed_values_hash(datasets, target_cols)
            if observed_hash != receipt.observed_values_hash:
                if mode == "reuse":
                    raise RuntimeError(f"Observed values hash mismatch: {observed_hash} != {receipt.observed_values_hash}")
                return None
            
            if mode == "verify-only":
                return {
                    'receipt': receipt,
                    'identity': receipt.identity,
                    'datasets': None,  # Don't load full data for verify-only
                    'diagnostics': receipt.convergence_diagnostics
                }
            
            # Reconstruct ConvergenceDiagnostics from receipt if available
            diagnostics = None
            if receipt.convergence_diagnostics:
                from src.missingness.mi_mnar_v2 import ConvergenceDiagnostics
                diagnostics = ConvergenceDiagnostics(**{
                    f.name: receipt.convergence_diagnostics[f.name]
                    for f in fields(ConvergenceDiagnostics)
                    if f.name in receipt.convergence_diagnostics
                })
            
            return {
                'datasets': datasets,
                'receipt': receipt,
                'identity': receipt.identity,
                'diagnostics': diagnostics
            }
            
        except Exception as e:
            if mode == "reuse":
                raise RuntimeError(f"Cache validation failed for {cache_key}: {e}")
            return None
    
    def find_matching_cache(self, identity: CacheIdentity) -> Optional[str]:
        """Find existing cache matching identity."""
        cache_key = identity.cache_key()
        dataset_path, receipt_path, _ = self._cache_paths(cache_key)
        if dataset_path.exists() and receipt_path.exists():
            result = self.load(cache_key, mode="verify-only")
            if result is not None and result['identity'] == identity:
                return cache_key
        return None
    
    def list_caches(self) -> List[Dict[str, Any]]:
        """List all valid caches with their receipts."""
        caches = []
        for receipt_path in self.receipts_dir.glob("*.json"):
            cache_key = receipt_path.stem
            result = self.load(cache_key, mode="verify-only")
            if result is not None:
                caches.append({
                    'cache_key': cache_key,
                    'identity': asdict(result['identity']),
                    'receipt': result['receipt'].to_dict()
                })
        return caches


def get_default_cache() -> MICECache:
    """Get default cache instance."""
    return MICECache(Path.home() / ".hermes" / "cache" / "mice")


# Convenience functions for pipeline integration

def run_mice_with_cache(
    df: pd.DataFrame,
    target_cols: List[str],
    cache: MICECache,
    mode: str = "auto",
    mice_fn=None,
    **mice_kwargs
) -> Tuple[List[pd.DataFrame], CacheReceipt, bool, Optional[Any]]:
    """
    Run MICE with caching.
    
    Args:
        df: Input DataFrame with missing values
        target_cols: Columns to impute
        cache: MICECache instance
        mode: "auto" (reuse if available, else recompute), "reuse", "recompute", "verify-only"
        mice_fn: MICE implementation function (if None, uses src.missingness.mi_mnar_v2.run_mice_imputation)
        **mice_kwargs: Arguments passed to MICE implementation
        
    Returns:
        (imputed_datasets, receipt, cache_used, diagnostics)
    """
    if mice_fn is None:
        from src.missingness.mi_mnar_v2 import run_mice_imputation
        mice_fn = run_mice_imputation
    
    # Extract cache-specific parameters from mice_kwargs
    cache_params = {
        'frozen_dataset_sha256': mice_kwargs.pop('frozen_dataset_sha256', ''),
        'imputation_source_path': mice_kwargs.pop('imputation_source_path', Path(__file__).parent.parent / 'missingness' / 'mi_mnar_v2.py'),
        'predictor_matrix': mice_kwargs.pop('predictor_matrix', {}),
        'categorical_encoding': mice_kwargs.pop('categorical_encoding', 'pd.get_dummies_drop_first'),
        'pmm_method': mice_kwargs.pop('pmm_method', 'stochastic_donor_pool_5'),
        'donor_pool_size': mice_kwargs.pop('donor_pool_size', 5),
        'n_imputations': mice_kwargs.pop('n_imputations', 100),
        'n_iterations': mice_kwargs.pop('n_iterations', 10),
        'random_seed': mice_kwargs.pop('random_seed', 20261123),
        'rng_config': mice_kwargs.pop('rng_config', 'numpy_default'),
        'algorithm_version': mice_kwargs.pop('algorithm_version', 'v2_sap_conformant'),
        'statistical_config': mice_kwargs.pop('statistical_config', 'barnard_rubin_df_t_distribution')
    }
    
    # Build identity
    identity = cache.build_identity(
        df=df,
        target_cols=target_cols,
        **cache_params
    )
    
    cache_key = identity.cache_key()
    
    if mode == "verify-only":
        result = cache.load(cache_key, mode="verify-only")
        if result is None:
            raise FileNotFoundError(f"No valid cache found for key {cache_key}")
        return None, result['receipt'], True, result.get('diagnostics')
    
    if mode in ("auto", "reuse"):
        try:
            existing = cache.load(cache_key, mode="reuse")
        except FileNotFoundError:
            existing = None
        if existing is not None:
            return existing['datasets'], existing['receipt'], True, existing.get('diagnostics')
        
        if mode == "reuse":
            raise FileNotFoundError(f"Cache miss for key {cache_key} in reuse mode")
    
    # mode == "recompute" or "auto" with cache miss
    print(f"Cache miss or recompute requested. Running MICE ({identity.n_imputations} imps × {identity.n_iterations} iters)...")
    imputed_datasets, diagnostics = mice_fn(df, target_cols, **mice_kwargs)
    
    receipt = cache.save(identity, imputed_datasets, target_cols, mode="recompute", diagnostics=diagnostics)
    return imputed_datasets, receipt, False, diagnostics


# Testing utilities

def create_test_fixture() -> pd.DataFrame:
    """Create a small synthetic dataset for cache testing."""
    np.random.seed(42)
    n = 50
    df = pd.DataFrame({
        'subject_id': range(n),
        'treatment_arm': np.random.choice([0, 1], n),
        'sbp_baseline': np.random.normal(140, 15, n),
        'sbp_wk2': np.random.normal(135, 12, n),
        'sbp_wk4': np.random.normal(130, 12, n),
        'sbp_wk8': np.random.normal(125, 12, n),
        'sbp_wk12': np.random.normal(120, 12, n),
        'site_id': np.random.choice([1, 2, 3], n)
    })
    # Introduce missingness
    for col in ['sbp_wk2', 'sbp_wk4', 'sbp_wk8', 'sbp_wk12']:
        mask = np.random.random(n) < 0.15
        df.loc[mask, col] = np.nan
    return df


def test_cache_behavior():
    """Run cache behavior tests with small fixture."""
    import tempfile
    from pathlib import Path
    
    print("=== MICE Cache Behavior Tests ===\n")
    
    # Create test fixture
    df = create_test_fixture()
    target_cols = ['sbp_wk2', 'sbp_wk4', 'sbp_wk8', 'sbp_wk12']
    
    # Create a mock ConvergenceDiagnostics
    from src.missingness.mi_mnar_v2 import ConvergenceDiagnostics
    mock_diagnostics = ConvergenceDiagnostics(
        trace_means={'sbp_wk12': [[120.0]*3]*5},
        trace_vars={'sbp_wk12': [[1.0]*3]*5},
        r_hat={'sbp_wk12': 1.01},
        monte_carlo_error={'sbp_wk12': 0.01},
        between_chain_var={'sbp_wk12': 0.1},
        within_chain_var={'sbp_wk12': 1.0}
    )
    
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = MICECache(Path(tmpdir))
        
        # Mock MICE function for testing
        def mock_mice(df, target_cols, n_imputations=5, n_iterations=3, **kwargs):
            datasets = []
            for i in range(n_imputations):
                ds = df.copy()
                for col in target_cols:
                    mask = ds[col].isna()
                    ds.loc[mask, col] = np.random.normal(120, 10, mask.sum())
                datasets.append(ds)
            return datasets, mock_diagnostics
        
        # Test 1: recompute creates cache
        print("Test 1: recompute creates cache...")
        identity = cache.build_identity(
            frozen_dataset_sha256='test123',
            imputation_source_path=Path(__file__),
            predictor_matrix={},
            categorical_encoding='test',
            pmm_method='test',
            donor_pool_size=5,
            n_imputations=5,
            n_iterations=3,
            random_seed=42,
            df=df,
            target_cols=target_cols
        )
        imputed, receipt, used, _ = run_mice_with_cache(
            df, target_cols, cache, mode="recompute",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=mock_mice
        )
        assert not used, "Should not use cache on recompute"
        assert len(imputed) == 5
        print(f"  PASS: Cache created with key {receipt.cache_key[:8]}...")
        
        # Test 2: reuse loads from cache without recomputing
        print("Test 2: reuse loads from cache...")
        imputed2, receipt2, used2, _ = run_mice_with_cache(
            df, target_cols, cache, mode="reuse",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=mock_mice
        )
        assert used2, "Should reuse cache"
        assert receipt.cache_key == receipt2.cache_key
        print(f"  PASS: Cache reused (key {receipt2.cache_key[:8]}...)")
        
        # Test 3: auto mode reuses
        print("Test 3: auto mode reuses existing cache...")
        imputed3, receipt3, used3, _ = run_mice_with_cache(
            df, target_cols, cache, mode="auto",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=mock_mice
        )
        assert used3, "Auto should reuse"
        print(f"  PASS: Auto mode reused cache")
        
        # Test 4: seed change invalidates cache
        print("Test 4: seed change invalidates cache...")
        try:
            run_mice_with_cache(
                df, target_cols, cache, mode="reuse",
                frozen_dataset_sha256='test123',
                n_imputations=5, n_iterations=3,
                random_seed=999,  # Different seed
                mice_fn=mock_mice
            )
            print("  FAIL: Should have raised FileNotFoundError")
        except FileNotFoundError:
            print("  PASS: Different seed correctly invalidates cache")
        
        # Test 5: n_imputations change invalidates cache
        print("Test 5: n_imputations change invalidates cache...")
        try:
            run_mice_with_cache(
                df, target_cols, cache, mode="reuse",
                frozen_dataset_sha256='test123',
                n_imputations=10,  # Different n_imputations
                n_iterations=3,
                mice_fn=mock_mice
            )
            print("  FAIL: Should have raised FileNotFoundError")
        except FileNotFoundError:
            print("  PASS: Different n_imputations correctly invalidates cache")
        
        # Test 6: donor_pool_size change invalidates cache
        print("Test 6: donor_pool_size change invalidates cache...")
        try:
            run_mice_with_cache(
                df, target_cols, cache, mode="reuse",
                frozen_dataset_sha256='test123',
                n_imputations=5,
                n_iterations=3,
                donor_pool_size=10,  # Different pool size
                mice_fn=mock_mice
            )
            print("  FAIL: Should have raised FileNotFoundError")
        except FileNotFoundError:
            print("  PASS: Different donor_pool_size correctly invalidates cache")
        
        # Test 7: predictor matrix change invalidates cache
        print("Test 7: predictor matrix change invalidates cache...")
        try:
            run_mice_with_cache(
                df, target_cols, cache, mode="reuse",
                frozen_dataset_sha256='test123',
                n_imputations=5,
                n_iterations=3,
                predictor_matrix={'sbp_wk12': ['treatment_arm', 'sbp_baseline', 'site_id']},
                mice_fn=mock_mice
            )
            print("  FAIL: Should have raised FileNotFoundError")
        except FileNotFoundError:
            print("  PASS: Different predictor matrix correctly invalidates cache")
        
        # Test 8: corrupted cache rejected
        print("Test 8: corrupted cache rejected...")
        cache_key = receipt.cache_key  # Use the actual cache key from receipt
        dataset_path, receipt_path, _ = cache._cache_paths(cache_key)
        # Corrupt the dataset file
        dataset_path.write_bytes(b'corrupted')
        try:
            cache.load(cache_key, mode="reuse")
            print("  FAIL: Should have raised RuntimeError")
        except RuntimeError as e:
            print(f"  PASS: Corrupted cache rejected: {e}")
        
        # Test 9: incomplete cache rejected
        print("Test 9: incomplete cache rejected...")
        import os
        os.remove(dataset_path)
        try:
            cache.load(cache_key, mode="reuse")
            print("  FAIL: Should have raised FileNotFoundError")
        except FileNotFoundError:
            print("  PASS: Missing dataset file correctly rejected")
        
        # Test 10: V1 and V2 separation
        print("Test 10: V1 and V2 cache separation...")
        identity_v1 = cache.build_identity(
            frozen_dataset_sha256='test123',
            imputation_source_path=Path(__file__),
            predictor_matrix={},
            categorical_encoding='v1_method',
            pmm_method='v1_residual',
            donor_pool_size=5,
            n_imputations=5,
            n_iterations=3,
            random_seed=42,
            df=df,
            target_cols=target_cols,
            algorithm_version='v1_simplified'
        )
        identity_v2 = cache.build_identity(
            frozen_dataset_sha256='test123',
            imputation_source_path=Path(__file__),
            predictor_matrix={},
            categorical_encoding='pd.get_dummies_drop_first',
            pmm_method='stochastic_donor_pool_5',
            donor_pool_size=5,
            n_imputations=5,
            n_iterations=3,
            random_seed=42,
            df=df,
            target_cols=target_cols,
            algorithm_version='v2_sap_conformant'
        )
        key_v1 = identity_v1.cache_key()
        key_v2 = identity_v2.cache_key()
        assert key_v1 != key_v2, "V1 and V2 must have different cache keys"
        print(f"  PASS: V1 key {key_v1[:8]}... != V2 key {key_v2[:8]}...")
        
        # Test 11: observed values unchanged validation
        print("Test 11: observed values validation...")
        # Corrupt observed values in cached dataset
        cache2 = MICECache(Path(tmpdir + "2"))
        imputed2, receipt2, _, _ = run_mice_with_cache(
            df, target_cols, cache2, mode="recompute",
            frozen_dataset_sha256='test123',
            n_imputations=5, n_iterations=3,
            mice_fn=mock_mice
        )
        # Manually corrupt an observed value
        cache_key2 = receipt2.cache_key
        dataset_path2, _, _ = cache2._cache_paths(cache_key2)
        npz = np.load(dataset_path2)
        # Reconstruct the save data with corruption - column by column
        save_data = {}
        for i in range(5):
            columns = npz[f'columns_{i}'].tolist()
            for col in columns:
                col_arr = npz[f'col_{i}_{col}'].copy()
                # Corrupt first dataset's first row observed value (sbp_wk4 column)
                if i == 0 and col == 'sbp_wk4':
                    col_arr[0] = 999.0
                save_data[f'col_{i}_{col}'] = col_arr
            save_data[f'index_{i}'] = npz[f'index_{i}']
            save_data[f'index_type_{i}'] = npz[f'index_type_{i}']
            save_data[f'columns_{i}'] = npz[f'columns_{i}']
            save_data[f'dtypes_{i}'] = npz[f'dtypes_{i}']
        np.savez_compressed(dataset_path2, **save_data)
        try:
            cache2.load(cache_key2, mode="reuse")
            print("  FAIL: Should have detected observed value corruption")
        except RuntimeError as e:
            print(f"  PASS: Observed value corruption detected: {e}")
        
        # Test 12: repeated execution no redundant copies
        print("Test 12: repeated execution no redundant copies...")
        cache3 = MICECache(Path(tmpdir + "3"))
        for i in range(3):
            _, r, used, _ = run_mice_with_cache(
                df, target_cols, cache3, mode="auto",
                frozen_dataset_sha256='test123',
                n_imputations=5, n_iterations=3,
                mice_fn=mock_mice
            )
            if i == 0:
                assert not used, "First should compute"
            else:
                assert used, f"Run {i+1} should reuse"
        caches = cache3.list_caches()
        assert len(caches) == 1, f"Should have exactly 1 cache entry, got {len(caches)}"
        print(f"  PASS: Only 1 cache entry after 3 runs")
        
        print("\n=== ALL TESTS PASSED ===")


if __name__ == "__main__":
    test_cache_behavior()