# Learned Cardinality Estimation

Reproduction of **MSCN** from Kipf et al., *Learned Cardinalities: Estimating Correlated Joins with
Deep Learning* (CIDR 2019, [arXiv:1809.00677](https://arxiv.org/abs/1809.00677)), compared against
PostgreSQL's built-in cardinality estimator on the IMDb dataset.

This README covers the **PostgreSQL baseline**. For Linus's accuracy comparison scripts,
metrics, graphs, input requirements and analysis workflow, see [evaluation/README.md](evaluation/README.md).
Accuracy evaluation runs on exported CSVs without a local IMDb database or trained model.
The completed [PostgreSQL-versus-MSCN accuracy comparison](results/mscn_comparison/README.md)
includes all three workloads, figures, per-query diagnostics and interpretation.

## Repository layout

| Folder | Contents |
|---|---|
| `postgres/` | IMDb loader, PostgreSQL estimate collection, multicolumn statistics |
| `common/` | Workload parser and the shared result format |
| `mscn/` | Adapted MSCN training code and upstream license |
| `data/` | MSCN training queries, sample bitmaps, and column ranges |
| `workloads/` | MSCN job-light, synthetic, and scale benchmark inputs |
| `results/` | Output CSV files |
| `evaluation/` | Accuracy metrics, plots, paired comparisons and analysis reports |

The MSCN benchmark inputs are included under the [upstream MIT license](mscn/LICENSE-mscn).

## 1. Requirements

- PostgreSQL 16 (or newer)
- Python 3.9+
- Git
  
## 2. Setup

```bash
mkdir -p ~/project && cd ~/project

# This repository
git clone https://github.com/Nillyfer/learned-cardinality-estimation.git

# IMDb schema and foreign-key indexes
git clone https://github.com/gregrahn/join-order-benchmark.git

# Python packages
cd learned-cardinality-estimation
python3 -m pip install -r requirements.txt
```

Expected layout:
```
project/
├── learned-cardinality-estimation/   <- this repository
│   ├── data/                         <- MSCN training inputs
│   └── workloads/                    <- MSCN test inputs
├── join-order-benchmark/             <- schema.sql, fkindexes.sql
└── imdb_csv/                         <- unpacked IMDb data (step 3)
```

All commands below are run from inside `learned-cardinality-estimation/`.

## 3. Load the IMDb dataset

The dataset is the 2013 IMDb snapshot used by the Join Order Benchmark (JOB). It is distributed
by CWI for query-optimizer research only, so it is **not** included in this repository.

```bash
cd ~/project
curl -O https://event.cwi.nl/da/job/imdb.tgz        # ~1.2 GB
mkdir imdb_csv && tar -xzf imdb.tgz -C imdb_csv     # 21 CSV files

cd learned-cardinality-estimation
bash postgres/load_imdb.sh ~/project/imdb_csv ~/project/join-order-benchmark imdb
```

The script creates the `imdb` database, loads all 21 tables, builds the foreign-key indexes, runs
`ANALYZE`, and prints row counts. Expected counts for the tables used by the workloads:

| Table | Rows |
|---|---|
| title | 2,528,312 |
| movie_companies | 2,609,129 |
| cast_info | 36,244,344 |
| movie_info | 14,835,720 |
| movie_info_idx | 1,380,035 |
| movie_keyword | 4,523,930 |

## 4. Collect PostgreSQL's estimates

```bash
python3 postgres/pg_estimates.py workloads/job-light.csv \
    --dsn "dbname=imdb" --out results/postgres_job-light.csv

python3 postgres/pg_estimates.py workloads/synthetic.csv \
    --dsn "dbname=imdb" --out results/postgres_synthetic.csv

python3 postgres/pg_estimates.py workloads/scale.csv \
    --dsn "dbname=imdb" --out results/postgres_scale.csv
```

For each query, the script runs `EXPLAIN (FORMAT JSON, SUMMARY)` and records PostgreSQL's
estimated row count and planning time. No query is executed; the true cardinalities come from the
workload files.

| Workload | Queries | Joins |
|---|---|---|
| `job-light` | 70 | 1-4 |
| `synthetic` | 5,000 | 0-2 |
| `scale` | 500 | 0-4 |

Options:
- `--psql "psql -d imdb"`: use the `psql` client instead of psycopg
- `--analyze`: run `ANALYZE` on the workload tables first
- `--stats-target N`: set `default_statistics_target` (histogram detail, default 100) before `ANALYZE`
- `--repeats N`: number of `EXPLAIN` runs per query; the median planning time is kept (default 3)

Planning time covers all of query optimization (estimation and plan search), so it is an upper
bound on estimation time.

## 5. Multicolumn statistics

PostgreSQL assumes columns are independent unless told otherwise. `extended_stats.sql` creates
multicolumn statistics on column pairs that the workloads filter on together:

```bash
psql -d imdb -f postgres/extended_stats.sql
python3 postgres/pg_estimates.py workloads/job-light.csv \
    --dsn "dbname=imdb" --out results/postgres_extstats_job-light.csv
```

Multicolumn statistics only capture correlations within a single table, not across joins.

Drop them before running step 6, so the two variants are measured separately:

```bash
psql -d imdb -c "DROP STATISTICS IF EXISTS st_title_kind_year, st_mc_company_type, st_ci_role_person;"
psql -d imdb -c "ANALYZE title; ANALYZE movie_companies; ANALYZE cast_info;"
```

## 6. Histogram detail

```bash
python3 postgres/pg_estimates.py workloads/job-light.csv \
    --dsn "dbname=imdb" --analyze --stats-target 1000 \
    --out results/postgres_stats1000_job-light.csv

psql -d imdb -c "ANALYZE;"    # restore default statistics afterwards
```

## 7. Result format

Every result file has one row per workload query:

```
query_id,num_joins,true_card,est_card,est_time_ms
0,2,715,169.0,0.419
```

| Column | Meaning |
|---|---|
| `query_id` | 0-based line number in the workload file |
| `num_joins` | number of joins in the query |
| `true_card` | true result size (from the workload file) |
| `est_card` | PostgreSQL's estimate |
| `est_time_ms` | median planning time in milliseconds |

## References

- Kipf et al., *Learned Cardinalities: Estimating Correlated Joins with Deep Learning*, CIDR 2019.
- Leis et al., *How Good Are Query Optimizers, Really?*, PVLDB 9(3), 2015.
- PostgreSQL documentation: [Statistics Used by the Planner](https://www.postgresql.org/docs/current/planner-stats.html), [Row Estimation Examples](https://www.postgresql.org/docs/current/row-estimation-examples.html).
