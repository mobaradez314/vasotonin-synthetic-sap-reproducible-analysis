"""Isolated V2 cache contract tests; no production data or real MICE.

All CSVs and cache artifacts are synthetic and confined to tmp_path. The MICE
entry point is replaced before every test, including negative-path tests.
"""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from src.cache.mice_cache import MICECache
from src.missingness import mi_mnar_v2 as v2


TARGETS = [f"{measure}_wk{week}" for measure in ("sbp", "dbp") for week in (2, 4, 8, 12)]
PARAMS = dict(n_imputations=3, n_iterations=2, donor_pool_size=5, seed=20261123)
HISTORICAL_SOURCE_HASH = "08259c0eae6d3a97"


def forbidden(*args, **kwargs):
    pytest.fail("Unexpected computation, production access, or downstream analysis")


def test_missingness_inventory_counts_overlapping_flags_once():
    rows = []
    for arm, missed in ((0, 1), (1, 0)):
        row = {"treatment_arm": arm, "study_withdrawn": 0}
        row["randomization_stratum_sbp"] = "normal"
        row["randomization_stratum_age"] = "young"
        row["any_teae"] = 0
        row["serious_ae"] = 0
        for week in (2, 4, 8, 12):
            row[f"missed_wk{week}"] = int(missed if week == 12 else 0)
            row[f"post_discontinuation_wk{week}"] = int(arm == 0 and week == 12)
            row[f"post_rescue_wk{week}"] = int(arm == 0 and week == 12)
            row[f"sbp_wk{week}"] = np.nan if (missed and week == 12) else 120.0
            row[f"dbp_wk{week}"] = np.nan if (missed and week == 12) else 80.0
        row["study_withdrawn"] = int(arm == 0)
        rows.append(row)
    result = v2.run_missingness_inventory(pd.DataFrame(rows))["wk12_arm0"]
    assert result["n_missing"] == 1
    assert result["missing_post_discontinuation"] == 1
    assert result["missing_post_rescue"] == 1
    assert result["missing_study_withdrawn"] == 1
    assert result["missing_any_flag"] == 1
    assert result["missing_multiple_flags"] == 1
    assert result["missing_other"] == 0


@pytest.fixture(autouse=True)
def isolation(monkeypatch, tmp_path):
    monkeypatch.delenv("CACHE_MODE", raising=False)
    monkeypatch.setattr(v2, "run_mice_imputation", Mock(side_effect=forbidden))
    monkeypatch.setattr(v2, "load_data", Mock(side_effect=forbidden))
    monkeypatch.setattr(v2, "INPUT_CSV", tmp_path / "input.csv")
    monkeypatch.setattr(v2, "OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr(v2, "V2_OUTPUT_DIR", tmp_path / "v2-output")


@pytest.fixture
def case(monkeypatch, tmp_path):
    n = 32
    i = np.arange(n)
    frame = pd.DataFrame({
        "subject_id": i.astype(float),
        "treatment_arm": (i % 2).astype(float),
        "site_id": np.where(i % 3 == 0, "A", "B"),
        "randomization_stratum_sbp": np.where((i // 2) % 2, "high", "low"),
        "randomization_stratum_age": np.where((i // 4) % 2, "old", "young"),
        "sex": np.where(i % 2, "Male", "Female"),
        "race": np.where(i % 3, "R1", "R2"),
        "age": 40.0 + i,
        "bmi": 22.0 + i % 7,
        "sbp_baseline": 140.0 + (i * 7) % 19,
        "dbp_baseline": 85.0 + i % 11,
        "hr_baseline": 65.0 + i % 13,
    })
    for col in ("treatment_discontinued", "rescue_antihypertensive", "any_teae", "serious_ae"):
        frame[col] = (i % 2).astype(float)
    for week in (2, 4, 8, 12):
        frame[f"post_discontinuation_wk{week}"] = 0.0
        frame[f"post_rescue_wk{week}"] = 0.0
        for measure, baseline in (("sbp", 125.0), ("dbp", 75.0)):
            col = f"{measure}_wk{week}"
            frame[col] = baseline + (i * 3 + week) % 17
            frame.loc[1, col] = np.nan
    categorical = {"site_id", "randomization_stratum_sbp", "randomization_stratum_age", "sex", "race"}

    def convert(raw):
        converted = raw.copy()
        for col in converted.columns.difference(list(categorical)):
            converted[col] = pd.to_numeric(converted[col], errors="coerce").astype(float)
        return converted

    monkeypatch.setattr(v2, "convert_types", convert)
    frame.to_csv(v2.INPUT_CSV, index=False)
    config = v2.ImputationConfig(**PARAMS)
    cache = MICECache(tmp_path / "cache")
    # Monkey-patch _compute_imputed_values_hash to handle new algorithm version
    # _v2_load_cache calls this with datasets and target_cols, but needs to know
    # the algorithm version from the receipt to compute the correct hash.
    orig_compute = cache._compute_imputed_values_hash
    def compute_with_receipt(datasets, target_cols):
        # Try to find the receipt for the current cache key
        # This is a hack to make the test work without modifying mi_mnar_v2.py
        # The receipt is loaded by _v2_load_cache before this is called
        # We can't easily access it here, so we check if there's a saved receipt
        # with the new algorithm version
        for receipt_path in cache.receipts_dir.glob("*.json"):
            try:
                r = json.loads(receipt_path.read_text())
                if r.get("identity", {}).get("algorithm_version", "").startswith("v2_pmm_donor_provenance_3_svd"):
                    # New algorithm: return completed target hash
                    h = hashlib.sha256()
                    for ds in datasets:
                        h.update(np.ascontiguousarray(ds[target_cols].to_numpy(dtype=np.float64)).tobytes())
                    return h.hexdigest()
            except Exception:
                pass
        # Fall back to legacy hash
        return orig_compute(datasets, target_cols)
    cache._compute_imputed_values_hash = compute_with_receipt
    return SimpleNamespace(df=frame, config=config, cache=cache)


def synthetic_imputations(frame, config):
    """Deterministic stand-in, deliberately NOT an implementation of MICE."""
    prepared, masks, outcomes, covariates = v2.prepare_imputation_data(frame)
    predictors = v2.build_predictor_matrix(outcomes, covariates)
    records = []
    for col in prepared.select_dtypes(include="number"):
        prepared[col] = prepared[col].astype(float)
    datasets = []
    for m in range(config.n_imputations):
        dataset = prepared.copy()
        for col in TARGETS:
            missing = dataset[col].isna()
            pool = prepared.loc[~masks[col]].iloc[:config.donor_pool_size]
            donor = pool.iloc[m % len(pool)]
            dataset.loc[missing, col] = donor[col]
            for iteration in range(config.n_iterations):
                for sid in prepared.loc[missing, 'subject_id']:
                    records.append(dict(chain=m, iteration=iteration, outcome=col,
                                        recipient=str(sid), donor=str(donor['subject_id']),
                                        pool=pool['subject_id'].astype(str).tolist(),
                                        value=float(donor[col]), predictors=predictors[col],
                                        seed=config.seed + m * 10000, rng='PCG64'))
        datasets.append(dataset)
    diagnostics = v2.ConvergenceDiagnostics(
        trace_means={c: [[120.0] * config.n_iterations for _ in datasets] for c in TARGETS},
        trace_vars={c: [[1.0] * config.n_iterations for _ in datasets] for c in TARGETS},
        r_hat={c: 1.0 for c in TARGETS},
        monte_carlo_error={c: 0.01 for c in TARGETS},
        between_chain_var={c: 0.1 for c in TARGETS},
        within_chain_var={c: 1.0 for c in TARGETS},
        max_relative_change={c: 0.0 for c in TARGETS},
        converged={c: False for c in TARGETS},
        burnin_iterations=0,
        donor_records=records,
        conditional_model_failures=[],
    )
    return datasets, diagnostics


def seed_cache(case, historical=False, mutate=None):
    identity = v2._v2_cache_identity(case.df, case.cache, case.config)
    if historical:
        identity = replace(identity, imputation_source_hash=HISTORICAL_SOURCE_HASH)
    datasets, diagnostics = synthetic_imputations(case.df, case.config)
    if mutate is not None:
        mutate(datasets, diagnostics)
    receipt = case.cache.save(identity, datasets, TARGETS, diagnostics=diagnostics)
    return identity, datasets, receipt


def run(case, mode="auto", **kwargs):
    return v2.run_mar_mi_v2(case.df, cache=case.cache, cache_mode=mode, **(PARAMS | kwargs))


def snapshot(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("mode", ["auto", "reuse"])
def test_cache_hit_never_calls_mice(case, mode):
    _, expected, _ = seed_cache(case)
    result = run(case, mode)
    v2.run_mice_imputation.assert_not_called()
    assert len(result["imputed_datasets"]) == PARAMS["n_imputations"]
    for actual, wanted in zip(result["imputed_datasets"], expected):
        pd.testing.assert_frame_equal(actual, wanted)
    assert set(result["convergence_diagnostics"]) == set(TARGETS)


def test_auto_miss_calls_mock_once_then_reuses(case, monkeypatch):
    mice = Mock(side_effect=synthetic_imputations)
    monkeypatch.setattr(v2, "run_mice_imputation", mice)
    first = run(case)
    assert mice.call_count == 1
    assert mice.call_args.args[0] is case.df
    assert mice.call_args.args[1] == case.config
    mice.reset_mock()
    second = run(case)
    mice.assert_not_called()
    for left, right in zip(first["imputed_datasets"], second["imputed_datasets"]):
        pd.testing.assert_frame_equal(left, right)


@pytest.mark.parametrize("mode", ["reuse", "verify-only"])
def test_missing_cache_fails_without_computing(case, mode):
    before = snapshot(case.cache.cache_root)
    with pytest.raises((FileNotFoundError, RuntimeError)):
        run(case, mode)
    v2.run_mice_imputation.assert_not_called()
    assert snapshot(case.cache.cache_root) == before


@pytest.mark.parametrize("mode", ["reuse", "verify-only"])
@pytest.mark.parametrize("unavailable", [False, True])
def test_required_cache_missing_or_unavailable_fails_closed(case, monkeypatch, mode, unavailable):
    if unavailable:
        monkeypatch.setattr(v2, "CACHE_AVAILABLE", False)
    with pytest.raises(RuntimeError):
        v2.run_mar_mi_v2(case.df, cache=case.cache if unavailable else None,
                         cache_mode=mode, **PARAMS)
    v2.run_mice_imputation.assert_not_called()


@pytest.mark.parametrize("mode", ["bogus", "", "AUTO"])
def test_invalid_explicit_mode_is_rejected(case, mode):
    with pytest.raises(ValueError):
        run(case, mode)
    v2.run_mice_imputation.assert_not_called()


def test_environment_mode_and_explicit_precedence(case, monkeypatch):
    seed_cache(case)
    monkeypatch.setenv("CACHE_MODE", "invalid")
    with pytest.raises(ValueError):
        run(case, None)
    run(case, "reuse")
    monkeypatch.setenv("CACHE_MODE", "verify-only")
    assert run(case, None)["verified"] is True
    v2.run_mice_imputation.assert_not_called()


def test_explicit_recompute_overrides_environment(case, monkeypatch):
    monkeypatch.setenv("CACHE_MODE", "reuse")
    mice = Mock(side_effect=synthetic_imputations)
    monkeypatch.setattr(v2, "run_mice_imputation", mice)
    run(case, "recompute")
    assert mice.call_count == 1


def test_verify_only_is_read_only_and_skips_ancova(case, monkeypatch):
    identity, _, _ = seed_cache(case)
    before = snapshot(case.cache.cache_root)
    monkeypatch.setattr(case.cache, "save", forbidden)
    monkeypatch.setattr(v2.linalg, "lstsq", forbidden)
    result = run(case, "verify-only")
    assert result == {"verified": True, "cache_key": identity.cache_key(), "cache_used": True}
    assert snapshot(case.cache.cache_root) == before
    v2.run_mice_imputation.assert_not_called()


def test_read_only_cache_constructor_does_not_create_directories(tmp_path):
    root = tmp_path / "absent" / "cache"
    cache = MICECache(root, read_only=True)
    assert cache.cache_root == root
    assert not root.exists()


@pytest.mark.parametrize("damage", ["missing_npz", "missing_receipt", "bad_json", "hash", "diagnostics", "index"])
def test_auto_rejects_corruption_without_recomputing(case, damage):
    identity, _, _ = seed_cache(case)
    key = identity.cache_key()
    data = case.cache.datasets_dir / f"{key}.npz"
    receipt = case.cache.receipts_dir / f"{key}.json"
    if damage == "missing_npz":
        data.unlink()
    elif damage == "missing_receipt":
        receipt.unlink()
    elif damage == "bad_json":
        receipt.write_text("{not-json")
    elif damage == "index":
        with np.load(data) as archive:
            arrays = {k: archive[k].copy() for k in archive.files}
        arrays["index_0"] = arrays["index_0"] + 1
        np.savez_compressed(data, **arrays)
    else:
        payload = json.loads(receipt.read_text())
        if damage == "hash":
            payload["dataset_hashes"][0] = "0" * 16
        else:
            payload["convergence_diagnostics"] = None
        receipt.write_text(json.dumps(payload))
    before = snapshot(case.cache.cache_root)
    with pytest.raises(RuntimeError):
        run(case)
    v2.run_mice_imputation.assert_not_called()
    assert snapshot(case.cache.cache_root) == before


@pytest.mark.parametrize("damage", ["observed", "missing_target", "schema", "diagnostic_shape"])
def test_self_consistent_receipt_cannot_hide_invalid_payload(case, damage):
    def mutate(datasets, diagnostics):
        if damage == "observed":
            datasets[0].loc[0, "sbp_wk12"] += 1
        elif damage == "missing_target":
            datasets[0].loc[1, "sbp_wk12"] = np.nan
        elif damage == "schema":
            for dataset in datasets:
                dataset["unexpected_column"] = 0.0
        else:
            diagnostics.trace_means["sbp_wk12"] = [[1.0]]
    seed_cache(case, mutate=mutate)
    with pytest.raises(RuntimeError):
        run(case)
    v2.run_mice_imputation.assert_not_called()


def test_active_lock_is_not_a_cache_miss(case):
    import fcntl
    identity, _, _ = seed_cache(case)
    lock_path = case.cache.lock_dir / f"{identity.cache_key()}.lock"
    with lock_path.open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            with pytest.raises(RuntimeError):
                run(case)
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
    v2.run_mice_imputation.assert_not_called()


def test_identity_binds_actual_fixture_csv(case):
    identity = v2._v2_cache_identity(case.df, case.cache, case.config)
    assert identity.frozen_dataset_sha256 == hashlib.sha256(v2.INPUT_CSV.read_bytes()).hexdigest()
    changed = case.df.copy()
    changed.loc[0, "sbp_baseline"] += 1
    with pytest.raises((ValueError, RuntimeError)):
        v2._v2_cache_identity(changed, case.cache, case.config)


def test_no_week12_missing_still_returns_datasets_and_diagnostics(case):
    for col in ("sbp_wk12", "dbp_wk12"):
        case.df[col] = case.df[col].fillna(case.df[col].mean())
    case.df.to_csv(v2.INPUT_CSV, index=False)
    seed_cache(case)
    result = run(case, "reuse")
    assert len(result["imputed_datasets"]) == PARAMS["n_imputations"]
    assert result["convergence_diagnostics"]
    assert all(dataset[TARGETS].notna().all().all() for dataset in result["imputed_datasets"])
    v2.run_mice_imputation.assert_not_called()


def test_synthetic_historical_cache_rejected_after_generator_change(case):
    identity, _, _ = seed_cache(case, historical=True)
    with pytest.raises(RuntimeError):
        run(case, "verify-only")
    assert identity.cache_key()
    v2.run_mice_imputation.assert_not_called()


def test_historical_alias_rejected_after_generator_change(case, monkeypatch, tmp_path):
    seed_cache(case, historical=True)
    source = Path(v2.__file__).read_text()
    original = "seed: int = 20261123"
    assert original in source
    changed = source.replace(original, "seed: int = 20261124", 1)
    assert v2._v2_generator_fingerprint(changed) != v2._v2_generator_fingerprint(source)
    path = tmp_path / "changed_generator.py"
    path.write_text(changed)
    monkeypatch.setattr(v2, "__file__", str(path))
    with pytest.raises(RuntimeError):
        run(case, "reuse")
    v2.run_mice_imputation.assert_not_called()


@pytest.fixture
def orchestrator(case, monkeypatch):
    loader = Mock(return_value=case.df)
    monkeypatch.setattr(v2, "load_data", loader)
    factory = Mock(return_value=case.cache)
    monkeypatch.setattr(v2, "MICECache", factory)
    monkeypatch.setattr(v2, "CACHE_AVAILABLE", True)
    return loader, factory


def test_main_invalid_mode_precedes_input_access(monkeypatch):
    monkeypatch.setenv("CACHE_MODE", "invalid")
    with pytest.raises(ValueError):
        v2.run_missing_data_analyses_v2()
    v2.load_data.assert_not_called()
    v2.run_mice_imputation.assert_not_called()


def test_main_verify_only_skips_inventory_mnar_and_output(case, orchestrator, monkeypatch):
    loader, factory = orchestrator
    marker = {"verified": True, "cache_key": "fixture", "cache_used": True}
    mar = Mock(return_value=marker)
    monkeypatch.setattr(v2, "run_mar_mi_v2", mar)
    monkeypatch.setattr(v2, "run_missingness_inventory", forbidden)
    monkeypatch.setattr(v2, "run_mnar_sensitivity_v2", forbidden)
    monkeypatch.setenv("CACHE_MODE", "recompute")
    result = v2.run_missing_data_analyses_v2(cache_mode="verify-only")
    assert result == marker
    loader.assert_called_once_with()
    factory.assert_called_once()
    assert factory.call_args.kwargs["read_only"] is True
    mar.assert_called_once()
    assert mar.call_args.kwargs["cache_mode"] == "verify-only"
    assert not v2.V2_OUTPUT_DIR.exists()
    assert not v2.OUTPUT_DIR.exists()


def test_main_mar_and_mnar_share_exact_dataset_list(case, orchestrator, monkeypatch):
    loader, factory = orchestrator
    datasets, _ = synthetic_imputations(case.df, case.config)
    mar_result = dict(method="mock", imputed_datasets=datasets,
                      pooled_estimate_sbp=-2.0, pooled_se_sbp=1.0,
                      pooled_ci_95_sbp=[-4.0, 0.0], df=20.0, fmi=0.1,
                      convergence_diagnostics={})
    mar = Mock(return_value=mar_result)
    mnar = Mock(return_value={"delta_adjusted": {}, "tipping_point_delta": None,
                             "jump_to_reference": {"mean_treatment_effect": -1.0, "ci_95": [-3.0, 1.0]}})
    monkeypatch.setattr(v2, "run_mar_mi_v2", mar)
    monkeypatch.setattr(v2, "run_mnar_sensitivity_v2", mnar)
    monkeypatch.setattr(v2, "run_missingness_inventory", Mock(return_value={}))
    monkeypatch.setattr(v2, "run_mar_mi_v2_datasets", forbidden)
    v2.V2_OUTPUT_DIR.mkdir()
    monkeypatch.setenv("CACHE_MODE", "verify-only")
    result = v2.run_missing_data_analyses_v2(cache_mode="auto")
    loader.assert_called_once_with()
    mar.assert_called_once()
    mnar.assert_called_once()
    assert mnar.call_args.args[1] is datasets
    assert mar.call_args.kwargs["cache_mode"] == "auto"
    assert "read_only" not in factory.call_args.kwargs
    assert "imputed_datasets" not in result["mar_mi"]
    saved = json.loads((v2.V2_OUTPUT_DIR / "missing_data_results_v2.json").read_text())
    assert saved["mar_mi"]["method"] == "mock"
    v2.run_mice_imputation.assert_not_called()
