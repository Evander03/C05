"""
Reproducible data integrity & exact rank-k SVD baseline checker for C05 (Member B).

Usage:
    python -m src.check_data_baseline --data-path path/to/data.npz
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from src.exact_svd import exact_svd_baseline


def inspect_data_and_baseline(data_path: Path, k: int = 10) -> dict:
    """Inspect data.npz integrity, spectrum adherence, and exact rank-k baseline."""
    if not data_path.exists():
        raise FileNotFoundError(f"Data file not found: {data_path}")

    raw_bytes = data_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    with np.load(data_path, allow_pickle=False) as archive:
        keys = list(archive.files)
        if "X" not in archive:
            raise KeyError(f"Expected key 'X' in {data_path}, found {keys}")
        X_raw = archive["X"]

    X = X_raw.astype(np.float64)
    baseline = exact_svd_baseline(X, k=k)
    sv = baseline["all_singular_values"]

    # Compare leading 120 singular values against the C05 analytical j^-0.65 rule
    rank_expected = min(120, len(sv))
    sv_theo = np.arange(1, rank_expected + 1, dtype=np.float64) ** (-0.65)
    max_sv_diff = float(np.max(np.abs(sv[:rank_expected] - sv_theo)))
    max_tail_sv = float(np.max(sv[rank_expected:])) if len(sv) > rank_expected else 0.0

    return {
        "data_path": str(data_path.resolve()),
        "bytes": len(raw_bytes),
        "sha256": sha256,
        "keys": keys,
        "raw_dtype": str(X_raw.dtype),
        "shape": list(X.shape),
        "all_finite": bool(np.isfinite(X).all()),
        "min": float(X.min()),
        "max": float(X.max()),
        "mean": float(X.mean()),
        "std": float(X.std()),
        "k": k,
        "frobenius_norm": baseline["frobenius_norm"],
        "optimal_relative_error": baseline["optimal_relative_error"],
        "optimal_relative_error_reconstructed": baseline["optimal_relative_error_reconstructed"],
        "energy_retention": baseline["energy_retention"],
        "boundary_ratio_sigma11_over_sigma10": baseline["boundary_ratio"],
        "max_sv_diff_first_120": max_sv_diff,
        "max_tail_sv_after_120": max_tail_sv,
    }


def main():
    parser = argparse.ArgumentParser(description="Audit C05 data.npz and exact SVD baseline.")
    parser.add_argument(
        "--data-path",
        type=Path,
        default=Path("data.npz"),
        help="Path to the C05 data.npz file (default: ./data.npz).",
    )
    parser.add_argument("--k", type=int, default=10, help="Target truncation rank (default: 10).")
    args = parser.parse_args()

    report = inspect_data_and_baseline(args.data_path, k=args.k)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
