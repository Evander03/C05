
"""
Unit tests for the randomized SVD implementation.
"""

import unittest
from unittest import mock

import numpy as np

from src.randomized_svd import power_iteration_step, randomized_svd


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

    def test_power_iteration_step_shape_and_equivalence(self):
        """X @ (X.T @ Q) matches (X @ X.T) @ Q and uses a 240x15 intermediate."""
        G = np.random.default_rng(17).normal(size=(self.X.shape[1], 15))
        Q, _ = np.linalg.qr(self.X @ G, mode="reduced")

        # The first product X.T @ Q produces only 240 x 15 = 3,600 entries;
        # an explicit X @ X.T would produce 180 x 180 = 32,400 entries.
        Z = self.X.T @ Q
        self.assertEqual(Z.shape, (240, 15))
        self.assertEqual(Z.size, 3600)
        self.assertEqual((self.X @ self.X.T).size, 32400)

        P_fast = power_iteration_step(self.X, Q)
        P_naive = (self.X @ self.X.T) @ Q

        self.assertEqual(P_fast.shape, (180, 15))
        self.assertEqual(P_fast.size, 2700)
        self.assertEqual(P_fast.shape, P_naive.shape)

        rel_diff = (
            np.linalg.norm(P_fast - P_naive, ord="fro")
            / np.linalg.norm(P_naive, ord="fro")
        )
        self.assertLess(rel_diff, 1e-14)
        np.testing.assert_allclose(P_fast, P_naive, rtol=1e-12, atol=1e-14)

    def test_power_iteration_step_does_not_form_xtx(self):
        """Record matmul operands: no product of shape (180, 240) @ (240, 180)."""
        log = []

        class RecordingArray(np.ndarray):
            def __new__(cls, arr, log):
                obj = np.asarray(arr).view(cls)
                obj._log = log
                return obj

            def __array_finalize__(self, obj):
                if obj is None:
                    return
                self._log = getattr(obj, "_log", None)

            def __matmul__(self, other):
                self._log.append((tuple(self.shape), tuple(np.shape(other))))
                return np.asarray(self) @ np.asarray(other)

        X_tracked = RecordingArray(self.X, log)
        Q = np.linalg.qr(
            np.random.default_rng(17).normal(size=(self.X.shape[0], 15))
        )[0]

        P = power_iteration_step(X_tracked, Q)

        self.assertEqual(P.shape, (180, 15))
        self.assertEqual(
            log,
            [((240, 180), (180, 15)), ((180, 240), (240, 15))],
        )
        # Neither recorded product is the m x m Gram product X @ X.T.
        for left_shape, right_shape in log:
            self.assertNotEqual((left_shape, right_shape), ((180, 240), (240, 180)))

    def test_randomized_svd_calls_power_iteration_step(self):
        """randomized_svd must route every iteration through the two-matmul step."""
        calls = []
        real_step = power_iteration_step

        def wrapped(X, Q):
            calls.append((tuple(X.shape), tuple(Q.shape)))
            return real_step(X, Q)

        with mock.patch(
            "src.randomized_svd.power_iteration_step", side_effect=wrapped
        ) as patched:
            U, S, Vt = randomized_svd(
                self.X, k=10, n_oversamples=5, n_iter=2, random_state=17
            )

        self.assertEqual(patched.call_count, 2)
        self.assertEqual(calls, [((180, 240), (180, 15)), ((180, 240), (180, 15))])
        self.assertEqual(U.shape, (180, 10))
        self.assertEqual(S.shape, (10,))
        self.assertEqual(Vt.shape, (10, 240))

        with mock.patch(
            "src.randomized_svd.power_iteration_step", wraps=real_step
        ) as patched_zero:
            randomized_svd(
                self.X, k=10, n_oversamples=5, n_iter=0, random_state=17
            )
        self.assertEqual(patched_zero.call_count, 0)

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

        with self.assertRaises(ValueError):
            power_iteration_step(np.ones((4, 5)), np.ones((5, 2)))

        with self.assertRaises(ValueError):
            power_iteration_step(np.ones(5), np.ones((5, 2)))

        with self.assertRaises(ValueError):
            power_iteration_step(np.ones((4, 5)), np.ones((4, 2, 1)))


if __name__ == "__main__":
    unittest.main()
