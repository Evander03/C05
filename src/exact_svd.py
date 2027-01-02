"""
Exact Truncated SVD baseline and Frobenius error utilities for C05.

Implements the exact rank-k truncated SVD benchmark (Eckart-Young-Mirsky
optimal low-rank approximation in the Frobenius norm) and unified relative
Frobenius error metrics aligned with the C05 experimental protocol.
"""

from typing import Dict, Tuple

import numpy as np


def _validate_matrix(X: np.ndarray) -> np.ndarray:
    """Validate and convert input matrix X to a finite 2D float64 ndarray."""
    arr = np.asarray(X, dtype=np.float64)
    if arr.ndim != 2:
        raise ValueError("X must be a 2D matrix.")
    m, n = arr.shape
    if m == 0 or n == 0:
        raise ValueError("X must not have empty dimensions.")
    if not np.isfinite(arr).all():
        raise ValueError("X must contain only finite values.")
    return arr


def _validate_rank(k: int, m: int, n: int) -> int:
    """Validate target truncation rank k against matrix shape (m, n)."""
    if isinstance(k, (bool, np.bool_)) or not isinstance(k, (int, np.integer)):
        raise TypeError("k must be an integer.")
    k_int = int(k)
    if not 1 <= k_int <= min(m, n):
        raise ValueError("k must be between 1 and min(X.shape).")
    return k_int


def exact_truncated_svd(
    X: np.ndarray,
    k: int = 10,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Compute the exact rank-k truncated SVD of a 2D matrix X.

    Parameters
    ----------
    X : array_like, shape (m, n)
        Input 2D matrix.
    k : int, default=10
        Target truncation rank with 1 <= k <= min(m, n).

    Returns
    -------
    U_k : ndarray, shape (m, k)
        Top-k left singular vectors (orthonormal columns).
    S_k : ndarray, shape (k,)
        Top-k singular values in descending order.
    Vt_k : ndarray, shape (k, n)
        Top-k right singular vectors as rows (orthonormal rows).
    """
    arr = _validate_matrix(X)
    m, n = arr.shape
    k_int = _validate_rank(k, m, n)

    U, S, Vt = np.linalg.svd(arr, full_matrices=False)
    return U[:, :k_int], S[:k_int], Vt[:k_int, :]


def reconstruct_low_rank(
    U: np.ndarray,
    S: np.ndarray,
    Vt: np.ndarray,
) -> np.ndarray:
    """
    Reconstruct the low-rank approximation X_hat = U @ diag(S) @ Vt
    without explicitly materializing a diagonal matrix.
    """
    U_arr = np.asarray(U, dtype=np.float64)
    S_arr = np.asarray(S, dtype=np.float64)
    Vt_arr = np.asarray(Vt, dtype=np.float64)

    if U_arr.ndim != 2 or Vt_arr.ndim != 2 or S_arr.ndim != 1:
        raise ValueError("Expected U (m, k), S (k,), Vt (k, n).")
    k = S_arr.shape[0]
    if U_arr.shape[1] != k or Vt_arr.shape[0] != k:
        raise ValueError("Inner dimensions of U, S, and Vt must match.")

    return (U_arr * S_arr) @ Vt_arr


def relative_frobenius_error(
    X: np.ndarray,
    X_approx: np.ndarray,
) -> float:
    """
    Compute the relative Frobenius reconstruction error:
        ||X - X_approx||_F / ||X||_F.
    """
    arr = _validate_matrix(X)
    approx = _validate_matrix(X_approx)
    if arr.shape != approx.shape:
        raise ValueError("X and X_approx must have the same shape.")

    denom = float(np.linalg.norm(arr, ord="fro"))
    if denom == 0.0:
        raise ValueError("Frobenius norm of X must be non-zero.")

    num = float(np.linalg.norm(arr - approx, ord="fro"))
    return num / denom


def optimal_relative_frobenius_error(
    X: np.ndarray,
    k: int = 10,
) -> float:
    """
    Compute the Eckart-Young-Mirsky optimal rank-k relative Frobenius error
    directly from the singular value spectrum:
        ||sigma[k:]||_2 / ||sigma||_2.

    Matches the exact reference definition used in the C05 lab protocol.
    """
    arr = _validate_matrix(X)
    m, n = arr.shape
    k_int = _validate_rank(k, m, n)

    singular_values = np.linalg.svd(arr, compute_uv=False)
    total_norm = float(np.linalg.norm(singular_values))
    if total_norm == 0.0:
        raise ValueError("Frobenius norm of X must be non-zero.")

    tail_norm = float(np.linalg.norm(singular_values[k_int:]))
    return tail_norm / total_norm


def exact_svd_baseline(X: np.ndarray, k: int = 10) -> Dict[str, object]:
    """
    Compute the complete exact truncated SVD baseline summary for matrix X.

    Returns a dictionary containing the truncated factors, full singular value
    spectrum, optimal relative Frobenius errors (both spectrum-based and
    reconstruction-based for cross-checking), energy retention, and truncation
    boundary singular value ratio sigma_{k+1} / sigma_k.
    """
    arr = _validate_matrix(X)
    m, n = arr.shape
    k_int = _validate_rank(k, m, n)

    U, S, Vt = np.linalg.svd(arr, full_matrices=False)
    total_norm = float(np.linalg.norm(S))
    if total_norm == 0.0:
        raise ValueError("Frobenius norm of X must be non-zero.")

    U_k, S_k, Vt_k = U[:, :k_int], S[:k_int], Vt[:k_int, :]
    X_k = reconstruct_low_rank(U_k, S_k, Vt_k)

    opt_err_spectrum = float(np.linalg.norm(S[k_int:]) / total_norm)
    opt_err_reconstructed = relative_frobenius_error(arr, X_k)
    energy_retention = float(np.sum(S_k ** 2) / np.sum(S ** 2))
    boundary_ratio = (
        float(S[k_int] / S[k_int - 1])
        if k_int < len(S) and S[k_int - 1] > 0.0
        else 0.0
    )

    return {
        "U": U_k,
        "S": S_k,
        "Vt": Vt_k,
        "all_singular_values": S,
        "frobenius_norm": float(np.linalg.norm(arr, ord="fro")),
        "optimal_relative_error": opt_err_spectrum,
        "optimal_relative_error_reconstructed": opt_err_reconstructed,
        "energy_retention": energy_retention,
        "boundary_ratio": boundary_ratio,
    }
