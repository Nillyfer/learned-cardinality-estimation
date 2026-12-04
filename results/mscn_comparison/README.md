# PostgreSQL versus MSCN — accuracy findings

Prepared for Linus's accuracy-comparison contribution, 2026-12-04.

**MSCN has lower overall median, tail Q-error and MAE than the default PostgreSQL
baseline on all three supplied workloads. It does not win every query.** Some test
queries also occur in the training corpus, so report the full benchmark and the
comparison excluding those overlaps together. MSCN's advantage remains after exclusion.

## What was compared and verified

The main comparison uses `results/postgres_<workload>.csv` and
`results/mscn_<workload>.csv`. PostgreSQL-only configuration experiments remain in the
older `eval_<workload>` folders. The main pairwise outputs are:

- [JOB-light results](../eval_job-light_mscn/analysis.md), [metrics](../eval_job-light_mscn/metrics.md)
- [Synthetic results](../eval_synthetic_mscn/analysis.md), [metrics](../eval_synthetic_mscn/metrics.md)
- [Scale results](../eval_scale_mscn/analysis.md), [metrics](../eval_scale_mscn/metrics.md)

All result files pass checks for matching unique query IDs, true cardinalities and join
counts against the checked-in workloads. Converted MSCN predictions match the raw
exports exactly, and recomputed Q-error summaries match the saved training logs.
`validation.json` records these checks and source hashes. Labels are supplied benchmark
counts; we did not rerun SQL against a live IMDb database to independently verify them.

The saved logs show 90,000 training queries, 10,000 validation queries and 100 epochs.
These are one saved set of model predictions per workload, not a multi-seed average.
The training script defaults to seed 0, but the logs do not record the complete launch
command. Do not infer every training setting solely from current defaults.

## Full-workload results

Lower is better. Q-error is a multiplicative factor with 1 meaning exact; MAE is in rows.
The evaluator floors counts at 1 for Q-error and uses unmodified counts for MAE.
Percentiles use linear interpolation. Tables here round for readability; CSVs retain precision.

| workload | estimator | n | median | p90 | p95 | p99 | max | mae |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| job-light | PostgreSQL | 70 | 6.9305 | 157.379 | 806.415 | 3064.27 | 3534.75 | 2.0016e+08 |
| job-light | MSCN | 70 | 2.74582 | 19.854 | 38.6327 | 193.698 | 360.141 | 1.93474e+08 |
| synthetic | PostgreSQL | 5000 | 2.11291 | 13.8377 | 31.125 | 252.5 | 40374 | 4.67915e+06 |
| synthetic | MSCN | 5000 | 1.22125 | 3.69668 | 8 | 33.0033 | 2515.25 | 1.93902e+06 |
| scale | PostgreSQL | 500 | 2.54771 | 185.768 | 566.76 | 1823.61 | 233863 | 2.27703e+09 |
| scale | MSCN | 500 | 1.5127 | 40.0446 | 134.703 | 698.736 | 3626.05 | 2.27445e+09 |

On JOB-light, the median Q-error falls from **6.93 to 2.75** (2.52-fold lower), and
p95 falls from **806.41 to 38.63** (20.87-fold lower). MSCN wins 58 of 70 individual
queries. Synthetic has a median of 1.22 versus 2.11 and p95 of 8.00 versus 31.13.
Scale has a median of 1.51 versus 2.55 and p95 of 134.70 versus 566.76.

These are accuracy comparisons, not query execution speedups. PostgreSQL planning time
and batch-average MSCN inference time measure different operations; do not interpret
the timing columns as a controlled latency comparison.

## Training overlap and sensitivity analysis

The current loader trains on the first 90,000 rows of `data/train.csv` and validates on
the next 10,000 for these run sizes. The audit compares sorted table/alias strings, join
expressions and predicate triples, ignoring their ordering and excluding labels from
the identity key. Matching queries also have consistent labels. It does not detect all
logically equivalent SQL rewrites, so zero detected matches is not proof of all possible
forms of separation.

| workload | queries | training_matches | validation_matches | remaining_queries |
| --- | --- | --- | --- | --- |
| job-light | 70 | 10 | 0 | 60 |
| synthetic | 5000 | 0 | 0 | 5000 |
| scale | 500 | 181 | 0 | 319 |

JOB-light has **10/70 training overlaps**; scale has **181/500**. No training overlap was
detected for synthetic and no validation overlap was detected for any workload. Exact
IDs and an example matching training-row ID are in `overlap_queries.csv`.

For a sensitivity check, we excluded those queries from **both** estimators, without
retraining or changing the original benchmark files:

| workload | estimator | n | median | p95 | max | mae |
| --- | --- | --- | --- | --- | --- | --- |
| job-light | PostgreSQL | 60 | 9.49158 | 1088.97 | 3534.75 | 2.29312e+08 |
| job-light | MSCN | 60 | 3.77276 | 44.935 | 360.141 | 2.24028e+08 |
| synthetic | PostgreSQL | 5000 | 2.11291 | 31.125 | 40374 | 4.67915e+06 |
| synthetic | MSCN | 5000 | 1.22125 | 8 | 2515.25 | 1.93902e+06 |
| scale | PostgreSQL | 319 | 6.18082 | 927.434 | 233863 | 3.56537e+09 |
| scale | MSCN | 319 | 2.47532 | 205.264 | 3626.05 | 3.56248e+09 |

The conclusion remains: on the 60 remaining JOB-light queries, MSCN's median/p95 are
**3.77/44.94**, versus PostgreSQL's **9.49/1088.97**; on the 319 remaining scale queries,
MSCN's median/p95 are **2.48/205.26**, versus **6.18/927.43**. Removing overlap changes
query composition, so these are different subsets, not a controlled estimate of the
effect of memorization. A clean retraining experiment would be needed for that claim.

| workload | subset | n | postgres_wins | mscn_wins | ties |
| --- | --- | --- | --- | --- | --- |
| job-light | all | 70 | 12 | 58 | 0 |
| job-light | excluding_overlap | 60 | 10 | 50 | 0 |
| synthetic | all | 5000 | 1527 | 3471 | 2 |
| synthetic | excluding_overlap | 5000 | 1527 | 3471 | 2 |
| scale | all | 500 | 181 | 319 | 0 |
| scale | excluding_overlap | 319 | 77 | 242 | 0 |

Wins count lower Q-error on the same query; ties use the evaluator's numerical tolerance.

## Where each method performs well or poorly

**Complex joins show large improvements, but remain difficult.** In full JOB-light,
median Q-error for three joins drops from 25.62 to 5.22, and for four joins from 100.82
to 19.12. For the three one-join queries, PostgreSQL is better in the median: 1.09
versus MSCN's 2.19. That subgroup is too small to generalize to all one-join queries.
On scale, zero-join median Q-error favors PostgreSQL (1.01 versus 1.19), while
four-join median Q-error favors MSCN (67.42 versus 229.55). All group sizes and metrics
are in each workload's `by_joins.csv`.

**Concrete examples (zero-based JOB-light query IDs):**

| Query | Actual rows | PostgreSQL estimate / Q-error | MSCN estimate / Q-error | Observation |
| --- | ---: | ---: | ---: | --- |
| 68 | 268,172 | 94 / 2852.89 | 24,123 / 11.12 | Large MSCN improvement on a four-join query with keyword 7084 and a year range; both underestimate. |
| 31 | 14,102 | 5,536 / 2.55 | 1,381 / 10.21 | PostgreSQL is better on a two-join query filtering keyword 398 and company type 2. |
| 59 | 9,537,310,863 | 9,090,544 / 1049.15 | 26,482,128 / 360.14 | Both badly underestimate this very large four-join result. |

SQL for these and all other queries is included in `per_query.csv` and `worst_queries.csv`.
The patterns are consistent with learned estimates handling some join dependencies
better, but the error tables alone do not establish the causal role of correlation.

**MAE tells a different part of the story.** On JOB-light it improves by only about
3.34%, despite the large Q-error gains. On scale it improves by only about 0.11%.
Very large results dominate absolute error: query 59 alone misses billions of rows
under both methods. In the scale four-join subgroup, MSCN's MAE is slightly worse even
though its Q-error distribution is better. Keep both metrics in the report.

The maximum training cardinality is 460,456,073; five JOB-light and 47 scale queries
exceed it. The model's sigmoid output and inverse normalization constrain its output
range, which is a structural limitation for very large results. This does not explain
all error; it helps explain why huge results remain challenging.

## Figures to use in the presentation

![JOB-light Q-error distribution](../eval_job-light_mscn/qerror_boxplot.png)

![JOB-light error by join count](../eval_job-light_mscn/qerror_by_joins.png)

These figures use the full JOB-light workload. Mention the 10 training overlaps and
show the excluding-overlap table alongside the main result. There are also CDFs and
matching figures for synthetic and scale in their result directories.

## Reproduction and report guidance

Follow [evaluation/README.md](../../evaluation/README.md) to rerun all three comparisons.
Then regenerate the overlap tables from the repository root:

```bash
python3 -m evaluation.audit_overlap
```

`summary.csv` and this narrative summarize the saved full-workload run; review/update
them if predictions change. The overlap script regenerates `metrics_by_subset.csv`,
`wins_by_subset.csv`, `overlap_summary.csv`, `overlap_queries.csv` and its input manifest.

In the report, present the full metrics, the overlap check and sensitivity results,
join-count breakdowns, and both a success and failure example. Describe this as a
reproduction using the supplied public workloads, not an exact recreation of the
paper's experiment: the checked-in synthetic/scale join-count distributions differ
from the paper's Table 1 (also noted in `CHALLENGES.md`). JOB-light is small, tail
percentiles depend on a few queries, and these comparisons do not establish significance
across random seeds. The separate training-size extension provides seed variation;
it should not be silently mixed into the main baseline run.
