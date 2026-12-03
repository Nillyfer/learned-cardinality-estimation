"""Validation and descriptive analysis for paired cardinality estimates."""
from itertools import combinations

import numpy as np
import pandas as pd

from common.results import read_results


def load_frames(paths, names):
    """Reject incomplete/misaligned comparisons instead of silently dropping rows."""
    if len(names) != len(paths) or len(set(names)) != len(names):
        raise ValueError("Provide one unique estimator name per result file.")
    if any(not name.strip() for name in names):
        raise ValueError("Estimator names must not be blank.")
    frames = {}
    for name, path in zip(names, paths):
        df = read_results(path)
        if df.empty:
            raise ValueError(f"{name}: result file is empty.")
        for col in ("query_id", "num_joins", "true_card", "est_card"):
            df[col] = pd.to_numeric(df[col], errors="raise")
            values = df[col].to_numpy(dtype=float)
            if not np.isfinite(values).all() or (values < 0).any():
                raise ValueError(f"{name}: {col} must contain finite, nonnegative numbers.")
            if col != "est_card" and (values != np.floor(values)).any():
                raise ValueError(f"{name}: {col} must contain integers.")
        if df.query_id.duplicated().any():
            raise ValueError(f"{name}: duplicate query_id values.")
        times = pd.to_numeric(df.est_time_ms, errors="raise")
        known = times.dropna().to_numpy(dtype=float)
        if not np.isfinite(known).all() or (known < 0).any():
            raise ValueError(f"{name}: known est_time_ms values must be finite and nonnegative.")
        df["est_time_ms"] = times
        frames[name] = df.sort_values("query_id").reset_index(drop=True)
    ref_name, ref = next(iter(frames.items()))
    for name, df in frames.items():
        for col in ("query_id", "true_card", "num_joins"):
            if not np.array_equal(df[col].to_numpy(), ref[col].to_numpy()):
                raise ValueError(f"{name} and {ref_name}: {col} mismatch; use the same complete workload.")
    return frames


def verify_workload(frames, path):
    from common.workload import load_workload
    queries = load_workload(path)
    ref = next(iter(frames.values()))
    for col, values in {
        "query_id": [q.query_id for q in queries],
        "true_card": [q.true_card for q in queries],
        "num_joins": [q.num_joins for q in queries],
    }.items():
        if not np.array_equal(ref[col].to_numpy(), values):
            raise ValueError(f"Result {col} does not match the supplied workload file.")
    return {q.query_id: q.to_sql() for q in queries}


def markdown_table(frame):
    """Avoid an optional tabulate dependency; escape names for Markdown tables."""
    def cell(value):
        if isinstance(value, (float, np.floating)):
            value = "-" if pd.isna(value) else f"{value:.6g}"
        return str(value).replace("|", "\\|").replace("\n", " ")
    rows = [list(frame.columns)] + list(frame.itertuples(index=False, name=None))
    lines = ["| " + " | ".join(map(cell, row)) + " |" for row in rows]
    lines.insert(1, "| " + " | ".join("---" for _ in frame.columns) + " |")
    return "\n".join(lines)


def write_analysis(frames, metrics, out, summarize, sql=None):
    """Export auditable observations; do not infer causation from error alone."""
    detailed, groups = [], []
    for name, df in frames.items():
        detail = df.copy()
        detail.insert(0, "estimator", name)
        detail["absolute_error"] = abs(detail.est_card - detail.true_card)
        detail["direction"] = np.where(detail.est_card > detail.true_card, "over",
                                       np.where(detail.est_card < detail.true_card, "under", "exact"))
        # Q-error and this diagnostic use the same explicit floor-at-one convention.
        detail["log10_est_true"] = np.log10(np.maximum(detail.est_card, 1) / np.maximum(detail.true_card, 1))
        detail["cardinality_range"] = pd.cut(
            detail.true_card, [-1, 0, 99, 999, 9999, 99999, np.inf],
            labels=["0", "1-99", "100-999", "1000-9999", "10000-99999", "100000+"])
        if sql is not None:
            detail["sql"] = detail.query_id.map(sql)
        detailed.append(detail)
        for bucket, g in detail.groupby("cardinality_range", observed=True):
            groups.append({"estimator": name, "cardinality_range": bucket,
                           **summarize(g.qerror, g.est_card, g.true_card, g.est_time_ms)})
    per_query = pd.concat(detailed, ignore_index=True)
    per_query.to_csv(out / "per_query.csv", index=False)
    pd.DataFrame(groups).to_csv(out / "by_cardinality.csv", index=False)
    worst = per_query.sort_values("qerror", ascending=False).groupby("estimator", sort=False).head(10)
    worst.to_csv(out / "worst_queries.csv", index=False)

    pairs = []
    pair_rows = []
    for a, b in combinations(frames, 2):
        qa, qb = frames[a].qerror.to_numpy(), frames[b].qerror.to_numpy()
        tied = np.isclose(qa, qb, rtol=1e-9, atol=1e-12)
        winner = np.where(tied, "tie", np.where(qa < qb, "a", "b"))
        pairs.append({"estimator_a": a, "estimator_b": b, "n": len(qa),
                      "a_wins": int(sum(winner == "a")), "b_wins": int(sum(winner == "b")),
                      "ties": int(sum(tied)), "median_qerror_b_over_a": float(np.median(qb / qa))})
        pair_rows.append(pd.DataFrame({"query_id": frames[a].query_id, "estimator_a": a,
                                      "estimator_b": b, "qerror_a": qa, "qerror_b": qb,
                                      "qerror_b_over_a": qb / qa, "winner": winner}))
    pair_columns = ["estimator_a", "estimator_b", "n", "a_wins", "b_wins", "ties", "median_qerror_b_over_a"]
    paired = pd.DataFrame(pairs, columns=pair_columns)
    paired.to_csv(out / "pairwise.csv", index=False)
    if pair_rows:
        pair_details = pd.concat(pair_rows, ignore_index=True)
    else:
        pair_details = pd.DataFrame(columns=["query_id", "estimator_a", "estimator_b",
                                            "qerror_a", "qerror_b", "qerror_b_over_a", "winner"])
    pair_details.to_csv(out / "pairwise_queries.csv", index=False)

    lines = ["# Accuracy analysis", "", "## Scope and conventions", "",
             f"Evaluated {len(next(iter(frames.values())))} matched queries for: {', '.join(frames)}.", "",
             "These observations describe the supplied estimates only. Paper reference values are not reproduced MSCN predictions.", "",
             "Q-error floors estimates and actual counts at 1; MAE uses the original counts (rows). "
             "Direction counts also use the original values. Percentiles use NumPy's default linear interpolation. "
             "Near-equal paired Q-errors are ties (rtol=1e-9, atol=1e-12).", "",
             "Q-error is identical for cardinalities and selectivities with a shared positive denominator before flooring. "
             "Do not floor selectivity fractions at 1. MAE here measures rows, not selectivity error.", "",
             "## Observations", ""]
    for name, df in frames.items():
        row = metrics.loc[name]
        under, over, exact = (int(sum(df.est_card < df.true_card)), int(sum(df.est_card > df.true_card)),
                              int(sum(df.est_card == df.true_card)))
        lines.append(f"- **{name}**: median Q-error {row['median']:.3g}, p95 {row['p95']:.3g}, "
                     f"max {row['max']:.3g}; MAE {row['mae']:.3g} rows. "
                     f"Underestimates: {under}; overestimates: {over}; exact: {exact}. "
                     f"Actual zero counts: {sum(df.true_card == 0)}; estimates below 1: {sum(df.est_card < 1)}.")
        join_medians = df.groupby("num_joins").qerror.median()
        hardest = join_medians.idxmax()
        lines.append(f"  The highest median Q-error by join count is {join_medians.loc[hardest]:.3g} "
                     f"at {hardest:g} joins (n={sum(df.num_joins == hardest)}).")
    if len(paired):
        lines += ["", "## Paired comparison", "", markdown_table(paired), "",
                  "Wins count lower Q-error on the same query. A b/a ratio above 1 favors estimator A. "
                  "Win counts and median ratios do not establish statistical significance."]
    lines += ["", "## Largest errors to investigate", "",
              markdown_table(worst[["estimator", "query_id", "num_joins", "true_card", "est_card", "qerror", "direction"]]),
              "", "See per_query.csv and pairwise_queries.csv for all queries; worst_queries.csv includes up to ten per estimator. "
              "With --workload-file, SQL is included for inspecting filters and joins.", "",
              "## Interpretation limits and next steps", "",
              "- A high join-count median identifies a difficult group; it does not prove joins alone cause the errors. "
              "Inspect predicates, result sizes, sample counts and query plans before attributing a cause.",
              "- Compare by_cardinality.csv alongside by_joins.csv. MAE is sensitive to large result sizes, "
              "while Q-error measures multiplicative error.",
              "- Tail percentiles in small workloads (especially 70-query JOB-light) depend on very few queries. "
              "Report group sample counts and inspect the outliers.",
              "- Matching IDs, labels and join counts is necessary but does not prove identical SQL or database snapshots. "
              "Record dataset version and generator settings; --workload-file checks the supplied labels and join counts.",
              "- PostgreSQL planning time and MSCN inference time measure different operations. "
              "Timing columns are descriptive, not a controlled speed comparison.",
              "- Evaluate MSCN on held-out queries and repeat training with multiple seeds before making robustness claims."]
    (out / "analysis.md").write_text("\n".join(lines) + "\n")
