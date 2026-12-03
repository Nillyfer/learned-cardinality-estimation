"""The one result format every estimator writes, so evaluate.py works on all of them.

Columns:
    query_id     0-based line number in the workload file
    num_joins    number of joins in the query
    true_card    true result size (from the workload file)
    est_card     the estimator's estimate
    est_time_ms  time to produce the estimate for this query (blank if unknown)
"""
import csv

COLUMNS = ["query_id", "num_joins", "true_card", "est_card", "est_time_ms"]


def write_results(path, rows):
    """rows: iterable of dicts with the keys in COLUMNS."""
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in COLUMNS})


def read_results(path):
    import pandas as pd
    df = pd.read_csv(path)
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path} is missing columns {missing}. Expected {COLUMNS}.")
    return df
