# Accuracy analysis

## Scope and conventions

Evaluated 70 matched queries for: PostgreSQL, PostgreSQL-extstats, PostgreSQL-stats1000.

These observations describe the supplied estimates only. Paper reference values are not reproduced MSCN predictions.

Q-error floors estimates and actual counts at 1; MAE uses the original counts (rows). Direction counts also use the original values. Percentiles use NumPy's default linear interpolation. Near-equal paired Q-errors are ties (rtol=1e-9, atol=1e-12).

Q-error is identical for cardinalities and selectivities with a shared positive denominator before flooring. Do not floor selectivity fractions at 1. MAE here measures rows, not selectivity error.

## Observations

- **PostgreSQL**: median Q-error 6.93, p95 806, max 3.53e+03; MAE 2e+08 rows. Underestimates: 68; overestimates: 2; exact: 0. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 101 at 4 joins (n=12).
- **PostgreSQL-extstats**: median Q-error 8.09, p95 815, max 3.49e+03; MAE 2e+08 rows. Underestimates: 69; overestimates: 1; exact: 0. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 105 at 4 joins (n=12).
- **PostgreSQL-stats1000**: median Q-error 6.12, p95 825, max 1.67e+04; MAE 2e+08 rows. Underestimates: 70; overestimates: 0; exact: 0. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 99.4 at 4 joins (n=12).

## Paired comparison

| estimator_a | estimator_b | n | a_wins | b_wins | ties | median_qerror_b_over_a |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | PostgreSQL-extstats | 70 | 52 | 14 | 4 | 1.02257 |
| PostgreSQL | PostgreSQL-stats1000 | 70 | 37 | 31 | 2 | 1.0027 |
| PostgreSQL-extstats | PostgreSQL-stats1000 | 70 | 20 | 48 | 2 | 0.9792 |

Wins count lower Q-error on the same query. A b/a ratio above 1 favors estimator A. Win counts and median ratios do not establish statistical significance.

## Largest errors to investigate

| estimator | query_id | num_joins | true_card | est_card | qerror | direction |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL-stats1000 | 67 | 4 | 1067496 | 64 | 16679.6 | under |
| PostgreSQL-stats1000 | 68 | 4 | 268172 | 21 | 12770.1 | under |
| PostgreSQL-stats1000 | 58 | 4 | 191935 | 21 | 9139.76 | under |
| PostgreSQL | 67 | 4 | 1067496 | 302 | 3534.75 | under |
| PostgreSQL-extstats | 67 | 4 | 1067496 | 306 | 3488.55 | under |
| PostgreSQL | 68 | 4 | 268172 | 94 | 2852.89 | under |
| PostgreSQL-extstats | 68 | 4 | 268172 | 101 | 2655.17 | under |
| PostgreSQL-extstats | 58 | 4 | 191935 | 100 | 1919.35 | under |
| PostgreSQL | 58 | 4 | 191935 | 104 | 1845.53 | under |
| PostgreSQL-stats1000 | 59 | 4 | 9537310863 | 8.95344e+06 | 1065.21 | under |
| PostgreSQL-extstats | 59 | 4 | 9537310863 | 9.06786e+06 | 1051.77 | under |
| PostgreSQL | 59 | 4 | 9537310863 | 9.09054e+06 | 1049.15 | under |
| PostgreSQL-stats1000 | 57 | 4 | 1352809555 | 2.54289e+06 | 531.997 | under |
| PostgreSQL-extstats | 57 | 4 | 1352809555 | 2.56838e+06 | 526.716 | under |
| PostgreSQL | 57 | 4 | 1352809555 | 2.6539e+06 | 509.743 | under |
| PostgreSQL-extstats | 41 | 3 | 206778521 | 1.04858e+06 | 197.198 | under |
| PostgreSQL-stats1000 | 41 | 3 | 206778521 | 1.06039e+06 | 195.003 | under |
| PostgreSQL | 41 | 3 | 206778521 | 1.09104e+06 | 189.524 | under |
| PostgreSQL-stats1000 | 40 | 3 | 512575801 | 3.05422e+06 | 167.825 | under |
| PostgreSQL-extstats | 40 | 3 | 512575801 | 3.05612e+06 | 167.721 | under |
| PostgreSQL | 40 | 3 | 512575801 | 3.13715e+06 | 163.389 | under |
| PostgreSQL-stats1000 | 42 | 3 | 625302823 | 3.86481e+06 | 161.794 | under |
| PostgreSQL-extstats | 42 | 3 | 625302823 | 3.87137e+06 | 161.52 | under |
| PostgreSQL | 42 | 3 | 625302823 | 3.99015e+06 | 156.712 | under |
| PostgreSQL-extstats | 65 | 4 | 26718423 | 231275 | 115.527 | under |
| PostgreSQL | 65 | 4 | 26718423 | 237811 | 112.352 | under |
| PostgreSQL-stats1000 | 65 | 4 | 26718423 | 242734 | 110.073 | under |
| PostgreSQL-extstats | 66 | 4 | 15813608 | 168986 | 93.5794 | under |
| PostgreSQL | 66 | 4 | 15813608 | 177111 | 89.2864 | under |
| PostgreSQL-stats1000 | 66 | 4 | 15813608 | 178136 | 88.7727 | under |

See per_query.csv and pairwise_queries.csv for all queries; worst_queries.csv includes up to ten per estimator. With --workload-file, SQL is included for inspecting filters and joins.

## Interpretation limits and next steps

- A high join-count median identifies a difficult group; it does not prove joins alone cause the errors. Inspect predicates, result sizes, sample counts and query plans before attributing a cause.
- Compare by_cardinality.csv alongside by_joins.csv. MAE is sensitive to large result sizes, while Q-error measures multiplicative error.
- Tail percentiles in small workloads (especially 70-query JOB-light) depend on very few queries. Report group sample counts and inspect the outliers.
- Matching IDs, labels and join counts is necessary but does not prove identical SQL or database snapshots. Record dataset version and generator settings; --workload-file checks the supplied labels and join counts.
- PostgreSQL planning time and MSCN inference time measure different operations. Timing columns are descriptive, not a controlled speed comparison.
- Evaluate MSCN on held-out queries and repeat training with multiple seeds before making robustness claims.
