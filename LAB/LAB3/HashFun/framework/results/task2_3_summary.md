# Task 2-3 Summary: Runtime vs. Total Probe Count

## Part A: Task 2-1 Re-run (`N = 499883`, `linear_probe`)

| Case | `bad` Time (ms) | `good` Time (ms) | Time Ratio | `bad` Total Probes | `good` Total Probes | Probe Ratio |
|---|---:|---:|---:|---:|---:|---:|
| scale_10k | 474.18 | 8.18 | 57.97x | 111,690,258 | 20,263 | 5512.03x |
| scale_20k | 1925.69 | 7.28 | 264.69x | 473,673,411 | 40,992 | 11555.26x |
| scale_30k | 4453.05 | 11.87 | 375.12x | 1,084,402,584 | 62,430 | 17369.90x |
| scale_50k | 12619.76 | 22.39 | 563.72x | 3,056,411,027 | 107,076 | 28544.31x |
| hit100_30k | 3491.43 | 12.29 | 284.09x | 859,731,588 | 61,900 | 13889.04x |
| hit000_30k | 5337.19 | 16.53 | 322.90x | 1,307,602,899 | 62,953 | 20771.10x |

## Part B: Task 2-2 Re-run (`N = 50023`, `good_hashing`, `overflow_ratio = 0.4`)

| Case | `linear` Time (ms) | `quad` Time (ms) | `overflow` Time (ms) | `linear` Probes | `quad` Probes | `overflow` Probes | `lin/quad` Time | `lin/quad` Probes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| t22_low_zipf | 27.01 | 26.26 | 26.53 | 206,357 | 206,368 | 796,855 | 1.03x | 1.00x |
| t22_low_uniform | 29.78 | 28.59 | 60.02 | 222,785 | 222,882 | 16,833,056 | 1.04x | 1.00x |
| t22_mid_uniform | 19.32 | 17.81 | 1235.09 | 238,220 | 220,666 | 554,048,586 | 1.08x | 1.08x |
| t22_high_miss | 42.92 | 29.88 | 6376.40 | 4,677,541 | 1,386,024 | 2,790,942,740 | 1.44x | 3.37x |
