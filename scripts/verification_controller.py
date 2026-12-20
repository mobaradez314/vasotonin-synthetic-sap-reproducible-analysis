#!/usr/bin/env python3
"""
Deterministic Verification Controller for VASOTONIN Analysis
Coordinates: Auditor, Verifier, Worker, Challenger
"""

from __future__ import annotations
import json
import subprocess
import sys
import time
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum

class TestState(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    ERROR = "ERROR"
    NOT_RUN = "NOT_RUN"
    BLOCKED = "BLOCKED"

class GateState(Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    BLOCKED = "BLOCKED"

@dataclass
class TestResult:
    test_id: str
    state: TestState
    message: str
    evidence: Dict[str, Any]
    duration_ms: float
    commit_sha: str
    timestamp: str

@dataclass
class GateResult:
    gate_id: str
    state: GateState
    passed_requirements: List[str]
    failed_requirements: List[str]
    blocked_requirements: List[str]
    evidence: Dict[str, Any]

class VerificationController:
    """Deterministic controller coordinating Auditor, Verifier, Worker, Challenger"""

    def __init__(self, repo_root: Path, commit_sha: str):
        self.repo_root = repo_root
        self.commit_sha = commit_sha
        self.results: List[TestResult] = []
        self.gates: List[GateResult] = []
        self.cycle_count = 0
        self.start_time = datetime.now(timezone.utc)

        # Load requirements
        with open(repo_root / "requirements_spec.json") as f:
            self.spec = json.load(f)

        # Verify frozen inputs
        self.frozen_inputs = self._verify_frozen_inputs()

    def _verify_frozen_inputs(self) -> Dict[str, str]:
        """Verify frozen input SHA256 hashes"""
        inputs = {
            "sap_docx": "inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx",
            "dataset_csv": "inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv",
            "generator_py": "inputs/frozen/VASOTONIN_generate_corrected_v2.py"
        }
        expected = {
            "sap_docx": "fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a",
            "dataset_csv": "82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd",
            "generator_py": "bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c"
        }

        verified = {}
        for name, path in inputs.items():
            full_path = self.repo_root / path
            if full_path.exists():
                sha = hashlib.sha256(full_path.read_bytes()).hexdigest()
                if sha == expected[name]:
                    verified[name] = sha
                else:
                    raise RuntimeError(f"Hash mismatch for {name}: expected {expected[name]}, got {sha}")
            else:
                raise RuntimeError(f"Missing frozen input: {path}")
        return verified

    def sync_work_queue(self, path: Path) -> Dict[str, Any]:
        """Persist execution state without treating historical receipts as PASS.

        Explicit dependency hashes permit selective invalidation. Grounding is
        separate from execution state. This queue is not a qualification gate.
        """
        states = {'PENDING', 'RUNNING', 'VERIFIED', 'FAILED', 'STALE', 'BLOCKED', 'QUALIFIED'}
        queue = json.loads(path.read_text()) if path.exists() else {
            'schema_version': 1, 'scope': 'LOCAL_ONLY',
            'requirements_complete': False, 'items': []}
        existing = {item['queue_id']: item for item in queue['items']}
        seen = {}
        requirements = self.spec['requirements'] + self.spec['simulation_requirements']
        for req in requirements:
            rid = req['id']
            seen[rid] = seen.get(rid, 0) + 1
            # Preserve the malformed source ID; distinguish occurrences visibly.
            qid = rid if seen[rid] == 1 else f'{rid}#occurrence-{seen[rid]}'
            if qid not in existing:
                item = {'queue_id': qid, 'source_id': rid, 'requirement': req,
                        'state': 'PENDING', 'grounding': 'NOT_EVALUATED',
                        'dependencies': {}, 'evidence': [], 'next_action':
                        'Reconcile exact SAP passage and acceptance criteria before verification'}
                queue['items'].append(item)
                existing[qid] = item
        for item in queue['items']:
            if item['state'] not in states:
                raise ValueError(f"Invalid queue state: {item['state']}")
            changed = []
            for relative, expected in item['dependencies'].items():
                source = self.repo_root / relative
                actual = hashlib.sha256(source.read_bytes()).hexdigest() if source.is_file() else None
                if actual != expected:
                    changed.append(relative)
            if changed and item['state'] in {'VERIFIED', 'RUNNING'}:
                item['state'] = 'STALE'
                item['stale_dependencies'] = changed
        queue['head'] = self.commit_sha
        queue['frozen_inputs'] = self.frozen_inputs
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(queue, indent=2) + '\n')
        temporary.replace(path)
        return queue

    def _run_test(self, test_id: str, command: List[str], timeout: int = 300) -> TestResult:
        """Execute a single test and return result"""
        start = time.time()
        source_hashes = self._current_verification_hashes()
        try:
            result = subprocess.run(
                command,
                cwd=self.repo_root,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            duration = (time.time() - start) * 1000

            if result.returncode == 0:
                state = TestState.PASS
                message = "Test passed"
            else:
                state = TestState.FAIL
                message = f"Exit code {result.returncode}: {result.stderr[:500]}"

        except subprocess.TimeoutExpired:
            duration = (time.time() - start) * 1000
            state = TestState.ERROR
            message = f"Timeout after {timeout}s"
            result = type('obj', (object,), {'stdout': '', 'stderr': 'Timeout'})()
        except Exception as e:
            duration = (time.time() - start) * 1000
            state = TestState.ERROR
            message = f"Execution error: {str(e)}"
            result = type('obj', (object,), {'stdout': '', 'stderr': str(e)})()

        evidence = {
            "stdout": result.stdout if hasattr(result, 'stdout') else '',
            "stderr": result.stderr if hasattr(result, 'stderr') else '',
            "command": command,
            "exit_code": getattr(result, 'returncode', None),
            "source_hashes": source_hashes,
            "scope": "execution_only",
        }

        test_result = TestResult(
            test_id=test_id,
            state=state,
            message=message,
            evidence=evidence,
            duration_ms=duration,
            commit_sha=self.commit_sha,
            timestamp=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        )

        self.results.append(test_result)
        return test_result

    def _current_verification_hashes(self) -> Dict[str, str]:
        """Bind evidence to the dirty implementation, tests and frozen inputs."""
        paths = [self.repo_root / 'requirements_spec.json', self.repo_root / 'requirements.txt']
        paths.extend(self.repo_root / p for p in ['config/analysis.yaml', 'config/local_only.yaml'])
        for directory in ['src', 'scripts', 'tests', 'inputs/frozen']:
            paths.extend(p for p in (self.repo_root / directory).rglob('*')
                         if p.is_file() and '__pycache__' not in p.parts
                         and p.suffix in {'.py', '.R', '.csv', '.json', '.docx'})
        return {str(p.relative_to(self.repo_root)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(set(paths))}

    def _current_requirement_evidence(self, result: TestResult) -> bool:
        """An exit-zero execution alone cannot qualify a scientific requirement."""
        dimensions = {'scientific_grounding', 'production_verification',
                      'independent_numerical', 'integrated_pipeline',
                      'execution_completeness', 'dependency_qualification'}
        evidence = result.evidence
        try:
            timestamp = datetime.fromisoformat(result.timestamp.replace('Z', '+00:00'))
            valid_time = timestamp.tzinfo is not None and timestamp <= datetime.now(timezone.utc)
        except (ValueError, TypeError):
            return False
        assessments = evidence.get('assessments', {})
        # Labels alone are insufficient: every assessment needs an inspectable,
        # hash-bound requirement receipt. Full qualification producers must
        # supply these; bounded fixture execution deliberately does not.
        receipts = evidence.get('assessment_receipts', {})
        if not dimensions.issubset(receipts):
            return False
        for dimension in dimensions:
            try:
                pointer = receipts[dimension]
                path = self.repo_root / pointer['path']
                payload = path.read_bytes()
                if hashlib.sha256(payload).hexdigest() != pointer['sha256']:
                    return False
                record = json.loads(payload)
                if (record.get('requirement_id') != result.test_id
                        or record.get('dimension') != dimension
                        or record.get('source_hashes') != self._current_verification_hashes()
                        or record.get('head') != self.commit_sha
                        or not record.get('supporting_artifacts')):
                    return False
                for source, digest in record['supporting_artifacts'].items():
                    if hashlib.sha256((self.repo_root / source).read_bytes()).hexdigest() != digest:
                        return False
            except (OSError, KeyError, TypeError, ValueError):
                return False
        return (valid_time and result.state == TestState.PASS
                and result.commit_sha == self.commit_sha
                and evidence.get('scope') == 'complete_requirement'
                and evidence.get('requirement_id') == result.test_id
                and evidence.get('exit_code') == 0
                and evidence.get('tests', 0) > 0
                and evidence.get('skipped') == 0
                and evidence.get('source_hashes') == self._current_verification_hashes()
                and dimensions.issubset(assessments)
                and all(assessments[d] == 'PASS' for d in dimensions))

    def verify_responder_component(self, receipt_dir: Path) -> TestResult:
        """Execute only deterministic V2 fixtures; never regenerate clinical outputs.

        This produces component execution evidence, not an integrated SAP PASS.
        """
        receipt_dir.mkdir(parents=True, exist_ok=False)
        junit = receipt_dir / 'pytest.xml'
        command = [sys.executable, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
                   'tests/test_responder_production.py', 'tests/test_responder_marginal.py',
                   'tests/test_pooling.py', 'tests/test_verification_controller.py',
                   f'--junitxml={junit}']
        result = self._run_test('REQ-SEC-03', command)
        try:
            cases = ET.parse(junit).findall('.//testcase')
            skipped = sum(c.find('skipped') is not None for c in cases)
            failures = sum(c.find('failure') is not None or c.find('error') is not None for c in cases)
            reference = [c for c in cases if c.attrib.get('name', '').startswith('test_complete_r_reference[')]
            if not cases or skipped or failures or len(reference) != 2:
                result.state = TestState.FAIL
            result.evidence.update(tests=len(cases), skipped=skipped, failures=failures,
                                   junit_sha256=hashlib.sha256(junit.read_bytes()).hexdigest(),
                                   node_ids=[c.attrib for c in cases])
        except (OSError, ET.ParseError):
            result.state = TestState.ERROR
        result.message = 'Isolated component execution only; integrated and scientific qualification assessed separately'
        (receipt_dir / 'execution.json').write_text(json.dumps(result.__dict__, indent=2,
                                                             default=lambda x: x.value) + '\n')
        return result

    def reconcile_responder_component(self, execution_path: Path, numerical_dir: Path,
                                      mutation_path: Path, scientific_path: Path) -> Dict[str, Any]:
        """Reconcile retained component evidence; never promote integrated queues.

        Current approved scope is conditional computational verification. Full
        scientific qualification needs a resolved SAP interpretation and two
        clean reviews; neither can be inferred from passing fixture tests.
        """
        current = self._current_verification_hashes()
        assessments = dict(scientific_grounding='NOT_ESTABLISHED',
                           production_verification='NOT_ESTABLISHED',
                           independent_numerical='NOT_ESTABLISHED',
                           mutation_verification='NOT_ESTABLISHED',
                           integrated_pipeline='NOT_RUN',
                           execution_completeness='INCOMPLETE',
                           dependency_qualification='PENDING')
        errors = []
        try:
            execution = json.loads(execution_path.read_text())
            e = execution['evidence']
            junit_path = execution_path.parent / 'pytest.xml'
            cases = ET.parse(junit_path).findall('.//testcase')
            names = [c.attrib.get('name', '') for c in cases]
            mandatory = ['test_complete_r_reference[3183]', 'test_complete_r_reference[7181]',
                         'test_bad_completed_data_fails[separation]',
                         'test_bad_completed_data_fails[quasi_separation]',
                         'test_bad_completed_data_fails[singular]',
                         'test_canonical_pooling_called_twice', 'test_conversion_preparation_contract',
                         'test_orchestrator_uses_declared_scale_and_serializes',
                         'test_no_evidence_cannot_open_any_required_gate']
            if (execution['state'] == 'PASS' and execution['commit_sha'] == self.commit_sha
                    and e['source_hashes'] == current and e['exit_code'] == 0
                    and e['tests'] == len(cases) and len(cases) > 0
                    and all(name in names for name in mandatory)
                    and e['junit_sha256'] == hashlib.sha256(junit_path.read_bytes()).hexdigest()
                    and not any(any(c.find(k) is not None for k in ['failure','error','skipped']) for c in cases)):
                assessments['production_verification'] = 'PASS'
            comparisons = []
            for seed in [3183, 7181]:
                directory = numerical_dir / f'seed-{seed}'
                record = json.loads((directory / 'comparison.json').read_text())
                if record['source_hashes'] != current or record['exit_code'] != 0:
                    raise ValueError('Stale or failed independent reference')
                expected_files = {'production.json','reference.json','original.csv',
                                  'completed-0.csv','completed-1.csv','completed-2.csv'}
                if not expected_files.issubset(record['artifact_hashes']):
                    raise ValueError('Incomplete independent artifact hashes')
                for name, digest in record['artifact_hashes'].items():
                    if hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
                        raise ValueError('Independent numerical artifact changed')
                actual = json.loads((directory / 'production.json').read_text())
                reference = json.loads((directory / 'reference.json').read_text())
                if len(actual['per_imputation']) != 3 or len(reference['per_imputation']) != 3:
                    raise ValueError('Incomplete imputation references')
                detail_keys = {'marginal_rd','marginal_log_or','marginal_p1_bar','marginal_p0_bar',
                               'marginal_rd_var','marginal_log_or_var','marginal_or',
                               'conditional_log_or','conditional_se_log_or',
                               'n_complete','rank','df_complete','responder_rate_placebo','responder_rate_vasotonin'}
                pooled_keys = {'estimate','se','ci_95','df','fmi','p_value',
                               'within_var','between_var','total_var'}
                if (any(set(b) != detail_keys for b in reference['per_imputation'])
                        or set(reference['risk_difference']) != pooled_keys
                        or set(reference['pooled_log_or']) != pooled_keys):
                    raise ValueError('Incomplete numerical comparison quantities')
                for a, b in zip(actual['per_imputation'], reference['per_imputation']):
                    comparisons.extend((a[k], v) for k, v in b.items())
                comparisons.extend((actual['risk_difference'][k], v) for k, v in reference['risk_difference'].items())
                import math
                for k, value in reference['pooled_log_or'].items():
                    alias = {'estimate':'log_or','se':'se_log_or'}.get(k,k)
                    if k == 'ci_95':
                        value = [math.exp(x) for x in value]
                    comparisons.append((actual['odds_ratio'][alias], value))
                comparisons.append((actual['odds_ratio']['estimate'], reference['odds_ratio']['estimate']))
            def close(a, b):
                if isinstance(b, list):
                    return isinstance(a, list) and len(a) == len(b) and all(close(x,y) for x,y in zip(a,b))
                return math.isfinite(a) and math.isfinite(b) and abs(a-b) <= 1e-6
            if comparisons and all(close(a,b) for a,b in comparisons):
                assessments['independent_numerical'] = 'PASS'
            mutation = json.loads(mutation_path.read_text())
            required = {'threshold','standardization','cross_covariance','conditional_or','pooling_df','multiplicity','ridge'}
            controls = mutation['mutations']
            for run in [mutation['baseline'], *controls]:
                xml = self.repo_root / run['junit']
                if hashlib.sha256(xml.read_bytes()).hexdigest() != run['junit_sha256']:
                    raise ValueError('Mutated execution receipt changed')
                run_cases = ET.parse(xml).findall('.//testcase')
                if not run_cases or any(c.find('skipped') is not None or c.find('error') is not None for c in run_cases):
                    raise ValueError('Invalid mutation execution')
                if run is mutation['baseline']:
                    if any(c.find('failure') is not None for c in run_cases):
                        raise ValueError('Mutation baseline failed')
                else:
                    failure_text = '\n'.join(c.find('failure').text or '' for c in run_cases if c.find('failure') is not None)
                    if 'AssertionError' not in failure_text and 'DID NOT RAISE' not in failure_text:
                        raise ValueError('Mutation not detected by an assertion')
            if (mutation['source_hashes'] == current and required.issubset({m['id'] for m in controls})
                    and mutation['baseline']['exit_code'] == 0
                    and all(m['exit_code'] == 1 and m['assertion_detected'] and m['original_sha256'] != m['mutated_sha256'] for m in controls)
                    and mutation['active_source_unchanged']):
                assessments['mutation_verification'] = 'PASS'
            science = json.loads(scientific_path.read_text())
            if science['unresolved_material_questions']:
                assessments['scientific_grounding'] = 'PARTIAL'
                errors.extend(science['unresolved_material_questions'])
            else:
                # A narrative clearing questions is not executable proof of SAP approval.
                errors.append('Resolved scientific interpretation requires a separately validated requirement receipt')
        except (OSError, KeyError, ValueError, TypeError, ET.ParseError) as exc:
            errors.append(str(exc))
        computational = all(assessments[d] == 'PASS' for d in
                            ['production_verification','independent_numerical','mutation_verification'])
        if computational:
            assessments['execution_completeness'] = 'BOUNDED_COMPONENT_CHECKS_COMPLETE'
        return dict(requirement_id='REQ-SEC-03', assessments=assessments, blockers=errors,
                    scientific_qualification='PARTIALLY_QUALIFIED' if computational else 'NOT_QUALIFIED',
                    source_hashes=current, head=self.commit_sha,
                    timestamp=datetime.now(timezone.utc).isoformat())

    def _audit_requirement(self, req: Dict[str, Any]) -> TestResult:
        """Require explicit evidence; executing V1 analyses is not verification."""
        return TestResult(test_id=req['id'], state=TestState.NOT_RUN,
                          message='No current requirement-specific evidence supplied; no analysis launched',
                          evidence={}, duration_ms=0, commit_sha=self.commit_sha,
                          timestamp=datetime.now(timezone.utc).isoformat())

    def _verify_requirement(self, req: Dict[str, Any]) -> TestResult:
        """Verifier: Run verification tests for requirement"""
        # Run the actual analysis and check outputs
        return self._audit_requirement(req)

    def _work_on_requirement(self, req: Dict[str, Any]) -> TestResult:
        """Worker: Fix implementation if needed (for now, just verify)"""
        return self._audit_requirement(req)

    def _challenge_requirement(self, req: Dict[str, Any]) -> TestResult:
        """Challenger: Try to break the implementation"""
        # Run negative control tests
        negative_tests = {
            "REQ-PRIM-02": "test_mmrm_negative_control.py",
            "REQ-MISS-02": "test_mi_negative_control.py",
            "REQ-IV-01": "test_iv_negative_control.py",
        }

        test_file = negative_tests.get(req["id"])
        if test_file and (self.repo_root / test_file).exists():
            return self._run_test(f"{req['id']}_challenge", [sys.executable, test_file])

        return TestResult(
            test_id=f"{req['id']}_challenge",
            state=TestState.NOT_RUN,
            message="No negative control test defined",
            evidence={},
            duration_ms=0,
            commit_sha=self.commit_sha,
            timestamp=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        )

    def _serialize_result(self, result: TestResult) -> Dict[str, Any]:
        """Serialize TestResult to JSON-compatible dict"""
        d = asdict(result)
        d['state'] = result.state.value  # Convert enum to string
        return d

    def _serialize_gate(self, gate: GateResult) -> Dict[str, Any]:
        """Serialize GateResult to JSON-compatible dict"""
        d = asdict(gate)
        d['state'] = gate.state.value  # Convert enum to string
        return d

    def run_cycle(self, cycle_num: int) -> Dict[str, Any]:
        """Run a complete verification cycle"""
        print(f"\n{'='*60}")
        print(f"VERIFICATION CYCLE {cycle_num}")
        print(f"{'='*60}")

        self.cycle_count = cycle_num
        cycle_results = {
            "cycle": cycle_num,
            "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            "commit_sha": self.commit_sha,
            "tests": [],
            "gates": []
        }

        # Phase 1: Auditor - check all requirements
        print("\n[AUDITOR] Checking requirements...")
        audit_results = []
        for req in self.spec["requirements"]:
            result = self._audit_requirement(req)
            audit_results.append(result)
            cycle_results["tests"].append(self._serialize_result(result))
            status = "✓" if result.state == TestState.PASS else "✗" if result.state == TestState.FAIL else "?"
            print(f"  {status} {req['id']}: {result.message}")

        # Phase 2: Verifier - run verification
        print("\n[VERIFIER] Running verification...")
        verify_results = []
        for req in self.spec["requirements"]:
            if req["type"] == "mandatory":
                result = self._verify_requirement(req)
                verify_results.append(result)
                cycle_results["tests"].append(self._serialize_result(result))
                status = "✓" if result.state == TestState.PASS else "✗" if result.state == TestState.FAIL else "?"
                print(f"  {status} {req['id']}: {result.message}")

        # Phase 3: Challenger - negative controls
        print("\n[CHALLENGER] Running negative controls...")
        challenge_results = []
        for req in self.spec["requirements"]:
            if req["type"] == "mandatory":
                result = self._challenge_requirement(req)
                challenge_results.append(result)
                cycle_results["tests"].append(self._serialize_result(result))
                status = "✓" if result.state == TestState.PASS else "✗" if result.state == TestState.FAIL else "?"
                print(f"  {status} {req['id']}_challenge: {result.message}")

        # Phase 4: Gates evaluation
        print("\n[GATES] Evaluating release gates...")
        gates = self._evaluate_gates(audit_results + verify_results + challenge_results)
        cycle_results["gates"] = [self._serialize_gate(g) for g in gates]

        for gate in gates:
            status = "OPEN" if gate.state == GateState.OPEN else "CLOSED" if gate.state == GateState.CLOSED else "BLOCKED"
            print(f"  {status} {gate.gate_id}: {len(gate.passed_requirements)} passed, {len(gate.failed_requirements)} failed, {len(gate.blocked_requirements)} blocked")

        # Summary
        all_passed = all(g.state == GateState.OPEN for g in gates)
        cycle_results["all_gates_open"] = all_passed
        cycle_results["total_tests"] = len(cycle_results["tests"])
        cycle_results["passed_tests"] = sum(1 for t in cycle_results["tests"] if t.get("state") == TestState.PASS.value)
        cycle_results["failed_tests"] = sum(1 for t in cycle_results["tests"] if t.get("state") == TestState.FAIL.value)
        cycle_results["error_tests"] = sum(1 for t in cycle_results["tests"] if t.get("state") == TestState.ERROR.value)
        cycle_results["not_run_tests"] = sum(1 for t in cycle_results["tests"] if t.get("state") == TestState.NOT_RUN.value)

        print(f"\nCycle {cycle_num} Summary:")
        print(f"  Tests: {cycle_results['passed_tests']} passed, {cycle_results['failed_tests']} failed, {cycle_results['error_tests']} error, {cycle_results['not_run_tests']} not run")
        print(f"  All gates open: {all_passed}")

        return cycle_results

    def _evaluate_gates(self, test_results: List[TestResult]) -> List[GateResult]:
        """Evaluate release gates based on test results"""
        gates = []

        def complete_and_passed(results, prefix):
            expected = {r['id'] for r in self.spec['requirements']
                        if r['id'].startswith(prefix)}
            actual = {r.test_id for r in results}
            return (bool(expected) and expected.issubset(actual)
                    and all(self._current_requirement_evidence(r) for r in results))

        # Gate 1: Data Integrity
        data_tests = [r for r in test_results if r.test_id.startswith("REQ-DATA")]
        data_passed = complete_and_passed(data_tests, 'REQ-DATA')
        gates.append(GateResult(
            gate_id="GATE-DATA",
            state=GateState.OPEN if data_passed else GateState.CLOSED,
            passed_requirements=[r.test_id for r in data_tests if r.state == TestState.PASS],
            failed_requirements=[r.test_id for r in data_tests if r.state == TestState.FAIL],
            blocked_requirements=[r.test_id for r in data_tests if r.state in (TestState.ERROR, TestState.NOT_RUN, TestState.BLOCKED)],
            evidence={"data_tests": len(data_tests), "passed": sum(1 for r in data_tests if r.state == TestState.PASS)}
        ))

        # Gate 2: Primary Analysis
        prim_tests = [r for r in test_results if r.test_id.startswith("REQ-PRIM")]
        prim_passed = complete_and_passed(prim_tests, 'REQ-PRIM')
        gates.append(GateResult(
            gate_id="GATE-PRIMARY",
            state=GateState.OPEN if prim_passed else GateState.CLOSED,
            passed_requirements=[r.test_id for r in prim_tests if r.state == TestState.PASS],
            failed_requirements=[r.test_id for r in prim_tests if r.state == TestState.FAIL],
            blocked_requirements=[r.test_id for r in prim_tests if r.state in (TestState.ERROR, TestState.NOT_RUN, TestState.BLOCKED)],
            evidence={"prim_tests": len(prim_tests), "passed": sum(1 for r in prim_tests if r.state == TestState.PASS)}
        ))

        # Gate 3: Missing Data
        miss_tests = [r for r in test_results if r.test_id.startswith("REQ-MISS")]
        miss_passed = complete_and_passed(miss_tests, 'REQ-MISS')
        gates.append(GateResult(
            gate_id="GATE-MISSING",
            state=GateState.OPEN if miss_passed else GateState.CLOSED,
            passed_requirements=[r.test_id for r in miss_tests if r.state == TestState.PASS],
            failed_requirements=[r.test_id for r in miss_tests if r.state == TestState.FAIL],
            blocked_requirements=[r.test_id for r in miss_tests if r.state in (TestState.ERROR, TestState.NOT_RUN, TestState.BLOCKED)],
            evidence={"miss_tests": len(miss_tests), "passed": sum(1 for r in miss_tests if r.state == TestState.PASS)}
        ))

        # Gate 4: Secondary Endpoints
        sec_tests = [r for r in test_results if r.test_id.startswith("REQ-SEC")]
        sec_passed = complete_and_passed(sec_tests, 'REQ-SEC')
        gates.append(GateResult(
            gate_id="GATE-SECONDARY",
            state=GateState.OPEN if sec_passed else GateState.CLOSED,
            passed_requirements=[r.test_id for r in sec_tests if r.state == TestState.PASS],
            failed_requirements=[r.test_id for r in sec_tests if r.state == TestState.FAIL],
            blocked_requirements=[r.test_id for r in sec_tests if r.state in (TestState.ERROR, TestState.NOT_RUN, TestState.BLOCKED)],
            evidence={"sec_tests": len(sec_tests), "passed": sum(1 for r in sec_tests if r.state == TestState.PASS)}
        ))

        # Gate 5: Independent Verification
        iv_tests = [r for r in test_results if r.test_id.startswith("REQ-IV")]
        iv_passed = complete_and_passed(iv_tests, 'REQ-IV')
        gates.append(GateResult(
            gate_id="GATE-IV",
            state=GateState.OPEN if iv_passed else GateState.CLOSED,
            passed_requirements=[r.test_id for r in iv_tests if r.state == TestState.PASS],
            failed_requirements=[r.test_id for r in iv_tests if r.state == TestState.FAIL],
            blocked_requirements=[r.test_id for r in iv_tests if r.state in (TestState.ERROR, TestState.NOT_RUN, TestState.BLOCKED)],
            evidence={"iv_tests": len(iv_tests), "passed": sum(1 for r in iv_tests if r.state == TestState.PASS)}
        ))

        # Gate 6: Evidence Mode Separation
        evid_tests = [r for r in test_results if r.test_id.startswith("REQ-EVID")]
        evid_passed = complete_and_passed(evid_tests, 'REQ-EVID')
        gates.append(GateResult(
            gate_id="GATE-EVIDENCE",
            state=GateState.OPEN if evid_passed else GateState.CLOSED,
            passed_requirements=[r.test_id for r in evid_tests if r.state == TestState.PASS],
            failed_requirements=[r.test_id for r in evid_tests if r.state == TestState.FAIL],
            blocked_requirements=[r.test_id for r in evid_tests if r.state in (TestState.ERROR, TestState.NOT_RUN, TestState.BLOCKED)],
            evidence={"evid_tests": len(evid_tests), "passed": sum(1 for r in evid_tests if r.state == TestState.PASS)}
        ))

        # Gate 7: Cross-Mode Comparison
        cross_tests = [r for r in test_results if "CROSS" in r.test_id or "COMPARISON" in r.test_id]
        if not cross_tests:
            cross_tests = [r for r in test_results if r.test_id in ["REQ-EVID-03"]]
        cross_passed = (any(r.test_id == 'REQ-EVID-03' for r in cross_tests)
                        and all(self._current_requirement_evidence(r) for r in cross_tests))
        gates.append(GateResult(
            gate_id="GATE-CROSS",
            state=GateState.OPEN if cross_passed else GateState.CLOSED,
            passed_requirements=[r.test_id for r in cross_tests if r.state == TestState.PASS],
            failed_requirements=[r.test_id for r in cross_tests if r.state == TestState.FAIL],
            blocked_requirements=[r.test_id for r in cross_tests if r.state in (TestState.ERROR, TestState.NOT_RUN, TestState.BLOCKED)],
            evidence={"cross_tests": len(cross_tests), "passed": sum(1 for r in cross_tests if r.state == TestState.PASS)}
        ))

        # Category gates are not a substitute for all mandatory SAP obligations.
        mandatory = [r['id'] for r in self.spec['requirements'] if r['type'] == 'mandatory']
        mandatory += [r['id'] for r in self.spec['simulation_requirements']]
        passed = {r.test_id for r in test_results if self._current_requirement_evidence(r)}
        complete = (bool(mandatory) and len(mandatory) == len(set(mandatory))
                    and set(mandatory).issubset(passed)
                    and all(self._current_requirement_evidence(r) for r in test_results if r.test_id in mandatory))
        gates.append(GateResult('GATE-COMPLETE', GateState.OPEN if complete else GateState.CLOSED,
                                sorted(set(mandatory) & passed), [], sorted(set(mandatory)-passed),
                                {'mandatory_count':len(mandatory)}))
        return gates

    def run_multiple_cycles(self, min_cycles: int = 10) -> List[Dict[str, Any]]:
        """Run multiple verification cycles"""
        all_cycles = []

        # Find the next available round number to avoid overwriting historical rounds
        existing_rounds = []
        rounds_dir = self.repo_root / "audit/rounds"
        if rounds_dir.exists():
            for d in rounds_dir.iterdir():
                if d.is_dir() and d.name.startswith("R"):
                    try:
                        round_num = int(d.name[1:])
                        existing_rounds.append(round_num)
                    except ValueError:
                        pass
        next_round = max(existing_rounds) + 1 if existing_rounds else 1
        print(f"[VERIFICATION CONTROLLER] Starting new cycles at round R{next_round:02d} (existing rounds: {sorted(existing_rounds)})")

        for i in range(1, min_cycles + 1):
            cycle_result = self.run_cycle(i)
            all_cycles.append(cycle_result)

            # Check if all gates open for two consecutive cycles
            if i >= 2:
                prev_open = all_cycles[-2].get("all_gates_open", False)
                curr_open = cycle_result.get("all_gates_open", False)
                if prev_open and curr_open:
                    print(f"\n*** TWO CONSECUTIVE SUCCESSFUL CYCLES ({i-1} and {i}) ***")
                    break

            # Save cycle manifest to next available round number
            round_num = next_round + i - 1
            manifest_path = self.repo_root / f"audit/rounds/R{round_num:02d}/manifest.json"
            manifest_path.parent.mkdir(parents=True, exist_ok=True)
            with open(manifest_path, 'w') as f:
                json.dump(cycle_result, f, indent=2)

        return all_cycles

def main():
    repo_root = Path(__file__).parent.parent

    # Get current commit SHA
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True
    )
    commit_sha = result.stdout.strip()

    print(f"Repository: {repo_root}")
    print(f"Commit: {commit_sha}")
    print(f"Branch: remediation/dual-study-audit-v4")

    # Create controller and run cycles
    controller = VerificationController(repo_root, commit_sha)
    cycles = controller.run_multiple_cycles(min_cycles=10)

    # Save final report
    report_path = repo_root / "audit/final_verification_report.json"
    with open(report_path, 'w') as f:
        json.dump({
            "commit_sha": commit_sha,
            "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            "cycles": cycles,
            "total_cycles": len(cycles),
            "final_disposition": "QUALIFIED" if all(c.get("all_gates_open", False) for c in cycles[-2:]) else "BLOCKED"
        }, f, indent=2)

    print(f"\nFinal report saved to: {report_path}")

    # Check final disposition
    final_disposition = "QUALIFIED" if all(c.get("all_gates_open", False) for c in cycles[-2:]) else "BLOCKED"
    print(f"\nFinal Disposition: {final_disposition}")

    if final_disposition == "BLOCKED":
        sys.exit(1)

if __name__ == "__main__":
    main()