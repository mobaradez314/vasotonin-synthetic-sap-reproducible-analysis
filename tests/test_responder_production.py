"""Direct production tests; only expensive upstream MI is replaced by fixtures."""
import json
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from src.secondary import endpoints_v2 as production
from responder_fixture import completed_fixture
from scripts.verification_controller import VerificationController


def run(monkeypatch, original, datasets):
    def upstream(df, **kwargs):
        assert df is original
        return datasets
    monkeypatch.setattr(production, 'run_mar_mi_v2_datasets', upstream)
    return production.run_responder_analysis_mi_v2(original, n_imputations=3)


@pytest.mark.parametrize('seed', [3183, 7181])
def test_complete_r_reference(monkeypatch, tmp_path, seed):
    assert shutil.which('Rscript'), 'R is mandatory; missing reference must not skip'
    original, datasets = completed_fixture(seed)
    before = [d.copy(deep=True) for d in [original] + datasets]
    actual = run(monkeypatch, original, datasets)
    for d, b in zip([original] + datasets, before):
        pd.testing.assert_frame_equal(d, b)
    for i, d in enumerate(datasets):
        d.to_csv(tmp_path / f'completed-{i}.csv', index=False)
    original.to_csv(tmp_path / 'original.csv', index=False)
    script = Path(__file__).with_name('responder_reference.R')
    command = ['Rscript', str(script), str(tmp_path), str(tmp_path / 'reference.json')]
    ref_run = subprocess.run(
        command, 
        capture_output=True, 
        text=True,
        env={**os.environ, 'R_LIBS_USER': '/home/mobaradez/R/library'}
    )
    assert ref_run.returncode == 0, ref_run.stdout + ref_run.stderr
    reference = json.loads((tmp_path / 'reference.json').read_text())
    comparisons = []
    def compare(label, a, b):
        aa, bb = np.asarray(a), np.asarray(b)
        comparisons.append(dict(quantity=label, actual=a, reference=b,
                                max_absolute_error=float(np.max(np.abs(aa-bb)))))
        np.testing.assert_allclose(a, b, atol=1e-6, rtol=1e-6, err_msg=label)
    for i, (a, b) in enumerate(zip(actual['per_imputation'], reference['per_imputation'])):
        for k, value in b.items():
            compare(f'imputation-{i}.{k}', a[k], value)
    for k, value in reference['risk_difference'].items():
        compare(f'RD.{k}', actual['risk_difference'][k], value)
    for k, value in reference['pooled_log_or'].items():
        alias = {'estimate':'log_or', 'se':'se_log_or'}.get(k,k)
        if k == 'ci_95':
            value = np.exp(value).tolist()
        compare(f'OR.{k}', actual['odds_ratio'][alias], value)
    compare('OR.estimate', actual['odds_ratio']['estimate'], reference['odds_ratio']['estimate'])
    assert actual['df_complete'] == 127
    assert actual['n_imputations'] == 3
    rates = actual['standardized_responder_rates']
    compare('RD.rate_consistency', rates['vasotonin']-rates['placebo'], actual['risk_difference']['estimate'])
    assert actual['missing_by_arm']['vasotonin'] == int(original.loc[original.treatment_arm==1, ['sbp_wk12','dbp_wk12']].isna().any(axis=1).sum())
    assert 'fixed_empirical' in actual['inference_convention']
    assert actual['primary_clinical_effect'] == 'risk_difference'
    json.dumps(actual, allow_nan=False)
    assert all(d['max_abs_score'] < 1e-7 for d in actual['per_imputation'])
    assert any(abs(d['conditional_log_or']-d['marginal_log_or']) > 0.01 for d in actual['per_imputation'])
    # Optional persistent audit output; no clinical outputs are written.
    if os.environ.get('RESPONDER_AUDIT_DIR'):
        out = Path(os.environ['RESPONDER_AUDIT_DIR']) / f'seed-{seed}'
        out.mkdir(parents=True, exist_ok=False)
        for f in tmp_path.iterdir():
            if f.is_file(): shutil.copy2(f, out / f.name)
        (out/'production.json').write_text(json.dumps(actual,indent=2,allow_nan=False))
        controller = VerificationController(Path(__file__).resolve().parents[1], 'test')
        (out/'comparison.json').write_text(json.dumps(dict(command=command,exit_code=ref_run.returncode,stdout=ref_run.stdout,stderr=ref_run.stderr,tolerance={'absolute':1e-6,'relative':1e-6},comparisons=comparisons,
            source_hashes=controller._current_verification_hashes(),
            artifact_hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.iterdir() if f.is_file()}),indent=2))


@pytest.mark.parametrize('defect', ['missing','infinite','binary','duplicate_id','lost_id','observed_changed','site_overlap','site_schema','singular','separation','quasi_separation','count'])
def test_bad_completed_data_fails(monkeypatch, defect):
    original, datasets = completed_fixture()
    d = datasets[0]
    if defect == 'missing': d.loc[0,'dbp_wk12'] = np.nan
    elif defect == 'infinite': d.loc[0,'dbp_wk12'] = np.inf
    elif defect == 'binary': d.loc[0,'randomization_stratum_age'] = 2
    elif defect == 'duplicate_id': d.loc[0,'subject_id'] = d.loc[1,'subject_id']
    elif defect == 'lost_id': datasets[0] = d.iloc[1:]
    elif defect == 'observed_changed': d.loc[1,'sbp_wk12'] += 1
    elif defect == 'site_overlap': d.loc[0,['site_id_S01','site_id_S02']] = 1
    elif defect == 'site_schema': datasets[1] = datasets[1].drop(columns='site_id_S01')
    elif defect == 'singular':
        original['randomization_stratum_age'] = original['randomization_stratum_sbp']
        for imp in datasets: imp['randomization_stratum_age'] = imp['randomization_stratum_sbp']
    elif defect in ['separation','quasi_separation']:
        original[['sbp_wk12','dbp_wk12']] = np.nan
        if defect == 'separation':
            d['sbp_wk12'] = np.where(d.treatment_arm==1,135,145)
            d['dbp_wk12'] = 85
        else:
            d.loc[d.treatment_arm==1,['sbp_wk12','dbp_wk12']] = [135,85]
    elif defect == 'count': datasets.pop()
    with pytest.raises((ValueError, RuntimeError), match='Imputation|imputation'):
        run(monkeypatch, original, datasets)


@pytest.mark.parametrize('fault', ['lp_failure','nan_prediction','boundary_prediction','nonconvergence','covariance','variance'])
def test_numerical_failures_halt(monkeypatch, fault):
    original, datasets = completed_fixture()
    if fault == 'lp_failure':
        monkeypatch.setattr(production.optimize,'linprog',lambda *a,**k:SimpleNamespace(success=False))
    elif fault in ['nan_prediction','boundary_prediction']:
        monkeypatch.setattr(production,'expit',lambda x:np.full_like(x, np.nan if fault=='nan_prediction' else 1.0))
    else:
        solve = production.linalg.solve
        def broken(a,b,**kw):
            if fault == 'nonconvergence' and b.ndim == 1:
                return np.full_like(b,1e-3)
            if b.ndim == 2:
                if fault == 'covariance': return np.full_like(b,np.nan)
                if fault == 'variance': return np.zeros_like(b)
            return solve(a,b,**kw)
        monkeypatch.setattr(production.linalg,'solve',broken)
    with pytest.raises(RuntimeError, match='Imputation'):
        run(monkeypatch, original, datasets)


def test_upstream_identity_and_order(monkeypatch):
    original, datasets = completed_fixture()
    a = run(monkeypatch, original, datasets)
    shuffled = [d.sample(frac=1,random_state=19).loc[:,list(reversed(d.columns))] for d in datasets]
    b = run(monkeypatch, original, shuffled)
    assert a['risk_difference'] == b['risk_difference']
    assert a['odds_ratio'] == b['odds_ratio']


@pytest.mark.parametrize('value', [-1,1.001,np.nan,np.inf,-np.inf])
def test_invalid_multiplicity_rejected(value):
    with pytest.raises(ValueError,match='p-values'):
        production.run_multiplicity_adjustment(.01,.01,value,.01)


@pytest.mark.parametrize('failed_stage', [0,1,2,3,4])
def test_multiplicity_stops(failed_stage):
    p = [.01]*4
    if failed_stage < 4: p[failed_stage] = .05
    r = production.run_multiplicity_adjustment(*p)
    assert [s['gate_passed'] for s in r['stages']] == [i < failed_stage for i in range(4)]
    assert [s['significant'] for s in r['stages']] == [i < failed_stage for i in range(4)]


def test_orchestrator_uses_declared_scale_and_serializes(monkeypatch,tmp_path):
    original, datasets = completed_fixture()
    real_responder = production.run_responder_analysis_mi_v2
    monkeypatch.setattr(production,'load_data',lambda:original)
    monkeypatch.setattr(production,'convert_types',lambda x:x)
    monkeypatch.setattr(production,'run_mar_mi_v2_datasets',lambda *a,**k:datasets)
    monkeypatch.setattr(production,'run_responder_analysis_mi_v2',lambda df,**kw:real_responder(df,n_imputations=3))
    monkeypatch.setattr(production,'run_dbp_mmrM',lambda df:{'week12_contrast':{'p_value':.01}})
    monkeypatch.setattr(production,'run_hr_mmrM',lambda df:{'week12_contrast':{'p_value':.01}})
    monkeypatch.setattr(production,'OUTPUT_DIR',tmp_path)
    monkeypatch.setattr(production,'V2_OUTPUT_DIR',tmp_path)
    (tmp_path/'primary_mmrM_results.json').write_text(json.dumps({'week12_contrast':{'p_value':.01}}))
    result = production.run_secondary_analyses_v2()
    assert result['multiplicity']['stages'][2]['p_value'] == result['responder']['odds_ratio']['p_value']
    assert json.loads((tmp_path/'secondary_endpoints_results_v2.json').read_text()) == result


def test_canonical_pooling_called_twice(monkeypatch):
    original, datasets = completed_fixture()
    calls = []
    canonical = production.pool_scalar
    def spy(q,u,df):
        calls.append((q,u,df))
        return canonical(q,u,df)
    monkeypatch.setattr(production,'pool_scalar',spy)
    result = run(monkeypatch, original, datasets)
    assert len(calls) == 2
    assert [c[2] for c in calls] == [127,127]
    assert calls[0][0] == [x['marginal_rd'] for x in result['per_imputation']]
    assert calls[1][0] == [x['marginal_log_or'] for x in result['per_imputation']]


def test_conversion_preparation_contract(monkeypatch):
    # Exercise the real categorical-preparation path, bypass only MICE.
    from missingness.mi_mnar_v2 import prepare_imputation_data
    original, datasets = completed_fixture()
    def raw(d):
        d = d.copy()
        sites = [c for c in d if c.startswith('site_id_')]
        d['site_id'] = 'S00'
        for c in sites: d.loc[d[c]==1,'site_id'] = c[len('site_id_'):]
        d = d.drop(columns=sites)
        d['randomization_stratum_sbp'] = d.randomization_stratum_sbp.map({0:'low',1:'high'})
        d['randomization_stratum_age'] = d.randomization_stratum_age.map({0:'young',1:'old'})
        for c, value in dict(age=50,sex='Female',race='fixture',bmi=25,hr_baseline=70,
                             treatment_discontinued=0,rescue_antihypertensive=0,any_teae=0,serious_ae=0).items(): d[c]=value
        for w in [2,4,8,12]:
            for prefix in ['post_discontinuation','post_rescue']: d[f'{prefix}_wk{w}']=0
            if w != 12:
                d[f'sbp_wk{w}']=140.;d[f'dbp_wk{w}']=88.
        return d
    source = raw(original)
    prepared = [prepare_imputation_data(raw(d))[0] for d in datasets]
    a = run(monkeypatch, source, prepared)
    b = run(monkeypatch, original, datasets)
    assert a['risk_difference'] == b['risk_difference']


@pytest.mark.parametrize('column', ['randomization_stratum_age','site_id_S01'])
def test_fixed_covariates_cannot_change(monkeypatch,column):
    original, datasets = completed_fixture()
    if column.startswith('site'):
        datasets[0][column] = 0
    else:
        datasets[0][column] = 1-datasets[0][column]
    with pytest.raises(ValueError,match='changed'):
        run(monkeypatch, original, datasets)


def test_pooled_overflow_is_explicit_failure(monkeypatch):
    original, datasets = completed_fixture()
    canonical = production.pool_scalar
    def corrupt(q,u,df):
        r=canonical(q,u,df);r['ci_95']=[-1000,1000];return r
    monkeypatch.setattr(production,'pool_scalar',corrupt)
    with pytest.raises(RuntimeError,match='pooled odds-ratio'):
        run(monkeypatch, original, datasets)
