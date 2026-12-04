"""Audit benchmark overlap with the supplied MSCN training corpus.

Run from the repository root: python3 -m evaluation.audit_overlap
Uses the current loader's first-90% training / next-10% validation split.
The default 100,000 corpus queries matches the saved logs (90,000 / 10,000).
Reports a sensitivity analysis without modifying inputs or retraining models.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from common.workload import load_workload
from evaluation.analysis import load_frames, verify_workload
from evaluation.evaluate import qerror, summarize


def query_key(query):
    """Match tables/aliases, joins and predicate triples, ignoring their order.

    Labels are deliberately excluded. This does not detect every SQL equivalence
    (e.g. reversed join operands or equivalent range rewrites).
    """
    return (tuple(sorted(query.tables)), tuple(sorted(query.joins)), tuple(sorted(query.predicates)))


def partition_queries(queries, count):
    if count < 2 or count > len(queries):
        raise ValueError("Corpus query count must be between 2 and the available row count.")
    split = int(count * 0.9)
    return queries[:split], queries[split:count]


def audit(project_root, out_dir, corpus_queries=100000):
    root, out = Path(project_root), Path(out_dir)
    corpus = load_workload(root / "data/train.csv")
    training, validation = partition_queries(corpus, corpus_queries)
    train_map = {query_key(q): q for q in training}
    val_map = {query_key(q): q for q in validation}
    max_train = max(q.true_card for q in training)
    files = {root / "data/train.csv", root / "mscn/data.py", root / "mscn/train.py"}
    details, counts, metrics, wins = [], [], [], []
    for workload in ("job-light", "synthetic", "scale"):
        path = root / f"workloads/{workload}.csv"
        queries = load_workload(path)
        result_paths = [root / f"results/{name}_{workload}.csv" for name in ("postgres", "mscn")]
        files.update([path, *result_paths])
        frames = load_frames(result_paths, ["PostgreSQL", "MSCN"])
        verify_workload(frames, path)
        excluded = set()
        n_train, n_val = 0, 0
        for query in queries:
            key = query_key(query)
            train_match, val_match = train_map.get(key), val_map.get(key)
            for match in (train_match, val_match):
                if match is not None and match.true_card != query.true_card:
                    raise ValueError(f"{workload} query {query.query_id}: overlapping query has conflicting labels.")
            n_train += train_match is not None
            n_val += val_match is not None
            if train_match is not None or val_match is not None:
                excluded.add(query.query_id)
            details.append({"workload": workload, "query_id": query.query_id,
                            "in_training": train_match is not None, "in_validation": val_match is not None,
                            "matching_training_id": train_match.query_id if train_match is not None else None,
                            "matching_validation_id": val_match.query_id if val_match is not None else None,
                            "true_card": query.true_card, "above_training_max": query.true_card > max_train})
        counts.append({"workload": workload, "queries": len(queries), "training_matches": n_train,
                       "validation_matches": n_val, "remaining_queries": len(queries) - len(excluded)})
        for subset in ("all", "excluding_overlap"):
            scored = {}
            for name, frame in frames.items():
                selected = frame if subset == "all" else frame[~frame.query_id.isin(excluded)]
                if selected.empty:
                    raise ValueError(f"{workload}: no queries remain after excluding overlap.")
                q = qerror(selected.est_card, selected.true_card)
                scored[name] = q
                metrics.append({"workload": workload, "subset": subset, "estimator": name,
                                **summarize(q, selected.est_card, selected.true_card, selected.est_time_ms)})
            pg, ml = scored["PostgreSQL"], scored["MSCN"]
            tied = np.isclose(pg, ml, rtol=1e-9, atol=1e-12)
            wins.append({"workload": workload, "subset": subset, "n": len(pg),
                         "postgres_wins": int(sum((pg < ml) & ~tied)),
                         "mscn_wins": int(sum((ml < pg) & ~tied)), "ties": int(sum(tied))})
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(details).to_csv(out / "overlap_queries.csv", index=False)
    pd.DataFrame(counts).to_csv(out / "overlap_summary.csv", index=False)
    pd.DataFrame(metrics).to_csv(out / "metrics_by_subset.csv", index=False)
    pd.DataFrame(wins).to_csv(out / "wins_by_subset.csv", index=False)
    manifest = {"corpus_queries": corpus_queries, "training_queries": len(training),
                "validation_queries": len(validation), "max_training_cardinality": max_train,
                "assumption": "Saved runs used the current loader's sequential 90/10 split, as indicated by their logs.",
                "matching": "Sorted table/alias strings, join expressions, predicate triples; not all SQL equivalences.",
                "inputs": [{"path": str(p.relative_to(root)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                           for p in sorted(files)]}
    (out / "overlap_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(pd.DataFrame(counts).to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--out-dir", type=Path, default=Path("results/mscn_comparison"))
    parser.add_argument("--corpus-queries", type=int, default=100000)
    args = parser.parse_args()
    audit(args.project_root, args.out_dir, args.corpus_queries)


if __name__ == "__main__":
    main()
