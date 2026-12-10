"""Tiny isolated tests: no production module initialization or clinical inputs."""
import ast
import copy
import sys
import types
import os
import fcntl
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Tuple, Optional

import numpy as np
import pandas as pd
import pytest
from scipy import linalg

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def engine(monkeypatch):
    # Execute canonical definitions only; omit import-time output mkdir/config IO.
    module = types.ModuleType('src.missingness.mi_mnar_v2')
    module.__dict__.update(np=np, pd=pd, linalg=linalg, os=os, fcntl=fcntl, dataclass=dataclass,
                           field=field, Dict=Dict, List=List, Tuple=Tuple, Optional=Optional)
    monkeypatch.setitem(sys.modules, module.__name__, module)
    wanted = {'ImputationConfig', 'ConvergenceDiagnostics', 'build_predictor_matrix',
              'predictive_mean_matching', 'fit_linear_model_with_uncertainty', '_estimable_conditional_design',
              'run_mice_imputation', 'validate_donor_records', '_v2_validate_diagnostics',
              '_v2_compatible_identity', '_v2_load_cache'}
    tree = ast.parse((ROOT / 'src/missingness/mi_mnar_v2.py').read_text())
    tree.body = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))
                 and node.name in wanted]
    exec(compile(tree, str(ROOT / 'src/missingness/mi_mnar_v2.py'), 'exec'), module.__dict__)
    def prepare(df):
        return df.copy(), {'sbp_wk12': df.sbp_wk12.isna()}, ['sbp_wk12'], ['x']
    module.prepare_imputation_data = prepare
    return module


@pytest.fixture
def tiny(engine):
    df = pd.DataFrame({'subject_id': ['a', 'b', 'c', 'd', 'e'],
                       'x': [1., 2., 3., 4., 5.], 'sbp_wk12': [8., 13., 25., np.nan, np.nan]})
    cfg = engine.ImputationConfig(n_imputations=2, n_iterations=3, donor_pool_size=2, seed=73)
    datasets, diagnostics = engine.run_mice_imputation(df, cfg)
    return df, cfg, datasets, diagnostics


def test_selection_preserves_rng_and_values(engine):
    obs = np.array([10., 20., 30., 40.])
    predictions = np.array([1., 2., 5., 8.])
    missing = np.array([2.1, 7.])
    a, b = np.random.default_rng(12), np.random.default_rng(12)
    records = []
    actual = engine.predictive_mean_matching(obs, predictions, missing, 2, a, records)
    expected = []
    for pred, record in zip(missing, records):
        pool = np.argsort(abs(predictions - pred))[:2]
        selected = b.choice(pool)
        assert record['pool_positions'] == pool.tolist()
        assert record['donor_position'] == selected
        expected.append(obs[selected])
    np.testing.assert_array_equal(actual, expected)
    assert a.bit_generator.state == b.bit_generator.state


def test_chain_iteration_mapping_and_repeatability(engine, tiny):
    df, cfg, datasets, diag = tiny
    assert len(diag.donor_records) == 12
    assert {(r['chain'], r['iteration']) for r in diag.donor_records} == {
        (m, it) for m in range(2) for it in range(3)}
    again, other = engine.run_mice_imputation(df, cfg)
    assert diag.donor_records == other.donor_records
    for a, b in zip(datasets, again):
        pd.testing.assert_frame_equal(a, b)
    engine.validate_donor_records(datasets, diag.donor_records, df, cfg)


@pytest.mark.parametrize('damage', ['absent', 'duplicate', 'donor', 'pool', 'value', 'seed', 'predictors', 'final'])
def test_reject_inconsistent_records(engine, tiny, damage):
    df, cfg, datasets, diag = tiny
    records = copy.deepcopy(diag.donor_records)
    if damage == 'absent':
        records = []
    elif damage == 'duplicate':
        records.append(records[0])
    elif damage == 'final':
        datasets[0].loc[3, 'sbp_wk12'] = -100.
    else:
        records[0][damage] = {'donor': 'd', 'pool': ['d'], 'value': -1.,
                              'seed': -1, 'predictors': []}[damage]
    with pytest.raises(RuntimeError):
        engine.validate_donor_records(datasets, records, df, cfg)


def test_real_cache_roundtrip_and_historical_isolation(engine, tiny, tmp_path):
    from src.cache.mice_cache import MICECache
    from dataclasses import replace
    df, cfg, datasets, diag = tiny
    cache = MICECache(tmp_path / 'cache')
    identity = cache.build_identity('fixture', ROOT / 'src/missingness/mi_mnar_v2.py',
                                   {'sbp_wk12': ['x']}, 'fixed', 'pmm', 2, 2, 3, 73, df, ['sbp_wk12'],
                                   algorithm_version='v2_pmm_donor_provenance_1')
    historical = replace(identity, algorithm_version='v2_sap_conformant')
    cache.save(historical, datasets, ['sbp_wk12'], diagnostics=None)
    paths = cache._cache_paths(historical.cache_key())[:2]
    before = [p.read_bytes() for p in paths]
    cache.save(identity, datasets, ['sbp_wk12'], diagnostics=diag)
    loaded = cache.load(identity.cache_key())
    assert loaded['diagnostics'].donor_records == diag.donor_records
    engine.validate_donor_records(loaded['datasets'], loaded['diagnostics'].donor_records, df, cfg)
    assert engine._v2_load_cache(cache, identity, df, cfg)['diagnostics'].donor_records == diag.donor_records
    receipt_path = cache._cache_paths(identity.cache_key())[1]
    receipt = json.loads(receipt_path.read_text())
    receipt['convergence_diagnostics']['donor_records'] = []
    receipt_path.write_text(json.dumps(receipt))
    with pytest.raises(RuntimeError, match='Missing mandatory donor records'):
        engine._v2_load_cache(cache, identity, df, cfg)
    assert engine._v2_compatible_identity(identity, cache) == identity
    assert before == [p.read_bytes() for p in paths]
    assert cache.load(historical.cache_key())['diagnostics'] is None
    raw = asdict(diag)
    raw.pop('donor_records')
    with pytest.raises(RuntimeError):
        engine._v2_validate_diagnostics(raw, ['sbp_wk12'], cfg)
