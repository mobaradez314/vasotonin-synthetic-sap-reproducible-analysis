"""Deterministic simulator-only regression fixtures; no fitted pipeline."""
import importlib
import numpy as np
import pandas as pd
import pytest

MODULES = ['scripts.simulation_validation_full', 'scripts.simulation_validation_fast', 'scripts.simulation_validation']


def generated(module, monkeypatch, effect):
    if hasattr(module, 'simulate_dataset'):
        return module.simulate_dataset(30000, effect)
    if effect == 0:
        return module.simulate_null_dataset(30000)
    captured = []
    def capture(frame):
        captured.append(frame.copy())
        return {'converged': False}
    monkeypatch.setattr(module, 'run_mmrM_on_simulated', capture)
    module.run_power_simulation(1, true_effect=effect)
    assert len(captured) == 1
    return captured[0]


@pytest.mark.parametrize('name', MODULES)
def test_effect_only_at_actual_week12(name, monkeypatch):
    module = importlib.import_module(name)
    null = generated(module, monkeypatch, 0)
    alternative = generated(module, monkeypatch, -3.39)
    expected = np.where((null.treatment == 1) & (null.visit == 12), -3.39, 0.)
    # Engineering tolerance for subtracting floating-point SBP, not SAP metric bands.
    np.testing.assert_allclose(alternative.sbp - null.sbp, expected, rtol=0, atol=5e-14)
    missing12 = set(null.loc[null.treatment == 1, 'subject_id']) - set(null.loc[(null.treatment == 1) & (null.visit == 12), 'subject_id'])
    assert missing12, 'Fixture must include active subjects lacking Week 12'
    assert (alternative.loc[alternative.subject_id.isin(missing12), 'sbp'].to_numpy() == null.loc[null.subject_id.isin(missing12), 'sbp'].to_numpy()).all()
    pd.testing.assert_frame_equal(alternative.drop(columns='sbp'), null.drop(columns='sbp'))


@pytest.mark.parametrize('name', MODULES)
def test_retained_baseline_and_full_rank(name, monkeypatch):
    module = importlib.import_module(name)
    frame = generated(module, monkeypatch, 0)
    real = module.prepare_long_data(module.convert_types(module.load_data()))
    baseline = real.groupby('subject_id').sbp_baseline_centered.first()
    np.testing.assert_array_equal(frame.sbp_baseline_centered, frame.subject_id.map(baseline))
    design, names = module.build_design_matrix(frame)
    assert np.linalg.matrix_rank(design) == len(names)


@pytest.mark.parametrize('name', MODULES)
def test_seed_and_pattern_reproducibility(name, monkeypatch):
    module = importlib.import_module(name)
    a = generated(module, monkeypatch, 0)
    b = generated(module, monkeypatch, 0)
    pd.testing.assert_frame_equal(a, b)
    actual = module.prepare_long_data(module.convert_types(module.load_data()))
    assert set(zip(a.subject_id, a.visit)) == set(zip(actual.subject_id, actual.visit))
    assert a.subject_id.nunique() == 272
    assert a.groupby('subject_id').treatment.first().value_counts().to_dict() == {0:136,1:136}
