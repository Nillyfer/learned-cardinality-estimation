"""Convert MSCN's output file into the shared result format.  (Owner: Person 2)

The MSCN repo's train.py writes  results/predictions_<workload>.csv  with one line per
test query:  [prediction],true_cardinality  (same order as the workload file).

It does not save timing per query; it prints
    "Prediction time per test sample: X"   (milliseconds)
Pass that number with --time-ms so evaluate.py can compare estimation times.

Usage:
    python mscn/convert_predictions.py \
        ../learnedcardinalities/results/predictions_job-light.csv \
        ../learnedcardinalities/workloads/job-light.csv \
        --time-ms 0.05 --out results/mscn_job-light.csv
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.workload import load_workload, workload_name  # noqa: E402
from common.results import write_results  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("predictions", help="results/predictions_<workload>.csv from MSCN's train.py")
    ap.add_argument("workload", help="the matching workload CSV, e.g. workloads/job-light.csv")
    ap.add_argument("--time-ms", type=float, help='"Prediction time per test sample" printed by train.py')
    ap.add_argument("--out", help="output CSV (default: results/mscn_<workload>.csv)")
    args = ap.parse_args()

    queries = load_workload(args.workload)
    with open(args.predictions) as f:
        preds = [row for row in csv.reader(f) if row]

    if len(preds) != len(queries):
        sys.exit(f"{len(preds)} predictions but {len(queries)} queries: wrong workload file?")

    rows = []
    for q, row in zip(queries, preds):
        if len(row) > 1 and int(float(row[1])) != q.true_card:
            sys.exit(f"Query {q.query_id}: label {row[1]} != workload cardinality {q.true_card}. Order mismatch?")
        rows.append({
            "query_id": q.query_id,
            "num_joins": q.num_joins,
            "true_card": q.true_card,
            "est_card": float(row[0].strip("[] ")),  # train.py writes e.g. "[715]"
            "est_time_ms": args.time_ms if args.time_ms is not None else "",
        })

    out = Path(args.out or f"results/mscn_{workload_name(args.workload)}.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    write_results(out, rows)
    print(f"Wrote {len(rows)} estimates to {out}")


if __name__ == "__main__":
    main()
