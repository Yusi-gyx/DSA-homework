# Task 2-2 Benchmark Summary

- Dataset: `poj.txt` | Hash: `good_hashing` | Table Size: `50023` ($4k+3$ prime) | Overflow Base Size: `19997` (Overflow Cap: `30026`) | Repeats: `3`

## Runtime Comparison (Internal Elapsed Time, ms)

| Case | Insert | Query | Hit Ratio | Query Dist | Load Factor | `linear` (ms) | `quad` (ms) | `overflow` (ms) |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| t22_low_zipf | 5002 | 200000 | 1.0 | zipf | 0.10 | 26.01 | 25.98 | 27.05 |
| t22_low_uniform | 5002 | 200000 | 0.5 | uniform | 0.10 | 27.56 | 26.27 | 58.91 |
| t22_mid_uniform | 25011 | 100000 | 0.5 | uniform | 0.50 | 18.35 | 18.38 | 1459.78 |
| t22_high_miss | 45020 | 100000 | 0.0 | uniform | 0.90 | 42.50 | 29.20 | 6035.83 |

## Exact Average Probe Count Diagnostics

| Case | `linear` (ins / qry) | `quad` (ins / qry) | `overflow` (ins / qry) | Overflow Entries Used |
|---|---|---|---|---:|
| t22_low_zipf | 1.06 / 1.01 | 1.06 / 1.01 | 35.38 / 3.10 | 586 |
| t22_low_uniform | 1.06 / 1.09 | 1.06 / 1.09 | 35.38 / 83.28 | 586 |
| t22_mid_uniform | 1.49 / 2.01 | 1.45 / 1.84 | 2311.88 / 4962.26 | 10751 |
| t22_high_miss | 5.23 / 44.42 | 2.95 / 12.53 | 8220.51 / 24208.55 | 27204 |
