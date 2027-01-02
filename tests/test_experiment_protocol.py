"""
Protocol integrity, output traceability, and power-iteration equivalence tests (Member B).
"""

import csv
import hashlib
import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from src.exact_svd import optimal_relative_frobenius_error
from src.run_member_b_experiments import (
    EXPECTED_DATA_SHA256,
    power_iteration_step,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "output"
DATA_PATH = REPO_ROOT / "data.npz"
EVIDENCE_PATH = REPO_ROOT / "evidence.csv"


class TestExperimentProtocol(unittest.TestCase):
    def test_data_file_unmodified(self):
        """Official data.npz must remain intact with its original SHA-256."""
        self.assertTrue(DATA_PATH.exists())
        sha = hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()
        self.assertEqual(sha, EXPECTED_DATA_SHA256)

    def test_power_iteration_step_equivalence_and_shape(self):
        """X @ (X.T @ Q) matches (X @ X.T) @ Q to machine precision with smaller intermediate."""
        with np.load(DATA_PATH, allow_pickle=False) as f:
            X = f["X"].astype(np.float64)
        G = np.random.default_rng(17).normal(size=(X.shape[1], 15))
        Q, _ = np.linalg.qr(X @ G, mode="reduced")

        Z = X.T @ Q
        self.assertEqual(Z.shape, (240, 15))
        self.assertEqual(Z.size, 3600)

        P_fast = power_iteration_step(X, Q)
        P_naive = (X @ X.T) @ Q
        self.assertEqual(P_fast.shape, (180, 15))
        rel_diff = np.linalg.norm(P_fast - P_naive) / np.linalg.norm(P_naive)
        self.assertLess(rel_diff, 1e-14)

    def test_formal_12_run_outputs(self):
        """Verify results.csv, detail.csv, summary.csv, protocol.json, and compare.png."""
        res_path = OUT_DIR / "results.csv"
        det_path = OUT_DIR / "detail.csv"
        sum_path = OUT_DIR / "summary.csv"
        proto_path = OUT_DIR / "protocol.json"
        fig_path = OUT_DIR / "compare.png"

        for p in [res_path, det_path, sum_path, proto_path, fig_path]:
            self.assertTrue(p.exists(), f"Missing output artifact: {p}")

        res = pd.read_csv(res_path)
        det = pd.read_csv(det_path)

        # Exact 12-row formal protocol: values={0,1,2,3} x seeds={17,29,43}
        self.assertEqual(list(res.columns), ["value", "seed", "A", "B"])
        self.assertEqual(list(det.columns), ["value", "seed", "method", "a", "b", "c"])
        self.assertEqual(len(res), 12)
        self.assertEqual(len(det), 12)
        self.assertFalse(res.duplicated(["value", "seed"]).any())
        self.assertEqual(sorted(res["value"].unique().tolist()), [0, 1, 2, 3])
        self.assertEqual(sorted(res["seed"].unique().tolist()), [17, 29, 43])

        # Exact benchmark consistency against data.npz
        with np.load(DATA_PATH, allow_pickle=False) as f:
            X = f["X"].astype(np.float64)
        ref = optimal_relative_frobenius_error(X, k=10)
        np.testing.assert_allclose(res["B"].values, ref, rtol=0, atol=1e-12)

        # Theoretical lower bound R_F >= 1, orthogonality < 1e-12, matmul count c = 2 + 2*v
        np.testing.assert_allclose(det["a"].values, res["A"].values / res["B"].values, rtol=1e-12)
        self.assertTrue((det["a"] >= 1.0 - 1e-12).all())
        self.assertTrue((det["b"] < 1e-12).all())
        np.testing.assert_array_equal(det["c"].values, 2 + 2 * det["value"].values)

        # Mean error decreases monotonically as v increases 0 -> 1 -> 2 -> 3
        means = res.groupby("value")["A"].mean().loc[[0, 1, 2, 3]].values
        self.assertTrue(all(means[i + 1] < means[i] for i in range(3)))

        # Protocol metadata completeness
        meta = json.loads(proto_path.read_text(encoding="utf-8"))
        self.assertEqual(meta["code"], "C05")
        self.assertEqual(meta["values"], [0, 1, 2, 3])
        self.assertEqual(meta["seeds"], [17, 29, 43])
        for field in ["prediction", "why", "observation", "limit_of_claim"]:
            self.assertTrue(meta[field].strip(), f"Empty protocol field: {field}")

        # Figure decodes cleanly with PIL
        with Image.open(fig_path) as im:
            w, h = im.size
        self.assertGreaterEqual(w, 1000)
        self.assertGreaterEqual(h, 600)

    def test_evidence_csv_populated(self):
        """Verify evidence.csv keeps exact 6-column schema and has >= 4 populated records."""
        self.assertTrue(EVIDENCE_PATH.exists())
        with EVIDENCE_PATH.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(
            rows[0],
            ["函数与形状", "测试输入", "预期", "实际", "误差标准", "成本与局限"],
        )
        data_rows = [r for r in rows[1:] if any(cell.strip() for cell in r)]
        self.assertGreaterEqual(len(data_rows), 4)
        for r in data_rows:
            self.assertEqual(len(r), 6)
            self.assertTrue(all(cell.strip() for cell in r))


if __name__ == "__main__":
    unittest.main()
