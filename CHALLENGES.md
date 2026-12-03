# Challenges log

One line per problem. These become the report's "Challenges Faced" section.

| Date | Who | What happened | How we fixed it / impact |
|---|---|---|---|
| 2026-12-02 | Nilufer | Setup: `imdb.tgz` had been downloaded to the home folder, not `~/project/`, and the `join-order-benchmark` and `learnedcardinalities` repos were not cloned yet. | Unpacked the archive into `~/project/imdb_csv` (21 CSVs, 3.6 GB; the archive has no top-level folder) and cloned both repos. No effect on results. |
| 2026-12-02 | Nilufer | `pg_estimates.py` failed to import `psycopg`, because the package was not installed for the python.org Python 3.13. | `python3 -m pip install "psycopg[binary]"` (it is listed in `requirements.txt`). Everyone should install with `python3 -m pip install -r requirements.txt`. |
| 2026-12-02 | Nilufer | Our PostgreSQL baseline does not exactly match the paper's. On job-light with PostgreSQL 16.16 (default statistics target 100), the q-error is median 6.93, 90th 157, 95th 806, 99th 3064, max 3535, mean 162. The paper reports 7.93 / 164 / 1104 / 2912 / 3477 / 174. | Expected: the paper used an older PostgreSQL version, and ANALYZE samples rows at random, so estimates change slightly between runs. The overall pattern matches (68 of 70 queries are underestimated). We report our own numbers next to the paper's. |
| 2026-12-02 | Nilufer | On synthetic (5,000 queries), our PostgreSQL 16.16 q-error is median 2.11, 90th 13.8, 95th 31.1, 99th 252, max 40,374, mean 24.0. The paper (Table 2) reports 1.69 / 9.57 / 23.9 / 465 / 373,901 / 154. Our median is a little worse, but the tail is much smaller. | Probably comes from improvements to the planner and statistics since the paper's PostgreSQL version. The paper's mean is driven by one extreme outlier (max 373,901). We report both sets of numbers and compare medians and percentiles rather than the mean. |
