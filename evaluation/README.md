# Accuracy comparison — Linus

This part of the project scores exported estimates. You do **not** need a local IMDb
database, PostgreSQL server, or trained model to run it. You need result CSVs for the
same workload and dataset snapshot. PostgreSQL and MSCN predictions are now included for
JOB-light, synthetic and scale. Start with [the comparison findings](../results/mscn_comparison/README.md).
The paper's numbers remain separately labeled historical references.

## Install and run

From the repository root, use Python 3.9+:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r evaluation/requirements.txt

# Optional: compare three PostgreSQL configurations on JOB-light.
python3 -m evaluation.evaluate \
  results/postgres_job-light.csv \
  results/postgres_extstats_job-light.csv \
  results/postgres_stats1000_job-light.csv \
  --names PostgreSQL PostgreSQL-extstats PostgreSQL-stats1000 \
  --workload job-light --out-dir results/eval_job-light
```

For `synthetic` or `scale`, replace every `job-light` in that command with the desired
workload. Evaluate workloads separately: their query IDs overlap. A single input file
is also supported for inspecting a baseline.

Run the main PostgreSQL-versus-MSCN comparison using the supplied predictions:

```bash
python3 -m evaluation.evaluate \
  results/postgres_job-light.csv results/mscn_job-light.csv \
  --names PostgreSQL MSCN --workload job-light \
  --workload-file workloads/job-light.csv \
  --out-dir results/eval_job-light_mscn
```

To regenerate all three main comparisons:

```bash
for workload in job-light synthetic scale; do
  python3 -m evaluation.evaluate \
    "results/postgres_${workload}.csv" "results/mscn_${workload}.csv" \
    --names PostgreSQL MSCN --workload "$workload" \
    --workload-file "workloads/${workload}.csv" \
    --out-dir "results/eval_${workload}_mscn"
done
```

The saved results include training-query overlap in JOB-light and scale. Regenerate
the overlap audit and comparison excluding those queries with:

```bash
python3 -m evaluation.audit_overlap
```

The existing `eval_job-light`, `eval_synthetic` and `eval_scale` directories contain
PostgreSQL-only configuration comparisons. The new `_mscn` directories contain the
main PostgreSQL-versus-MSCN results. The overview in `results/mscn_comparison/README.md`
is an interpretation of the saved run; review it if predictions change.

If predictions are still in the original MSCN output format, first use the existing converter:

```bash
python3 mscn/convert_predictions.py /path/to/predictions_job-light.csv \
  /path/to/workloads/job-light.csv --out results/mscn_job-light.csv
```

Optionally add `--workload-file /path/to/workloads/job-light.csv` to the evaluator.
This checks query IDs, true counts and join counts against the workload and includes
SQL in the per-query diagnostics. `--workload job-light` alone is a display/reference
label; it does not check that the input really is JOB-light.

## Handoff agreement

Each estimator exports the existing shared format:

```csv
query_id,num_joins,true_card,est_card,est_time_ms
0,2,715,169.0,0.419
```

- IDs are zero-based workload line numbers; row order may differ between exports.
- `true_card` is the actual result cardinality from the matching workload snapshot.
- `est_card` is a nonnegative predicted **row count**, not a normalized neural-network
  output, selectivity fraction, or `COUNT(*)` aggregate's one-row output.
- `est_time_ms` may be blank. PostgreSQL planning and MSCN inference timings are not
  directly comparable; rigorous timing experiments belong to the cost evaluation.
- Every file must contain the same unique IDs, true counts and join counts. The script
  rejects missing queries, duplicate names/IDs, nonfinite values and invalid counts.
- Keep dataset version, workload source/revision, PostgreSQL version/statistics settings,
  and MSCN training configuration/seed with the experiment records. The output manifest
  records input SHA-256 hashes and analysis package versions, but cannot recover these
  upstream settings from CSVs. Matching labels cannot prove matching database contents.

## Outputs

| File | Use |
|---|---|
| `metrics.csv`, `metrics.md` | Count; Q-error median, p90, p95, p99, max, mean; MAE; available timing |
| `by_joins.csv` | Metrics and sample counts per join count |
| `by_cardinality.csv` | Metrics by actual result-size range |
| `per_query.csv` | Every estimate, Q-error, absolute error, direction, optional SQL |
| `worst_queries.csv` | Up to ten largest Q-errors per estimator |
| `pairwise.csv` | Query-level wins/losses/ties for every estimator pair |
| `pairwise_queries.csv` | Individual paired Q-errors and ratios; `a`/`b` identifies the winner |
| `analysis.md` | Generated observations, outlier table and interpretation limits |
| `manifest.json` | Input hashes, workload label, runtime versions and metric conventions |
| `qerror_boxplot.png` | Distribution on a log scale, including outliers |
| `qerror_by_joins.png` | Signed log10 estimate/actual ratio by joins; outliers hidden for readability |
| `qerror_cdf.png` | Percentage of queries at or below each Q-error |

Use a distinct output directory for each experiment; rerunning replaces its report files.
CSV metrics retain numerical precision; Markdown tables round for readability.

## Metric definitions and interpretation

For positive counts, Q-error is `max(estimate / actual, actual / estimate)`; 1 is perfect.
Our zero policy floors both counts at 1 before computing Q-error. Thus a prediction of
0 and an actual count of 1 receive Q-error 1. Consult zero counts and the unmodified
absolute errors too. This is an explicit evaluation convention, not a claim that the
paper evaluated empty-result queries. Percentiles use linear interpolation.

MAE is `mean(abs(estimate - actual))` on **unmodified row counts**. Large results can
dominate MAE. Q-error has the same value for cardinalities and selectivities when both
are divided by the same positive reference population (before applying any floor).
Never apply the floor-at-one policy directly to fractions. MAE here is in rows.

For analysis, compare central accuracy and tail error separately. A method may win on
more queries while having a worse maximum. Use join-count and result-size breakdowns,
then inspect the largest disagreements in `pairwise_queries.csv`. A ratio
`qerror_b_over_a > 1` favors A; below 1 favors B. Ties use rtol=1e-9 and atol=1e-12.

Do not infer causes such as correlation solely from a graph. Inspect the corresponding
SQL, predicates, plans and sample behavior. Include group sizes: JOB-light has only
70 queries, and its p99/max describe a handful of observations. Repeated MSCN seeds
and controlled statistics collection are needed to assess variability. Do not pool
multiple seeds as though they were independent benchmark queries.

## Verification

```bash
python3 -m unittest evaluation.test_evaluate evaluation.test_overlap -v
```

Tests cover hand-calculated metrics, zeros, row alignment, invalid inputs, workload
verification and a full CLI run producing tables and figures. Artificial fixture
predictions are used only inside temporary test directories.
