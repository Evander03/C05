
"""
Unit tests for the randomized SVD implementation.
"""

import unittest
import numpy as np

from src.randomized_svd import randomized_svd


class TestRandomizedSVD(unittest.TestCase):

    def setUp(self):
        """Prepare a reproducible test matrix."""
        rng = np.random.default_rng(1701)
        self.X = rng.standard_normal((180, 240))

    def test_output_shapes(self):
        """Check the dimensions of U, S and Vt."""
        U, S, Vt = randomized_svd(
            self.X, k=10, n_oversamples=5,
            n_iter=2, random_state=17
        )

        self.assertEqual(U.shape, (180, 10))
        self.assertEqual(S.shape, (10,))
        self.assertEqual(Vt.shape, (10, 240))

    def test_orthogonality(self):
        """Check the orthogonality of U and V."""
        U, S, Vt = randomized_svd(
            self.X, k=10, n_oversamples=5,
            n_iter=2, random_state=17
        )

        np.testing.assert_allclose(
            U.T @ U, np.eye(10), atol=1e-10
        )
        np.testing.assert_allclose(
            Vt @ Vt.T, np.eye(10), atol=1e-10
        )

    def test_reproducibility(self):
        """Check that the same random seed gives the same result."""
        result1 = randomized_svd(
            self.X, k=10, n_iter=2, random_state=17
        )
        result2 = randomized_svd(
            self.X, k=10, n_iter=2, random_state=17
        )

        for a, b in zip(result1, result2):
            np.testing.assert_allclose(a, b)

    def test_power_iteration_improves_error(self):
        """Check that power iterations improve approximation."""
        singular_values = np.linalg.svd(
            self.X, compute_uv=False
        )
        optimal_error = (
            np.linalg.norm(singular_values[10:])
            / np.linalg.norm(singular_values)
        )

        errors = []

        for q in [0, 1, 2, 3]:
            U, S, Vt = randomized_svd(
                self.X, k=10, n_oversamples=5,
                n_iter=q, random_state=17
            )

            error = (
                np.linalg.norm(
                    self.X - U @ np.diag(S) @ Vt, ord="fro"
                )
                / np.linalg.norm(self.X, ord="fro")
            )

            errors.append(error)

        # Error should decrease as power iterations increase.
        self.assertTrue(
            all(errors[i + 1] < errors[i]
                for i in range(len(errors) - 1))
        )

        # Randomized SVD cannot outperform the exact
        # optimal rank-k approximation.
        self.assertTrue(
            all(error >= optimal_error - 1e-10
                for error in errors)
        )

    def test_invalid_inputs(self):
        """Check that invalid inputs raise appropriate errors."""
        with self.assertRaises(ValueError):
            randomized_svd(np.ones(10))

        with self.assertRaises(ValueError):
            randomized_svd(np.empty((0, 5)))

        with self.assertRaises(ValueError):
            randomized_svd(np.full((5, 5), np.nan))

        with self.assertRaises(ValueError):
            randomized_svd(np.ones((5, 5)), k=0)

        with self.assertRaises(ValueError):
            randomized_svd(
                np.ones((5, 5)), k=2, n_iter=-1
            )

        with self.assertRaises(TypeError):
            randomized_svd(np.ones((5, 5)), k=2.5)


if __name__ == "__main__":
    unittest.main()
