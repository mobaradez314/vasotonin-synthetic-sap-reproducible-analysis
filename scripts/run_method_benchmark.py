#!/usr/bin/env python3
"""
Method-specific worker limit benchmark for VASOTONIN simulation.
Tests MMRM and MI separately to determine optimal worker counts per method.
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

from scripts.simulation_validation_full import ScenarioConfig, run_full_simulation
import psutil


def run_method_benchmark(
    method: str,
    n_workers: int,
    n_replicates: int,
    output_dir: Path,
    log_file
) -> Dict[str, Any]:
    """Run benchmark for a specific method and worker count."""
    
    if method == 'MMRM':
        scenario = ScenarioConfig(f'bench_{method.lower()}_w{n_workers}', n_replicates, 900000, 0.0, 'MAR', analysis_method='MMRM')
    else:
        scenario = ScenarioConfig(f'bench_{method.lower()}_w{n_workers}', n_replicates, 910000, 0.0, 'MAR', analysis_method='MAR_MI', n_imputations=100)
    
    bench_output = output_dir / f"{method.lower()}_w{n_workers}"
    bench_output.mkdir(parents=True, exist_ok=True)
    
    log_file.write(f"\n  {method} @ {n_workers} workers: {n_replicates} replicates\n")
    log_file.flush()
    
    process = psutil.Process()
    mem_before = process.memory_info().rss / 1024 / 1024
    
    start_time = time.time()
    
    summary = run_full_simulation(
        scenarios=[scenario],
        output_dir=bench_output,
        use_stochastic_mar=True,
        resume=False,
        max_workers=n_workers
    )
    
    elapsed = time.time() - start_time
    mem_after = process.memory_info().rss / 1024 / 1024
    try:
        mem_peak_children = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
    except:
        mem_peak_children = 0
    mem_peak = max(mem_after - mem_before, mem_peak_children)
    
    perf = summary['performance'].get(scenario.name, {})
    converged = perf.get('n_converged', 0)
    throughput = converged / elapsed if elapsed > 0 else 0
    
    result = {
        'method': method,
        'workers': n_workers,
        'replicates': n_replicates,
        'elapsed_seconds': elapsed,
        'converged': converged,
        'convergence_rate': converged / n_replicates if n_replicates > 0 else 0,
        'throughput_reps_per_sec': throughput,
        'memory_peak_mb': mem_peak,
        'bias': perf.get('bias'),
        'coverage': perf.get('coverage'),
        'rejection_rate': perf.get('rejection_rate')
    }
    
    log_file.write(f"    -> {elapsed:.1f}s, {converged}/{n_replicates} converged, {throughput:.3f} reps/sec, peak_mem={mem_peak:.1f}MB\n")
    log_file.flush()
    
    return result


def main():
    output_dir = Path(__file__).parent.parent / "results" / "method_specific_benchmark"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    log_path = output_dir / "method_benchmark_log.txt"
    results_path = output_dir / "method_benchmark_results.json"
    
    # Test configurations
    methods = ['MMRM', 'MAR_MI']
    worker_counts = [1, 2, 4, 6, 8, 10, 12]
    n_replicates = {'MMRM': 5, 'MAR_MI': 5}  # 5 each for reasonable test time
    
    with open(log_path, 'w') as log_file:
        log_file.write("VASOTONIN METHOD-SPECIFIC WORKER LIMIT BENCHMARK\n")
        log_file.write(f"Started: {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}\n")
        log_file.write(f"Methods: {methods}\n")
        log_file.write(f"Worker counts: {worker_counts}\n")
        log_file.write(f"MI imputations: 100 (production)\n")
        log_file.flush()
        
        all_results = {
            'timestamp_utc': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'methods': methods,
            'worker_counts': worker_counts,
            'replicates': n_replicates,
            'results': {}
        }
        
        for method in methods:
            all_results['results'][method] = {}
            baseline_time = None
            
            for n_workers in worker_counts:
                try:
                    result = run_method_benchmark(method, n_workers, n_replicates[method], output_dir, log_file)
                    all_results['results'][method][n_workers] = result
                    
                    if baseline_time is None:
                        baseline_time = result['elapsed_seconds']
                    
                    # Stop if convergence drops below 80%
                    if result['convergence_rate'] < 0.8:
                        log_file.write(f"\n  WARNING: {method} convergence {result['convergence_rate']:.0%} below 80%. Stopping.\n")
                        log_file.flush()
                        break
                        
                except Exception as e:
                    log_file.write(f"\n  ERROR {method} @ {n_workers} workers: {e}\n")
                    log_file.flush()
                    all_results['results'][method][n_workers] = {'error': str(e)}
                    break
            
            # Calculate speedup and efficiency
            if baseline_time:
                for n_workers in worker_counts:
                    if n_workers in all_results['results'][method] and 'elapsed_seconds' in all_results['results'][method][n_workers]:
                        t = all_results['results'][method][n_workers]['elapsed_seconds']
                        speedup = baseline_time / t if t > 0 else 0
                        efficiency = speedup / n_workers if n_workers > 0 else 0
                        all_results['results'][method][n_workers]['speedup_vs_1'] = speedup
                        all_results['results'][method][n_workers]['parallel_efficiency'] = efficiency
        
        # Save results
        with open(results_path, 'w') as f:
            json.dump(all_results, f, indent=2, default=str)
        
        log_file.write(f"\n{'='*70}\n")
        log_file.write("METHOD-SPECIFIC BENCHMARK COMPLETE\n")
        log_file.write(f"{'='*70}\n")
        log_file.write(f"Results saved to: {results_path}\n")
        log_file.flush()
    
    print(f"Method-specific benchmark complete. Results: {results_path}")
    return all_results


if __name__ == '__main__':
    main()