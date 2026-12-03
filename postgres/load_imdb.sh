#!/usr/bin/env bash
# Load the JOB IMDb snapshot into PostgreSQL.
#
# Before running:
#   1. Download the CSVs (~1.2 GB):  https://event.cwi.nl/da/job/imdb.tgz
#      mkdir imdb_csv && tar -xzf imdb.tgz -C imdb_csv
#   2. Clone the schema:  git clone https://github.com/gregrahn/join-order-benchmark.git
#
# Usage:
#   bash postgres/load_imdb.sh <csv_dir> <join-order-benchmark_dir> [db_name]
#   e.g. bash postgres/load_imdb.sh ~/project/imdb_csv ~/project/join-order-benchmark imdb
#
# Connection settings come from the usual PG* environment variables
# (PGHOST, PGPORT, PGUSER, PGPASSWORD) if you need them.
#
# Takes roughly 5-30 minutes depending on the machine. The database ends up around 8-10 GB with indexes.
# The database must not exist yet (drop it first with: dropdb imdb).
set -euo pipefail

CSV_DIR=${1:?"usage: load_imdb.sh <csv_dir> <join-order-benchmark_dir> [db_name]"}
JOB_DIR=${2:?"usage: load_imdb.sh <csv_dir> <join-order-benchmark_dir> [db_name]"}
DB=${3:-imdb}
PSQL="psql -X -v ON_ERROR_STOP=1 -d $DB"

createdb "$DB"

echo "Creating tables..."
$PSQL -q -f "$JOB_DIR/schema.sql"

for f in "$CSV_DIR"/*.csv; do
  t=$(basename "$f" .csv)
  echo "Loading $t ..."
  # The JOB CSVs escape quotes with a backslash, hence ESCAPE '\'.
  $PSQL -q -c "\\copy $t FROM '$f' WITH (FORMAT csv, ESCAPE '\\')"
done

echo "Creating foreign-key indexes..."
$PSQL -q -f "$JOB_DIR/fkindexes.sql"

echo "Collecting statistics (ANALYZE)..."
$PSQL -q -c "ANALYZE;"

echo "Row counts for the tables used by job-light:"
$PSQL -c "SELECT 'title' AS t, COUNT(*) FROM title UNION ALL
          SELECT 'movie_companies', COUNT(*) FROM movie_companies UNION ALL
          SELECT 'cast_info', COUNT(*) FROM cast_info UNION ALL
          SELECT 'movie_info', COUNT(*) FROM movie_info UNION ALL
          SELECT 'movie_info_idx', COUNT(*) FROM movie_info_idx UNION ALL
          SELECT 'movie_keyword', COUNT(*) FROM movie_keyword;"
echo "Expected (from MSCN's column_min_max_vals.csv): title 2528312, movie_companies 2609129,"
echo "cast_info 36244344, movie_info 14835720, movie_info_idx 1380035, movie_keyword 4523930."
