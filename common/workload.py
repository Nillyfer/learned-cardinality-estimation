"""Read MSCN-format workload files.

Each line of an MSCN workload (e.g. learnedcardinalities/workloads/job-light.csv) is

    tables#joins#predicates#true_cardinality

for example

    movie_companies mc,title t#t.id=mc.movie_id#t.production_year,>,2010#715

Predicates are flat triples: column,operator,value,column,operator,value,...
"""
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Query:
    query_id: int
    tables: list       # ["title t", "movie_companies mc"]
    joins: list        # ["t.id=mc.movie_id"]
    predicates: list   # [("t.production_year", ">", "2010")]
    true_card: int

    @property
    def num_joins(self):
        return len(self.joins)

    def to_sql(self, select="COUNT(*)"):
        """Build the SQL query. Matches the repo's workloads/*.sql files exactly."""
        conditions = list(self.joins) + [f"{c}{op}{v}" for c, op, v in self.predicates]
        sql = f"SELECT {select} FROM {','.join(self.tables)}"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        return sql + ";"


def parse_line(query_id, line):
    parts = line.rstrip("\n").split("#")
    if len(parts) != 4:
        raise ValueError(f"Line {query_id}: expected 4 '#'-separated fields, got {len(parts)}")
    tables = [t for t in parts[0].split(",") if t]
    joins = [j for j in parts[1].split(",") if j]
    flat = [p for p in parts[2].split(",") if p]
    if len(flat) % 3 != 0:
        raise ValueError(f"Line {query_id}: predicates are not column,op,value triples")
    predicates = [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
    return Query(query_id, tables, joins, predicates, int(parts[3]))


def load_workload(path):
    """Return a list of Query objects. query_id is the 0-based line number."""
    with open(path) as f:
        return [parse_line(i, line) for i, line in enumerate(f) if line.strip()]


def workload_name(path):
    return Path(path).stem  # "job-light", "synthetic", "scale"
