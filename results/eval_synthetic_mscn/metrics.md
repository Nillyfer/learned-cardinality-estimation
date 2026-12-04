# Q-error on synthetic (5000 queries)

| Estimator | Median | 90th | 95th | 99th | Max | Mean | MAE | Median time (ms) |
|---|---|---|---|---|---|---|---|---|
| PostgreSQL (ours) | 2.11 | 13.8 | 31.1 | 252 | 40,374 | 24.0 | 4,679,154 | 0.033 |
| MSCN (ours) | 1.22 | 3.7 | 8 | 33.0 | 2,515 | 3.29 | 1,939,025 | 0.0113 |
| PostgreSQL (paper) | 1.69 | 9.57 | 23.9 | 465 | 373,901 | 154 | - | - |
| Random Samp. (paper) | 1.89 | 19.2 | 53.4 | 587 | 272,501 | 125 | - | - |
| IB Join Samp. (paper) | 1.09 | 9.93 | 33.2 | 295 | 272,514 | 118 | - | - |
| MSCN (paper) | 1.18 | 3.32 | 6.84 | 30.5 | 1,322 | 2.89 | - | - |
