#!/usr/bin/env python3
"""
Automated build, verification, benchmark, and diagnostics script
for HashFun (Task 1, Task 2-1, and Task 2-2).
"""

import argparse
import csv
import math
import os
import re
import statistics
import subprocess
import sys
import time
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


FRAMEWORK_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATASET = os.path.join(FRAMEWORK_DIR, "..", "dataset", "poj.txt")
MAIN_BIN = os.path.join(FRAMEWORK_DIR, "main")
GENERATOR_PY = os.path.join(FRAMEWORK_DIR, "generator.py")
DATA_DIR = os.path.join(FRAMEWORK_DIR, "data")
RESULTS_DIR = os.path.join(FRAMEWORK_DIR, "results")
TABLE_SIZE_DEFAULT = 499883
TABLE_SIZE_TASK2_2 = 50023  # 12505 * 4 + 3 (prime of form 4k + 3)


@dataclass
class TestCaseSpec:
    name: str
    num_insert: int
    num_query: int
    hit_ratio: float = 0.5
    op_order: str = "sequential"
    insert_dist: str = "random"
    query_dist: str = "uniform"
    zipf_alpha: float = 1.2
    str_repeat: int = 1
    str_prefix_len: int = 0
    seed: int = 42
    table_size: int = TABLE_SIZE_DEFAULT


def build_project() -> None:
    print("[Build] Running make...")
    subprocess.run(["make"], cwd=FRAMEWORK_DIR, check=True)


def run_once(
    hash_name: str,
    collision_name: str,
    table_size: int,
    input_path: str,
    expected_output_path: Optional[str] = None,
    overflow_ratio: float = 0.4,
) -> Tuple[float, float, int, int, int, bool]:
    """Run ./main once. Returns (internal_ms, wall_ms, ins_probes, qry_probes, total_probes, verified)."""
    cmd = [
        MAIN_BIN,
        "--hash",
        hash_name,
        "--collision",
        collision_name,
        "--size",
        str(table_size),
        "--overflow-ratio",
        str(overflow_ratio),
        "--timing",
        "--probes",
    ]
    with open(input_path, "rb") as fin:
        t0 = time.perf_counter()
        proc = subprocess.run(
            cmd,
            stdin=fin,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
        wall_ms = (time.perf_counter() - t0) * 1000.0

    stderr_text = proc.stderr.decode("utf-8", errors="replace")
    m_time = re.search(r"ELAPSED_MS=([0-9.]+)", stderr_text)
    internal_ms = float(m_time.group(1)) if m_time else wall_ms
    m_ins = re.search(r"INSERT_PROBES=(\d+)", stderr_text)
    m_qry = re.search(r"QUERY_PROBES=(\d+)", stderr_text)
    m_tot = re.search(r"TOTAL_PROBES=(\d+)", stderr_text)
    ins_probes = int(m_ins.group(1)) if m_ins else 0
    qry_probes = int(m_qry.group(1)) if m_qry else 0
    tot_probes = int(m_tot.group(1)) if m_tot else (ins_probes + qry_probes)

    verified = True
    if expected_output_path is not None:
        with open(expected_output_path, "rb") as fans:
            expected_bytes = fans.read()
        actual_lines = proc.stdout.decode("utf-8").strip().splitlines()
        expected_lines = expected_bytes.decode("utf-8").strip().splitlines()
        verified = actual_lines == expected_lines
        if not verified:
            raise AssertionError(
                f"Output mismatch for hash={hash_name}, collision={collision_name} on {input_path}: "
                f"got {len(actual_lines)} lines, expected {len(expected_lines)} lines"
            )

    return internal_ms, wall_ms, ins_probes, qry_probes, tot_probes, verified


def verify_sample() -> None:
    sample_in = os.path.join(FRAMEWORK_DIR, "1.in")
    sample_out = os.path.join(FRAMEWORK_DIR, "1.out")
    if not (os.path.exists(sample_in) and os.path.exists(sample_out)):
        return
    print("[Verify] Checking sample 1.in / 1.out for all hash & collision strategies...")
    for h in ("naive", "bad", "good"):
        run_once(h, "linear", TABLE_SIZE_DEFAULT, sample_in, sample_out)
    for c in ("linear", "quad", "overflow"):
        run_once("good", c, TABLE_SIZE_DEFAULT, sample_in, sample_out)
    print("[Verify] All strategies passed 1.in / 1.out!")


def generate_case(spec: TestCaseSpec, dataset_path: str) -> Tuple[str, str]:
    os.makedirs(DATA_DIR, exist_ok=True)
    in_path = os.path.join(DATA_DIR, f"{spec.name}.in")
    ans_path = os.path.join(DATA_DIR, f"{spec.name}.ans")
    cmd = [
        sys.executable,
        GENERATOR_PY,
        "--dataset",
        dataset_path,
        "-o",
        in_path,
        "-a",
        ans_path,
        "-n",
        str(spec.num_insert),
        "-q",
        str(spec.num_query),
        "--hit-ratio",
        str(spec.hit_ratio),
        "--op-order",
        spec.op_order,
        "--insert-dist",
        spec.insert_dist,
        "--query-dist",
        spec.query_dist,
        "--zipf-alpha",
        str(spec.zipf_alpha),
        "--str-repeat",
        str(spec.str_repeat),
        "--str-prefix-len",
        str(spec.str_prefix_len),
        "--seed",
        str(spec.seed),
    ]
    subprocess.run(cmd, check=True)
    return in_path, ans_path


# Mirror C++ hash implementations in Python for bucket distribution diagnostics
def py_bad_hash(s: str, n: int) -> int:
    return sum(s.encode("utf-8")) % n


def py_good_hash(s: str, n: int) -> int:
    h = 0
    for b in s.encode("utf-8"):
        h = (h * 131 + b) % n
    return h


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def overflow_base_size(table_size: int, ratio: float) -> int:
    target = max(2, min(table_size - 1, int(table_size * ratio)))
    while target > 2 and not is_prime(target):
        target -= 1
    return target


def analyze_hash_distribution(input_path: str, table_size: int) -> Dict[str, Dict[str, float]]:
    """Compute bucket distribution & single-char sensitivity metrics on inserted keys."""
    keys: List[str] = []
    with open(input_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("0 "):
                parts = line.split()
                if len(parts) >= 2:
                    keys.append(parts[1])

    m = len(keys)
    stats: Dict[str, Dict[str, float]] = {}

    for name, fn in (("bad", py_bad_hash), ("good", py_good_hash)):
        hashes = [fn(k, table_size) for k in keys]
        counts = Counter(hashes)
        non_empty = len(counts)
        max_bucket = max(counts.values()) if counts else 0
        min_h = min(hashes) if hashes else 0
        max_h = max(hashes) if hashes else 0
        mean_all = m / table_size
        sum_sq = sum((c - mean_all) ** 2 for c in counts.values()) + (
            table_size - non_empty
        ) * (mean_all ** 2)
        std_all = math.sqrt(sum_sq / table_size)
        chi2_norm = sum_sq / (mean_all * table_size) if mean_all > 0 else 0.0
        collision_rate = (m - non_empty) / m if m > 0 else 0.0

        sample_keys = keys[: min(2000, m)]
        changed = 0
        total_mut = 0
        for k in sample_keys:
            orig_h = fn(k, table_size)
            for idx, ch in enumerate(k):
                alt_ch = chr(ord(ch) + 1) if ord(ch) < 126 else chr(ord(ch) - 1)
                mut_k = k[:idx] + alt_ch + k[idx + 1 :]
                total_mut += 1
                if fn(mut_k, table_size) != orig_h:
                    changed += 1
        sensitivity = changed / total_mut if total_mut > 0 else 0.0

        stats[name] = {
            "num_keys": m,
            "table_size": table_size,
            "min_hash": min_h,
            "max_hash": max_h,
            "non_empty_buckets": non_empty,
            "bucket_coverage_pct": non_empty / table_size * 100.0,
            "max_bucket_size": max_bucket,
            "collision_rate_pct": collision_rate * 100.0,
            "bucket_std": std_all,
            "chi2_per_df": chi2_norm,
            "single_char_change_pct": sensitivity * 100.0,
        }
    return stats


def simulate_probe_stats(
    input_path: str, table_size: int, overflow_ratio: float
) -> Dict[str, Dict[str, float]]:
    """Compute exact average probe count per insert and per query for all 3 collision strategies."""
    ops: List[Tuple[int, str]] = []
    with open(input_path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if not parts:
                continue
            t = int(parts[0])
            if t == 2:
                break
            ops.append((t, parts[1]))

    results: Dict[str, Dict[str, float]] = {}
    base_sz = overflow_base_size(table_size, overflow_ratio)

    for col in ("linear", "quad", "overflow"):
        table: List[Optional[str]] = [None] * table_size
        h_range = base_sz if col == "overflow" else table_size
        ins_cnt = 0
        ins_probes = 0
        qry_cnt = 0
        qry_probes = 0
        overflow_used = 0
        # For fast overflow simulation of insert/query without changing probe counts:
        # overflow entries occupy [base_sz, base_sz + overflow_used - 1].
        overflow_index: Dict[str, int] = {}

        for t, key in ops:
            first = py_good_hash(key, h_range)
            if col == "overflow":
                if t == 0:
                    ins_cnt += 1
                    if table[first] is None:
                        table[first] = key
                        ins_probes += 1
                    else:
                        # Linearly probes base_sz .. base_sz + overflow_used
                        pos = base_sz + overflow_used
                        ins_probes += 1 + overflow_used + 1
                        table[pos] = key
                        overflow_index[key] = overflow_used
                        overflow_used += 1
                else:
                    qry_cnt += 1
                    if table[first] is None or table[first] == key:
                        qry_probes += 1
                    else:
                        idx = overflow_index.get(key)
                        if idx is not None:
                            qry_probes += 1 + idx + 1
                        else:
                            # Scans entire overflow area plus trailing NULL check
                            qry_probes += 1 + overflow_used + 1
            else:
                pos = first
                probes = 1
                step = 1
                positive = True
                if t == 0:
                    ins_cnt += 1
                    while table[pos] is not None:
                        if col == "linear":
                            pos = (pos + 1) % table_size
                        else:
                            off = (step * step) % table_size
                            if positive:
                                pos = (first + off) % table_size
                                positive = False
                            else:
                                pos = (first - off + table_size) % table_size
                                positive = True
                                step += 1
                        probes += 1
                    table[pos] = key
                    ins_probes += probes
                else:
                    qry_cnt += 1
                    while table[pos] is not None and table[pos] != key:
                        if col == "linear":
                            pos = (pos + 1) % table_size
                        else:
                            off = (step * step) % table_size
                            if positive:
                                pos = (first + off) % table_size
                                positive = False
                            else:
                                pos = (first - off + table_size) % table_size
                                positive = True
                                step += 1
                        probes += 1
                    qry_probes += probes

        results[col] = {
            "avg_ins_probes": ins_probes / ins_cnt if ins_cnt else 0.0,
            "avg_qry_probes": qry_probes / qry_cnt if qry_cnt else 0.0,
            "overflow_used": overflow_used,
        }
    return results


def default_task2_1_suite(table_size: int) -> List[TestCaseSpec]:
    return [
        TestCaseSpec("scale_10k", num_insert=10000, num_query=10000, hit_ratio=0.5, table_size=table_size),
        TestCaseSpec("scale_20k", num_insert=20000, num_query=20000, hit_ratio=0.5, table_size=table_size),
        TestCaseSpec("scale_30k", num_insert=30000, num_query=30000, hit_ratio=0.5, table_size=table_size),
        TestCaseSpec("scale_50k", num_insert=50000, num_query=50000, hit_ratio=0.5, table_size=table_size),
        TestCaseSpec("hit100_30k", num_insert=30000, num_query=30000, hit_ratio=1.0, table_size=table_size),
        TestCaseSpec("hit000_30k", num_insert=30000, num_query=30000, hit_ratio=0.0, table_size=table_size),
    ]


def default_task2_2_suite(table_size: int) -> List[TestCaseSpec]:
    return [
        # Case 1: Low load factor + Zipf hot-key hits
        TestCaseSpec(
            "t22_low_zipf",
            num_insert=int(table_size * 0.10),
            num_query=200000,
            hit_ratio=1.0,
            op_order="sequential",
            insert_dist="random",
            query_dist="zipf",
            zipf_alpha=1.2,
            seed=42,
            table_size=table_size,
        ),
        # Case 2: Low load factor + uniform mixed queries
        TestCaseSpec(
            "t22_low_uniform",
            num_insert=int(table_size * 0.10),
            num_query=200000,
            hit_ratio=0.5,
            op_order="sequential",
            insert_dist="random",
            query_dist="uniform",
            seed=42,
            table_size=table_size,
        ),
        # Case 3: Medium load factor + balanced interleaved workload
        TestCaseSpec(
            "t22_mid_uniform",
            num_insert=int(table_size * 0.50),
            num_query=100000,
            hit_ratio=0.5,
            op_order="sequential",
            insert_dist="random",
            query_dist="uniform",
            seed=42,
            table_size=table_size,
        ),
        # Case 4: High load factor (alpha = 0.90) + miss-only queries
        TestCaseSpec(
            "t22_high_miss",
            num_insert=int(table_size * 0.90),
            num_query=100000,
            hit_ratio=0.0,
            op_order="sequential",
            insert_dist="random",
            query_dist="uniform",
            seed=42,
            table_size=table_size,
        ),
    ]


def run_task2_1(args: argparse.Namespace) -> None:
    suite = default_task2_1_suite(args.table_size)
    os.makedirs(RESULTS_DIR, exist_ok=True)

    rows = []
    dist_target_in = None

    print(f"\n[Benchmark] Running Task 2-1 suite (repeats={args.repeats}, table_size={args.table_size})...")
    for spec in suite:
        in_path, ans_path = generate_case(spec, args.dataset)
        if spec.name == "scale_50k":
            dist_target_in = in_path

        timings: Dict[str, List[float]] = {"bad": [], "good": []}
        for h in ("bad", "good"):
            for r in range(args.repeats):
                verify_path = ans_path if r == 0 else None
                internal_ms, _, _, _, _, _ = run_once(h, "linear", spec.table_size, in_path, verify_path)
                timings[h].append(internal_ms)

        bad_avg = statistics.mean(timings["bad"])
        good_avg = statistics.mean(timings["good"])
        speedup = bad_avg / good_avg if good_avg > 0 else float("inf")

        row = {
            "case": spec.name,
            "num_insert": spec.num_insert,
            "num_query": spec.num_query,
            "hit_ratio": spec.hit_ratio,
            "op_order": spec.op_order,
            "table_size": spec.table_size,
            "load_factor": round(spec.num_insert / spec.table_size, 4),
            "bad_ms_avg": round(bad_avg, 2),
            "bad_ms_min": round(min(timings["bad"]), 2),
            "good_ms_avg": round(good_avg, 2),
            "good_ms_min": round(min(timings["good"]), 2),
            "speedup": round(speedup, 2),
        }
        rows.append(row)
        print(
            f"  - {spec.name:12s} | insert={spec.num_insert:6d}, query={spec.num_query:6d}, "
            f"hit={spec.hit_ratio:.1f} | bad={bad_avg:9.2f} ms | good={good_avg:7.2f} ms | "
            f"ratio={speedup:6.2f}x"
        )

    csv_path = os.path.join(RESULTS_DIR, "task2_1_results.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    dist_stats = (
        analyze_hash_distribution(dist_target_in, args.table_size)
        if dist_target_in
        else {}
    )

    md_path = os.path.join(RESULTS_DIR, "task2_1_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Task 2-1 Benchmark Summary\n\n")
        f.write(
            f"- Dataset: `{os.path.basename(args.dataset)}` | Collision: `linear_probe` | "
            f"Table Size: `{args.table_size}` | Repeats: `{args.repeats}`\n\n"
        )
        f.write("## Runtime Comparison (Internal Elapsed Time)\n\n")
        f.write(
            "| Case | Insert | Query | Hit Ratio | Load Factor | `bad_hashing` (ms) | "
            "`good_hashing` (ms) | Speedup (`bad / good`) |\n"
        )
        f.write("|---|---:|---:|---:|---:|---:|---:|---:|\n")
        for r in rows:
            f.write(
                f"| {r['case']} | {r['num_insert']} | {r['num_query']} | {r['hit_ratio']:.1f} | "
                f"{r['load_factor']:.4f} | {r['bad_ms_avg']:.2f} | {r['good_ms_avg']:.2f} | "
                f"{r['speedup']:.2f}x |\n"
            )
        if dist_stats:
            f.write("\n## Hash Distribution Diagnostics (`scale_50k`, M=50000, N=499883)\n\n")
            f.write(
                "| Strategy | Hash Range | Occupied Buckets | Max Bucket | Collision Rate | "
                "Bucket StdDev | $\\chi^2 / \\text{df}$ | Single-Char Sensitivity |\n"
            )
            f.write("|---|---|---:|---:|---:|---:|---:|---:|\n")
            for h in ("bad", "good"):
                s = dist_stats[h]
                f.write(
                    f"| `{h}_hashing` | [{int(s['min_hash'])}, {int(s['max_hash'])}] | "
                    f"{int(s['non_empty_buckets'])} ({s['bucket_coverage_pct']:.3f}%) | "
                    f"{int(s['max_bucket_size'])} | {s['collision_rate_pct']:.2f}% | "
                    f"{s['bucket_std']:.4f} | {s['chi2_per_df']:.2f} | "
                    f"{s['single_char_change_pct']:.2f}% |\n"
                )

    print(f"\n[Done] Saved CSV to {csv_path}")
    print(f"[Done] Saved Markdown summary to {md_path}")


def run_task2_2(args: argparse.Namespace) -> None:
    table_size = args.table_size
    base_sz = overflow_base_size(table_size, args.overflow_ratio)
    suite = default_task2_2_suite(table_size)
    os.makedirs(RESULTS_DIR, exist_ok=True)

    rows = []
    print(
        f"\n[Benchmark] Running Task 2-2 suite (hash=good, repeats={args.repeats}, "
        f"table_size={table_size}, overflow_base={base_sz}, overflow_cap={table_size - base_sz})..."
    )
    for spec in suite:
        in_path, ans_path = generate_case(spec, args.dataset)
        timings: Dict[str, List[float]] = {"linear": [], "quad": [], "overflow": []}

        for c in ("linear", "quad", "overflow"):
            for r in range(args.repeats):
                verify_path = ans_path if r == 0 else None
                internal_ms, _, _, _, _, _ = run_once(
                    "good",
                    c,
                    spec.table_size,
                    in_path,
                    verify_path,
                    overflow_ratio=args.overflow_ratio,
                )
                timings[c].append(internal_ms)

        probes = simulate_probe_stats(in_path, spec.table_size, args.overflow_ratio)

        lin_avg = statistics.mean(timings["linear"])
        quad_avg = statistics.mean(timings["quad"])
        ov_avg = statistics.mean(timings["overflow"])

        row = {
            "case": spec.name,
            "num_insert": spec.num_insert,
            "num_query": spec.num_query,
            "hit_ratio": spec.hit_ratio,
            "query_dist": spec.query_dist,
            "table_size": spec.table_size,
            "load_factor": round(spec.num_insert / spec.table_size, 4),
            "linear_ms": round(lin_avg, 2),
            "quad_ms": round(quad_avg, 2),
            "overflow_ms": round(ov_avg, 2),
            "linear_ins_probes": round(probes["linear"]["avg_ins_probes"], 2),
            "quad_ins_probes": round(probes["quad"]["avg_ins_probes"], 2),
            "overflow_ins_probes": round(probes["overflow"]["avg_ins_probes"], 2),
            "linear_qry_probes": round(probes["linear"]["avg_qry_probes"], 2),
            "quad_qry_probes": round(probes["quad"]["avg_qry_probes"], 2),
            "overflow_qry_probes": round(probes["overflow"]["avg_qry_probes"], 2),
            "overflow_used": int(probes["overflow"]["overflow_used"]),
        }
        rows.append(row)
        print(
            f"  - {spec.name:16s} | alpha={row['load_factor']:.2f}, Q={spec.num_query:6d}, "
            f"hit={spec.hit_ratio:.1f}, {spec.query_dist:7s} | "
            f"linear={lin_avg:7.2f} ms (q={row['linear_qry_probes']:5.2f}) | "
            f"quad={quad_avg:7.2f} ms (q={row['quad_qry_probes']:5.2f}) | "
            f"overflow={ov_avg:9.2f} ms (q={row['overflow_qry_probes']:8.2f}, ov={row['overflow_used']})"
        )

    csv_path = os.path.join(RESULTS_DIR, "task2_2_results.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    md_path = os.path.join(RESULTS_DIR, "task2_2_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Task 2-2 Benchmark Summary\n\n")
        f.write(
            f"- Dataset: `{os.path.basename(args.dataset)}` | Hash: `good_hashing` | "
            f"Table Size: `{table_size}` ($4k+3$ prime) | Overflow Base Size: `{base_sz}` "
            f"(Overflow Cap: `{table_size - base_sz}`) | Repeats: `{args.repeats}`\n\n"
        )
        f.write("## Runtime Comparison (Internal Elapsed Time, ms)\n\n")
        f.write(
            "| Case | Insert | Query | Hit Ratio | Query Dist | Load Factor | "
            "`linear` (ms) | `quad` (ms) | `overflow` (ms) |\n"
        )
        f.write("|---|---:|---:|---:|---|---:|---:|---:|---:|\n")
        for r in rows:
            f.write(
                f"| {r['case']} | {r['num_insert']} | {r['num_query']} | {r['hit_ratio']:.1f} | "
                f"{r['query_dist']} | {r['load_factor']:.2f} | {r['linear_ms']:.2f} | "
                f"{r['quad_ms']:.2f} | {r['overflow_ms']:.2f} |\n"
            )

        f.write("\n## Exact Average Probe Count Diagnostics\n\n")
        f.write(
            "| Case | `linear` (ins / qry) | `quad` (ins / qry) | "
            "`overflow` (ins / qry) | Overflow Entries Used |\n"
        )
        f.write("|---|---|---|---|---:|\n")
        for r in rows:
            f.write(
                f"| {r['case']} | {r['linear_ins_probes']:.2f} / {r['linear_qry_probes']:.2f} | "
                f"{r['quad_ins_probes']:.2f} / {r['quad_qry_probes']:.2f} | "
                f"{r['overflow_ins_probes']:.2f} / {r['overflow_qry_probes']:.2f} | "
                f"{r['overflow_used']} |\n"
            )

    print(f"\n[Done] Saved CSV to {csv_path}")
    print(f"[Done] Saved Markdown summary to {md_path}")


def run_task2_3(args: argparse.Namespace) -> None:
    """Re-run Task 2-1 and Task 2-2 measuring BOTH runtime (ms) and C++ probe counts."""
    os.makedirs(RESULTS_DIR, exist_ok=True)

    # --- Part A: Task 2-1 re-run ---
    t21_size = TABLE_SIZE_DEFAULT
    t21_suite = default_task2_1_suite(t21_size)
    t21_rows = []
    print(f"\n[Task 2-3 / Part A] Re-running Task 2-1 with probe counting (repeats={args.repeats}, N={t21_size})...")
    for spec in t21_suite:
        in_path, ans_path = generate_case(spec, args.dataset)
        timings: Dict[str, List[float]] = {"bad": [], "good": []}
        probes: Dict[str, Tuple[int, int, int]] = {}
        for h in ("bad", "good"):
            for r in range(args.repeats):
                verify_path = ans_path if r == 0 else None
                ms, _, ins_p, qry_p, tot_p, _ = run_once(h, "linear", t21_size, in_path, verify_path)
                timings[h].append(ms)
                probes[h] = (ins_p, qry_p, tot_p)

        bad_ms = statistics.mean(timings["bad"])
        good_ms = statistics.mean(timings["good"])
        time_ratio = bad_ms / good_ms if good_ms > 0 else float("inf")
        bad_tot = probes["bad"][2]
        good_tot = probes["good"][2]
        probe_ratio = bad_tot / good_tot if good_tot > 0 else float("inf")

        row = {
            "case": spec.name,
            "num_insert": spec.num_insert,
            "num_query": spec.num_query,
            "hit_ratio": spec.hit_ratio,
            "bad_ms": round(bad_ms, 2),
            "good_ms": round(good_ms, 2),
            "time_ratio": round(time_ratio, 2),
            "bad_ins_probes": probes["bad"][0],
            "bad_qry_probes": probes["bad"][1],
            "bad_total_probes": bad_tot,
            "good_ins_probes": probes["good"][0],
            "good_qry_probes": probes["good"][1],
            "good_total_probes": good_tot,
            "probe_ratio": round(probe_ratio, 2),
        }
        t21_rows.append(row)
        print(
            f"  - {spec.name:11s} | time: bad={bad_ms:8.2f}ms, good={good_ms:5.2f}ms ({time_ratio:6.1f}x) | "
            f"probes: bad={bad_tot:11d}, good={good_tot:7d} ({probe_ratio:8.1f}x)"
        )

    # --- Part B: Task 2-2 re-run ---
    t22_size = TABLE_SIZE_TASK2_2
    t22_suite = default_task2_2_suite(t22_size)
    t22_rows = []
    print(f"\n[Task 2-3 / Part B] Re-running Task 2-2 with probe counting (repeats={args.repeats}, N={t22_size})...")
    for spec in t22_suite:
        in_path, ans_path = generate_case(spec, args.dataset)
        timings2: Dict[str, List[float]] = {"linear": [], "quad": [], "overflow": []}
        probes2: Dict[str, Tuple[int, int, int]] = {}
        for c in ("linear", "quad", "overflow"):
            for r in range(args.repeats):
                verify_path = ans_path if r == 0 else None
                ms, _, ins_p, qry_p, tot_p, _ = run_once(
                    "good", c, t22_size, in_path, verify_path, overflow_ratio=args.overflow_ratio
                )
                timings2[c].append(ms)
                probes2[c] = (ins_p, qry_p, tot_p)

        lin_ms = statistics.mean(timings2["linear"])
        quad_ms = statistics.mean(timings2["quad"])
        ov_ms = statistics.mean(timings2["overflow"])

        row2 = {
            "case": spec.name,
            "load_factor": round(spec.num_insert / t22_size, 2),
            "num_query": spec.num_query,
            "hit_ratio": spec.hit_ratio,
            "query_dist": spec.query_dist,
            "linear_ms": round(lin_ms, 2),
            "quad_ms": round(quad_ms, 2),
            "overflow_ms": round(ov_ms, 2),
            "linear_total_probes": probes2["linear"][2],
            "quad_total_probes": probes2["quad"][2],
            "overflow_total_probes": probes2["overflow"][2],
            "linear_ins_probes": probes2["linear"][0],
            "linear_qry_probes": probes2["linear"][1],
            "quad_ins_probes": probes2["quad"][0],
            "quad_qry_probes": probes2["quad"][1],
            "overflow_ins_probes": probes2["overflow"][0],
            "overflow_qry_probes": probes2["overflow"][1],
        }
        t22_rows.append(row2)
        print(
            f"  - {spec.name:16s} | time(ms): lin={lin_ms:6.2f}, quad={quad_ms:6.2f}, ov={ov_ms:8.2f} | "
            f"probes: lin={probes2['linear'][2]:9d}, quad={probes2['quad'][2]:9d}, ov={probes2['overflow'][2]:11d}"
        )

    # Save CSVs & Markdown summary
    csv1 = os.path.join(RESULTS_DIR, "task2_3_t21_results.csv")
    with open(csv1, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(t21_rows[0].keys()))
        w.writeheader()
        w.writerows(t21_rows)

    csv2 = os.path.join(RESULTS_DIR, "task2_3_t22_results.csv")
    with open(csv2, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(t22_rows[0].keys()))
        w.writeheader()
        w.writerows(t22_rows)

    md_path = os.path.join(RESULTS_DIR, "task2_3_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Task 2-3 Summary: Runtime vs. Total Probe Count\n\n")
        f.write("## Part A: Task 2-1 Re-run (`N = 499883`, `linear_probe`)\n\n")
        f.write(
            "| Case | `bad` Time (ms) | `good` Time (ms) | Time Ratio | "
            "`bad` Total Probes | `good` Total Probes | Probe Ratio |\n"
        )
        f.write("|---|---:|---:|---:|---:|---:|---:|\n")
        for r in t21_rows:
            f.write(
                f"| {r['case']} | {r['bad_ms']:.2f} | {r['good_ms']:.2f} | {r['time_ratio']:.2f}x | "
                f"{r['bad_total_probes']:,} | {r['good_total_probes']:,} | {r['probe_ratio']:.2f}x |\n"
            )

        f.write("\n## Part B: Task 2-2 Re-run (`N = 50023`, `good_hashing`, `overflow_ratio = 0.4`)\n\n")
        f.write(
            "| Case | `linear` Time (ms) | `quad` Time (ms) | `overflow` Time (ms) | "
            "`linear` Probes | `quad` Probes | `overflow` Probes | `lin/quad` Time | `lin/quad` Probes |\n"
        )
        f.write("|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for r in t22_rows:
            lq_t = r["linear_ms"] / r["quad_ms"] if r["quad_ms"] > 0 else 0.0
            lq_p = r["linear_total_probes"] / r["quad_total_probes"] if r["quad_total_probes"] > 0 else 0.0
            f.write(
                f"| {r['case']} | {r['linear_ms']:.2f} | {r['quad_ms']:.2f} | {r['overflow_ms']:.2f} | "
                f"{r['linear_total_probes']:,} | {r['quad_total_probes']:,} | {r['overflow_total_probes']:,} | "
                f"{lq_t:.2f}x | {lq_p:.2f}x |\n"
            )

    print(f"\n[Done] Saved Task 2-3 summary to {md_path}")


def avg_key_length(input_path: str) -> float:
    total_len = 0
    count = 0
    with open(input_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("0 "):
                parts = line.split()
                if len(parts) >= 2:
                    total_len += len(parts[1])
                    count += 1
    return total_len / count if count else 0.0


def linear_regression(xs: List[float], ys: List[float]) -> Tuple[float, float, float]:
    """Fit y = intercept + slope * x. Returns (intercept, slope, r_squared)."""
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    syy = sum((y - my) ** 2 for y in ys)
    slope = sxy / sxx if sxx > 0 else 0.0
    intercept = my - slope * mx
    r2 = (sxy * sxy) / (sxx * syy) if (sxx > 0 and syy > 0) else 1.0
    return intercept, slope, r2


def run_task2_4(args: argparse.Namespace) -> None:
    """Task 2-4: Effect of string length on hash table performance."""
    os.makedirs(RESULTS_DIR, exist_ok=True)

    # Group A: Fixed good_hashing, N=50023, alpha=0.90 (45020 ins + 100000 qry, hit=0.5), linear vs quad
    n_a = TABLE_SIZE_TASK2_2
    m_a = int(n_a * 0.90)
    q_a = 100000
    specs_a = [
        TestCaseSpec("t24a_len_x1", m_a, q_a, hit_ratio=0.5, str_repeat=1, str_prefix_len=0, table_size=n_a),
        TestCaseSpec("t24a_len_x20", m_a, q_a, hit_ratio=0.5, str_repeat=20, str_prefix_len=0, table_size=n_a),
        TestCaseSpec("t24a_len_x50", m_a, q_a, hit_ratio=0.5, str_repeat=50, str_prefix_len=0, table_size=n_a),
        TestCaseSpec("t24a_pref_421", m_a, q_a, hit_ratio=0.5, str_repeat=1, str_prefix_len=421, table_size=n_a),
    ]

    rows_a = []
    print(f"\n[Task 2-4 / Group A] good_hashing, N={n_a}, alpha=0.90 (M={m_a}, Q={q_a}, hit=0.5), linear vs quad...")
    for spec in specs_a:
        in_path, ans_path = generate_case(spec, args.dataset)
        avg_len = avg_key_length(in_path)
        timings: Dict[str, List[float]] = {"linear": [], "quad": []}
        probes: Dict[str, Tuple[int, int, int]] = {}
        for col in ("linear", "quad"):
            for r in range(args.repeats):
                verify_path = ans_path if r == 0 else None
                ms, _, ins_p, qry_p, tot_p, _ = run_once("good", col, n_a, in_path, verify_path)
                timings[col].append(ms)
                probes[col] = (ins_p, qry_p, tot_p)

        lin_ms = statistics.mean(timings["linear"])
        quad_ms = statistics.mean(timings["quad"])
        tot_ops = spec.num_insert + spec.num_query
        lin_avg_p = probes["linear"][2] / tot_ops
        quad_avg_p = probes["quad"][2] / tot_ops

        row = {
            "case": spec.name,
            "avg_len": round(avg_len, 1),
            "str_repeat": spec.str_repeat,
            "str_prefix_len": spec.str_prefix_len,
            "linear_ms": round(lin_ms, 2),
            "quad_ms": round(quad_ms, 2),
            "linear_avg_probes": round(lin_avg_p, 2),
            "quad_avg_probes": round(quad_avg_p, 2),
            "linear_qry_avg_probes": round(probes["linear"][1] / spec.num_query, 2),
            "quad_qry_avg_probes": round(probes["quad"][1] / spec.num_query, 2),
        }
        rows_a.append(row)
        print(
            f"  - {spec.name:14s} | avg_len={avg_len:5.1f} | "
            f"linear={lin_ms:7.2f}ms (avg_p={lin_avg_p:5.2f}, q_p={row['linear_qry_avg_probes']:5.2f}) | "
            f"quad={quad_ms:7.2f}ms (avg_p={quad_avg_p:5.2f}, q_p={row['quad_qry_avg_probes']:5.2f})"
        )

    # Group B: Fixed linear_probe, N=499883 (M=20000, Q=20000, hit=0.5), bad vs good across repeat=1,20,50
    n_b = TABLE_SIZE_DEFAULT
    m_b = 20000
    q_b = 20000
    specs_b = [
        TestCaseSpec("t24b_len_x1", m_b, q_b, hit_ratio=0.5, str_repeat=1, table_size=n_b),
        TestCaseSpec("t24b_len_x20", m_b, q_b, hit_ratio=0.5, str_repeat=20, table_size=n_b),
        TestCaseSpec("t24b_len_x50", m_b, q_b, hit_ratio=0.5, str_repeat=50, table_size=n_b),
    ]

    rows_b = []
    print(f"\n[Task 2-4 / Group B] linear_probe, N={n_b} (M={m_b}, Q={q_b}, hit=0.5), bad vs good...")
    for spec in specs_b:
        in_path, ans_path = generate_case(spec, args.dataset)
        avg_len = avg_key_length(in_path)
        timings_b: Dict[str, List[float]] = {"bad": [], "good": []}
        probes_b: Dict[str, Tuple[int, int, int]] = {}
        for h in ("bad", "good"):
            for r in range(args.repeats):
                verify_path = ans_path if r == 0 else None
                ms, _, ins_p, qry_p, tot_p, _ = run_once(h, "linear", n_b, in_path, verify_path)
                timings_b[h].append(ms)
                probes_b[h] = (ins_p, qry_p, tot_p)

        bad_ms = statistics.mean(timings_b["bad"])
        good_ms = statistics.mean(timings_b["good"])
        tot_ops = spec.num_insert + spec.num_query
        bad_avg_p = probes_b["bad"][2] / tot_ops
        good_avg_p = probes_b["good"][2] / tot_ops

        row_b = {
            "case": spec.name,
            "avg_len": round(avg_len, 1),
            "str_repeat": spec.str_repeat,
            "bad_ms": round(bad_ms, 2),
            "good_ms": round(good_ms, 2),
            "bad_avg_probes": round(bad_avg_p, 2),
            "good_avg_probes": round(good_avg_p, 2),
        }
        rows_b.append(row_b)
        print(
            f"  - {spec.name:14s} | avg_len={avg_len:5.1f} | "
            f"bad={bad_ms:8.2f}ms (avg_p={bad_avg_p:8.2f}) | "
            f"good={good_ms:6.2f}ms (avg_p={good_avg_p:5.2f})"
        )

    csv_a = os.path.join(RESULTS_DIR, "task2_4_groupA.csv")
    with open(csv_a, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_a[0].keys()))
        w.writeheader()
        w.writerows(rows_a)

    csv_b = os.path.join(RESULTS_DIR, "task2_4_groupB.csv")
    with open(csv_b, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_b[0].keys()))
        w.writeheader()
        w.writerows(rows_b)

    md_path = os.path.join(RESULTS_DIR, "task2_4_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Task 2-4 Summary: String Length vs. Performance\n\n")
        f.write(
            f"## Group A: Fixed `good_hashing`, `N = {n_a}`, $\\alpha = 0.90$ "
            f"(`M = {m_a}`, `Q = {q_a}`, `hit = 0.5`)\n\n"
        )
        f.write(
            "| Case | Avg Len | `linear` (ms) | `quad` (ms) | "
            "`linear` Avg Probes (All / Qry) | `quad` Avg Probes (All / Qry) |\n"
        )
        f.write("|---|---:|---:|---:|---|---|\n")
        for r in rows_a:
            f.write(
                f"| {r['case']} | {r['avg_len']:.1f} | {r['linear_ms']:.2f} | {r['quad_ms']:.2f} | "
                f"{r['linear_avg_probes']:.2f} / {r['linear_qry_avg_probes']:.2f} | "
                f"{r['quad_avg_probes']:.2f} / {r['quad_qry_avg_probes']:.2f} |\n"
            )

        f.write(
            f"\n## Group B: Fixed `linear_probe`, `N = {n_b}` "
            f"(`M = {m_b}`, `Q = {q_b}`, `hit = 0.5`)\n\n"
        )
        f.write(
            "| Case | Avg Len | `bad` (ms) | `good` (ms) | `bad` Avg Probes | `good` Avg Probes |\n"
        )
        f.write("|---|---:|---:|---:|---:|---:|\n")
        for r in rows_b:
            f.write(
                f"| {r['case']} | {r['avg_len']:.1f} | {r['bad_ms']:.2f} | {r['good_ms']:.2f} | "
                f"{r['bad_avg_probes']:.2f} | {r['good_avg_probes']:.2f} |\n"
            )

    print(f"\n[Done] Saved Task 2-4 summary to {md_path}")


def run_task2_5(args: argparse.Namespace) -> None:
    """Task 2-5: Effect of query hit ratio on performance and linear probe relationship."""
    os.makedirs(RESULTS_DIR, exist_ok=True)
    n_sz = TABLE_SIZE_TASK2_2
    m_ins = int(n_sz * 0.90)
    q_cnt = 100000
    hit_ratios = [0.0, 0.25, 0.5, 0.75, 1.0]

    rows = []
    print(
        f"\n[Task 2-5] good_hashing, N={n_sz}, alpha=0.90 (M={m_ins}, Q={q_cnt}), "
        f"hit_ratio in {hit_ratios}, linear vs quad vs overflow..."
    )
    for hr in hit_ratios:
        tag = f"t25_hit_{int(round(hr * 100)):03d}"
        spec = TestCaseSpec(
            name=tag,
            num_insert=m_ins,
            num_query=q_cnt,
            hit_ratio=hr,
            op_order="sequential",
            insert_dist="random",
            query_dist="uniform",
            seed=42,
            table_size=n_sz,
        )
        in_path, ans_path = generate_case(spec, args.dataset)

        timings: Dict[str, List[float]] = {"linear": [], "quad": [], "overflow": []}
        probes: Dict[str, Tuple[int, int, int]] = {}
        for col in ("linear", "quad", "overflow"):
            # overflow is deterministic and slow (~3-6s); cap repeats at min(repeats, 2) if needed
            reps = args.repeats if col != "overflow" else min(args.repeats, 2)
            for r in range(reps):
                verify_path = ans_path if r == 0 else None
                ms, _, ins_p, qry_p, tot_p, _ = run_once(
                    "good", col, n_sz, in_path, verify_path, overflow_ratio=args.overflow_ratio
                )
                timings[col].append(ms)
                probes[col] = (ins_p, qry_p, tot_p)

        tot_ops = m_ins + q_cnt
        row = {
            "hit_ratio": hr,
            "linear_ms": round(statistics.mean(timings["linear"]), 2),
            "quad_ms": round(statistics.mean(timings["quad"]), 2),
            "overflow_ms": round(statistics.mean(timings["overflow"]), 2),
            "linear_qry_probes": round(probes["linear"][1] / q_cnt, 2),
            "quad_qry_probes": round(probes["quad"][1] / q_cnt, 2),
            "overflow_qry_probes": round(probes["overflow"][1] / q_cnt, 2),
            "linear_all_probes": round(probes["linear"][2] / tot_ops, 2),
            "quad_all_probes": round(probes["quad"][2] / tot_ops, 2),
            "overflow_all_probes": round(probes["overflow"][2] / tot_ops, 2),
        }
        rows.append(row)
        print(
            f"  - hit={hr:.2f} | ms: lin={row['linear_ms']:6.2f}, quad={row['quad_ms']:6.2f}, "
            f"ov={row['overflow_ms']:8.2f} | qry_avg_p: lin={row['linear_qry_probes']:5.2f}, "
            f"quad={row['quad_qry_probes']:5.2f}, ov={row['overflow_qry_probes']:9.2f}"
        )

    # Linear regression E_qry(p) = a + b * p
    xs = [r["hit_ratio"] for r in rows]
    fits = {}
    print("\n[Task 2-5 Linear Fit: E_qry(p) = a + b * p]")
    for col in ("linear", "quad", "overflow"):
        ys = [r[f"{col}_qry_probes"] for r in rows]
        a, b, r2 = linear_regression(xs, ys)
        fits[col] = (a, b, r2)
        print(f"  - {col:8s}: E_qry(p) = {a:.2f} + ({b:.2f}) * p   | R^2 = {r2:.6f}")

    csv_path = os.path.join(RESULTS_DIR, "task2_5_results.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    md_path = os.path.join(RESULTS_DIR, "task2_5_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Task 2-5 Summary: Hit Ratio vs. Performance\n\n")
        f.write(
            f"- Dataset: `poj.txt` | Hash: `good_hashing` | Table Size: `{n_sz}` | "
            f"Insert: `{m_ins}` ($\\alpha = 0.90$) | Query: `{q_cnt}`\n\n"
        )
        f.write("## Runtime & Query Average Probe Count\n\n")
        f.write(
            "| Hit Ratio $p$ | `linear` (ms) | `quad` (ms) | `overflow` (ms) | "
            "`linear` Qry Probes | `quad` Qry Probes | `overflow` Qry Probes |\n"
        )
        f.write("|---:|---:|---:|---:|---:|---:|---:|\n")
        for r in rows:
            f.write(
                f"| {r['hit_ratio']:.2f} | {r['linear_ms']:.2f} | {r['quad_ms']:.2f} | {r['overflow_ms']:.2f} | "
                f"{r['linear_qry_probes']:.2f} | {r['quad_qry_probes']:.2f} | {r['overflow_qry_probes']:.2f} |\n"
            )

        f.write("\n## Linear Regression Verification ($E_{\\text{qry}}(p) = a + b \\cdot p$)\n\n")
        f.write("| Strategy | Intercept $a \\approx E_{\\text{miss}}$ | Slope $b \\approx -(E_{\\text{miss}} - E_{\\text{hit}})$ | $R^2$ |\n")
        f.write("|---|---:|---:|---:|\n")
        for col in ("linear", "quad", "overflow"):
            a, b, r2 = fits[col]
            f.write(f"| `{col}` | {a:.2f} | {b:.2f} | {r2:.6f} |\n")

    print(f"\n[Done] Saved Task 2-5 summary to {md_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Automated test runner for HashFun Task 2-1 .. 2-5."
    )
    parser.add_argument(
        "--task",
        choices=["2-1", "2-2", "2-3", "2-4", "2-5"],
        default="2-1",
        help="Which subtask benchmark suite to run (default: 2-1)",
    )
    parser.add_argument(
        "--dataset",
        default=DEFAULT_DATASET,
        help="Path to dataset file (default: ../dataset/poj.txt)",
    )
    parser.add_argument(
        "--repeats",
        type=int,
        default=3,
        help="Number of repeated runs per test case (default: 3)",
    )
    parser.add_argument(
        "--table-size",
        type=int,
        default=None,
        help=f"Hash table size N (default: {TABLE_SIZE_DEFAULT} for 2-1, {TABLE_SIZE_TASK2_2} for 2-2)",
    )
    parser.add_argument(
        "--overflow-ratio",
        type=float,
        default=0.4,
        help="Fraction of table_size reserved for base hash table in overflow strategy (default: 0.4)",
    )
    parser.add_argument(
        "--no-build",
        action="store_true",
        help="Skip running make before testing",
    )
    args = parser.parse_args()
    if args.table_size is None:
        args.table_size = TABLE_SIZE_DEFAULT if args.task == "2-1" else TABLE_SIZE_TASK2_2
    return args


def main() -> None:
    args = parse_args()
    if not args.no_build:
        build_project()
    verify_sample()

    if args.task == "2-1":
        run_task2_1(args)
    elif args.task == "2-2":
        run_task2_2(args)
    elif args.task == "2-3":
        run_task2_3(args)
    elif args.task == "2-4":
        run_task2_4(args)
    else:
        run_task2_5(args)


if __name__ == "__main__":
    main()
