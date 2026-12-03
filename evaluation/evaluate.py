"""Compare estimators on the same workload.  (Owner: Person 3)

Reads any number of result CSVs in the shared format (common/results.py) and writes:
    metrics.csv / metrics.md     q-error median, 90th, 95th, 99th, max, mean; MAE; median est. time
                                 (metrics.md also lists the paper's numbers for the same workload)
    by_joins.csv                 the same q-error percentiles split by number of joins
    qerror_boxplot.png           q-error distribution per estimator (log scale)
    qerror_by_joins.png          over-/under-estimation per number of joins
    qerror_cdf.png               share of queries below each q-error
    per_query.csv / worst_queries.csv / by_cardinality.csv
    pairwise.csv / pairwise_queries.csv / analysis.md / manifest.json

Q-error = max(est/true, true/est), with est and true floored at 1 by our evaluation convention.
MAE uses original row counts. analysis.md explains limitations and paired results.

Usage:
    python evaluation/evaluate.py results/postgres_job-light.csv results/mscn_job-light.csv \
        --names PostgreSQL MSCN --workload job-light --out-dir results/eval_job-light
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation.analysis import load_frames, verify_workload, write_analysis  # noqa: E402
from evaluation.paper_results import PAPER  # noqa: E402

# Categorical colors, fixed order (estimator 1, 2, 3, ...). Validated colorblind-safe for up to 3 series.
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"


def qerror(est, true):
    est = np.maximum(np.asarray(est, dtype=float), 1.0)
    true = np.maximum(np.asarray(true, dtype=float), 1.0)
    return np.maximum(est / true, true / est)


def summarize(q, est, true, times):
    t = pd.to_numeric(pd.Series(times), errors="coerce").dropna()
    return {
        "n": len(q),
        "median": np.median(q),
        "p90": np.percentile(q, 90),
        "p95": np.percentile(q, 95),
        "p99": np.percentile(q, 99),
        "max": np.max(q),
        "mean": np.mean(q),
        "mae": np.mean(np.abs(np.asarray(est, float) - np.asarray(true, float))),
        "median_time_ms": np.median(t) if len(t) else np.nan,
    }


def fmt(x):
    if pd.isna(x):
        return "-"
    if abs(x) >= 1000:
        return f"{x:,.0f}"
    if abs(x) >= 100:
        return f"{x:.0f}"
    return f"{x:.3g}" if abs(x) < 10 else f"{x:.1f}"


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelcolor=TEXT)
    ax.grid(True, axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", nargs="+", help="result CSVs in the shared format")
    ap.add_argument("--names", nargs="+", help="display names, same order as the files")
    ap.add_argument("--workload", help="job-light / synthetic / scale (adds the paper's numbers)")
    ap.add_argument("--out-dir", default="results/eval")
    ap.add_argument("--workload-file", help="optional MSCN workload: validate labels and include SQL in diagnostics")
    args = ap.parse_args()

    names = args.names or [Path(p).stem for p in args.results]
    try:
        frames = load_frames(args.results, names)
        sql = verify_workload(frames, args.workload_file) if args.workload_file else None
        for df in frames.values():
            df["qerror"] = qerror(df["est_card"], df["true_card"])
            if not np.isfinite(df["qerror"]).all():
                raise ValueError("Q-error overflow: input cardinalities exceed numeric range.")
    except (ValueError, OSError) as exc:
        ap.error(str(exc))
    ref = next(iter(frames.values()))
    out = Path(args.out_dir)
    # Do not accidentally overwrite an input CSV with an output file.
    if any(Path(p).resolve().parent == out.resolve() for p in args.results):
        ap.error("Use an output directory separate from the input CSVs.")
    out.mkdir(parents=True, exist_ok=True)

    # Overall metrics
    metrics = pd.DataFrame(
        {n: summarize(df["qerror"], df["est_card"], df["true_card"], df["est_time_ms"]) for n, df in frames.items()}
    ).T
    metrics.index.name = "estimator"
    metrics.to_csv(out / "metrics.csv")

    # By number of joins
    by_joins = []
    for name, df in frames.items():
        for j, g in df.groupby("num_joins"):
            s = summarize(g["qerror"], g["est_card"], g["true_card"], g["est_time_ms"])
            by_joins.append({"estimator": name, "num_joins": j, **s})
    pd.DataFrame(by_joins).to_csv(out / "by_joins.csv", index=False)

    # Markdown table (ours + paper)
    cols = ["median", "p90", "p95", "p99", "max", "mean", "mae", "median_time_ms"]
    header = ["Estimator", "Median", "90th", "95th", "99th", "Max", "Mean", "MAE", "Median time (ms)"]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for name, row in metrics.iterrows():
        lines.append("| " + " | ".join([f"{name} (ours)"] + [fmt(row[c]) for c in cols]) + " |")
    if args.workload in PAPER:
        for name, vals in PAPER[args.workload].items():
            lines.append("| " + " | ".join([f"{name} (paper)"] + [fmt(v) for v in vals] + ["-", "-"]) + " |")
    table = "\n".join(lines)
    (out / "metrics.md").write_text(f"# Q-error on {args.workload or 'workload'} ({len(ref)} queries)\n\n{table}\n")
    print(table)
    write_analysis(frames, metrics, out, summarize, sql)
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "workload": args.workload,
        "query_count": len(ref),
        "qerror_policy": "max(max(est,1)/max(true,1), max(true,1)/max(est,1))",
        "mae_units": "rows; no flooring",
        "percentile_method": "linear",
        "python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__,
        "inputs": [{"estimator": name, "path": str(Path(path).resolve()),
                    "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}
                   for name, path in zip(names, args.results)],
    }
    if args.workload_file:
        manifest["workload_file"] = {"path": str(Path(args.workload_file).resolve()),
                                     "sha256": hashlib.sha256(Path(args.workload_file).read_bytes()).hexdigest()}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    # Plots
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
                         "text.color": TEXT, "axes.labelcolor": TEXT})
    colors = {n: COLORS[i % len(COLORS)] for i, n in enumerate(frames)}
    title_wl = f" ({args.workload})" if args.workload else ""

    # 1. Box plot of q-error
    fig, ax = plt.subplots(figsize=(max(6.4, 1.6 + 1.4 * len(frames)), 4.8))
    bp = ax.boxplot([df["qerror"] for df in frames.values()], whis=(5, 95), widths=0.5,
                    patch_artist=True, showfliers=True,
                    flierprops=dict(marker="o", markersize=3, alpha=0.5, markeredgewidth=0))
    for patch, flier, n in zip(bp["boxes"], bp["fliers"], frames):
        patch.set(facecolor=colors[n], alpha=0.85, edgecolor="white", linewidth=1)
        flier.set(markerfacecolor=colors[n])
    for k in ("whiskers", "caps"):
        for line in bp[k]:
            line.set(color=MUTED, linewidth=1)
    for line in bp["medians"]:
        line.set(color=TEXT, linewidth=2)
    ax.set_xticks(range(1, len(frames) + 1), list(frames), rotation=15, ha="right")
    ax.set_yscale("log")
    ax.set_ylabel("Q-error (log scale, 1 = perfect)")
    ax.set_title(f"Q-error distribution{title_wl}", loc="left")
    fig.text(0.02, 0.02, "Box: 25th-75th percentile; line: median; whiskers: 5th-95th percentile",
             fontsize=8, color=MUTED)
    style(ax)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(out / "qerror_boxplot.png", dpi=200)
    plt.close(fig)

    # 2. Over-/under-estimation by number of joins: log10(est/true), 0 = exact
    joins = sorted(ref["num_joins"].unique())
    fig, ax = plt.subplots(figsize=(max(5, 1.6 * len(joins) * len(frames) / 2 + 2), 4))
    width = 0.8 / len(frames)
    for i, (n, df) in enumerate(frames.items()):
        data = [np.log10(np.maximum(g["est_card"], 1) / np.maximum(g["true_card"], 1))
                for _, g in df.groupby("num_joins")]
        pos = np.arange(len(joins)) + (i - (len(frames) - 1) / 2) * width
        bp = ax.boxplot(data, positions=pos, widths=width * 0.85, whis=(5, 95), patch_artist=True,
                        showfliers=False)
        for patch in bp["boxes"]:
            patch.set(facecolor=colors[n], alpha=0.85, edgecolor="white", linewidth=1)
        for k in ("whiskers", "caps"):
            for line in bp[k]:
                line.set(color=MUTED, linewidth=1)
        for line in bp["medians"]:
            line.set(color=TEXT, linewidth=2)
        ax.plot([], [], color=colors[n], linewidth=8, alpha=0.85, label=n)
    ax.axhline(0, color=MUTED, linewidth=1, linestyle="--")
    ax.set_xticks(range(len(joins)), [str(j) for j in joins])
    ax.set_xlabel("Number of joins")
    ax.set_ylabel("log10(estimate / true)\n> 0 overestimate, < 0 underestimate")
    ax.set_title(f"Estimation error by number of joins{title_wl}", loc="left", pad=24)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(frames),
              borderaxespad=0.2, handlelength=1.2)
    style(ax)
    fig.tight_layout()
    fig.savefig(out / "qerror_by_joins.png", dpi=200)
    plt.close(fig)

    # 3. CDF of q-error
    fig, ax = plt.subplots(figsize=(6, 4))
    for n, df in frames.items():
        q = np.sort(df["qerror"].to_numpy())
        ax.step(q, np.arange(1, len(q) + 1) / len(q) * 100, where="post", color=colors[n], linewidth=2, label=n)
    ax.set_xscale("log")
    ax.set_xlabel("Q-error (log scale)")
    ax.set_ylabel("% of queries with q-error ≤ x")
    ax.set_ylim(0, 101)
    ax.set_title(f"Cumulative q-error{title_wl}", loc="left")
    ax.legend(frameon=False, loc="lower right")
    style(ax)
    ax.grid(True, axis="x", color=GRID, linewidth=0.8)
    fig.tight_layout()
    fig.savefig(out / "qerror_cdf.png", dpi=200)
    plt.close(fig)

    print(f"\nWrote metrics and plots to {out}/")


if __name__ == "__main__":
    main()
