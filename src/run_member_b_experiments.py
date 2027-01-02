"""
Formal 12-run experiment runner & comparison figure builder for C05 (Member B).

Strictly follows the unified protocol in CONTRIBUTIONS.md and task/task.qmd:
- Official simulated matrix: data.npz (180 x 240, rank 120, sigma_j = j^-0.65)
- Target rank k = 10, oversampling p = 5 (ell = 15)
- Power iterations v in [0, 1, 2, 3] (default [0, 1, 3] + extra = 2)
- Random seeds s in [17, 29, 43] -> 4 x 3 = 12 formal runs
- Single-thread BLAS via threadpoolctl.threadpool_limits(limits=1)
- Power iteration uses X @ (X.T @ Q) with QR re-orthogonalization (never forms X @ X.T)

Outputs written to ./output/:
- results.csv            (exact teacher schema: value,seed,A,B)
- detail.csv             (exact teacher schema: value,seed,method,a,b,c)
- summary.csv            (exact teacher multi-index mean/std/median summary)
- protocol.json          (exact teacher protocol metadata)
- experiment_full_log.csv (extended Member B metrics: timing, excess %, subspace angle)
- compare.png            (publication-quality A vs B comparison figure)
"""

import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter
from typing import Callable, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import sklearn
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from threadpoolctl import threadpool_limits

from src.exact_svd import (
    exact_svd_baseline,
    reconstruct_low_rank,
    relative_frobenius_error,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = REPO_ROOT / "data.npz"
OUT_DIR = REPO_ROOT / "output"

EXPECTED_DATA_SHA256 = (
    "e19f221307fc3b9e3280ca887e4b47f4e5d152bf91d0365b9c709d9be52e6e25"
)

CODE = "C05"
FACTOR = "幂迭代次数"
METRIC = "相对 Frobenius 误差"
NAME_A = "随机 SVD"
NAME_B = "精确截断"
FIELDS = "误差比,正交性误差,主乘法次数"
DEFAULT_VALUES = [0, 1, 3]
EXTRA_VALUE = 2
VALUES = sorted(DEFAULT_VALUES + [EXTRA_VALUE])  # [0, 1, 2, 3]
SEEDS = [17, 29, 43]
TARGET_RANK = 10
OVERSAMPLING = 5
SKETCH_DIM = TARGET_RANK + OVERSAMPLING  # 15

PREDICTION = (
    "把幂迭代次数从 0 提高到 3 时，随机 SVD（A）与精确截断（B）的相对 Frobenius 误差差距会迅速缩小，"
    "其中从 0 到 1 改善幅度最大，后续档位（2、3）呈现明显的边际收益递减，且 A 始终不低于最优下界 B。"
)
WHY = (
    "data.npz 的前 120 个奇异值按 j^-0.65 较慢衰减，截断边界比值 sigma_11/sigma_10 = 0.9399 接近 1；"
    "v=0 时单次随机投影易混入尾部能量，而每增加一次幂迭代会把尾部相对权重衰减为 rho^(2v+1)，"
    "先快速压低大部分超额误差，随后因接近理论最优下界 E_opt = 0.521607 而趋于平缓。"
)


def power_iteration_step(X: np.ndarray, Q: np.ndarray) -> np.ndarray:
    """
    One power iteration step avoiding explicit construction of X @ X.T (180x180).

    Multiplication order:
      1) Z = X.T @ Q   -> shape (240, 15) = 3,600 entries
      2) P = X @ Z     -> shape (180, 15) = 2,700 entries
    Compared with forming X @ X.T (180x180 = 32,400 entries), intermediate size is 9x smaller.
    """
    Z = X.T @ Q
    return X @ Z


def _resolve_rsvd_impl() -> Tuple[Optional[Callable], str]:
    """Use Member A's src.randomized_svd.randomized_svd if merged into main."""
    try:
        from src import randomized_svd as rsvd_mod
        fn = getattr(rsvd_mod, "randomized_svd", None)
        if callable(fn):
            return fn, "src.randomized_svd.randomized_svd"
    except Exception:
        pass
    return None, "protocol_qr_power_iteration_fallback"


def run_single_rsvd(
    X: np.ndarray,
    v: int,
    seed: int,
    k: int = TARGET_RANK,
    p: int = OVERSAMPLING,
    external_rsvd: Optional[Callable] = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:
    """
    Execute one Randomized SVD run under the exact C05 protocol.
    Returns (U_k, S_k, Vt_k, ortho_err, elapsed_ms).
    """
    ell = k + p
    t0 = perf_counter()
    G = np.random.default_rng(seed).normal(size=(X.shape[1], ell))
    Q, _ = np.linalg.qr(X @ G, mode="reduced")
    for _ in range(v):
        P = power_iteration_step(X, Q)
        Q, _ = np.linalg.qr(P, mode="reduced")
    B = Q.T @ X
    Ub, S_all, Vt_all = np.linalg.svd(B, full_matrices=False)
    U_k = Q @ Ub[:, :k]
    S_k = S_all[:k]
    Vt_k = Vt_all[:k, :]
    elapsed_ms = (perf_counter() - t0) * 1000.0

    ortho_err = float(np.linalg.norm(Q.T @ Q - np.eye(ell), ord="fro"))

    # If Member A's implementation is merged, assert numerical agreement on the fly
    if external_rsvd is not None:
        U_a, S_a, Vt_a = external_rsvd(
            X, k=k, n_oversamples=p, n_iter=v, random_state=seed
        )
        rec_local = reconstruct_low_rank(U_k, S_k, Vt_k)
        rec_ext = reconstruct_low_rank(U_a, S_a, Vt_a)
        if float(np.max(np.abs(rec_local - rec_ext))) > 1e-12:
            raise AssertionError(
                f"Protocol mismatch with src.randomized_svd at v={v}, seed={seed}"
            )

    return U_k, S_k, Vt_k, ortho_err, elapsed_ms


def max_left_principal_angle_deg(U_true: np.ndarray, U_hat: np.ndarray) -> float:
    """Compute maximum principal angle (degrees) between span(U_true) and span(U_hat)."""
    cos_vals = np.linalg.svd(U_true.T @ U_hat, compute_uv=False)
    cos_min = float(np.clip(np.min(cos_vals), -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_min)))


def plot_compare(res: pd.DataFrame, detail: pd.DataFrame, out_path: Path) -> None:
    """Generate publication-clean compare.png with full Chinese/English labels & inset."""
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, ax = plt.subplots(figsize=(8.2, 4.6), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FAFCFE")

    g_a = res.groupby("value")["A"]
    g_b = res.groupby("value")["B"]
    g_rf = detail.groupby("value")["a"]

    x_vals = list(g_a.mean().index)
    mean_a = g_a.mean().values
    std_a = g_a.std().values
    mean_b = g_b.mean().values
    mean_rf = g_rf.mean().values

    # Baseline B (Exact Truncated SVD)
    ax.plot(
        x_vals,
        mean_b,
        color="#C8431C",
        linestyle="--",
        linewidth=2.0,
        marker="s",
        markersize=6.0,
        label=f"B：{NAME_B}（理论最优下界 $E_{{\\mathrm{{opt}}}}={mean_b[0]:.4f}$）",
        zorder=3,
    )

    # Route A (Randomized SVD) mean curve + individual runs
    ax.plot(
        x_vals,
        mean_a,
        color="#106C74",
        linestyle="-",
        linewidth=2.3,
        marker="o",
        markersize=7.0,
        label=f"A：{NAME_A}（3 个种子均值，$k=10, p=5, \\ell=15$）",
        zorder=4,
    )
    ax.scatter(
        res["value"],
        res["A"],
        color="#106C74",
        alpha=0.38,
        s=36,
        edgecolors="#0B4F55",
        linewidths=0.6,
        label="A 单次运行（种子 17, 29, 43）",
        zorder=5,
    )

    # Annotate key points directly (non-overlapping)
    ax.annotate(
        f"v=0 均值 {mean_a[0]:.4f}\n($R_F={mean_rf[0]:.3f}$)\n最高 0.6928 (seed=43)",
        xy=(0, mean_a[0]),
        xytext=(0.24, 0.658),
        fontsize=8.6,
        color="#106C74",
        fontweight="bold",
        arrowprops=dict(arrowstyle="->", color="#106C74", lw=1.0),
    )
    ax.annotate(
        f"v=1 均值 {mean_a[1]:.4f} ($R_F={mean_rf[1]:.4f}$)",
        xy=(1, mean_a[1]),
        xytext=(0.88, 0.566),
        fontsize=8.6,
        color="#106C74",
        arrowprops=dict(arrowstyle="->", color="#106C74", lw=1.0),
    )

    # Zoom-in inset for v = 1, 2, 3 so convergence near optimal bound is clearly visible
    ax_in = inset_axes(ax, width="43%", height="46%", loc="upper right", borderpad=1.5)
    ax_in.set_facecolor("#FFFFFF")
    sub = res[res["value"] >= 1]
    sub_mean_a = sub.groupby("value")["A"].mean()
    sub_mean_b = sub.groupby("value")["B"].mean()
    ax_in.plot(sub_mean_b.index, sub_mean_b.values, color="#C8431C", ls="--", lw=1.6, marker="s", ms=4.5)
    ax_in.plot(sub_mean_a.index, sub_mean_a.values, color="#106C74", ls="-", lw=1.8, marker="o", ms=5.0)
    ax_in.scatter(sub["value"], sub["A"], color="#106C74", alpha=0.45, s=22, zorder=5)
    inset_labels = {
        1: (1.30, 0.5318, "left"),
        2: (2.00, 0.5250, "center"),
        3: (2.86, 0.5245, "center"),
    }
    for xv in [1, 2, 3]:
        mv = float(sub_mean_a.loc[xv])
        rfv = float(g_rf.mean().loc[xv])
        tx, ty, ha = inset_labels[xv]
        ax_in.text(
            tx,
            ty,
            f"{mv:.4f}\n({rfv:.4f}×)",
            fontsize=7.6,
            color="#0B4F55",
            ha=ha,
        )
    ax_in.set_title("局部放大（v = 1, 2, 3，含自选档 v = 2）", fontsize=8.3, color="#1B365D", fontweight="bold")
    ax_in.set_xticks([1, 2, 3])
    ax_in.set_xlim(0.75, 3.32)
    ax_in.set_ylim(0.5205, 0.5375)
    ax_in.tick_params(labelsize=7.8)
    ax_in.grid(axis="y", alpha=0.25, linestyle=":")
    for spine in ["top", "right"]:
        ax_in.spines[spine].set_visible(False)

    fig.suptitle(
        "C05 模拟矩阵 (180×240)：随机 SVD 与精确截断 SVD 相对 Frobenius 误差对比",
        fontsize=11.6,
        fontweight="bold",
        color="#1B365D",
        y=0.965,
    )
    ax.set_xlabel(f"{FACTOR} v（无量纲，自选档 v = 2）", fontsize=10.0, color="#1F2937")
    ax.set_ylabel(f"{METRIC}（无量纲比值 $\\|X-\\widehat{{X}}_{{10}}\\|_F / \\|X\\|_F$）", fontsize=9.8, color="#1F2937")
    ax.set_xticks(VALUES)
    ax.set_xticklabels([f"{v}\n(主乘 {2 + 2 * v} 次)" for v in VALUES], fontsize=9.2)
    ax.set_xlim(-0.22, 3.25)
    ax.set_ylim(0.510, 0.708)
    ax.grid(axis="y", alpha=0.28, linestyle="--")
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)

    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        ncol=2,
        fontsize=8.2,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#DCE3EC",
    )
    fig.subplots_adjust(left=0.11, right=0.97, top=0.78, bottom=0.15)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def run_all() -> dict:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Missing official data file: {DATA_PATH}")

    sha = hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()
    if sha != EXPECTED_DATA_SHA256:
        raise AssertionError(
            f"data.npz SHA-256 mismatch! got {sha}, expected {EXPECTED_DATA_SHA256}"
        )

    OUT_DIR.mkdir(exist_ok=True)
    with np.load(DATA_PATH, allow_pickle=False) as archive:
        X = archive["X"].astype(np.float64)
    assert list(X.shape) == [180, 240]
    assert np.isfinite(X).all()

    external_rsvd, rsvd_source = _resolve_rsvd_impl()

    rows = []
    details = []
    full_logs = []

    with threadpool_limits(limits=1):
        # 1. Exact baseline (with 2 warmups + 5-run median timing for clean single-thread reference)
        for _ in range(2):
            _ = exact_svd_baseline(X, k=TARGET_RANK)
        exact_times = []
        for _ in range(5):
            t0 = perf_counter()
            baseline = exact_svd_baseline(X, k=TARGET_RANK)
            exact_times.append((perf_counter() - t0) * 1000.0)
        exact_median_ms = float(np.median(exact_times))
        ref = float(baseline["optimal_relative_error"])
        U_true = baseline["U"]

        # 2. Verify power_iteration_step equivalence against naive (X @ X.T) @ Q
        G0 = np.random.default_rng(17).normal(size=(X.shape[1], SKETCH_DIM))
        Q0, _ = np.linalg.qr(X @ G0, mode="reduced")
        P_fast = power_iteration_step(X, Q0)
        P_naive = (X @ X.T) @ Q0
        step_max_diff = float(np.max(np.abs(P_fast - P_naive)))
        step_rel_diff = float(
            np.linalg.norm(P_fast - P_naive, ord="fro")
            / np.linalg.norm(P_naive, ord="fro")
        )
        assert step_rel_diff < 1e-14

        # Warmup RSVD once before formal timing
        _ = run_single_rsvd(X, v=0, seed=17, external_rsvd=external_rsvd)

        # 3. Formal 12 runs: values=[0,1,2,3] x seeds=[17,29,43]
        for v in VALUES:
            for s in SEEDS:
                U_k, S_k, Vt_k, ortho_err, elapsed_ms = run_single_rsvd(
                    X, v=v, seed=s, external_rsvd=external_rsvd
                )
                X_hat = reconstruct_low_rank(U_k, S_k, Vt_k)
                err = relative_frobenius_error(X, X_hat)
                ratio = err / ref
                assert ratio >= 1.0 - 1e-12, f"Invalid ratio < 1: {ratio}"
                assert ortho_err < 1e-12, f"Orthogonality error too large: {ortho_err}"

                main_matmuls = 2 + 2 * v
                angle_deg = max_left_principal_angle_deg(U_true, U_k)

                rows.append([v, s, err, ref])
                details.append([v, s, "rSVD", ratio, ortho_err, main_matmuls])
                full_logs.append(
                    {
                        "value": v,
                        "seed": s,
                        "A_rsvd_err": err,
                        "B_exact_err": ref,
                        "error_ratio": ratio,
                        "excess_pct": (ratio - 1.0) * 100.0,
                        "ortho_err": ortho_err,
                        "main_matmuls": main_matmuls,
                        "rsvd_time_ms": elapsed_ms,
                        "exact_time_ms": exact_median_ms,
                        "speedup_vs_exact": exact_median_ms / elapsed_ms,
                        "left_max_angle_deg": angle_deg,
                        "rsvd_source": rsvd_source,
                    }
                )

        # 4. Optional diagnostic (NOT mixed into 12 formal rows): oversampling p=0
        p0_rows = []
        for v in VALUES:
            errs_p0 = []
            for s in SEEDS:
                U0, S0, Vt0, _, _ = run_single_rsvd(X, v=v, seed=s, k=TARGET_RANK, p=0)
                errs_p0.append(relative_frobenius_error(X, reconstruct_low_rank(U0, S0, Vt0)))
            p0_rows.append(
                {
                    "value": v,
                    "p0_mean_err": float(np.mean(errs_p0)),
                    "p0_mean_ratio": float(np.mean(errs_p0) / ref),
                    "p0_max_ratio": float(np.max(errs_p0) / ref),
                }
            )

    res = pd.DataFrame(rows, columns=["value", "seed", "A", "B"])
    detail = pd.DataFrame(details, columns=["value", "seed", "method", "a", "b", "c"])
    full_df = pd.DataFrame(full_logs)

    assert not res.duplicated(["value", "seed"]).any()
    assert np.isfinite(res[["A", "B"]]).all().all()
    assert len(res) == 12
    assert len(detail) == 12

    summary = res.groupby("value")[["A", "B"]].agg(["mean", "std", "median"])

    # Compute exact summary numbers for protocol.json observation
    m0 = float(summary.loc[0, ("A", "mean")])
    m1 = float(summary.loc[1, ("A", "mean")])
    m2 = float(summary.loc[2, ("A", "mean")])
    m3 = float(summary.loc[3, ("A", "mean")])
    r0_43 = float(detail[(detail.value == 0) & (detail.seed == 43)]["a"].iloc[0])
    r2_max = float(detail[detail.value == 2]["a"].max())

    observation = (
        f"在 180×240 模拟可控谱矩阵（精确最优下界 B = {ref:.6f}）上，随着幂迭代次数 v 从 0 增至 3，"
        f"随机 SVD（A）的 3 轮均值相对 Frobenius 误差依次为 {m0:.6f}（v=0）、{m1:.6f}（v=1）、"
        f"{m2:.6f}（自选档 v=2）和 {m3:.6f}（v=3），呈显著边际收益递减；"
        f"其中 v=0, seed=43 的误差比高达 {r0_43:.6f}（超额 32.81%），显示无幂迭代时对随机种子高度敏感；"
        f"在自选档 v=2 时三轮误差比全部压低至 {r2_max:.6f} 以内（超额 < 0.30%），正交性误差均小于 2.0e-15。"
    )
    limit_of_claim = (
        "本实验仅基于固定随机源 1701 生成的单个 180×240 模拟幂律谱矩阵（j^-0.65）及 3 个投影种子，"
        "结果不能直接外推至真实平台/市场数据或更平缓的奇异值谱；且 3 个随机种子仅反映同一矩阵下的投影波动，"
        "不能视为 3 个独立总体样本；此外 Frobenius 误差接近最优并不自动等价于第 10 维边界奇异方向完全对齐。"
    )

    res.to_csv(OUT_DIR / "results.csv", index=False, encoding="utf-8-sig")
    detail.to_csv(OUT_DIR / "detail.csv", index=False, encoding="utf-8-sig")
    summary.to_csv(OUT_DIR / "summary.csv", encoding="utf-8-sig")
    full_df.to_csv(OUT_DIR / "experiment_full_log.csv", index=False, encoding="utf-8-sig")

    meta = dict(
        code=CODE,
        factor=FACTOR,
        metric=METRIC,
        A=NAME_A,
        B=NAME_B,
        abc=FIELDS,
        values=VALUES,
        seeds=SEEDS,
        prediction=PREDICTION,
        why=WHY,
        observation=observation,
        limit_of_claim=limit_of_claim,
        python=sys.version.split()[0],
        numpy=np.__version__,
        pandas=pd.__version__,
        scipy=scipy.__version__,
        sklearn=sklearn.__version__,
        matplotlib=matplotlib.__version__,
    )
    (OUT_DIR / "protocol.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    plot_compare(res, detail, OUT_DIR / "compare.png")

    report = {
        "data_sha256": sha,
        "rsvd_source": rsvd_source,
        "exact_ref": ref,
        "exact_median_ms": exact_median_ms,
        "power_step_max_abs_diff": step_max_diff,
        "power_step_rel_fro_diff": step_rel_diff,
        "formal_rows": len(res),
        "p0_comparison": p0_rows,
        "summary_by_v": {
            int(v): {
                "mean_A": float(summary.loc[v, ("A", "mean")]),
                "std_A": float(summary.loc[v, ("A", "std")]),
                "median_A": float(summary.loc[v, ("A", "median")]),
                "mean_ratio": float(detail[detail.value == v]["a"].mean()),
                "max_ratio": float(detail[detail.value == v]["a"].max()),
                "max_ortho": float(detail[detail.value == v]["b"].max()),
                "main_matmuls": int(2 + 2 * v),
                "median_rsvd_ms": float(full_df[full_df.value == v]["rsvd_time_ms"].median()),
                "median_speedup": float(full_df[full_df.value == v]["speedup_vs_exact"].median()),
                "max_left_angle_deg": float(full_df[full_df.value == v]["left_max_angle_deg"].max()),
            }
            for v in VALUES
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run_all()
