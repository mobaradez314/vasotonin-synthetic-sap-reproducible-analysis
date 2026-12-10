"""Release gates must fail closed on missing requirement evidence."""
from pathlib import Path
import json
import hashlib
from scripts.verification_controller import VerificationController, GateState
from scripts.verification_controller import TestResult as VerificationResult, TestState as VerificationState
from datetime import datetime, timezone
import pytest


def test_no_evidence_cannot_open_any_required_gate():
    controller = VerificationController(Path(__file__).resolve().parents[1], 'test')
    gates = controller._evaluate_gates([])
    required = gates
    assert required
    assert all(g.state == GateState.CLOSED for g in required)


def test_queue_roundtrip_and_selective_staleness(tmp_path):
    controller = VerificationController(Path(__file__).resolve().parents[1], 'test')
    path = tmp_path / 'queue.json'
    queue = controller.sync_work_queue(path)
    assert len({x['queue_id'] for x in queue['items']}) == len(queue['items'])
    assert all(x['state'] == 'PENDING' for x in queue['items'])
    queue['items'][0].update(state='VERIFIED', dependencies={'requirements_spec.json': 'bad-hash'})
    digest = hashlib.sha256((controller.repo_root / 'requirements_spec.json').read_bytes()).hexdigest()
    queue['items'][1].update(state='VERIFIED', dependencies={'requirements_spec.json': digest})
    path.write_text(json.dumps(queue))
    result = controller.sync_work_queue(path)
    assert result['items'][0]['state'] == 'STALE'
    assert result['items'][1]['state'] == 'VERIFIED'
    assert len(result['items']) == len(queue['items'])


def candidate(controller):
    return VerificationResult('REQ-SEC-03', VerificationState.PASS, 'claimed pass',
        {'scope':'complete_requirement', 'requirement_id':'REQ-SEC-03',
         'exit_code':0, 'tests':1, 'skipped':0,
         'source_hashes':controller._current_verification_hashes(),
         'assessments': {d:'PASS' for d in ['scientific_grounding','production_verification',
                 'independent_numerical','integrated_pipeline','execution_completeness','dependency_qualification']}},
        0, controller.commit_sha, datetime.now(timezone.utc).isoformat())


@pytest.mark.parametrize('defect', ['empty_hashes','stale_hash','old_head','future','missing_assessment','skipped','zero_tests','exit_failure','execution_only','wrong_requirement','no_receipts'])
def test_unsubstantiated_or_stale_evidence_fails(defect):
    c = VerificationController(Path(__file__).resolve().parents[1], 'test')
    r = candidate(c)
    if defect == 'empty_hashes': r.evidence['source_hashes'] = {}
    elif defect == 'stale_hash': r.evidence['source_hashes']['src/secondary/endpoints_v2.py'] = 'stale'
    elif defect == 'old_head': r.commit_sha = 'old'
    elif defect == 'future': r.timestamp = '2999-01-01T00:00:00+00:00'
    elif defect == 'missing_assessment': del r.evidence['assessments']['dependency_qualification']
    elif defect == 'skipped': r.evidence['skipped'] = 1
    elif defect == 'zero_tests': r.evidence['tests'] = 0
    elif defect == 'exit_failure': r.evidence['exit_code'] = 1
    elif defect == 'execution_only': r.evidence['scope'] = 'execution_only'
    elif defect == 'wrong_requirement': r.evidence['requirement_id'] = 'REQ-SEC-01'
    assert not c._current_requirement_evidence(r)


def test_audit_does_not_launch_analysis(monkeypatch):
    c = VerificationController(Path(__file__).resolve().parents[1], 'test')
    def forbidden(*args, **kwargs):
        pytest.fail('Requirement audit must not launch unbounded analysis')
    monkeypatch.setattr(c, '_run_test', forbidden)
    for req in c.spec['requirements']:
        assert c._audit_requirement(req).state == VerificationState.NOT_RUN


@pytest.mark.parametrize('xml', ['<testsuites/>', '<testsuites><testcase name="x"><skipped/></testcase></testsuites>', '<testsuites><testcase name="x"/></testsuites>'])
def test_component_controller_rejects_empty_skipped_or_missing_reference(monkeypatch,tmp_path,xml):
    c = VerificationController(Path(__file__).resolve().parents[1], 'test')
    def fake_run(test_id,command):
        path = Path(next(s.split('=',1)[1] for s in command if s.startswith('--junitxml=')))
        path.write_text(xml)
        return candidate(c)
    monkeypatch.setattr(c,'_run_test',fake_run)
    result = c.verify_responder_component(tmp_path/'receipt')
    assert result.state != VerificationState.PASS
