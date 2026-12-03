-- Multicolumn (extended) statistics on same-table column pairs that the workloads filter on together.
-- job-light only uses the title pair; synthetic and scale use all three.
--
-- PostgreSQL normally assumes columns are independent. CREATE STATISTICS lets it learn
-- dependencies between columns of the same table, but not correlations across a join.
--
-- Run:   psql -d imdb -f postgres/extended_stats.sql
-- Then:  python3 postgres/pg_estimates.py <workload> --out results/postgres_extstats_<workload>.csv
-- Undo:  see the DROP statements at the bottom.

CREATE STATISTICS IF NOT EXISTS st_title_kind_year (dependencies, ndistinct, mcv)
    ON kind_id, production_year FROM title;

CREATE STATISTICS IF NOT EXISTS st_mc_company_type (dependencies, ndistinct, mcv)
    ON company_id, company_type_id FROM movie_companies;

CREATE STATISTICS IF NOT EXISTS st_ci_role_person (dependencies, ndistinct)
    ON role_id, person_id FROM cast_info;

ANALYZE title;
ANALYZE movie_companies;
ANALYZE cast_info;

-- DROP STATISTICS IF EXISTS st_title_kind_year, st_mc_company_type, st_ci_role_person;
-- ANALYZE title; ANALYZE movie_companies; ANALYZE cast_info;
