# Task 2-4 Summary: String Length vs. Performance

## Group A: Fixed `good_hashing`, `N = 50023`, $\alpha = 0.90$ (`M = 45020`, `Q = 100000`, `hit = 0.5`)

| Case | Avg Len | `linear` (ms) | `quad` (ms) | `linear` Avg Probes (All / Qry) | `quad` Avg Probes (All / Qry) |
|---|---:|---:|---:|---|---|
| t24a_len_x1 | 9.4 | 34.67 | 28.24 | 18.65 / 24.70 | 6.24 / 7.72 |
| t24a_len_x20 | 188.0 | 206.45 | 214.78 | 18.89 / 25.02 | 6.15 / 7.60 |
| t24a_len_x50 | 470.0 | 436.38 | 432.48 | 19.12 / 25.38 | 6.27 / 7.78 |
| t24a_pref_421 | 430.4 | 465.26 | 415.51 | 23.23 / 31.23 | 6.48 / 8.06 |

## Group B: Fixed `linear_probe`, `N = 499883` (`M = 20000`, `Q = 20000`, `hit = 0.5`)

| Case | Avg Len | `bad` (ms) | `good` (ms) | `bad` Avg Probes | `good` Avg Probes |
|---|---:|---:|---:|---:|---:|
| t24b_len_x1 | 9.4 | 1929.72 | 7.43 | 11841.84 | 1.02 |
| t24b_len_x20 | 188.0 | 483.20 | 51.45 | 2596.76 | 1.03 |
| t24b_len_x50 | 470.1 | 26.61 | 117.55 | 13.87 | 1.03 |
