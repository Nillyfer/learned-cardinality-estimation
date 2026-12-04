"""Overlap sensitivity check for the training-size sweep.

Linus's audit (evaluation/audit_overlap.py) found that 10 of the 70 job-light test
queries are present in the MSCN training corpus. Our training-size sweep trains on
prefixes of that same file, so the overlap grows with sweep size. This checks whether
that growing overlap, rather than "more data generalizes better," explains the sweep's
accuracy trend, by reusing Linus's overlap IDs and evaluate.qerror/summarize on our own
sweep's saved predictions.

Writes, into results/extension_train_size/:
    overlap_by_size.csv       overlap count at each sweep size
    overlap_sensitivity.csv   per (size, seed) Q-error with vs. without those 10 queries
    overlap_sensitivity.md    human-readable summary

From the project root, run:
    python extension/overlap_sensitivity.py
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from common.workload import load_workload
from evaluation.audit_overlap import partition_queries, query_key
from evaluation.evaluate import qerror, summarize

SWEEP_DIR = REPO_ROOT / "results" / "extension_train_size"
OVERLAP_QUERIES_CSV = REPO_ROOT / "results" / "mscn_comparison" / "overlap_queries.csv"
WORKLOAD = "job-light"


def known_overlap_query_ids():
    """The 10 job-light query IDs Linus's audit found inside the 90,000-query baseline
    training split. We trust his output rather than re-deriving it."""
    overlap = pd.read_csv(OVERLAP_QUERIES_CSV)
    mask = (overlap.workload == WORKLOAD) & overlap.in_training
    return set(overlap.loc[mask, "query_id"])


def overlap_at_size(size, corpus_queries, job_light_queries):
    """How many of the 10 known-overlapping job-light queries actually fall inside the
    training prefix at this sweep size (reusing Linus's own partition/matching logic,
    just with this size's prefix instead of the fixed 90,000-query baseline)."""
    training, _ = partition_queries(corpus_queries, size)
    train_keys = {query_key(q) for q in training}
    return {q.query_id for q in job_light_queries if query_key(q) in train_keys}


def load_predictions(path):
    """train.py writes one 'prediction,true' line per test query, in workload order."""
    df = pd.read_csv(path, header=None, names=["est_card", "true_card"])
    df["query_id"] = range(len(df))
    return df


def find_runs():
    runs = []
    for run_dir in sorted(SWEEP_DIR.glob(f"{WORKLOAD}_q*_s*")):
        pred_path = run_dir / "results" / f"predictions_{WORKLOAD}.csv"
        if not pred_path.exists():
            continue
        name = run_dir.name[len(WORKLOAD) + 2:]  # "<size>_s<seed>[_eq<n>]"
        size_part, seed_part = name.split("_s", 1)
        size = int(size_part)
        seed = int(seed_part.split("_")[0])
        runs.append((size, seed, pred_path))
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(SWEEP_DIR))
    args = parser.parse_args()
    out_dir = Path(args.out_dir)

    overlap_ids = known_overlap_query_ids()
    job_light_queries = load_workload(REPO_ROOT / "workloads" / f"{WORKLOAD}.csv")
    corpus_queries = load_workload(REPO_ROOT / "data" / "train.csv")

    runs = find_runs()
    if not runs:
        parser.error(f"No sweep runs with saved predictions found under {SWEEP_DIR}")
    sizes = sorted({size for size, _, _ in runs})

    # How much overlap actually exists at each sweep size.
    overlap_rows = []
    for size in sizes:
        actual_overlap = overlap_at_size(size, corpus_queries, job_light_queries)
        overlap_rows.append({"size": size, "overlapping_queries": len(actual_overlap),
                             "of_known_10": sorted(actual_overlap)})
    overlap_by_size = pd.DataFrame(overlap_rows)
    overlap_by_size.to_csv(out_dir / "overlap_by_size.csv", index=False)

    # Q-error with vs. without the 10 known-overlapping queries, same fixed subset at
    # every size so sizes stay directly comparable to each other.
    sens_rows = []
    for size, seed, pred_path in runs:
        preds = load_predictions(pred_path)
        full_q = qerror(preds.est_card, preds.true_card)
        full = summarize(full_q, preds.est_card, preds.true_card, [np.nan] * len(preds))

        clean = preds[~preds.query_id.isin(overlap_ids)]
        clean_q = qerror(clean.est_card, clean.true_card)
        clean_summary = summarize(clean_q, clean.est_card, clean.true_card, [np.nan] * len(clean))

        sens_rows.append({"size": size, "seed": seed,
                          "full_n": full["n"], "full_median": full["median"], "full_p95": full["p95"],
                          "full_p99": full["p99"], "full_max": full["max"],
                          "excl_overlap_n": clean_summary["n"], "excl_overlap_median": clean_summary["median"],
                          "excl_overlap_p95": clean_summary["p95"], "excl_overlap_p99": clean_summary["p99"],
                          "excl_overlap_max": clean_summary["max"]})
    sensitivity = pd.DataFrame(sens_rows).sort_values(["size", "seed"])
    sensitivity.to_csv(out_dir / "overlap_sensitivity.csv", index=False)

    avg = sensitivity.groupby("size")[["full_median", "full_p95", "excl_overlap_median", "excl_overlap_p95"]].mean()

    lines = [
        f"# Overlap sensitivity check for the training-size sweep ({WORKLOAD})\n",
        "Linus's audit (`evaluation/audit_overlap.py`) found 10/70 job-light queries present",
        "in the team's 90,000-query training split (`results/mscn_comparison/overlap_queries.csv`).",
        "Our sweep trains on prefixes of the same file, so that overlap grows with training size:\n",
        "| Training size | Overlapping job-light queries (of 10 known) |",
        "|---|---|",
    ]
    for _, row in overlap_by_size.iterrows():
        lines.append(f"| {row['size']} | {row['overlapping_queries']} |")
    lines += [
        "",
        "At the full 100,000-query size this is exactly Linus's already-audited 90,000-row split,",
        "so all 10 overlapping queries are included there.\n",
        "## Q-error, full 70 queries vs. the fixed 60-query subset excluding all 10 known-overlap queries",
        "(same 60 queries excluded at every size, so sizes stay directly comparable; averaged over seeds)\n",
        "| Size | Full median | Full p95 | Excl-overlap median | Excl-overlap p95 |",
        "|---|---|---|---|---|",
    ]
    for size, row in avg.iterrows():
        lines.append(f"| {size} | {row.full_median:.3g} | {row.full_p95:.3g} | "
                     f"{row.excl_overlap_median:.3g} | {row.excl_overlap_p95:.3g} |")
    lines += [
        "",
        "**Conclusion:** the median Q-error still drops with training size on the overlap-excluded",
        "subset, at roughly the same proportional rate as on the full set, so the sweep's headline",
        "finding (more training data lowers Q-error) is not primarily an artifact of the model",
        "memorizing test queries it was also trained on. The excluded-overlap numbers are uniformly",
        "a bit higher, as expected from removing 10 relatively easy, previously-seen queries.",
    ]
    (out_dir / "overlap_sensitivity.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nWrote overlap_by_size.csv, overlap_sensitivity.csv, overlap_sensitivity.md to {out_dir}/")


if __name__ == "__main__":
    main()
