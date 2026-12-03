# Q-error on synthetic (5000 queries)

| Estimator | Median | 90th | 95th | 99th | Max | Mean | MAE | Median time (ms) |
|---|---|---|---|---|---|---|---|---|
| PostgreSQL (ours) | 2.11 | 13.8 | 31.1 | 252 | 40,374 | 24.0 | 4,679,154 | 0.033 |
| PostgreSQL-extstats (ours) | 2.13 | 14.1 | 33.0 | 267 | 39,332 | 25.4 | 4,714,850 | 0.032 |
| PostgreSQL-stats1000 (ours) | 2.03 | 10.8 | 22.1 | 137 | 39,924 | 21.6 | 4,669,726 | 0.054 |
| PostgreSQL (paper) | 1.69 | 9.57 | 23.9 | 465 | 373,901 | 154 | - | - |
| Random Samp. (paper) | 1.89 | 19.2 | 53.4 | 587 | 272,501 | 125 | - | - |
| IB Join Samp. (paper) | 1.09 | 9.93 | 33.2 | 295 | 272,514 | 118 | - | - |
| MSCN (paper) | 1.18 | 3.32 | 6.84 | 30.5 | 1,322 | 2.89 | - | - |
