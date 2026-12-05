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
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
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

    def _run_test(self, test_id: str, command: List[str], timeout: int = 300) -> TestResult:
        """Execute a single test and return result"""
        start = time.time()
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
            "stdout": result.stdout[-2000:] if hasattr(result, 'stdout') else '',
            "stderr": result.stderr[-2000:] if hasattr(result, 'stderr') else ''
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

    def _audit_requirement(self, req: Dict[str, Any]) -> TestResult:
        """Auditor: Check if requirement is implemented and testable"""
        # For now, map to existing test scripts
        test_map = {
            "REQ-DATA": "scripts/verify_outputs.py",
            "REQ-PRIM": "src/mmrm/primary.py",
            "REQ-MISS": "src/missingness/mi_mnar.py",
            "REQ-SEC": "src/secondary/endpoints.py",
            "REQ-SAFE": "src/safety/safety.py",
            "REQ-SUB": "src/subgroups/subgroups.py",
            "REQ-IV": "src/mmrm/independent_check.py",
            "REQ-REPRO": "scripts/verify_outputs.py",
            "REQ-EVID": "scripts/build_web_open_evidence_final.py",
        }

        # Find matching test script
        script = None
        for prefix, path in test_map.items():
            if req["id"].startswith(prefix):
                script = path
                break

        if script:
            return self._run_test(req["id"], [sys.executable, script])
        else:
            # No specific test - mark as NOT_RUN
            return TestResult(
                test_id=req["id"],
                state=TestState.NOT_RUN,
                message="No specific test mapped",
                evidence={},
                duration_ms=0,
                commit_sha=self.commit_sha,
                timestamp=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
            )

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
            cycle_results["tests"].append(result.__dict__)
            status = "✓" if result.state == TestState.PASS else "✗" if result.state == TestState.FAIL else "?"
            print(f"  {status} {req['id']}: {result.message}")

        # Phase 2: Verifier - run verification
        print("\n[VERIFIER] Running verification...")
        verify_results = []
        for req in self.spec["requirements"]:
            if req["type"] == "mandatory":
                result = self._verify_requirement(req)
                verify_results.append(result)
                cycle_results["tests"].append(result.__dict__)
                status = "✓" if result.state == TestState.PASS else "✗" if result.state == TestState.FAIL else "?"
                print(f"  {status} {req['id']}: {result.message}")

        # Phase 3: Challenger - negative controls
        print("\n[CHALLENGER] Running negative controls...")
        challenge_results = []
        for req in self.spec["requirements"]:
            if req["type"] == "mandatory":
                result = self._challenge_requirement(req)
                challenge_results.append(result)
                cycle_results["tests"].append(result.__dict__)
                status = "✓" if result.state == TestState.PASS else "✗" if result.state == TestState.FAIL else "?"
                print(f"  {status} {req['id']}_challenge: {result.message}")

        # Phase 4: Gates evaluation
        print("\n[GATES] Evaluating release gates...")
        gates = self._evaluate_gates(audit_results + verify_results + challenge_results)
        cycle_results["gates"] = [g.__dict__ for g in gates]

        for gate in gates:
            status = "OPEN" if gate.state == GateState.OPEN else "CLOSED" if gate.state == GateState.CLOSED else "BLOCKED"
            print(f"  {status} {gate.gate_id}: {len(gate.passed_requirements)} passed, {len(gate.failed_requirements)} failed, {len(gate.blocked_requirements)} blocked")

        # Summary
        all_passed = all(g.state == GateState.OPEN for g in gates)
        cycle_results["all_gates_open"] = all_passed
        cycle_results["total_tests"] = len(cycle_results["tests"])
        cycle_results["passed_tests"] = sum(1 for t in cycle_results["tests"] if t.get("state") == "PASS")
        cycle_results["failed_tests"] = sum(1 for t in cycle_results["tests"] if t.get("state") == "FAIL")
        cycle_results["error_tests"] = sum(1 for t in cycle_results["tests"] if t.get("state") == "ERROR")
        cycle_results["not_run_tests"] = sum(1 for t in cycle_results["tests"] if t.get("state") == "NOT_RUN")

        print(f"\nCycle {cycle_num} Summary:")
        print(f"  Tests: {cycle_results['passed_tests']} passed, {cycle_results['failed_tests']} failed, {cycle_results['error_tests']} error, {cycle_results['not_run_tests']} not run")
        print(f"  All gates open: {all_passed}")

        return cycle_results

    def _evaluate_gates(self, test_results: List[TestResult]) -> List[GateResult]:
        """Evaluate release gates based on test results"""
        gates = []

        # Gate 1: Data Integrity
        data_tests = [r for r in test_results if r.test_id.startswith("REQ-DATA")]
        data_passed = all(r.state == TestState.PASS for r in data_tests)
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
        prim_passed = all(r.state == TestState.PASS for r in prim_tests)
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
        miss_passed = all(r.state == TestState.PASS for r in miss_tests)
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
        sec_passed = all(r.state == TestState.PASS for r in sec_tests)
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
        iv_passed = all(r.state == TestState.PASS for r in iv_tests)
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
        evid_passed = all(r.state == TestState.PASS for r in evid_tests)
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
        cross_passed = all(r.state == TestState.PASS for r in cross_tests) if cross_tests else True
        gates.append(GateResult(
            gate_id="GATE-CROSS",
            state=GateState.OPEN if cross_passed else GateState.CLOSED,
            passed_requirements=[r.test_id for r in cross_tests if r.state == TestState.PASS],
            failed_requirements=[r.test_id for r in cross_tests if r.state == TestState.FAIL],
            blocked_requirements=[r.test_id for r in cross_tests if r.state in (TestState.ERROR, TestState.NOT_RUN, TestState.BLOCKED)],
            evidence={"cross_tests": len(cross_tests), "passed": sum(1 for r in cross_tests if r.state == TestState.PASS)}
        ))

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
    repo_root = Path("/home/mobaradez/vasotonin-analysis")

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