# Accuracy analysis

## Scope and conventions

Evaluated 70 matched queries for: PostgreSQL, MSCN.

These observations describe the supplied estimates only. Paper reference values are not reproduced MSCN predictions.

Q-error floors estimates and actual counts at 1; MAE uses the original counts (rows). Direction counts also use the original values. Percentiles use NumPy's default linear interpolation. Near-equal paired Q-errors are ties (rtol=1e-9, atol=1e-12).

Q-error is identical for cardinalities and selectivities with a shared positive denominator before flooring. Do not floor selectivity fractions at 1. MAE here measures rows, not selectivity error.

## Observations

- **PostgreSQL**: median Q-error 6.93, p95 806, max 3.53e+03; MAE 2e+08 rows. Underestimates: 68; overestimates: 2; exact: 0. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 101 at 4 joins (n=12).
- **MSCN**: median Q-error 2.75, p95 38.6, max 360; MAE 1.93e+08 rows. Underestimates: 48; overestimates: 22; exact: 0. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 19.1 at 4 joins (n=12).

## Paired comparison

| estimator_a | estimator_b | n | a_wins | b_wins | ties | median_qerror_b_over_a |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | MSCN | 70 | 12 | 58 | 0 | 0.390887 |

Wins count lower Q-error on the same query. A b/a ratio above 1 favors estimator A. Win counts and median ratios do not establish statistical significance.

## Largest errors to investigate

| estimator | query_id | num_joins | true_card | est_card | qerror | direction |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | 67 | 4 | 1067496 | 302 | 3534.75 | under |
| PostgreSQL | 68 | 4 | 268172 | 94 | 2852.89 | under |
| PostgreSQL | 58 | 4 | 191935 | 104 | 1845.53 | under |
| PostgreSQL | 59 | 4 | 9537310863 | 9.09054e+06 | 1049.15 | under |
| PostgreSQL | 57 | 4 | 1352809555 | 2.6539e+06 | 509.743 | under |
| MSCN | 59 | 4 | 9537310863 | 2.64821e+07 | 360.141 | under |
| PostgreSQL | 41 | 3 | 206778521 | 1.09104e+06 | 189.524 | under |
| PostgreSQL | 40 | 3 | 512575801 | 3.13715e+06 | 163.389 | under |
| PostgreSQL | 42 | 3 | 625302823 | 3.99015e+06 | 156.712 | under |
| MSCN | 58 | 4 | 191935 | 1614 | 118.919 | under |
| PostgreSQL | 65 | 4 | 26718423 | 237811 | 112.352 | under |
| PostgreSQL | 66 | 4 | 15813608 | 177111 | 89.2864 | under |
| MSCN | 57 | 4 | 1352809555 | 1.82724e+07 | 74.0356 | under |
| MSCN | 69 | 4 | 258385218 | 5.95311e+06 | 43.4034 | under |
| MSCN | 60 | 4 | 492943940 | 1.50279e+07 | 32.8018 | under |
| MSCN | 67 | 4 | 1067496 | 42179 | 25.3087 | under |
| MSCN | 40 | 3 | 512575801 | 2.57292e+07 | 19.922 | under |
| MSCN | 42 | 3 | 625302823 | 3.1507e+07 | 19.8465 | under |
| MSCN | 61 | 4 | 32355583 | 2.50206e+06 | 12.9316 | under |
| MSCN | 62 | 3 | 81495003 | 6.68831e+06 | 12.1847 | under |

See per_query.csv and pairwise_queries.csv for all queries; worst_queries.csv includes up to ten per estimator. With --workload-file, SQL is included for inspecting filters and joins.

## Interpretation limits and next steps

- A high join-count median identifies a difficult group; it does not prove joins alone cause the errors. Inspect predicates, result sizes, sample counts and query plans before attributing a cause.
- Compare by_cardinality.csv alongside by_joins.csv. MAE is sensitive to large result sizes, while Q-error measures multiplicative error.
- Tail percentiles in small workloads (especially 70-query JOB-light) depend on very few queries. Report group sample counts and inspect the outliers.
- Matching IDs, labels and join counts is necessary but does not prove identical SQL or database snapshots. Record dataset version and generator settings; --workload-file checks the supplied labels and join counts.
- PostgreSQL planning time and MSCN inference time measure different operations. Timing columns are descriptive, not a controlled speed comparison.
- Evaluate MSCN on held-out queries and repeat training with multiple seeds before making robustness claims.
