
"""
Randomized SVD implementation for C05.

This module implements randomized SVD with optional power iterations.
"""

import numpy as np


def power_iteration_step(X, Q):
    """
    Perform one power-iteration step ``Y = X @ (X.T @ Q)``.

    The product is evaluated as two matrix multiplications so that the
    Gram matrix ``X @ X.T`` (shape m x m) is never formed explicitly.

    For the C05 setting (X: 180 x 240, Q: 180 x 15, ell = 15):
      1) ``Z = X.T @ Q`` -> shape (240, 15), 3,600 intermediate entries;
      2) ``P = X @ Z``   -> shape (180, 15), 2,700 output entries.
    Forming ``X @ X.T`` instead would materialize a 180 x 180 matrix with
    32,400 entries, so the intermediate storage here is 1/9 of that.

    Both multiplications cost O(m * n * ell); the matrix X is read twice
    (once as X.T and once as X) per power iteration.

    Parameters
    ----------
    X : ndarray, shape (m, n)
        Input matrix.
    Q : ndarray, shape (m, ell)
        Orthonormal sketch basis.

    Returns
    -------
    ndarray, shape (m, ell)
        ``X @ (X.T @ Q)``, to be re-orthonormalized with QR afterwards.
    """
    if getattr(X, "ndim", None) != 2 or getattr(Q, "ndim", None) != 2:
        raise ValueError("X and Q must be 2D matrices.")
    if X.shape[0] != Q.shape[0]:
        raise ValueError(
            "Row dimensions must match: X.shape[0] must equal Q.shape[0]."
        )

    Z = X.T @ Q
    return X @ Z


def randomized_svd(
    X,
    k=10,
    n_oversamples=5,
    n_iter=0,
    random_state=17
):
    """
    Compute the truncated randomized SVD of a matrix.

    Parameters
    ----------
    X : ndarray
        Input matrix with shape (m, n).
    k : int
        Target rank.
    n_oversamples : int
        Oversampling parameter.
    n_iter : int
        Number of power iterations.
    random_state : int
        Random seed for reproducibility.

    Returns
    -------
    U : ndarray, shape (m, k)
    S : ndarray, shape (k,)
    Vt : ndarray, shape (k, n)
    """

    # 1. Convert and validate input matrix
    X = np.asarray(X, dtype=np.float64)

    if X.ndim != 2:
        raise ValueError("X must be a 2D matrix.")

    m, n = X.shape

    if m == 0 or n == 0:
        raise ValueError("X must not have empty dimensions.")

    if not np.isfinite(X).all():
        raise ValueError("X must contain only finite values.")

    # 2. Validate parameters
    if isinstance(k, (bool, np.bool_)) or not isinstance(k, (int, np.integer)):
        raise TypeError("k must be an integer.")

    if isinstance(n_oversamples, (bool, np.bool_)) or not isinstance(
        n_oversamples, (int, np.integer)
    ):
        raise TypeError("n_oversamples must be an integer.")

    if isinstance(n_iter, (bool, np.bool_)) or not isinstance(
        n_iter, (int, np.integer)
    ):
        raise TypeError("n_iter must be an integer.")

    if not 1 <= k <= min(m, n):
        raise ValueError("k must be between 1 and min(X.shape).")

    if n_oversamples < 0:
        raise ValueError("n_oversamples must be non-negative.")

    if n_iter < 0:
        raise ValueError("n_iter must be non-negative.")

    # 3. Determine sketch dimension
    ell = min(k + n_oversamples, min(m, n))

    # 4. Generate Gaussian random matrix
    rng = np.random.default_rng(random_state)
    Omega = rng.standard_normal(size=(n, ell))

    # 5. Construct an approximate range of X
    Y = X @ Omega

    # Obtain an orthonormal basis
    Q, _ = np.linalg.qr(Y, mode="reduced")

    # 6. Power iterations
    # Use X @ (X.T @ Q) instead of explicitly forming X @ X.T.
    # power_iteration_step() performs the two-multiplication order and is
    # covered by tests/test_randomized_svd.py.
    for _ in range(n_iter):
        Q = power_iteration_step(X, Q)

        # Re-orthogonalize after each iteration
        Q, _ = np.linalg.qr(Q, mode="reduced")

    # 7. Project X onto the low-dimensional subspace
    B = Q.T @ X

    # 8. Compute exact SVD of the small matrix B
    Ub, S, Vt = np.linalg.svd(B, full_matrices=False)

    # 9. Recover the leading k singular components
    U = Q @ Ub[:, :k]
    S = S[:k]
    Vt = Vt[:k, :]

    return U, S, Vt
