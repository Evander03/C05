"""
Randomized SVD implementation for C05.

This module implements randomized SVD with optional power iterations.
"""

import numpy as np


def randomized_svd(
    X,
    k=10,
    n_oversamples=5,
    n_iter=0,
    random_state=17
):
    """
    Randomized SVD.

    Parameters
    ----------
    X : ndarray
        Input matrix.
    k : int
        Target rank.
    n_oversamples : int
        Oversampling parameter.
    n_iter : int
        Number of power iterations.
    random_state : int
        Random seed.

    Returns
    -------
    U : ndarray
    S : ndarray
    Vt : ndarray
    """
        # 检查输入矩阵
    X = np.asarray(X, dtype=np.float64)

    if X.ndim != 2:
        raise ValueError("X must be a 2D matrix.")

    m, n = X.shape

    if not 1 <= k <= min(m, n):
        raise ValueError("k must be between 1 and min(X.shape).")

    if n_oversamples < 0:
        raise ValueError("n_oversamples must be non-negative.")

    if n_iter < 0:
        raise ValueError("n_iter must be non-negative.")

    # 目标采样维度 ell = k + p
    ell = min(k + n_oversamples, min(m, n))

    # 固定随机种子，保证实验可复现
    rng = np.random.default_rng(random_state)

    # 生成高斯随机矩阵
    Omega = rng.standard_normal(size=(n, ell))

    # 计算随机采样矩阵
    Y = X @ Omega

        # 对采样矩阵进行 QR 分解，获得正交基 Q
    Q, _ = np.linalg.qr(Y, mode="reduced")

    # 幂迭代：增强较大奇异值方向的影响
    for _ in range(n_iter):
        Q = X @ (X.T @ Q)

        # 每轮幂迭代后重新正交化
        Q, _ = np.linalg.qr(Q, mode="reduced")
        # 将原矩阵投影到低维正交子空间
    B = Q.T @ X

    # 对低维矩阵进行精确 SVD
    Ub, S, Vt = np.linalg.svd(B, full_matrices=False)

    # 取前 k 个奇异值及对应奇异向量
    U = Q @ Ub[:, :k]
    S = S[:k]
    Vt = Vt[:k, :]

    return U, S, Vt
