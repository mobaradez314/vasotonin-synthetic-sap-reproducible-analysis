#!/usr/bin/env python3
"""
Production-equivalent parallel scaling benchmark for VASOTONIN simulation.
Tests MMRM and MI workloads with m=100 imputations, full-file logging.
"""

import sys
import os
import json
import time
import resource
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any

# Set thread limits BEFORE any numpy/scipy import
def set_thread_limits(n_threads: int = 1) -> None:
    os.environ['OMP_NUM_THREADS'] = str(n_threads)
    os.environ['OPENBLAS_NUM_THREADS'] = str(n_threads)
    os.environ['MKL_NUM_THREADS'] = str(n_threads)
    os.environ['NUMEXPR_NUM_THREADS'] = str(n_threads)
    os.environ['VECLIB_MAXIMUM_THREADS'] = str(n_threads)
    try:
        import mkl
        mkl.set_num_threads(n_threads)
    except ImportError:
        pass

set_thread_limits(1)

# Add repo to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Now import simulation functions
from scripts.simulation_validation_full import (
    ScenarioConfig, run_full_simulation, compute_performance_measures, 
    ReplicateStore, _run_single_replicate
)

import psutil


def run_benchmark_for_workers(
    n_workers: int,
    scenarios: List[ScenarioConfig],
    output_dir: Path,
    log_file
) -> Dict[str, Any]:
    """Run benchmark for a specific worker count with detailed logging."""
    
    bench_output = output_dir / f"workers_{n_workers}"
    bench_output.mkdir(parents=True, exist_ok=True)
    
    log_file.write(f"\n{'='*70}\n")
    log_file.write(f"BENCHMARK: {n_workers} worker(s)\n")
    log_file.write(f"{'='*70}\n")
    log_file.write(f"Scenarios: {[s.name for s in scenarios]}\n")
    log_file.write(f"Replicates: {[s.n_replicates for s in scenarios]}\n")
    log_file.write(f"Output: {bench_output}\n")
    log_file.write(f"Started: {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}\n")
    log_file.flush()
    
    process = psutil.Process()
    mem_before = process.memory_info().rss / 1024 / 1024  # MB
    
    start_time = time.time()
    
    # Run benchmark
    summary = run_full_simulation(
        scenarios=scenarios,
        output_dir=bench_output,
        use_stochastic_mar=True,
        resume=False,
        max_workers=n_workers
    )
    
    elapsed = time.time() - start_time
    
    # Measure memory
    mem_after = process.memory_info().rss / 1024 / 1024  # MB
    try:
        mem_peak_children = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024  # MB on Linux
    except:
        mem_peak_children = 0
    mem_peak = max(mem_after - mem_before, mem_peak_children)
    
    # Collect results
    total_reps = sum(s.n_replicates for s in scenarios)
    total_converged = sum(p['n_converged'] for p in summary['performance'].values())
    throughput = total_converged / elapsed if elapsed > 0 else 0
    
    # Per-scenario breakdown
    scenario_results = {}
    for s in scenarios:
        perf = summary['performance'].get(s.name, {})
        scenario_results[s.name] = {
            'analysis_method': s.analysis_method,
            'replicates': s.n_replicates,
            'converged': perf.get('n_converged', 0),
            'convergence_rate': perf.get('convergence_rate', 0),
            'bias': perf.get('bias', None),
            'coverage': perf.get('coverage', None),
            'rejection_rate': perf.get('rejection_rate', None),
            'elapsed_seconds': elapsed
        }
    
    result = {
        'workers': n_workers,
        'elapsed_seconds': elapsed,
        'total_replicates': total_reps,
        'total_converged': total_converged,
        'convergence_rate': total_converged / total_reps if total_reps > 0 else 0,
        'throughput_reps_per_sec': throughput,
        'memory_before_mb': mem_before,
        'memory_after_mb': mem_after,
        'memory_peak_mb': mem_peak,
        'cpu_percent': psutil.cpu_percent(interval=0.1),
        'scenario_results': scenario_results,
        'timestamp_utc': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    }
    
    log_file.write(f"  Completed in {elapsed:.1f}s\n")
    log_file.write(f"  Total converged: {total_converged}/{total_reps}\n")
    log_file.write(f"  Throughput: {throughput:.3f} reps/sec\n")
    log_file.write(f"  Peak memory: {mem_peak:.1f} MB\n")
    log_file.write(f"  CPU: {result['cpu_percent']:.1f}%\n")
    for name, sr in scenario_results.items():
        log_file.write(f"    {name} ({sr['analysis_method']}): {sr['converged']}/{sr['replicates']} converged\n")
    log_file.flush()
    
    return result


def main():
    # Production-equivalent benchmark scenarios
    # MMRM: 5 reps, MI m=100: 3 reps (to keep test time reasonable but representative)
    test_scenarios = [
        ScenarioConfig('bench_mmar_mmr_prod', 5, 900000, 0.0, 'MAR', analysis_method='MMRM'),
        ScenarioConfig('bench_mmar_mi_prod', 3, 910000, 0.0, 'MAR', analysis_method='MAR_MI', n_imputations=100),
    ]
    
    output_dir = Path(__file__).parent.parent / "results" / "production_benchmark"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    log_path = output_dir / "benchmark_log.txt"
    results_path = output_dir / "production_benchmark_results.json"
    
    worker_counts = [1, 2, 4, 6, 8]  # Test up to 8, stop if unstable
    
    with open(log_path, 'w') as log_file:
        log_file.write("VASOTONIN PRODUCTION-EQUIVALENT PARALLEL BENCHMARK\n")
        log_file.write(f"Started: {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}\n")
        log_file.write(f"Scenarios: {[s.name for s in test_scenarios]}\n")
        log_file.write(f"Worker counts: {worker_counts}\n")
        log_file.write(f"MI imputations: 100 (production)\n")
        log_file.write(f"MMRM replicates: 5, MI replicates: 3\n")
        log_file.flush()
        
        benchmark_results = {
            'timestamp_utc': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'worker_counts': worker_counts,
            'scenarios': [asdict(s) for s in test_scenarios],
            'results': {}
        }
        
        baseline_time = None
        
        for n_workers in worker_counts:
            try:
                result = run_benchmark_for_workers(n_workers, test_scenarios, output_dir, log_file)
                benchmark_results['results'][n_workers] = result
                
                if baseline_time is None:
                    baseline_time = result['elapsed_seconds']
                
                # Check stability - stop if MI convergence drops below 80%
                mi_converged = result['scenario_results'].get('bench_mmar_mi_prod', {}).get('convergence_rate', 0)
                if mi_converged < 0.8:
                    log_file.write(f"\n  WARNING: MI convergence rate {mi_converged:.0%} below 80% threshold. Stopping benchmark.\n")
                    log_file.flush()
                    break
                    
            except Exception as e:
                log_file.write(f"\n  ERROR at {n_workers} workers: {e}\n")
                log_file.flush()
                benchmark_results['results'][n_workers] = {
                    'workers': n_workers,
                    'error': str(e),
                    'timestamp_utc': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
                }
                break
        
        # Calculate speedup and efficiency
        if baseline_time:
            for n_workers in worker_counts:
                if n_workers in benchmark_results['results'] and 'elapsed_seconds' in benchmark_results['results'][n_workers]:
                    t = benchmark_results['results'][n_workers]['elapsed_seconds']
                    speedup = baseline_time / t if t > 0 else 0
                    efficiency = speedup / n_workers if n_workers > 0 else 0
                    benchmark_results['results'][n_workers]['speedup_vs_1'] = speedup
                    benchmark_results['results'][n_workers]['parallel_efficiency'] = efficiency
        
        # Save results
        with open(results_path, 'w') as f:
            json.dump(benchmark_results, f, indent=2, default=str)
        
        log_file.write(f"\n{'='*70}\n")
        log_file.write("BENCHMARK COMPLETE\n")
        log_file.write(f"{'='*70}\n")
        log_file.write(f"Results saved to: {results_path}\n")
        log_file.write(f"Log saved to: {log_path}\n")
        log_file.flush()
    
    print(f"Benchmark complete. Results: {results_path}")
    return benchmark_results


if __name__ == '__main__':
    main()