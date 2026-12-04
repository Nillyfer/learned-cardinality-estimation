# Accuracy analysis

## Scope and conventions

Evaluated 500 matched queries for: PostgreSQL, MSCN.

These observations describe the supplied estimates only. Paper reference values are not reproduced MSCN predictions.

Q-error floors estimates and actual counts at 1; MAE uses the original counts (rows). Direction counts also use the original values. Percentiles use NumPy's default linear interpolation. Near-equal paired Q-errors are ties (rtol=1e-9, atol=1e-12).

Q-error is identical for cardinalities and selectivities with a shared positive denominator before flooring. Do not floor selectivity fractions at 1. MAE here measures rows, not selectivity error.

## Observations

- **PostgreSQL**: median Q-error 2.55, p95 567, max 2.34e+05; MAE 2.28e+09 rows. Underestimates: 343; overestimates: 153; exact: 4. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 230 at 4 joins (n=75).
- **MSCN**: median Q-error 1.51, p95 135, max 3.63e+03; MAE 2.27e+09 rows. Underestimates: 307; overestimates: 192; exact: 1. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 67.4 at 4 joins (n=75).

## Paired comparison

| estimator_a | estimator_b | n | a_wins | b_wins | ties | median_qerror_b_over_a |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | MSCN | 500 | 181 | 319 | 0 | 0.727407 |

Wins count lower Q-error on the same query. A b/a ratio above 1 favors estimator A. Win counts and median ratios do not establish statistical significance.

## Largest errors to investigate

| estimator | query_id | num_joins | true_card | est_card | qerror | direction |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | 394 | 4 | 233863 | 1 | 233863 | under |
| PostgreSQL | 433 | 0 | 1 | 6861 | 6861 | over |
| PostgreSQL | 288 | 4 | 2675867885 | 580641 | 4608.47 | under |
| MSCN | 53 | 4 | 464212226736 | 1.28022e+08 | 3626.05 | under |
| PostgreSQL | 149 | 4 | 1360323800 | 613845 | 2216.07 | under |
| PostgreSQL | 330 | 4 | 3350499434 | 1.72339e+06 | 1944.13 | under |
| PostgreSQL | 53 | 4 | 464212226736 | 2.54726e+08 | 1822.4 | under |
| PostgreSQL | 410 | 3 | 4681531 | 3020 | 1550.18 | under |
| PostgreSQL | 351 | 4 | 43130516885 | 2.78555e+07 | 1548.37 | under |
| PostgreSQL | 186 | 3 | 717716 | 467 | 1536.87 | under |
| PostgreSQL | 224 | 4 | 502001560 | 361687 | 1387.94 | under |
| MSCN | 163 | 4 | 108291310961 | 8.21895e+07 | 1317.58 | under |
| MSCN | 393 | 4 | 78771931233 | 7.81165e+07 | 1008.39 | under |
| MSCN | 135 | 4 | 77646617468 | 7.78773e+07 | 997.038 | under |
| MSCN | 351 | 4 | 43130516885 | 6.01775e+07 | 716.722 | under |
| MSCN | 20 | 4 | 75018948820 | 1.07392e+08 | 698.554 | under |
| MSCN | 360 | 4 | 78673022863 | 1.15079e+08 | 683.642 | under |
| MSCN | 4 | 4 | 44007524882 | 8.83654e+07 | 498.018 | under |
| MSCN | 145 | 4 | 9711831379 | 2.94011e+07 | 330.322 | under |
| MSCN | 396 | 4 | 17212051539 | 5.67509e+07 | 303.291 | under |

See per_query.csv and pairwise_queries.csv for all queries; worst_queries.csv includes up to ten per estimator. With --workload-file, SQL is included for inspecting filters and joins.

## Interpretation limits and next steps

- A high join-count median identifies a difficult group; it does not prove joins alone cause the errors. Inspect predicates, result sizes, sample counts and query plans before attributing a cause.
- Compare by_cardinality.csv alongside by_joins.csv. MAE is sensitive to large result sizes, while Q-error measures multiplicative error.
- Tail percentiles in small workloads (especially 70-query JOB-light) depend on very few queries. Report group sample counts and inspect the outliers.
- Matching IDs, labels and join counts is necessary but does not prove identical SQL or database snapshots. Record dataset version and generator settings; --workload-file checks the supplied labels and join counts.
- PostgreSQL planning time and MSCN inference time measure different operations. Timing columns are descriptive, not a controlled speed comparison.
- Evaluate MSCN on held-out queries and repeat training with multiple seeds before making robustness claims.
