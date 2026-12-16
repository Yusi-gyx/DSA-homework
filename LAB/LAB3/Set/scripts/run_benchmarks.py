#!/usr/bin/env python3
"""
Automated data generation, correctness cross-checking, multi-run benchmarking,
and result aggregation script for CST LAB3-2 Set.
"""

import argparse
import csv
import json
import os
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build"
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"

BENCH_BIN = BUILD_DIR / "set_bench"
COUNT_BIN = BUILD_DIR / "set_count"
GEN_BIN = BUILD_DIR / "gen_data"

IMPLS = ["avl", "rb", "splay", "skiplist", "stl"]
IMPL_LABELS = {
    "avl": "AVL Tree",
    "rb": "Red-Black Tree",
    "splay": "Splay Tree",
    "skiplist": "Skip List",
    "stl": "std::set (STL)",
}

# Dataset specifications for Tasks 3-1, 3-2, 3-3, 3-4
TASK_3_1_CASES = [
    {
        "name": "random_small",
        "label": "Small (N0=50k, M=200k)",
        "mode": "random",
        "init": 50000,
        "ops": 200000,
        "read_ratio": 1.0 / 3.0,
        "seed": 1001,
        "warmup_ops": 0,
    },
    {
        "name": "random_medium",
        "label": "Medium (N0=200k, M=600k)",
        "mode": "random",
        "init": 200000,
        "ops": 600000,
        "read_ratio": 1.0 / 3.0,
        "seed": 1002,
        "warmup_ops": 0,
    },
    {
        "name": "random_large",
        "label": "Large (N0=500k, M=1.5M)",
        "mode": "random",
        "init": 500000,
        "ops": 1500000,
        "read_ratio": 1.0 / 3.0,
        "seed": 1003,
        "warmup_ops": 0,
    },
]

TASK_3_3_RATIOS = [0.00, 0.20, 0.50, 0.80, 0.95, 1.00]
TASK_3_3_CASES = [
    {
        "name": f"rw_r{int(round(r * 100)):03d}",
        "label": f"Read {int(round(r * 100))}% / Write {int(round((1 - r) * 100))}%",
        "mode": "rw_ratio",
        "init": 200000,
        "ops": 1000000,
        "read_ratio": r,
        "seed": 2026,
        "warmup_ops": 200000,
    }
    for r in TASK_3_3_RATIOS
]

TASK_3_4_ALPHAS = [0.0, 0.6, 0.9, 1.1, 1.3, 1.6, 2.0]
TASK_3_4_CASES = [
    {
        "name": f"zipf_a{str(a).replace('.', '_')}",
        "label": f"Zipf alpha={a:.1f}",
        "mode": "locality",
        "init": 200000,
        "ops": 1000000,
        "alpha": a,
        "seed": 3030,
        "warmup_ops": 200000,
    }
    for a in TASK_3_4_ALPHAS
]


def run_cmd(cmd, timeout=120):
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
        check=True,
    )
    return proc.stdout, proc.stderr


def generate_dataset(spec, force=False):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_path = DATA_DIR / f"{spec['name']}.in"
    if out_path.exists() and not force:
        return out_path, ""

    cmd = [
        str(GEN_BIN),
        "--mode", spec["mode"],
        "--init", str(spec["init"]),
        "--ops", str(spec["ops"]),
        "--seed", str(spec["seed"]),
        "--output", str(out_path),
    ]
    if "read_ratio" in spec:
        cmd.extend(["--read-ratio", f"{spec['read_ratio']:.10f}"])
    if "alpha" in spec:
        cmd.extend(["--alpha", f"{spec['alpha']:.4f}"])

    print(f"[GEN] {spec['name']} -> {out_path.name} ...", flush=True)
    _, stderr = run_cmd(cmd)
    if stderr.strip():
        print(f"      {stderr.strip()}", flush=True)
    return out_path, stderr.strip()


def run_single_benchmark(binary, impl, input_path, warmup_ops, timeout=60):
    cmd = [
        str(binary),
        "--impl", impl,
        "--input", str(input_path),
        "--bench",
        "--warmup-ops", str(warmup_ops),
    ]
    stdout, _ = run_cmd(cmd, timeout=timeout)
    return json.loads(stdout.strip())


def benchmark_case(spec, runs=5, force_gen=False):
    input_path, gen_note = generate_dataset(spec, force=force_gen)
    warmup = spec["warmup_ops"]
    case_results = {
        "spec": spec,
        "gen_note": gen_note,
        "impls": {},
    }

    expected_checksum = None

    for impl in IMPLS:
        # 1. Pure timing runs (zero visit-counter overhead)
        times = []
        checksum = None
        query_count = 0
        measured_ops = 0
        for r in range(runs):
            res = run_single_benchmark(BENCH_BIN, impl, input_path, warmup)
            times.append(res["elapsed_ms"])
            if checksum is None:
                checksum = res["checksum"]
                query_count = res["query_count"]
                measured_ops = res["measured_ops"]
            elif res["checksum"] != checksum:
                raise RuntimeError(
                    f"Non-deterministic checksum for {impl} on {spec['name']}: {checksum} vs {res['checksum']}"
                )

        if expected_checksum is None:
            expected_checksum = checksum
        elif checksum != expected_checksum:
            raise RuntimeError(
                f"Checksum mismatch for {impl} on {spec['name']}: got {checksum}, expected {expected_checksum}"
            )

        # 2. Exact node-visit run (deterministic count using set_count binary)
        cnt_res = run_single_benchmark(COUNT_BIN, impl, input_path, warmup)
        if cnt_res["checksum"] != expected_checksum:
            raise RuntimeError(
                f"Count binary checksum mismatch for {impl} on {spec['name']}"
            )

        mean_ms = statistics.mean(times)
        median_ms = statistics.median(times)
        std_ms = statistics.stdev(times) if len(times) > 1 else 0.0
        min_ms = min(times)
        max_ms = max(times)

        case_results["impls"][impl] = {
            "runs_ms": times,
            "mean_ms": round(mean_ms, 3),
            "median_ms": round(median_ms, 3),
            "std_ms": round(std_ms, 3),
            "min_ms": round(min_ms, 3),
            "max_ms": round(max_ms, 3),
            "checksum": checksum,
            "query_count": query_count,
            "measured_ops": measured_ops,
            "locate_visits": cnt_res["locate_visits"],
            "rebalance_visits": cnt_res["rebalance_visits"],
            "total_visits": cnt_res["total_visits"],
            "avg_locate_per_op": round(cnt_res["locate_visits"] / measured_ops, 3) if measured_ops else 0.0,
            "avg_rebalance_per_op": round(cnt_res["rebalance_visits"] / measured_ops, 3) if measured_ops else 0.0,
            "avg_total_per_op": round(cnt_res["total_visits"] / measured_ops, 3) if measured_ops else 0.0,
            "ns_per_visit": round((mean_ms * 1e6) / cnt_res["total_visits"], 2) if cnt_res["total_visits"] > 0 else None,
        }

        print(
            f"  [{spec['name']:15s}] {impl:8s} | mean={mean_ms:7.2f} ms (med={median_ms:7.2f}, std={std_ms:5.2f}) "
            f"| visits={cnt_res['total_visits']:11d} (loc={cnt_res['locate_visits']:10d}, reb={cnt_res['rebalance_visits']:10d})",
            flush=True,
        )

    return case_results


def export_csvs(all_results):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Task 3-1 & 3-2 CSV
    if "task3_1" in all_results:
        with open(RESULTS_DIR / "task3_1_random.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "case", "label", "impl", "measured_ops", "mean_ms", "median_ms", "std_ms", "min_ms", "max_ms",
                "locate_visits", "rebalance_visits", "total_visits", "avg_total_per_op", "ns_per_visit", "checksum"
            ])
            for c in all_results["task3_1"]:
                for impl in IMPLS:
                    d = c["impls"][impl]
                    writer.writerow([
                        c["spec"]["name"], c["spec"]["label"], impl, d["measured_ops"],
                        d["mean_ms"], d["median_ms"], d["std_ms"], d["min_ms"], d["max_ms"],
                        d["locate_visits"], d["rebalance_visits"], d["total_visits"],
                        d["avg_total_per_op"], d["ns_per_visit"] if d["ns_per_visit"] is not None else "",
                        d["checksum"],
                    ])

    # Task 3-3 CSV
    if "task3_3" in all_results:
        with open(RESULTS_DIR / "task3_3_rw_ratio.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "case", "read_ratio", "impl", "measured_ops", "mean_ms", "median_ms", "std_ms",
                "locate_visits", "rebalance_visits", "total_visits", "avg_total_per_op", "checksum"
            ])
            for c in all_results["task3_3"]:
                for impl in IMPLS:
                    d = c["impls"][impl]
                    writer.writerow([
                        c["spec"]["name"], c["spec"]["read_ratio"], impl, d["measured_ops"],
                        d["mean_ms"], d["median_ms"], d["std_ms"],
                        d["locate_visits"], d["rebalance_visits"], d["total_visits"],
                        d["avg_total_per_op"], d["checksum"],
                    ])

    # Task 3-4 CSV
    if "task3_4" in all_results:
        with open(RESULTS_DIR / "task3_4_locality.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "case", "alpha", "impl", "measured_ops", "mean_ms", "median_ms", "std_ms",
                "locate_visits", "rebalance_visits", "total_visits", "avg_total_per_op", "checksum"
            ])
            for c in all_results["task3_4"]:
                for impl in IMPLS:
                    d = c["impls"][impl]
                    writer.writerow([
                        c["spec"]["name"], c["spec"]["alpha"], impl, d["measured_ops"],
                        d["mean_ms"], d["median_ms"], d["std_ms"],
                        d["locate_visits"], d["rebalance_visits"], d["total_visits"],
                        d["avg_total_per_op"], d["checksum"],
                    ])


def main():
    parser = argparse.ArgumentParser(description="Run CST LAB3-2 Set benchmarks")
    parser.add_argument("--tasks", nargs="+", default=["3_1", "3_3", "3_4"],
                        choices=["3_1", "3_3", "3_4"], help="Which benchmark groups to run")
    parser.add_argument("--runs", type=int, default=5, help="Timing repetitions per (impl, case)")
    parser.add_argument("--force-gen", action="store_true", help="Regenerate datasets even if present")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    results_json_path = RESULTS_DIR / "benchmark_results.json"
    if results_json_path.exists():
        with open(results_json_path) as f:
            all_results = json.load(f)
    else:
        all_results = {}

    if "3_1" in args.tasks:
        print("\n=== Running Task 3-1 & 3-2: Random Workload Benchmarks ===", flush=True)
        all_results["task3_1"] = [
            benchmark_case(spec, runs=args.runs, force_gen=args.force_gen)
            for spec in TASK_3_1_CASES
        ]

    if "3_3" in args.tasks:
        print("\n=== Running Task 3-3: Read/Write Ratio Benchmarks ===", flush=True)
        all_results["task3_3"] = [
            benchmark_case(spec, runs=args.runs, force_gen=args.force_gen)
            for spec in TASK_3_3_CASES
        ]

    if "3_4" in args.tasks:
        print("\n=== Running Task 3-4: Zipfian Locality Benchmarks ===", flush=True)
        all_results["task3_4"] = [
            benchmark_case(spec, runs=args.runs, force_gen=args.force_gen)
            for spec in TASK_3_4_CASES
        ]

    with open(results_json_path, "w") as f:
        json.dump(all_results, f, indent=2)
    export_csvs(all_results)
    print(f"\n[DONE] Saved JSON & CSV results to {RESULTS_DIR}", flush=True)


if __name__ == "__main__":
    main()
