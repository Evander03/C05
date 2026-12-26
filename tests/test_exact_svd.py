"""
Unit tests for the exact truncated SVD baseline and error utilities (Member B).
"""

import unittest

import numpy as np

from src.exact_svd import (
    exact_svd_baseline,
    exact_truncated_svd,
    optimal_relative_frobenius_error,
    reconstruct_low_rank,
    relative_frobenius_error,
)


def _make_controlled_spectrum_matrix(m=180, n=240, rank=120, exponent=0.65, seed=1701):
    """Construct a reproducible matrix following the C05 make_data.py spectrum rule."""
    rng = np.random.default_rng(seed)
    L = np.linalg.qr(rng.normal(size=(m, rank)))[0]
    R = np.linalg.qr(rng.normal(size=(n, rank)))[0]
    sv = np.arange(1, rank + 1, dtype=np.float64) ** (-exponent)
    X = (L * sv) @ R.T
    return X, sv


class TestExactSVD(unittest.TestCase):
    def setUp(self):
        self.X, self.sv_true = _make_controlled_spectrum_matrix()

    def test_output_shapes_and_ordering(self):
        """Check shapes and descending non-negative singular values for k=10."""
        U, S, Vt = exact_truncated_svd(self.X, k=10)
        self.assertEqual(U.shape, (180, 10))
        self.assertEqual(S.shape, (10,))
        self.assertEqual(Vt.shape, (10, 240))
        self.assertTrue(np.all(S >= 0.0))
        self.assertTrue(np.all(np.diff(S) <= 0.0))

    def test_orthonormality(self):
        """Check that U_k and Vt_k have orthonormal columns/rows."""
        U, S, Vt = exact_truncated_svd(self.X, k=10)
        np.testing.assert_allclose(U.T @ U, np.eye(10), atol=1e-12)
        np.testing.assert_allclose(Vt @ Vt.T, np.eye(10), atol=1e-12)

    def test_analytical_spectrum_and_optimal_error(self):
        """Verify spectrum-based and reconstruction-based optimal errors agree with theory."""
        k = 10
        baseline = exact_svd_baseline(self.X, k=k)
        expected_opt = float(
            np.linalg.norm(self.sv_true[k:]) / np.linalg.norm(self.sv_true)
        )
        expected_energy = float(
            np.sum(self.sv_true[:k] ** 2) / np.sum(self.sv_true ** 2)
        )
        expected_boundary = float(self.sv_true[k] / self.sv_true[k - 1])

        np.testing.assert_allclose(
            baseline["all_singular_values"][:120], self.sv_true, rtol=1e-12, atol=1e-12
        )
        self.assertLess(float(np.max(baseline["all_singular_values"][120:])), 1e-13)
        self.assertAlmostEqual(baseline["optimal_relative_error"], expected_opt, places=12)
        self.assertAlmostEqual(
            baseline["optimal_relative_error_reconstructed"], expected_opt, places=12
        )
        self.assertAlmostEqual(
            optimal_relative_frobenius_error(self.X, k=k), expected_opt, places=12
        )
        self.assertAlmostEqual(baseline["energy_retention"], expected_energy, places=12)
        self.assertAlmostEqual(baseline["boundary_ratio"], expected_boundary, places=12)

    def test_eckart_young_optimality_against_perturbation(self):
        """Any alternative rank-k approximation cannot beat exact truncated SVD."""
        k = 10
        U, S, Vt = exact_truncated_svd(self.X, k=k)
        opt_err = optimal_relative_frobenius_error(self.X, k=k)

        # Build a suboptimal rank-k approximation by replacing the k-th singular
        # component with the (k+1)-th singular component.
        U_full, S_full, Vt_full = np.linalg.svd(self.X, full_matrices=False)
        idx = list(range(k - 1)) + [k]
        X_subopt = reconstruct_low_rank(U_full[:, idx], S_full[idx], Vt_full[idx, :])
        subopt_err = relative_frobenius_error(self.X, X_subopt)

        self.assertGreater(subopt_err, opt_err)
        self.assertAlmostEqual(
            relative_frobenius_error(self.X, reconstruct_low_rank(U, S, Vt)),
            opt_err,
            places=12,
        )

    def test_boundary_ranks_and_orientations(self):
        """Test k=1, full rank k=min(m, n), and both tall and wide matrices."""
        # Full rank on wide matrix (180x240)
        U_full, S_full, Vt_full = exact_truncated_svd(self.X, k=180)
        self.assertLess(
            relative_frobenius_error(self.X, reconstruct_low_rank(U_full, S_full, Vt_full)),
            1e-12,
        )
        self.assertAlmostEqual(optimal_relative_frobenius_error(self.X, k=180), 0.0, places=14)

        # Tall matrix with k=1
        X_tall = self.X.T
        U1, S1, Vt1 = exact_truncated_svd(X_tall, k=1)
        self.assertEqual(U1.shape, (240, 1))
        self.assertEqual(S1.shape, (1,))
        self.assertEqual(Vt1.shape, (1, 180))
        self.assertAlmostEqual(
            relative_frobenius_error(X_tall, reconstruct_low_rank(U1, S1, Vt1)),
            optimal_relative_frobenius_error(X_tall, k=1),
            places=12,
        )

    def test_invalid_inputs(self):
        """Verify invalid shapes, non-finite values, invalid k, and zero matrix errors."""
        with self.assertRaises(ValueError):
            exact_truncated_svd(np.ones(10), k=1)
        with self.assertRaises(ValueError):
            exact_truncated_svd(np.empty((0, 5)), k=1)
        with self.assertRaises(ValueError):
            exact_truncated_svd(np.full((5, 5), np.nan), k=1)
        with self.assertRaises(ValueError):
            exact_truncated_svd(np.full((5, 5), np.inf), k=1)
        with self.assertRaises(ValueError):
            exact_truncated_svd(np.ones((5, 5)), k=0)
        with self.assertRaises(ValueError):
            exact_truncated_svd(np.ones((5, 4)), k=5)
        with self.assertRaises(TypeError):
            exact_truncated_svd(np.ones((5, 5)), k=2.5)
        with self.assertRaises(TypeError):
            exact_truncated_svd(np.ones((5, 5)), k=True)
        with self.assertRaises(ValueError):
            optimal_relative_frobenius_error(np.zeros((5, 5)), k=2)
        with self.assertRaises(ValueError):
            relative_frobenius_error(np.ones((4, 4)), np.ones((4, 5)))


if __name__ == "__main__":
    unittest.main()
