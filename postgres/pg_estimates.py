"""Collect PostgreSQL's cardinality estimates for an MSCN workload.

For each query this runs  EXPLAIN (FORMAT JSON, SUMMARY)  on  SELECT * FROM ... WHERE ...
and records the top plan node's "Plan Rows" (PostgreSQL's estimate of the result size)
and the planning time. True cardinalities come from the workload file, so no query is
actually executed.

Why SELECT * instead of COUNT(*): with COUNT(*) the top node is an Aggregate that always
estimates 1 row. With SELECT * the top node's row estimate is the join result size.

"Planning Time" covers all of query optimization (estimation + plan search), so it is an
upper bound on the time spent estimating.

--analyze and --stats-target re-run ANALYZE, which replaces the stored statistics.
Run ANALYZE at the default target afterwards to go back to the baseline setup.

Usage:
    python3 postgres/pg_estimates.py ../learnedcardinalities/workloads/job-light.csv \
        --dsn "dbname=imdb" --out results/postgres_job-light.csv

    # Re-run ANALYZE with a higher statistics target first:
    python3 postgres/pg_estimates.py ... --analyze --stats-target 1000

    # Use the psql client instead of psycopg:
    python3 postgres/pg_estimates.py ... --psql "psql -d imdb"
"""
import argparse
import json
import shlex
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.workload import load_workload, workload_name  # noqa: E402
from common.results import write_results  # noqa: E402


class PsycopgRunner:
    def __init__(self, dsn):
        import psycopg  # python3 -m pip install "psycopg[binary]"
        self.conn = psycopg.connect(dsn, autocommit=True)

    def execute(self, sql):
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchone()[0] if cur.description else None


class PsqlRunner:
    """Fallback that shells out to psql. Slower, but planning time is still measured by PostgreSQL."""

    def __init__(self, psql_cmd):
        self.cmd = shlex.split(psql_cmd) + ["-X", "-A", "-t", "-q", "-v", "ON_ERROR_STOP=1"]

    def execute(self, sql):
        out = subprocess.run(self.cmd + ["-c", sql], capture_output=True, text=True, check=True)
        return out.stdout.strip()


def explain(runner, sql):
    result = runner.execute("EXPLAIN (FORMAT JSON, SUMMARY TRUE) " + sql)
    if isinstance(result, str):
        result = json.loads(result)
    top = result[0]
    return float(top["Plan"]["Plan Rows"]), float(top["Planning Time"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workload", help="MSCN workload CSV, e.g. workloads/job-light.csv")
    ap.add_argument("--dsn", default="dbname=imdb", help="psycopg connection string")
    ap.add_argument("--psql", help='use the psql client instead of psycopg, e.g. "psql -d imdb"')
    ap.add_argument("--out", help="output CSV (default: results/postgres_<workload>.csv)")
    ap.add_argument("--repeats", type=int, default=3, help="EXPLAIN runs per query; median time is kept")
    ap.add_argument("--analyze", action="store_true", help="run ANALYZE on the tables before estimating")
    ap.add_argument("--stats-target", type=int,
                    help="set default_statistics_target before ANALYZE (PostgreSQL default 100, max 10000)")
    args = ap.parse_args()

    queries = load_workload(args.workload)
    out = Path(args.out or f"results/postgres_{workload_name(args.workload)}.csv")
    out.parent.mkdir(parents=True, exist_ok=True)

    runner = PsqlRunner(args.psql) if args.psql else PsycopgRunner(args.dsn)

    if args.analyze or args.stats_target:
        tables = sorted({t.split()[0] for q in queries for t in q.tables})
        prefix = f"SET default_statistics_target = {args.stats_target}; " if args.stats_target else ""
        for t in tables:
            print(f"ANALYZE {t} ...", flush=True)
            runner.execute(prefix + f"ANALYZE {t};")

    rows = []
    for q in queries:
        sql = q.to_sql(select="*")
        runs = [explain(runner, sql) for _ in range(args.repeats)]
        rows.append({
            "query_id": q.query_id,
            "num_joins": q.num_joins,
            "true_card": q.true_card,
            "est_card": runs[0][0],
            "est_time_ms": round(statistics.median(r[1] for r in runs), 4),
        })
        if (q.query_id + 1) % 100 == 0:
            print(f"{q.query_id + 1}/{len(queries)} queries", flush=True)

    write_results(out, rows)
    print(f"Wrote {len(rows)} estimates to {out}")


if __name__ == "__main__":
    main()
