# Accuracy analysis

## Scope and conventions

Evaluated 5000 matched queries for: PostgreSQL, PostgreSQL-extstats, PostgreSQL-stats1000.

These observations describe the supplied estimates only. Paper reference values are not reproduced MSCN predictions.

Q-error floors estimates and actual counts at 1; MAE uses the original counts (rows). Direction counts also use the original values. Percentiles use NumPy's default linear interpolation. Near-equal paired Q-errors are ties (rtol=1e-9, atol=1e-12).

Q-error is identical for cardinalities and selectivities with a shared positive denominator before flooring. Do not floor selectivity fractions at 1. MAE here measures rows, not selectivity error.

## Observations

- **PostgreSQL**: median Q-error 2.11, p95 31.1, max 4.04e+04; MAE 4.68e+06 rows. Underestimates: 3067; overestimates: 1924; exact: 9. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 3.42 at 2 joins (n=2315).
- **PostgreSQL-extstats**: median Q-error 2.13, p95 33, max 3.93e+04; MAE 4.71e+06 rows. Underestimates: 3079; overestimates: 1916; exact: 5. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 3.46 at 2 joins (n=2315).
- **PostgreSQL-stats1000**: median Q-error 2.03, p95 22.1, max 3.99e+04; MAE 4.67e+06 rows. Underestimates: 3280; overestimates: 1706; exact: 14. Actual zero counts: 0; estimates below 1: 0.
  The highest median Q-error by join count is 3.4 at 2 joins (n=2315).

## Paired comparison

| estimator_a | estimator_b | n | a_wins | b_wins | ties | median_qerror_b_over_a |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | PostgreSQL-extstats | 5000 | 2591 | 2074 | 335 | 1.00008 |
| PostgreSQL | PostgreSQL-stats1000 | 5000 | 1892 | 3085 | 23 | 0.994873 |
| PostgreSQL-extstats | PostgreSQL-stats1000 | 5000 | 1840 | 3144 | 16 | 0.99415 |

Wins count lower Q-error on the same query. A b/a ratio above 1 favors estimator A. Win counts and median ratios do not establish statistical significance.

## Largest errors to investigate

| estimator | query_id | num_joins | true_card | est_card | qerror | direction |
| --- | --- | --- | --- | --- | --- | --- |
| PostgreSQL | 4344 | 1 | 1 | 40374 | 40374 | over |
| PostgreSQL-stats1000 | 4344 | 1 | 1 | 39924 | 39924 | over |
| PostgreSQL-extstats | 4344 | 1 | 1 | 39332 | 39332 | over |
| PostgreSQL-extstats | 4969 | 2 | 10 | 51592 | 5159.2 | over |
| PostgreSQL-stats1000 | 4969 | 2 | 10 | 41394 | 4139.4 | over |
| PostgreSQL-extstats | 1290 | 1 | 1 | 4078 | 4078 | over |
| PostgreSQL | 4969 | 2 | 10 | 40399 | 4039.9 | over |
| PostgreSQL-extstats | 4492 | 0 | 23 | 92466 | 4020.26 | over |
| PostgreSQL-stats1000 | 4492 | 0 | 23 | 91139 | 3962.57 | over |
| PostgreSQL | 4492 | 0 | 23 | 87462 | 3802.7 | over |
| PostgreSQL-stats1000 | 1290 | 1 | 1 | 2692 | 2692 | over |
| PostgreSQL-extstats | 2394 | 1 | 102 | 237292 | 2326.39 | over |
| PostgreSQL-stats1000 | 2394 | 1 | 102 | 207347 | 2032.81 | over |
| PostgreSQL-stats1000 | 2108 | 1 | 18 | 34899 | 1938.83 | over |
| PostgreSQL | 2394 | 1 | 102 | 196488 | 1926.35 | over |
| PostgreSQL | 2108 | 1 | 18 | 34213 | 1900.72 | over |
| PostgreSQL-extstats | 2108 | 1 | 18 | 33989 | 1888.28 | over |
| PostgreSQL | 1290 | 1 | 1 | 1867 | 1867 | over |
| PostgreSQL | 1830 | 2 | 24445 | 14 | 1746.07 | under |
| PostgreSQL-extstats | 1830 | 2 | 24445 | 14 | 1746.07 | under |
| PostgreSQL-stats1000 | 2830 | 2 | 308 | 530945 | 1723.85 | over |
| PostgreSQL-extstats | 2830 | 2 | 308 | 526842 | 1710.53 | over |
| PostgreSQL | 2830 | 2 | 308 | 514855 | 1671.61 | over |
| PostgreSQL-extstats | 4885 | 0 | 273 | 455424 | 1668.22 | over |
| PostgreSQL | 4885 | 0 | 273 | 435919 | 1596.77 | over |
| PostgreSQL-stats1000 | 4885 | 0 | 273 | 434241 | 1590.63 | over |
| PostgreSQL-extstats | 409 | 1 | 1815 | 2.34714e+06 | 1293.19 | over |
| PostgreSQL-stats1000 | 409 | 1 | 1815 | 2.30186e+06 | 1268.24 | over |
| PostgreSQL | 409 | 1 | 1815 | 2.29406e+06 | 1263.94 | over |
| PostgreSQL-stats1000 | 3130 | 0 | 1814 | 2.27614e+06 | 1254.76 | over |

See per_query.csv and pairwise_queries.csv for all queries; worst_queries.csv includes up to ten per estimator. With --workload-file, SQL is included for inspecting filters and joins.

## Interpretation limits and next steps

- A high join-count median identifies a difficult group; it does not prove joins alone cause the errors. Inspect predicates, result sizes, sample counts and query plans before attributing a cause.
- Compare by_cardinality.csv alongside by_joins.csv. MAE is sensitive to large result sizes, while Q-error measures multiplicative error.
- Tail percentiles in small workloads (especially 70-query JOB-light) depend on very few queries. Report group sample counts and inspect the outliers.
- Matching IDs, labels and join counts is necessary but does not prove identical SQL or database snapshots. Record dataset version and generator settings; --workload-file checks the supplied labels and join counts.
- PostgreSQL planning time and MSCN inference time measure different operations. Timing columns are descriptive, not a controlled speed comparison.
- Evaluate MSCN on held-out queries and repeat training with multiple seeds before making robustness claims.
