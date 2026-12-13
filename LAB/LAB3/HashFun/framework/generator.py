#!/usr/bin/env python3
"""
Parameterized test data generator for HashFun (Task 1 & Task 2).

Reads user records from poj.txt (ASCII) or hdu.txt (UTF-8), deduplicates keys,
and generates input operations in the format:
    0 <key> <value>   (insert, each key inserted at most once)
    1 <key>           (query)
    2                 (end of input)

Optionally writes the expected query results to an answer file for verification.
"""

import argparse
import os
import random
import sys
from typing import Dict, List, Tuple


DEFAULT_DATASET = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "dataset", "poj.txt"
)


def load_dataset(path: str, value_col: int = 2) -> List[Tuple[str, int]]:
    """Load unique (username, int_value) pairs from dataset file."""
    records: List[Tuple[str, int]] = []
    seen = set()
    with open(path, "r", encoding="utf-8", errors="strict") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) <= max(1, value_col):
                continue
            key = parts[1]
            if key in seen:
                continue
            try:
                val = int(parts[value_col])
            except ValueError:
                continue
            seen.add(key)
            records.append((key, val))
    return records


def build_zipf_weights(n: int, alpha: float = 1.2) -> List[float]:
    """Compute cumulative weights for a Zipf-like distribution over n items."""
    # Use a fast power-law prefix sum for random.choices / bisect
    weights = [1.0 / ((i + 1) ** alpha) for i in range(n)]
    total = sum(weights)
    cum = []
    acc = 0.0
    for w in weights:
        acc += w / total
        cum.append(acc)
    cum[-1] = 1.0
    return cum


def sample_zipf_index(cum_weights: List[float], rng: random.Random) -> int:
    import bisect

    return bisect.bisect_left(cum_weights, rng.random())


def transform_key(key: str, str_repeat: int = 1, str_prefix_len: int = 0) -> str:
    """Optionally lengthen a key by repeating it and/or prepending a fixed ASCII prefix."""
    res = key * str_repeat if str_repeat > 1 else key
    if str_prefix_len > 0:
        res = ("a" * str_prefix_len) + res
    return res


def generate_operations(
    records: List[Tuple[str, int]],
    num_insert: int,
    num_query: int,
    hit_ratio: float,
    op_order: str,
    insert_dist: str,
    query_dist: str,
    zipf_alpha: float,
    seed: int,
    str_repeat: int = 1,
    str_prefix_len: int = 0,
) -> Tuple[List[str], List[int]]:
    rng = random.Random(seed)

    if num_insert > len(records):
        raise ValueError(
            f"num_insert ({num_insert}) exceeds unique records in dataset ({len(records)})"
        )
    if not (0.0 <= hit_ratio <= 1.0):
        raise ValueError(f"hit_ratio must be in [0.0, 1.0], got {hit_ratio}")
    if str_repeat < 1:
        raise ValueError(f"str_repeat must be >= 1, got {str_repeat}")
    if str_prefix_len < 0:
        raise ValueError(f"str_prefix_len must be >= 0, got {str_prefix_len}")

    # Select records to insert and pool of uninserted real keys for miss queries
    if insert_dist == "head":
        insert_pool = records[:num_insert]
        miss_pool = [k for k, _ in records[num_insert:]]
    elif insert_dist == "random":
        indices = list(range(len(records)))
        rng.shuffle(indices)
        insert_pool = [records[i] for i in indices[:num_insert]]
        miss_pool = [records[i][0] for i in indices[num_insert:]]
    elif insert_dist == "tail":
        insert_pool = records[-num_insert:] if num_insert > 0 else []
        miss_pool = [k for k, _ in records[:-num_insert]] if num_insert > 0 else [k for k, _ in records]
    else:
        raise ValueError(f"Unknown insert_dist: {insert_dist}")

    if str_repeat > 1 or str_prefix_len > 0:
        insert_pool = [
            (transform_key(k, str_repeat, str_prefix_len), v) for k, v in insert_pool
        ]
        miss_pool = [transform_key(k, str_repeat, str_prefix_len) for k in miss_pool]

    inserted_set = {k for k, _ in insert_pool}

    def pick_miss_key(miss_idx: int) -> str:
        if miss_pool:
            return miss_pool[rng.randrange(len(miss_pool))]
        candidate = transform_key(f"miss_key_{miss_idx}", str_repeat, str_prefix_len)
        while candidate in inserted_set:
            miss_idx += 1
            candidate = transform_key(f"miss_key_{miss_idx}", str_repeat, str_prefix_len)
        return candidate

    ops: List[str] = []
    answers: List[int] = []

    num_hits = int(round(num_query * hit_ratio)) if num_insert > 0 else 0
    num_misses = num_query - num_hits

    if op_order == "sequential":
        # All inserts first, then all queries
        table_map: Dict[str, int] = {}
        for k, v in insert_pool:
            ops.append(f"0 {k} {v}")
            table_map[k] = v

        cum_weights = (
            build_zipf_weights(len(insert_pool), zipf_alpha)
            if (query_dist == "zipf" and insert_pool)
            else None
        )

        # Build query flags (True = hit, False = miss) and shuffle their order
        query_types = [True] * num_hits + [False] * num_misses
        rng.shuffle(query_types)

        for idx, is_hit in enumerate(query_types):
            if is_hit:
                if query_dist == "zipf" and cum_weights is not None:
                    k = insert_pool[sample_zipf_index(cum_weights, rng)][0]
                else:
                    k = insert_pool[rng.randrange(len(insert_pool))][0]
            else:
                k = pick_miss_key(idx)
            ops.append(f"1 {k}")
            answers.append(table_map.get(k, -1))

    elif op_order == "interleaved":
        # Randomly interleave inserts and queries; hit queries always target already-inserted keys
        schedule = ["I"] * num_insert + ["H"] * num_hits + ["M"] * num_misses
        rng.shuffle(schedule)

        # Ensure at least one insert occurs before the first hit query
        if num_insert > 0 and num_hits > 0:
            first_i = schedule.index("I")
            first_h = schedule.index("H")
            if first_h < first_i:
                schedule[first_h], schedule[first_i] = schedule[first_i], schedule[first_h]

        table_map = {}
        inserted_keys: List[str] = []
        ins_ptr = 0
        miss_counter = 0

        for step in schedule:
            if step == "I":
                k, v = insert_pool[ins_ptr]
                ins_ptr += 1
                ops.append(f"0 {k} {v}")
                table_map[k] = v
                inserted_keys.append(k)
            elif step == "H":
                if query_dist == "zipf":
                    # Sample skewed toward earlier-inserted keys
                    r = rng.random() ** zipf_alpha
                    k = inserted_keys[min(int(r * len(inserted_keys)), len(inserted_keys) - 1)]
                else:
                    k = inserted_keys[rng.randrange(len(inserted_keys))]
                ops.append(f"1 {k}")
                answers.append(table_map.get(k, -1))
            else:
                k = pick_miss_key(miss_counter)
                miss_counter += 1
                ops.append(f"1 {k}")
                answers.append(table_map.get(k, -1))
    else:
        raise ValueError(f"Unknown op_order: {op_order}")

    ops.append("2")
    return ops, answers


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate HashFun test cases from poj.txt or hdu.txt."
    )
    parser.add_argument(
        "--dataset",
        default=DEFAULT_DATASET,
        help="Path to dataset file (default: ../dataset/poj.txt)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output .in file path (writes to stdout if omitted)",
    )
    parser.add_argument(
        "-a",
        "--answer",
        default=None,
        help="Optional output .ans file path for ground-truth verification",
    )
    parser.add_argument(
        "-n",
        "--num-insert",
        type=int,
        default=50000,
        help="Number of insert (0) operations (default: 50000)",
    )
    parser.add_argument(
        "-q",
        "--num-query",
        type=int,
        default=50000,
        help="Number of query (1) operations (default: 50000)",
    )
    parser.add_argument(
        "--hit-ratio",
        type=float,
        default=0.5,
        help="Fraction of queries that hit inserted keys, in [0.0, 1.0] (default: 0.5)",
    )
    parser.add_argument(
        "--op-order",
        choices=["sequential", "interleaved"],
        default="sequential",
        help="Operation order: all inserts then queries, or interleaved (default: sequential)",
    )
    parser.add_argument(
        "--insert-dist",
        choices=["random", "head", "tail"],
        default="random",
        help="How to select keys to insert from the dataset (default: random)",
    )
    parser.add_argument(
        "--query-dist",
        choices=["uniform", "zipf"],
        default="uniform",
        help="Distribution of hit queries over inserted keys (default: uniform)",
    )
    parser.add_argument(
        "--zipf-alpha",
        type=float,
        default=1.2,
        help="Exponent for zipf query distribution (default: 1.2)",
    )
    parser.add_argument(
        "--value-col",
        type=int,
        default=2,
        choices=[0, 2, 3],
        help="Column index for mapped integer value: 0=rank, 2=solved, 3=submitted (default: 2)",
    )
    parser.add_argument(
        "--str-repeat",
        type=int,
        default=1,
        help="Repeat each string key K times to increase average length (default: 1)",
    )
    parser.add_argument(
        "--str-prefix-len",
        type=int,
        default=0,
        help="Prepend a shared ASCII prefix of length P to every key (default: 0)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility (default: 42)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    records = load_dataset(args.dataset, value_col=args.value_col)
    ops, answers = generate_operations(
        records=records,
        num_insert=args.num_insert,
        num_query=args.num_query,
        hit_ratio=args.hit_ratio,
        op_order=args.op_order,
        insert_dist=args.insert_dist,
        query_dist=args.query_dist,
        zipf_alpha=args.zipf_alpha,
        seed=args.seed,
        str_repeat=args.str_repeat,
        str_prefix_len=args.str_prefix_len,
    )

    if args.output:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write("\n".join(ops) + "\n")
    else:
        sys.stdout.write("\n".join(ops) + "\n")

    if args.answer:
        os.makedirs(os.path.dirname(os.path.abspath(args.answer)), exist_ok=True)
        with open(args.answer, "w", encoding="utf-8") as f:
            f.write("\n".join(str(x) for x in answers) + ("\n" if answers else ""))


if __name__ == "__main__":
    main()
