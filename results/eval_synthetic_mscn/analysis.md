# Accuracy analysis

## Scope and conventions

Evaluated 5000 matched queries for: PostgreSQL, MSCN.

These observations describe the supplied estimates only. Paper reference values are not reproduced MSCN predictions.

Q-error floors estimates and actual counts at 1; MAE uses the original counts (rows). Direction counts also use the original values. Percentiles use NumPy's default linear interpolation. Near-equal paired Q-errors are ties (rtol=1e-9, atol=1e-12).

Q-error is identical for cardinalities and selectivities with a shared positive denominator before flooring. Do not floor selectivity fractions at 1. MAE here measures rows, not selectivity error.

## Observations

- **PostgreSQL**: median Q-error 2.11, p95 31.1, max 4.04e+04; MAE 4.68e+06 rows. Underestimates: 3067; overestimates: 1924; exact: 9. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 3.42 at 2 joins (n=2315).
- **MSCN**: median Q-error 1.22, p95 8, max 2.52e+03; MAE 1.94e+06 rows. Underestimates: 2624; overestimates: 2366; exact: 10. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 1.27 at 1 joins (n=1411).

## Paired comparison

| estimator_a | estimator_b | n | a_wins | b_wins | ties | median_qerror_b_over_a |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | MSCN | 5000 | 1527 | 3471 | 2 | 0.677935 |

Wins count lower Q-error on the same query. A b/a ratio above 1 favors estimator A. Win counts and median ratios do not establish statistical significance.

## Largest errors to investigate

| estimator | query_id | num_joins | true_card | est_card | qerror | direction |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | 4344 | 1 | 1 | 40374 | 40374 | over |
| PostgreSQL | 4969 | 2 | 10 | 40399 | 4039.9 | over |
| PostgreSQL | 4492 | 0 | 23 | 87462 | 3802.7 | over |
| MSCN | 3909 | 2 | 8 | 20122 | 2515.25 | over |
| PostgreSQL | 2394 | 1 | 102 | 196488 | 1926.35 | over |
| PostgreSQL | 2108 | 1 | 18 | 34213 | 1900.72 | over |
| PostgreSQL | 1290 | 1 | 1 | 1867 | 1867 | over |
| PostgreSQL | 1830 | 2 | 24445 | 14 | 1746.07 | under |
| PostgreSQL | 2830 | 2 | 308 | 514855 | 1671.61 | over |
| PostgreSQL | 4885 | 0 | 273 | 435919 | 1596.77 | over |
| PostgreSQL | 409 | 1 | 1815 | 2.29406e+06 | 1263.94 | over |
| MSCN | 4311 | 2 | 1 | 252 | 252 | over |
| MSCN | 1927 | 2 | 3 | 478 | 159.333 | over |
| MSCN | 1830 | 2 | 24445 | 162 | 150.895 | under |
| MSCN | 2108 | 1 | 18 | 2686 | 149.222 | over |
| MSCN | 3431 | 1 | 1 | 134 | 134 | over |
| MSCN | 3291 | 1 | 1 | 131 | 131 | over |
| MSCN | 1806 | 2 | 1 | 124 | 124 | over |
| MSCN | 4622 | 2 | 13 | 1597 | 122.846 | over |
| MSCN | 2224 | 0 | 1 | 99 | 99 | over |

See per_query.csv and pairwise_queries.csv for all queries; worst_queries.csv includes up to ten per estimator. With --workload-file, SQL is included for inspecting filters and joins.

## Interpretation limits and next steps

- A high join-count median identifies a difficult group; it does not prove joins alone cause the errors. Inspect predicates, result sizes, sample counts and query plans before attributing a cause.
- Compare by_cardinality.csv alongside by_joins.csv. MAE is sensitive to large result sizes, while Q-error measures multiplicative error.
- Tail percentiles in small workloads (especially 70-query JOB-light) depend on very few queries. Report group sample counts and inspect the outliers.
- Matching IDs, labels and join counts is necessary but does not prove identical SQL or database snapshots. Record dataset version and generator settings; --workload-file checks the supplied labels and join counts.
- PostgreSQL planning time and MSCN inference time measure different operations. Timing columns are descriptive, not a controlled speed comparison.
- Evaluate MSCN on held-out queries and repeat training with multiple seeds before making robustness claims.
