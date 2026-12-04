"""Training-set-size sweep for MSCN. (Extension experiment)

For each (training size, seed) pair, trains MSCN via mscn/train.py on the first
N queries of data/train.csv, parses the resulting Q-error percentiles and
training time out of its log, and writes:
  <out-dir>/runs.csv              one row per (size, seed) run
  <out-dir>/summary.md            Q-error percentiles averaged over seeds, per size
  <out-dir>/qerror_vs_trainsize.png
  <out-dir>/train_time_vs_trainsize.png

Each run executes in its own scratch folder <out-dir>/<workload>_q<size>_s<seed>/,
so it never touches the project's top-level results/ (Mona's baseline files).
Runs that already finished (their log ends with "Saved model to") are skipped,
so the sweep can be stopped and restarted.

From the project root, run e.g.:
    python extension/train_size_sweep.py --workload job-light \
        --sizes 1000 5000 10000 25000 50000 100000 --seeds 0 1 2 --epochs 100 \
        --postgres results/postgres_job-light.csv
"""
import argparse
import csv
import math
import re
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
TRAIN_PY = REPO_ROOT / "mscn" / "train.py"

PERCENTILES = ["median", "p90", "p95", "p99"]
PERCENTILE_LABELS = {"median": "Median", "p90": "90th", "p95": "95th", "p99": "99th"}
# Fixed categorical order/colors, reused across both plots.
PERCENTILE_COLORS = {"median": "#2E5EAA", "p90": "#DB8A1D", "p95": "#C2432A", "p99": "#7A1F2B"}

LOG_PATTERNS = {
    "train_time": re.compile(r"Training time \(s\): ([\d.]+)"),
    "n_test": re.compile(r"Number of test samples: (\d+)"),
    "median": re.compile(r"Median: ([\d.eE+-]+)"),
    "p90": re.compile(r"90th percentile: ([\d.eE+-]+)"),
    "p95": re.compile(r"95th percentile: ([\d.eE+-]+)"),
    "p99": re.compile(r"99th percentile: ([\d.eE+-]+)"),
    "max": re.compile(r"Max: ([\d.eE+-]+)"),
    "mean": re.compile(r"Mean: ([\d.eE+-]+)"),
}


def run_dir_name(workload, size, seed, equal_steps):
    tag = f"_eq{equal_steps}" if equal_steps else ""
    return f"{workload}_q{size}_s{seed}{tag}"


def epochs_for_size(size, batch, epochs, equal_steps):
    if not equal_steps:
        return epochs
    num_train = int(size * 0.9)
    steps_per_epoch = max(1, math.ceil(num_train / batch))
    return max(1, round(equal_steps / steps_per_epoch))


def parse_log(log_text, workload):
    """Pull metrics for the workload-specific test block (the last Q-error block
    in the log), not the training/validation-split blocks printed earlier."""
    marker = f"Q-Error {workload}:"
    idx = log_text.rfind(marker)
    if idx == -1:
        return None
    tail = log_text[idx:]

    result = {}
    for key in ("median", "p90", "p95", "p99", "max", "mean"):
        m = LOG_PATTERNS[key].search(tail)
        if not m:
            return None
        result[key] = float(m.group(1))

    m = LOG_PATTERNS["train_time"].search(log_text)
    result["train_time_s"] = float(m.group(1)) if m else None

    m = LOG_PATTERNS["n_test"].search(log_text)
    result["n_test"] = int(m.group(1)) if m else None

    return result


def run_one(workload, size, seed, epochs, batch, hid, out_dir, equal_steps, fast_loss):
    run_dir = out_dir / run_dir_name(workload, size, seed, equal_steps)
    run_dir.mkdir(parents=True, exist_ok=True)
    log_path = run_dir / "log.txt"

    if log_path.exists():
        text = log_path.read_text()
        if "Saved model to" in text:
            metrics = parse_log(text, workload)
            if metrics is not None:
                print(f"  [skip, already done] {run_dir.name}")
                return metrics
        print(f"  [previous attempt incomplete, re-running] {run_dir.name}")

    run_epochs = epochs_for_size(size, batch, epochs, equal_steps)
    cmd = [
        sys.executable, "-u", str(TRAIN_PY),
        "--queries", str(size),
        "--epochs", str(run_epochs),
        "--batch", str(batch),
        "--hid", str(hid),
        "--seed", str(seed),
    ]
    if fast_loss:
        cmd.append("--fast-loss")
    cmd.append(workload)

    print(f"  [running] {run_dir.name}  (epochs={run_epochs})  {' '.join(cmd)}")
    with open(log_path, "w") as log_fh:
        proc = subprocess.run(cmd, cwd=run_dir, stdout=log_fh, stderr=subprocess.STDOUT)

    text = log_path.read_text()
    if proc.returncode != 0 or "Saved model to" not in text:
        raise RuntimeError(
            f"Run {run_dir.name} failed (exit {proc.returncode}). See {log_path}"
        )

    metrics = parse_log(text, workload)
    if metrics is None:
        raise RuntimeError(f"Could not parse Q-error from {log_path}")
    return metrics


def load_postgres_baseline(path, workload_csv):
    """Compute Q-error percentiles from a postgres estimates CSV (query_id,
    num_joins,true_card,est_card,est_time_ms), after checking its true
    cardinalities match the workload file."""
    rows = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    true_from_workload = []
    with open(workload_csv, newline="") as f:
        for rec in csv.reader(f, delimiter="#"):
            true_from_workload.append(int(rec[3]))

    if len(rows) != len(true_from_workload):
        raise ValueError(
            f"{path} has {len(rows)} rows but {workload_csv} has {len(true_from_workload)}"
        )
    for row, true_val in zip(rows, true_from_workload):
        if int(row["true_card"]) != true_val:
            raise ValueError(f"{path}: true_card mismatch with {workload_csv} for query_id {row['query_id']}")

    qerrors = []
    for row in rows:
        true_val = float(row["true_card"])
        est_val = float(row["est_card"])
        if est_val <= 0:
            est_val = 1.0
        qerrors.append(max(est_val / true_val, true_val / est_val))

    return {
        "median": float(np.median(qerrors)),
        "p90": float(np.percentile(qerrors, 90)),
        "p95": float(np.percentile(qerrors, 95)),
        "p99": float(np.percentile(qerrors, 99)),
        "max": float(np.max(qerrors)),
        "mean": float(np.mean(qerrors)),
    }


def write_runs_csv(path, rows):
    fieldnames = ["workload", "size", "seed", "epochs", "batch", "hid", "train_time_s",
                  "n_test", "median", "p90", "p95", "p99", "max", "mean"]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_summary_md(path, rows, sizes, seeds, workload, postgres_metrics):
    with open(path, "w") as f:
        f.write(f"# Q-error vs. training-set size ({workload})\n\n")
        f.write(f"Seeds: {seeds}\n\n")
        f.write("| Training size | Median | 90th | 95th | 99th | Max | Mean | Train time (s) |\n")
        f.write("|---|---|---|---|---|---|---|---|\n")
        for size in sizes:
            matching = [r for r in rows if r["size"] == size]
            if not matching:
                continue
            avg = {k: float(np.mean([r[k] for r in matching])) for k in
                   ("median", "p90", "p95", "p99", "max", "mean", "train_time_s")}
            f.write(
                f"| {size} | {avg['median']:.3g} | {avg['p90']:.3g} | {avg['p95']:.3g} | "
                f"{avg['p99']:.3g} | {avg['max']:.3g} | {avg['mean']:.3g} | {avg['train_time_s']:.1f} |\n"
            )
        if postgres_metrics:
            f.write(
                f"| PostgreSQL baseline | {postgres_metrics['median']:.3g} | {postgres_metrics['p90']:.3g} | "
                f"{postgres_metrics['p95']:.3g} | {postgres_metrics['p99']:.3g} | {postgres_metrics['max']:.3g} | "
                f"{postgres_metrics['mean']:.3g} | - |\n"
            )


def plot_qerror(path, rows, sizes, workload, postgres_metrics):
    fig, ax = plt.subplots(figsize=(7, 5))
    for key in PERCENTILES:
        ys = []
        for size in sizes:
            matching = [r[key] for r in rows if r["size"] == size]
            ys.append(np.mean(matching) if matching else np.nan)
        ax.plot(sizes, ys, marker="o", color=PERCENTILE_COLORS[key], linewidth=2,
                markersize=6, label=f"MSCN {PERCENTILE_LABELS[key]}")
        if postgres_metrics:
            ax.axhline(postgres_metrics[key], color=PERCENTILE_COLORS[key], linestyle="--",
                       linewidth=1.2, alpha=0.7)

    if postgres_metrics:
        ax.plot([], [], color="#666666", linestyle="--", label="PostgreSQL (dashed)")

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Training queries")
    ax.set_ylabel("Q-error")
    ax.set_title(f"MSCN Q-error vs. training-set size ({workload})")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_train_time(path, rows, sizes, workload):
    fig, ax = plt.subplots(figsize=(7, 5))
    for size in sizes:
        matching = [r for r in rows if r["size"] == size]
        for r in matching:
            ax.scatter(size, r["train_time_s"], color="#2E5EAA", alpha=0.6, s=30)
    means = [np.mean([r["train_time_s"] for r in rows if r["size"] == size]) for size in sizes]
    ax.plot(sizes, means, color="#2E5EAA", linewidth=2, marker="o", markersize=6, label="Mean training time")

    ax.set_xscale("log")
    ax.set_xlabel("Training queries")
    ax.set_ylabel("Training time (s)")
    ax.set_title(f"MSCN training time vs. training-set size ({workload})")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workload", default="job-light", help="synthetic, scale, or job-light")
    parser.add_argument("--sizes", type=int, nargs="+", required=True)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0])
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--batch", type=int, default=1024)
    parser.add_argument("--hid", type=int, default=256)
    parser.add_argument("--equal-steps", type=int, default=None,
                        help="if set, choose epochs per size so total gradient steps ~= this, instead of a fixed epoch count")
    parser.add_argument("--fast-loss", action="store_true")
    parser.add_argument("--postgres", default=None, help="path to a postgres estimates CSV for the dashed baseline")
    parser.add_argument("--out-dir", default=str(REPO_ROOT / "results" / "extension_train_size"))
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for size in args.sizes:
        for seed in args.seeds:
            print(f"Size {size}, seed {seed}:")
            metrics = run_one(args.workload, size, seed, args.epochs, args.batch, args.hid,
                              out_dir, args.equal_steps, args.fast_loss)
            row = {"workload": args.workload, "size": size, "seed": seed,
                   "epochs": epochs_for_size(size, args.batch, args.epochs, args.equal_steps),
                   "batch": args.batch, "hid": args.hid}
            row.update(metrics)
            rows.append(row)

    postgres_metrics = None
    if args.postgres:
        workload_csv = REPO_ROOT / "workloads" / f"{args.workload}.csv"
        postgres_metrics = load_postgres_baseline(args.postgres, workload_csv)

    write_runs_csv(out_dir / "runs.csv", rows)
    write_summary_md(out_dir / "summary.md", rows, args.sizes, args.seeds, args.workload, postgres_metrics)
    plot_qerror(out_dir / "qerror_vs_trainsize.png", rows, args.sizes, args.workload, postgres_metrics)
    plot_train_time(out_dir / "train_time_vs_trainsize.png", rows, args.sizes, args.workload)

    print(f"\nDone. See {out_dir}/runs.csv, summary.md, qerror_vs_trainsize.png, train_time_vs_trainsize.png")


if __name__ == "__main__":
    main()
