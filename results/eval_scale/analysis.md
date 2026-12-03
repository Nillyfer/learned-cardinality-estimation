# Accuracy analysis

## Scope and conventions

Evaluated 500 matched queries for: PostgreSQL, PostgreSQL-extstats, PostgreSQL-stats1000.

These observations describe the supplied estimates only. Paper reference values are not reproduced MSCN predictions.

Q-error floors estimates and actual counts at 1; MAE uses the original counts (rows). Direction counts also use the original values. Percentiles use NumPy's default linear interpolation. Near-equal paired Q-errors are ties (rtol=1e-9, atol=1e-12).

Q-error is identical for cardinalities and selectivities with a shared positive denominator before flooring. Do not floor selectivity fractions at 1. MAE here measures rows, not selectivity error.

## Observations

- **PostgreSQL**: median Q-error 2.55, p95 567, max 2.34e+05; MAE 2.28e+09 rows. Underestimates: 343; overestimates: 153; exact: 4. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 230 at 4 joins (n=75).
- **PostgreSQL-extstats**: median Q-error 2.55, p95 579, max 2.34e+05; MAE 2.28e+09 rows. Underestimates: 369; overestimates: 129; exact: 2. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 195 at 4 joins (n=75).
- **PostgreSQL-stats1000**: median Q-error 2.17, p95 561, max 2.34e+05; MAE 2.28e+09 rows. Underestimates: 352; overestimates: 139; exact: 9. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 230 at 4 joins (n=75).

## Paired comparison

| estimator_a | estimator_b | n | a_wins | b_wins | ties | median_qerror_b_over_a |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | PostgreSQL-extstats | 500 | 286 | 193 | 21 | 1.00181 |
| PostgreSQL | PostgreSQL-stats1000 | 500 | 200 | 293 | 7 | 0.996495 |
| PostgreSQL-extstats | PostgreSQL-stats1000 | 500 | 150 | 346 | 4 | 0.991992 |

Wins count lower Q-error on the same query. A b/a ratio above 1 favors estimator A. Win counts and median ratios do not establish statistical significance.

## Largest errors to investigate

| estimator | query_id | num_joins | true_card | est_card | qerror | direction |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL-stats1000 | 394 | 4 | 233863 | 1 | 233863 | under |
| PostgreSQL-extstats | 394 | 4 | 233863 | 1 | 233863 | under |
| PostgreSQL | 394 | 4 | 233863 | 1 | 233863 | under |
| PostgreSQL-stats1000 | 433 | 0 | 1 | 7284 | 7284 | over |
| PostgreSQL-extstats | 433 | 0 | 1 | 7199 | 7199 | over |
| PostgreSQL | 433 | 0 | 1 | 6861 | 6861 | over |
| PostgreSQL-extstats | 288 | 4 | 2675867885 | 566921 | 4720 | under |
| PostgreSQL | 288 | 4 | 2675867885 | 580641 | 4608.47 | under |
| PostgreSQL-stats1000 | 288 | 4 | 2675867885 | 583819 | 4583.39 | under |
| PostgreSQL-stats1000 | 149 | 4 | 1360323800 | 601056 | 2263.22 | under |
| PostgreSQL-extstats | 410 | 3 | 4681531 | 2093 | 2236.76 | under |
| PostgreSQL | 149 | 4 | 1360323800 | 613845 | 2216.07 | under |
| PostgreSQL-stats1000 | 330 | 4 | 3350499434 | 1.68612e+06 | 1987.1 | under |
| PostgreSQL-extstats | 330 | 4 | 3350499434 | 1.68662e+06 | 1986.52 | under |
| PostgreSQL | 330 | 4 | 3350499434 | 1.72339e+06 | 1944.13 | under |
| PostgreSQL-extstats | 53 | 4 | 464212226736 | 2.52446e+08 | 1838.86 | under |
| PostgreSQL | 53 | 4 | 464212226736 | 2.54726e+08 | 1822.4 | under |
| PostgreSQL-stats1000 | 53 | 4 | 464212226736 | 2.54946e+08 | 1820.82 | under |
| PostgreSQL-extstats | 149 | 4 | 1360323800 | 752043 | 1808.84 | under |
| PostgreSQL-extstats | 186 | 3 | 717716 | 461 | 1556.87 | under |
| PostgreSQL | 410 | 3 | 4681531 | 3020 | 1550.18 | under |
| PostgreSQL | 351 | 4 | 43130516885 | 2.78555e+07 | 1548.37 | under |
| PostgreSQL-stats1000 | 296 | 4 | 41554 | 27 | 1539.04 | under |
| PostgreSQL | 186 | 3 | 717716 | 467 | 1536.87 | under |
| PostgreSQL-stats1000 | 351 | 4 | 43130516885 | 2.81013e+07 | 1534.82 | under |
| PostgreSQL-extstats | 13 | 4 | 994094709 | 657880 | 1511.06 | under |
| PostgreSQL-stats1000 | 101 | 3 | 8966 | 6 | 1494.33 | under |
| PostgreSQL-extstats | 351 | 4 | 43130516885 | 3.06764e+07 | 1405.98 | under |
| PostgreSQL | 224 | 4 | 502001560 | 361687 | 1387.94 | under |
| PostgreSQL-stats1000 | 224 | 4 | 502001560 | 362665 | 1384.2 | under |

See per_query.csv and pairwise_queries.csv for all queries; worst_queries.csv includes up to ten per estimator. With --workload-file, SQL is included for inspecting filters and joins.

## Interpretation limits and next steps

- A high join-count median identifies a difficult group; it does not prove joins alone cause the errors. Inspect predicates, result sizes, sample counts and query plans before attributing a cause.
- Compare by_cardinality.csv alongside by_joins.csv. MAE is sensitive to large result sizes, while Q-error measures multiplicative error.
- Tail percentiles in small workloads (especially 70-query JOB-light) depend on very few queries. Report group sample counts and inspect the outliers.
- Matching IDs, labels and join counts is necessary but does not prove identical SQL or database snapshots. Record dataset version and generator settings; --workload-file checks the supplied labels and join counts.
- PostgreSQL planning time and MSCN inference time measure different operations. Timing columns are descriptive, not a controlled speed comparison.
- Evaluate MSCN on held-out queries and repeat training with multiple seeds before making robustness claims.
