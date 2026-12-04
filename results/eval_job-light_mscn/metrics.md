# Q-error on job-light (70 queries)

| Estimator | Median | 90th | 95th | 99th | Max | Mean | MAE | Median time (ms) |
|---|---|---|---|---|---|---|---|---|
| PostgreSQL (ours) | 6.93 | 157 | 806 | 3,064 | 3,535 | 162 | 200,160,298 | 0.202 |
| MSCN (ours) | 2.75 | 19.9 | 38.6 | 194 | 360 | 13.5 | 193,474,125 | 0.0574 |
| PostgreSQL (paper) | 7.93 | 164 | 1,104 | 2,912 | 3,477 | 174 | - | - |
| Random Samp. (paper) | 11.5 | 198 | 4,073 | 22,748 | 23,992 | 1,046 | - | - |
| IB Join Samp. (paper) | 1.59 | 150 | 3,198 | 14,309 | 15,775 | 590 | - | - |
| MSCN (paper) | 3.82 | 78.4 | 362 | 927 | 1,110 | 57.9 | - | - |
