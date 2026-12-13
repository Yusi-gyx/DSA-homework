# Task 2-5 Summary: Hit Ratio vs. Performance

- Dataset: `poj.txt` | Hash: `good_hashing` | Table Size: `50023` | Insert: `45020` ($\alpha = 0.90$) | Query: `100000`

## Runtime & Query Average Probe Count

| Hit Ratio $p$ | `linear` (ms) | `quad` (ms) | `overflow` (ms) | `linear` Qry Probes | `quad` Qry Probes | `overflow` Qry Probes |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 39.40 | 26.80 | 4919.37 | 44.42 | 12.53 | 24208.55 |
| 0.25 | 35.18 | 25.34 | 4180.17 | 34.78 | 10.13 | 20202.08 |
| 0.50 | 31.31 | 24.33 | 3367.51 | 24.70 | 7.72 | 16252.76 |
| 0.75 | 29.31 | 23.96 | 2652.29 | 14.96 | 5.30 | 12207.62 |
| 1.00 | 23.36 | 23.09 | 1898.28 | 5.22 | 2.93 | 8229.85 |

## Linear Regression Verification ($E_{\text{qry}}(p) = a + b \cdot p$)

| Strategy | Intercept $a \approx E_{\text{miss}}$ | Slope $b \approx -(E_{\text{miss}} - E_{\text{hit}})$ | $R^2$ |
|---|---:|---:|---:|
| `linear` | 44.46 | -39.29 | 0.999960 |
| `quad` | 12.53 | -9.61 | 0.999990 |
| `overflow` | 24210.54 | -15980.74 | 0.999990 |
