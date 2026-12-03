# Q-error on scale (500 queries)

| Estimator | Median | 90th | 95th | 99th | Max | Mean | MAE | Median time (ms) |
|---|---|---|---|---|---|---|---|---|
| PostgreSQL (ours) | 2.55 | 186 | 567 | 1,824 | 233,863 | 569 | 2,277,031,242 | 0.073 |
| PostgreSQL-extstats (ours) | 2.55 | 179 | 579 | 1,840 | 233,863 | 572 | 2,277,121,937 | 0.069 |
| PostgreSQL-stats1000 (ours) | 2.17 | 183 | 561 | 1,822 | 233,863 | 571 | 2,277,019,194 | 0.116 |
