# Task 2-1 Benchmark Summary

- Dataset: `poj.txt` | Collision: `linear_probe` | Table Size: `499883` | Repeats: `3`

## Runtime Comparison (Internal Elapsed Time)

| Case | Insert | Query | Hit Ratio | Load Factor | `bad_hashing` (ms) | `good_hashing` (ms) | Speedup (`bad / good`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| scale_10k | 10000 | 10000 | 0.5 | 0.0200 | 461.25 | 3.46 | 133.12x |
| scale_20k | 20000 | 20000 | 0.5 | 0.0400 | 1969.01 | 8.10 | 243.23x |
| scale_30k | 30000 | 30000 | 0.5 | 0.0600 | 4494.33 | 11.92 | 377.19x |
| scale_50k | 50000 | 50000 | 0.5 | 0.1000 | 12950.49 | 21.63 | 598.66x |
| hit100_30k | 30000 | 30000 | 1.0 | 0.0600 | 3542.58 | 11.35 | 312.10x |
| hit000_30k | 30000 | 30000 | 0.0 | 0.0600 | 5504.01 | 11.43 | 481.58x |

## Hash Distribution Diagnostics (`scale_50k`, M=50000, N=499883)

| Strategy | Hash Range | Occupied Buckets | Max Bucket | Collision Rate | Bucket StdDev | $\chi^2 / \text{df}$ | Single-Char Sensitivity |
|---|---|---:|---:|---:|---:|---:|---:|
| `bad_hashing` | [55, 2258] | 1646 (0.329%) | 101 | 96.71% | 2.2845 | 52.18 | 100.00% |
| `good_hashing` | [15, 499882] | 47633 (9.529%) | 4 | 4.73% | 0.3158 | 1.00 | 100.00% |
