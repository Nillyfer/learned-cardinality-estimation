"""Run with: python3 -m unittest evaluation.test_evaluate -v"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from evaluation.analysis import load_frames, verify_workload
from evaluation.evaluate import qerror, summarize


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = pd.DataFrame({"query_id": [0, 1, 2, 3], "num_joins": [1, 1, 2, 2],
                                  "true_card": [10, 10, 10, 10], "est_card": [10, 20, 40, 100],
                                  "est_time_ms": [None, None, None, None]})

    def save(self, df, name="a.csv"):
        path = self.root / name
        df.to_csv(path, index=False)
        return path

    def test_known_metrics(self):
        q = qerror(self.data.est_card, self.data.true_card)
        np.testing.assert_allclose(q, [1, 2, 4, 10])
        summary = summarize(q, self.data.est_card, self.data.true_card, self.data.est_time_ms)
        for key, expected in {"median": 3, "p90": 8.2, "p95": 9.1, "p99": 9.82,
                              "max": 10, "mean": 4.25, "mae": 32.5}.items():
            self.assertAlmostEqual(summary[key], expected)
        self.assertTrue(np.isnan(summary["median_time_ms"]))

    def test_zero_policy_and_unfloored_mae(self):
        np.testing.assert_allclose(qerror([0, 0, .5, 10], [0, 5, 1, 0]), [1, 5, 1, 10])
        self.assertEqual(summarize([1], [.5], [0], [None])["mae"], .5)

    def test_shuffled_rows_align_and_numeric_types_match(self):
        other = self.data.iloc[::-1].astype({"true_card": float})
        frames = load_frames([self.save(self.data), self.save(other, "b.csv")], ["PG", "MSCN"])
        self.assertEqual(frames["MSCN"].query_id.tolist(), [0, 1, 2, 3])

    def test_invalid_inputs_rejected(self):
        cases = [("est_card", -1), ("est_card", np.inf), ("est_card", np.nan),
                 ("true_card", 1.5), ("query_id", .5), ("num_joins", -1),
                 ("est_time_ms", -1), ("est_time_ms", "bad")]
        for column, value in cases:
            with self.subTest(column=column, value=value):
                bad = self.data.astype(object).copy()
                bad.loc[0, column] = value
                with self.assertRaises(ValueError):
                    load_frames([self.save(bad)], ["PG"])
        for bad in (self.data.iloc[:0], pd.concat([self.data, self.data.iloc[:1]]),
                    self.data.drop(columns="est_card")):
            with self.assertRaises(ValueError):
                load_frames([self.save(bad)], ["PG"])

    def test_mismatches_and_duplicate_names_rejected(self):
        a = self.save(self.data)
        with self.assertRaises(ValueError):
            load_frames([a, a], ["PG", "PG"])
        for col in ("query_id", "true_card", "num_joins"):
            bad = self.data.copy()
            bad.loc[0, col] = 99
            with self.subTest(col=col), self.assertRaises(ValueError):
                load_frames([a, self.save(bad, "b.csv")], ["PG", "MSCN"])
        with self.assertRaises(ValueError):
            load_frames([a, self.save(self.data.iloc[:-1], "b.csv")], ["PG", "MSCN"])

    def test_optional_workload_validation(self):
        frame = self.data.iloc[:1].copy()
        path = self.root / "workload.csv"
        path.write_text("title t,movie_info mi#t.id=mi.movie_id##10\n")
        frames = load_frames([self.save(frame)], ["PG"])
        self.assertIn("COUNT(*)", verify_workload(frames, path)[0])
        path.write_text("title t,movie_info mi#t.id=mi.movie_id##11\n")
        with self.assertRaises(ValueError):
            verify_workload(frames, path)

    def test_cli_reports_and_figures(self):
        a = self.save(self.data)
        other = self.data.copy()
        other["est_card"] = 10  # deliberately perfect fixture, never a benchmark claim
        b = self.save(other.iloc[::-1], "b.csv")
        out = self.root / "report"
        result = subprocess.run([sys.executable, "-m", "evaluation.evaluate", str(a), str(b),
                                 "--names", "PG", "Fixture", "--out-dir", str(out)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        pair = pd.read_csv(out / "pairwise.csv").iloc[0]
        self.assertEqual((pair.a_wins, pair.b_wins, pair.ties), (0, 3, 1))
        self.assertEqual(len(pd.read_csv(out / "per_query.csv")), 8)
        self.assertEqual(json.loads((out / "manifest.json").read_text())["query_count"], 4)
        for filename in ("qerror_boxplot.png", "qerror_by_joins.png", "qerror_cdf.png",
                         "metrics.md", "analysis.md", "by_cardinality.csv", "worst_queries.csv"):
            self.assertGreater((out / filename).stat().st_size, 100)
        self.assertIn("not reproduced MSCN predictions", (out / "analysis.md").read_text())


if __name__ == "__main__":
    unittest.main()
