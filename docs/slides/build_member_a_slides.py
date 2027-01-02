# -*- coding: utf-8 -*-
"""
Build Member A algorithm slides (6 pages) and merge with Member B's 6-page
experiment deck into a single final defense deck without touching B's source
PPTX.

Outputs:
- docs/slides/assets/a02_power_decay.png
- docs/slides/assets/a04_shape_compare.png
- docs/slides/C05_Member_A_Algorithm.pptx
- docs/slides/C05_Final_Presentation.pptx (A-1..A-5, B-1..B-6, A-6)
Optional `--export`: PDF for both decks via PowerPoint COM.
"""

import argparse
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches

SLIDES_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SLIDES_DIR))
import build_member_b_slides as mb  # noqa: E402

REPO_ROOT = SLIDES_DIR.parents[1]
ASSETS = SLIDES_DIR / "assets"
A_PPTX = SLIDES_DIR / "C05_Member_A_Algorithm.pptx"
A_PDF = SLIDES_DIR / "C05_Member_A_Algorithm.pdf"
B_PPTX = SLIDES_DIR / "C05_Member_B_Experiments.pptx"
FINAL_PPTX = SLIDES_DIR / "C05_Final_Presentation.pptx"
FINAL_PDF = SLIDES_DIR / "C05_Final_Presentation.pdf"

Y_TOP = mb.Y_CONTENT_TOP


def make_charts():
    ASSETS.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    # a02: tail weight suppression rho^(2v+1)
    rho = (11.0 / 10.0) ** (-0.65)
    v = np.array([0, 1, 2, 3])
    w = rho ** (2 * v + 1)
    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=300)
    fig.patch.set_facecolor("#F7F9FC")
    ax.set_facecolor("#FFFFFF")
    colors = ["#C8431C", "#D97706", "#106C74", "#0B4F55"]
    bars = ax.bar([f"v={x}" for x in v], w, color=colors, width=0.55, alpha=0.92)
    for b, val in zip(bars, w):
        ax.text(b.get_x() + b.get_width() / 2, val + 0.015, f"{val:.3f}", ha="center", va="bottom",
                fontsize=10.5, fontweight="bold", color="#1B365D")
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("截断边界尾部相对权重  $\\rho^{2v+1}$", fontsize=10.2, color="#1F2937")
    ax.set_title("幂迭代压低尾部权重（$\\rho=\\sigma_{11}/\\sigma_{10}=0.9399$）", fontsize=11.2,
                 fontweight="bold", color="#1B365D", pad=8)
    ax.grid(axis="y", alpha=0.25, ls=":")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.subplots_adjust(left=0.15, right=0.97, top=0.89, bottom=0.13)
    p = ASSETS / "a02_power_decay.png"
    fig.savefig(p, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)

    # a04: intermediate matrix element counts
    labels = ["显式 XX^T\n(180×180)", "先算 X^T Q\n(240×15)", "再左乘 X\n(180×15)"]
    vals = [180 * 180, 240 * 15, 180 * 15]
    cols = ["#C8431C", "#106C74", "#2563EB"]
    fig, ax = plt.subplots(figsize=(6.4, 3.5), dpi=300)
    fig.patch.set_facecolor("#F7F9FC")
    ax.set_facecolor("#FFFFFF")
    y = np.arange(len(labels))
    bars = ax.barh(y, vals, color=cols, height=0.52, alpha=0.92)
    ax.set_xscale("log")
    ax.set_xlim(1000, 120000)
    for b, val in zip(bars, vals):
        ax.text(val * 1.12, b.get_y() + b.get_height() / 2, f"{val:,} 个数", va="center",
                fontsize=10.5, fontweight="bold", color="#1B365D")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=10.0)
    ax.set_xlabel("中间矩阵元素数（对数刻度）", fontsize=10.0, color="#1F2937")
    ax.set_title("X^T Q 中间存储仅为显式 XX^T 的 1/9（3,600 vs 32,400）", fontsize=11.0,
                 fontweight="bold", color="#1B365D", pad=8)
    ax.grid(axis="x", alpha=0.25, ls=":")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.subplots_adjust(left=0.25, right=0.95, top=0.88, bottom=0.17)
    p2 = ASSETS / "a04_shape_compare.png"
    fig.savefig(p2, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p, p2


def init_a_slide(slide, page, total, section, title, subtitle, source):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = mb.rgb("bg_light")
    mb.add_text(slide, (mb.MARGIN_X, mb.Y_BREADCRUMB, 9.0, 0.26), section, size=11.0,
                color_key="teal", bold=True)
    mb.add_text(slide, (mb.CANVAS_W - mb.MARGIN_X - 1.6, mb.Y_BREADCRUMB, 1.6, 0.26),
                f"A-{page:02d} / {total:02d}", size=11.0, color_key="muted", bold=True,
                font_key="mono", align=PP_ALIGN.RIGHT)
    mb.add_text(slide, (mb.MARGIN_X, mb.Y_TITLE, mb.CONTENT_W, 0.50), title, size=24.0,
                color_key="navy", bold=True, line_spacing=1.10)
    mb.add_text(slide, (mb.MARGIN_X, mb.Y_SUBTITLE, mb.CONTENT_W, 0.34), subtitle, size=14.0,
                color_key="muted", line_spacing=1.15)
    mb.add_line(slide, mb.MARGIN_X, mb.Y_HEADER_RULE, mb.CANVAS_W - mb.MARGIN_X,
                mb.Y_HEADER_RULE, "border", 1.0)
    mb.add_line(slide, mb.MARGIN_X, mb.Y_HEADER_RULE, mb.MARGIN_X + 1.25,
                mb.Y_HEADER_RULE, "teal", 2.2)
    mb.add_line(slide, mb.MARGIN_X, mb.Y_FOOTER_RULE, mb.CANVAS_W - mb.MARGIN_X,
                mb.Y_FOOTER_RULE, "border", 0.75)
    mb.add_text(slide, (mb.MARGIN_X, mb.Y_FOOTER_TEXT, 8.6, 0.28), source, size=10.0,
                color_key="muted")
    mb.add_text(slide, (mb.CANVAS_W - mb.MARGIN_X - 4.2, mb.Y_FOOTER_TEXT, 4.2, 0.28),
                "C05 算法与统稿 · 成员 A（组长）Evander Zhang", size=10.0,
                color_key="muted", align=PP_ALIGN.RIGHT)


def bullets(slide, box, items, size=12.6, gap=5.0, color_key="body"):
    mb.add_rich(
        slide,
        box,
        [[(it, size, color_key, False, "cn")] for it in items],
        line_spacing=1.26,
        space_after_pt=gap,
    )


def add_a_slides(prs, chart_a02, chart_a04):
    res = np.genfromtxt(REPO_ROOT / "output" / "results.csv", delimiter=",", names=True, dtype=None, encoding="utf-8")
    blank = prs.slide_layouts[6]
    total = 6

    # ------------------------------------------------------------------ A-1
    s = prs.slides.add_slide(blank)
    init_a_slide(
        s, 1, total,
        "C05 算法实践 · 问题背景与研究目标",
        "只看矩阵的 15 个随机方向，能逼近前 10 层吗？",
        "随机 SVD 与幂迭代：用少量随机投影与多次矩阵扫描，逼近精确秩-10 最优下界",
        "题目：task/task.qmd · 数据：data.npz（180×240 模拟可控谱矩阵，固定随机源 1701）· 文献：Halko et al. 2011",
    )
    lb = mb.grid_box(1, 6, Y_TOP + 0.04, 5.12)
    lx, ly, lw, lh = lb
    mb.add_card(s, lb, accent_key="teal", bg_key="white")
    mb.add_text(s, (lx + 0.22, ly + 0.16, lw - 0.44, 0.34), "研究问题与统一实验协议", size=16.0,
                color_key="navy", bold=True)
    bullets(
        s,
        (lx + 0.20, ly + 0.62, lw - 0.40, 4.30),
        [
            "• 模拟矩阵 X 为 180×240（有效秩 120，σ_j = j^-0.65）；目标秩 k=10，过采样 p=5，随机方向数 ℓ=15。",
            "• 路线 A：随机 SVD（高斯随机投影 + 薄 QR + v 次幂迭代）。",
            "• 路线 B：精确秩-10 截断 SVD，给出 Eckart–Young 最优下界 E_opt = 0.521607。",
            "• 自变量：幂迭代次数 v ∈ {0,1,3} 加自选 2；种子 17/29/43；共 12 次配对模拟运行。",
            "• 指标：相对 Frobenius 误差 E_rel、误差比 R_F = E_rel/E_opt ≥ 1、基正交误差、主乘次数 c = 2+2v。",
            "• 全部为模拟数据，不含任何真实个人、平台或市场记录。",
        ],
        size=12.2,
        gap=5.5,
    )
    rb = mb.grid_box(7, 6, Y_TOP + 0.04, 5.12)
    rx, ry, rw, rh = rb
    mb.add_card(s, rb, accent_key="vermilion", bg_key="white")
    mb.add_text(s, (rx + 0.22, ry + 0.16, rw - 0.44, 0.34), "实验前的预测与理由（可证伪）", size=16.0,
                color_key="navy", bold=True)
    mb.add_callout(
        s,
        (rx + 0.20, ry + 0.60, rw - 0.40, 1.42),
        "预测：0→1 改善最大，之后边际收益递减",
        "把 v 从 0 提到 3，A 与 B 的误差差距先快速缩小、再趋平；A 的误差不低于同秩最优 B；种子间波动随 v 增大而收窄。",
        accent_key="teal", bg_key="teal_light", title_size=13.2, body_size=11.8,
    )
    mb.add_callout(
        s,
        (rx + 0.20, ry + 2.14, rw - 0.40, 1.48),
        "理由：边界奇异值太接近（σ11/σ10 = 0.9399）",
        "v=0 时 15 个随机方向易混入尾部能量；每轮 X(XᵀQ) 把尾部相对权重压成 ρ^(2v+1)（0.940→0.830→0.734→0.648），但下界 E_opt 固定，越接近越难改进。",
        accent_key="navy", bg_key="cobalt_light", title_size=13.2, body_size=11.8,
    )
    mb.add_callout(
        s,
        (rx + 0.20, ry + 3.74, rw - 0.40, 1.22),
        "能改变判断的结果（停机排查）",
        "任一运行 R_F < 1−1e-12；或增大 v 后三轮均值不降反升；或 v=1→3 几乎线性下降而无边际递减。",
        accent_key="vermilion", bg_key="vermilion_light", title_size=13.2, body_size=11.8,
    )
    s.notes_slide.notes_text_frame.text = (
        "【A-01 问题背景】本页交代题目与统一协议：180×240 模拟矩阵，k=10，p=5，ℓ=15 个随机方向，"
        "比较随机 SVD（A）与精确秩-10 截断（B，下界 0.521607）。"
        "我们的预测是 0→1 改善最大、之后边际递减、A 永远不低于 B，并给出三条可证伪判据。"
    )

    # ------------------------------------------------------------------ A-2
    s = prs.slides.add_slide(blank)
    init_a_slide(
        s, 2, total,
        "C05 算法原理 · 随机值域搜索与幂迭代",
        "随机 SVD 原理：随机值域搜索 + 幂迭代放大主导方向",
        "Halko 等人的两阶段结构：先找近似列空间的正交基 Q，再对小矩阵做精确 SVD",
        "文献：Halko, Martinsson & Tropp (2011) SIAM Review, Algorithm 4.3 / 4.4；Martinsson & Tropp (2020) Acta Numerica",
    )
    lb = mb.grid_box(1, 6, Y_TOP + 0.04, 5.12)
    lx, ly, lw, lh = lb
    mb.add_card(s, lb, accent_key="teal", bg_key="white")
    mb.add_text(s, (lx + 0.22, ly + 0.16, lw - 0.44, 0.34), "两阶段流程（k=10, p=5, ℓ=15）", size=15.5,
                color_key="navy", bold=True)
    bullets(
        s,
        (lx + 0.20, ly + 0.60, lw - 0.40, 3.25),
        [
            "① 随机投影：Y = XΩ，X 为 180×240，Ω 为 240×15 高斯随机矩阵 → Y 为 180×15。",
            "② 薄 QR：Q ← qr(Y)，得到 180×15 列正交基（每轮幂迭代后都重新正交化）。",
            "③ 幂迭代：重复 v 次 Q ← qr(X(XᵀQ))，放大前 10 层、压低尾部。",
            "④ 投影到低维：B = QᵀX 为 15×240。",
            "⑤ 小矩阵精确 SVD：B = Ub S Vᵀ；取前 k 列得 U_k = Q Ub[:, :k]、S_k、Vₜ_k。",
            "⑥ 重构：X̂_k = U_k S_k Vₜ_k；相对误差 E_rel = ‖X−X̂_k‖_F / ‖X‖_F。",
        ],
        size=12.0,
        gap=5.0,
    )
    mb.add_callout(
        s,
        (lx + 0.20, ly + 4.02, lw - 0.40, 0.94),
        "与伪代码步骤的对应",
        "第 3–4 行 = 随机值域搜索；第 5–8 行 = v 次幂迭代 + 每轮 QR；第 9–11 行 = 小矩阵精确 SVD。",
        accent_key="navy", bg_key="cobalt_light", title_size=12.2, body_size=10.8,
    )
    rb = mb.grid_box(7, 6, Y_TOP + 0.04, 5.12)
    rx, ry, rw, rh = rb
    mb.add_card(s, rb, accent_key="navy", bg_key="white")
    mb.add_text(s, (rx + 0.22, ry + 0.16, rw - 0.44, 0.34), "幂迭代为什么有效", size=15.5,
                color_key="navy", bold=True)
    mb.add_picture_fit(s, (rx + 0.24, ry + 0.56, rw - 0.48, 2.55), chart_a02)
    mb.add_text(
        s,
        (rx + 0.22, ry + 3.16, rw - 0.44, 0.56),
        "(XXᵀ)^v XΩ = UΣ^(2v+1)VᵀΩ：方向不变，奇异值取 2v+1 次方。",
        size=11.2, color_key="teal_dark", bold=True,
    )
    bullets(
        s,
        (rx + 0.22, ry + 3.78, rw - 0.44, 1.28),
        [
            "• 尾部相对比值由 ρ 变为 ρ^(2v+1)：v=3 时 0.9399^7 ≈ 0.648。",
            "• 每轮 QR 防止高次幂下溢与列共线（实测正交误差 ≤ 1.98e-15）。",
        ],
        size=11.4,
        gap=3.0,
    )
    s.notes_slide.notes_text_frame.text = (
        "【A-02 算法原理】随机 SVD 分两阶段：先随机投影并用 QR 得到列空间基，再在 15×240 的小矩阵上做精确 SVD。"
        "幂迭代把奇异值变成 2v+1 次方，边界尾部相对权重按 0.9399^(2v+1) 从 0.940 压到 0.648；"
        "每轮都必须 QR 重新正交化，实测正交误差都在 2e-15 以下。"
    )

    # ------------------------------------------------------------------ A-3
    s = prs.slides.add_slide(blank)
    init_a_slide(
        s, 3, total,
        "C05 关键实现 · 伪代码与代码映射",
        "伪代码与关键实现：固定 v 次循环 + 每轮 QR",
        "对应 src/randomized_svd.py::randomized_svd 与 power_iteration_step；Notebook 中 student(X,Q) 为同一实现",
        "代码：src/randomized_svd.py · Notebook：lab.ipynb · 命令行：run_lab.py · 测试：tests/test_randomized_svd.py",
    )
    lb = mb.grid_box(1, 7, Y_TOP + 0.04, 5.12)
    lx, ly, lw, lh = lb
    mb.add_card(s, lb, accent_key="navy", bg_key="white")
    mb.add_text(s, (lx + 0.22, ly + 0.16, lw - 0.44, 0.32), "算法 1　带幂迭代的随机 SVD", size=15.5,
                color_key="navy", bold=True)
    code = (
        "输入: X (180×240), k=10, p=5, v, seed s\n"
        "输出: U_k (180×10), S_k (10,), Vt_k (10×240)\n"
        "1  ℓ ← min(k+p, min(m,n)) = 15\n"
        "2  Ω ← N(0,1)^(240×15), rng(s)\n"
        "3  Y ← X @ Ω                 # 180×15, 主乘法 1\n"
        "4  Q ← qr(Y, \"reduced\")     # 180×15 列正交\n"
        "5  for t = 1..v do           # 固定循环，无阈值\n"
        "6      Z ← X.T @ Q           # 240×15 = 3,600 个数\n"
        "7      P ← X @ Z             # 180×15 = 2,700 个数\n"
        "8      Q ← qr(P, \"reduced\") # 每轮重新正交化\n"
        "9  B ← Q.T @ X               # 15×240, 主乘法 1\n"
        "10 [Ub, S, Vt] ← svd(B, full_matrices=false)\n"
        "11 return Q @ Ub[:, :k], S[:k], Vt[:k, :]"
    )
    mb.add_text(s, (lx + 0.22, ly + 0.58, lw - 0.44, 4.35), code, size=12.0,
                color_key="ink", font_key="mono", line_spacing=1.24)
    rb = mb.grid_box(8, 5, Y_TOP + 0.04, 5.12)
    rx, ry, rw, rh = rb
    mb.add_card(s, rb, accent_key="teal", bg_key="white")
    mb.add_text(s, (rx + 0.20, ry + 0.16, rw - 0.40, 0.34), "关键实现与核验点", size=15.5,
                color_key="navy", bold=True)
    mb.add_callout(
        s,
        (rx + 0.18, ry + 0.62, rw - 0.36, 1.56),
        "randomized_svd(...)",
        "输入校验（2D、有限值、整数 k、1≤k≤min(m,n)、n_iter≥0）→ Ω=rng.standard_normal((n,ℓ)) → Y=XΩ → QR → v 轮 power_iteration_step + QR → B=QᵀX → 小 SVD → 取前 k 个分量。",
        accent_key="teal", bg_key="teal_light", title_size=12.8, body_size=11.0,
    )
    mb.add_callout(
        s,
        (rx + 0.18, ry + 2.30, rw - 0.36, 1.34),
        "power_iteration_step(X, Q) = X @ (X.T @ Q)",
        "先算 240×15 的 Z，再左乘 X 得 180×15；不显式构造 XXᵀ。mock 测试验证 n_iter=2 调用 2 次、n_iter=0 调用 0 次。",
        accent_key="navy", bg_key="cobalt_light", title_size=12.8, body_size=11.0,
    )
    mb.add_callout(
        s,
        (rx + 0.18, ry + 3.76, rw - 0.36, 1.16),
        "Notebook 与命令行为同一实现",
        "lab.ipynb 中 student(X,Q): return X @ (X.T @ Q)；run_lab.py 的 prediction/why/extra/observation/limit 与 Notebook 完全一致。",
        accent_key="vermilion", bg_key="vermilion_light", title_size=12.8, body_size=10.8,
    )
    s.notes_slide.notes_text_frame.text = (
        "【A-03 伪代码与实现】算法采用固定 v 次幂迭代循环、没有收敛阈值；第 6–8 行是核心："
        "Z=XᵀQ 是 240×15，P=XZ 是 180×15，然后每轮薄 QR。代码对应 src/randomized_svd.py 的 randomized_svd 和 power_iteration_step，"
        "Notebook 的 student 函数写的就是 X @ (X.T @ Q)，run_lab.py 与 Notebook 字段保持一致。"
    )

    # ------------------------------------------------------------------ A-4
    s = prs.slides.add_slide(blank)
    init_a_slide(
        s, 4, total,
        "C05 计算代价 · 乘法顺序、形状与复杂度",
        "乘法顺序与计算代价：先算 XᵀQ，中间存储仅为 1/9",
        "纸笔练习答案：X 为 180×240、Q 为 180×15 时，两种次序最终形状一致，但中间矩阵规模相差 9 倍",
        "实测：最大绝对差 5.55e-17，相对 Frobenius 差 2.91e-16（evidence.csv 第 1 条；tests/test_randomized_svd.py）",
    )
    lb = mb.grid_box(1, 6, Y_TOP + 0.04, 5.12)
    lx, ly, lw, lh = lb
    mb.add_card(s, lb, accent_key="teal", bg_key="white")
    mb.add_text(s, (lx + 0.22, ly + 0.16, lw - 0.44, 0.32), "两种乘法次序对比", size=15.5,
                color_key="navy", bold=True)
    # good order
    mb.add_rect(s, (lx + 0.20, ly + 0.60, lw - 0.40, 1.42), fill_key="teal_light", border_key="teal", border_pt=1.1)
    mb.add_rich(
        s,
        (lx + 0.32, ly + 0.68, lw - 0.64, 1.28),
        [
            [("✔ 正式写法：X @ (X.T @ Q)", 13.0, "teal_dark", True, "cn")],
            [("Xᵀ(240×180) @ Q(180×15) → Z(240×15) = 3,600 个数", 11.0, "ink", True, "cn")],
            [("X(180×240) @ Z(240×15) → P(180×15) = 2,700 个数", 11.0, "body", False, "cn")],
            [("每步 S=O(mnℓ)，读入 X 与 Xᵀ 各 1 遍（共 2 遍）", 11.0, "muted", False, "cn")],
        ],
        line_spacing=1.22, space_after_pt=2.5,
    )
    # bad order
    mb.add_rect(s, (lx + 0.20, ly + 2.14, lw - 0.40, 1.28), fill_key="vermilion_light", border_key="vermilion", border_pt=0.9)
    mb.add_rich(
        s,
        (lx + 0.32, ly + 2.22, lw - 0.64, 1.14),
        [
            [("✘ 显式构造：P = (X @ X.T) @ Q", 13.0, "vermilion", True, "cn")],
            [("先算 X @ Xᵀ 产生 180×180 = 32,400 个数", 11.2, "body", False, "cn")],
            [("中间存储是正式写法的 9 倍，复杂度 O(m²n)", 11.0, "muted", False, "cn")],
        ],
        line_spacing=1.22, space_after_pt=2.5,
    )
    mb.add_callout(
        s,
        (lx + 0.20, ly + 3.56, lw - 0.40, 1.40),
        "复杂度与读入代价",
        "• 主乘 c = 2+2v（XΩ、每轮 2 次、QᵀX）；总代价 O((2+2v)mnℓ)。\n"
        "• 读入 X 共 2+2v 遍；薄 QR O(mℓ²)、小 SVD O(nℓ²) 为低阶项。\n"
        "• 精确稠密 SVD 为 O(m²n)，需整体分解。",
        accent_key="navy", bg_key="cobalt_light", title_size=12.8, body_size=10.4,
    )
    rb = mb.grid_box(7, 6, Y_TOP + 0.04, 5.12)
    rx, ry, rw, rh = rb
    mb.add_card(s, rb, accent_key="navy", bg_key="white")
    mb.add_text(s, (rx + 0.22, ry + 0.16, rw - 0.44, 0.32), "元素数对比与实测耗时", size=15.5,
                color_key="navy", bold=True)
    mb.add_picture_fit(s, (rx + 0.24, ry + 0.50, rw - 0.48, 2.32), chart_a04)
    mb.add_three_line_table(
        s,
        (rx + 0.22, ry + 2.94, rw - 0.44, 1.68),
        headers=["v", "主乘次数 c=2+2v", "中位耗时", "相对 Exact"],
        rows=[
            ["0", "2", "0.30 ms", "12.8×"],
            ["1", "4", "0.40 ms", "9.6×"],
            ["2（自选）", "6", "0.49 ms", "7.8×"],
            ["3", "8", "0.61 ms", "6.3×"],
        ],
        col_widths=[0.9, 1.5, 1.2, 1.2],
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
        highlight_rows=[2],
        highlight_color="teal_light",
        highlight_text_key="teal_dark",
        font_size=10.5,
    )
    mb.add_text(s, (rx + 0.22, ry + 4.76, rw - 0.44, 0.28), "精确经济 SVD 单线程中位耗时 3.83 ms（output/experiment_full_log.csv）",
                size=9.4, color_key="muted")
    s.notes_slide.notes_text_frame.text = (
        "【A-04 乘法顺序与代价】这是题目纸笔练习：X 180×240、Q 180×15，先算 XᵀQ 只产生 240×15=3,600 个数，"
        "再左乘 X 得 180×15；若先算 XXᵀ 是 180×180=32,400 个数，中间存储 9 倍，且复杂度是 O(m²n)。"
        "主乘次数 2+2v，读入 X 也是 2+2v 遍；单线程实测 v=0..3 为 0.30/0.40/0.49/0.61 ms，精确是 3.83 ms。"
    )

    # ------------------------------------------------------------------ A-5
    s = prs.slides.add_slide(blank)
    init_a_slide(
        s, 5, total,
        "C05 算法测试 · 单元测试与证据",
        "单元测试与数值核验：18 项 unittest 全部通过",
        "成员 A 8 项算法测试 + 成员 B 10 项基准/协议测试；关键证据可追溯到 evidence.csv",
        "测试：tests/test_randomized_svd.py · tests/test_exact_svd.py · tests/test_experiment_protocol.py · evidence.csv 第 1–2、6 条",
    )
    mb.add_three_line_table(
        s,
        mb.grid_box(1, 12, Y_TOP + 0.04, 2.18),
        headers=["测试文件", "项数", "主要覆盖内容", "结果"],
        rows=[
            ["tests/test_randomized_svd.py（A）", "8", "形状(180×10)/(10,)/(10×240)、正交性、可复现、误差随 v 下降且 ≥ E_opt、非法输入；新增 power_iteration_step 等价/不构造 XXᵀ/调用次数 3 项", "8/8 通过"],
            ["tests/test_exact_svd.py（B）", "6", "精确基准双口径一致、Eckart–Young 下界、k=1/满秩/转置边界、非法输入", "6/6 通过"],
            ["tests/test_experiment_protocol.py（B）", "4", "data.npz SHA-256、12 行输出 schema、R_F≥1、正交误差<1e-12、c=2+2v、evidence.csv 六列", "4/4 通过"],
            ["合计", "18", "python -B -m unittest discover -s tests -p \"test_*.py\" -v（约 0.5 s）", "18/18 OK"],
        ],
        col_widths=[3.0, 0.7, 6.6, 1.1],
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.RIGHT],
        highlight_rows=[3],
        highlight_color="teal_light",
        highlight_text_key="teal_dark",
        font_size=11.0,
    )
    mb.add_callout(
        s,
        mb.grid_box(1, 6, 4.00, 2.56),
        "核心步骤的预期值与实测值",
        "• 预期：power_iteration_step(X,Q) 输出 (180,15)，与 (X@X.T)@Q 相对 Frobenius 差 < 1e-14；中间 XᵀQ 为 (240,15)。\n"
        "• 实测：最大绝对差 5.55e-17，相对差 2.91e-16；记录 matmul 操作数只出现 (240,180)@(180,15) 与 (180,240)@(240,15)，不出现 (180,240)@(240,180)。\n"
        "• mock 计数：n_iter=2 调用 2 次，n_iter=0 调用 0 次。",
        accent_key="teal", bg_key="teal_light", title_size=13.2, body_size=11.4,
    )
    mb.add_callout(
        s,
        mb.grid_box(7, 6, 4.00, 2.56),
        "数据与精确基准的核验",
        "• data.npz SHA-256 = e19f2213...52e6e25，全程只读未改；float32 存储、float64 计算，按 make_data.py 重建转 float32 最大差 0.0。\n"
        "• E_opt = 0.521606620621，奇异值口径与重构口径差 0.0；Eckart–Young 扰动误差严格大于 E_opt。\n"
        "• 全部 12 轮 R_F ≥ 1，正交误差 ≤ 1.98e-15；出现异常按“数据哈希→分母与秩→Q 正交性/种子→乘法次序”排查。",
        accent_key="vermilion", bg_key="vermilion_light", title_size=13.2, body_size=11.4,
    )
    s.notes_slide.notes_text_frame.text = (
        "【A-05 单元测试】我们共 18 项 unittest：A 负责的 8 项在 tests/test_randomized_svd.py，"
        "新增的 3 项分别验证幂迭代步等价与形状、用记录 matmul 操作数证明不构造 XXᵀ、以及 randomized_svd 的调用次数；"
        "B 负责 10 项基准和协议测试。所有断言通过，关键数字都登记在 evidence.csv。"
    )

    # ------------------------------------------------------------------ A-6
    s = prs.slides.add_slide(blank)
    init_a_slide(
        s, 6, total,
        "C05 最终统稿 · 复现与提交清单",
        "统稿、复现与提交清单",
        "代码、Notebook、论文、Slides 与证据全部对齐；下列数字均可在仓库与 output/ 中复核",
        "复现：data.npz（SHA-256 e19f2213...52e6e25）· output/* · evidence.csv · paper/paper.qmd",
    )
    cards = [
        ("01 · 代码与测试", "18/18 unittest 通过", "• randomized_svd 每轮调用 power_iteration_step\n• 合并后 B 脚本自动调用 A 实现，12 组在线断言通过\n• results/summary/detail 与原记录字节一致\n• 18 项（A 8 + B 10）约 0.5 s 全过", "teal"),
        ("02 · 论文与图表", "正文约 3386 汉字", "• paper.qmd 整合 A 算法章节 + B 实验章节\n• 图 1 + 表 1（4 档 12 轮实验）\n• 3 项 DOI 可定位参考文献；无模板占位符\n• paper.html / paper.pdf 已生成并检查相对路径", "navy"),
        ("03 · 复现与交付", "11 个代码格无错误", "• lab.ipynb 从零执行并保存输出；run_lab.py 一致\n• data.npz 未改动；output/ 全套产物齐全\n• evidence.csv 六列 6 条记录完整\n• 提交包：C05_302024562045.zip（论文 PDF、Notebook、数据、output、代码、Slides）", "vermilion"),
    ]
    for i, (tag, head, desc, ac) in enumerate(cards):
        box = mb.grid_box(1 + i * 4, 4, Y_TOP + 0.06, 3.42)
        bx, by, bw, bh = box
        mb.add_card(s, box, accent_key=ac, bg_key="white")
        mb.add_text(s, (bx + 0.18, by + 0.14, bw - 0.36, 0.28), tag, size=11.8, color_key=ac, bold=True)
        mb.add_text(s, (bx + 0.18, by + 0.46, bw - 0.36, 0.38), head, size=15.2, color_key="navy", bold=True)
        mb.add_line(s, bx + 0.18, by + 0.92, bx + bw - 0.18, by + 0.92, "border", 0.8)
        mb.add_text(s, (bx + 0.18, by + 1.04, bw - 0.36, 2.24), desc, size=11.0, color_key="body", line_spacing=1.28)
    banner = mb.grid_box(1, 12, 5.26, 1.42)
    bx, by, bw, bh = banner
    mb.add_rect(s, banner, fill_key="navy", border_key=None)
    mb.add_rect(s, (bx, by, 0.10, bh), fill_key="teal", border_key=None)
    mb.add_rich(
        s,
        (bx + 0.26, by + 0.14, bw - 0.46, 1.16),
        [
            [("一键复现命令（仓库根目录）", 13.8, "teal_light", True, "cn")],
            [("python -B -m src.check_data_baseline  →  python -B -m src.run_member_b_experiments  →  python -B -m unittest discover -s tests -p \"test_*.py\" -v  →  jupyter nbconvert --to notebook --execute lab.ipynb --inplace",
              10.2, "white", False, "mono")],
            [("答辩主线：问题与预测 → 随机 SVD 原理与伪代码 → 乘法顺序/复杂度/单元测试 → 12 轮实验与边界（B 部分 6 页）→ 统稿复现清单",
              11.6, "border", False, "cn")],
        ],
        line_spacing=1.28, space_after_pt=3.5,
    )
    s.notes_slide.notes_text_frame.text = (
        "【A-06 统稿与复现验收】最后汇报统稿状态：18 项测试全部通过，合并后 B 的实验脚本自动调用 A 的 randomized_svd 并通过 12 组在线断言，"
        "results/summary/detail 字节一致；论文正文约 3386 汉字，含图 1 和表 1、3 项 DOI 文献；Notebook 从零运行 11 个代码格无错误，"
        "data.npz 未改动，提交材料按题号+学号命名。"
    )
    return prs


def reorder_final(prs, n_a=6, n_b=6):
    """Move A-1..A-5 before B-1..B-6 and keep A-6 last."""
    sldIdLst = prs.slides._sldIdLst
    ids = list(sldIdLst)
    # ids: [B0..B5, A0..A5]
    if len(ids) != n_a + n_b:
        raise RuntimeError(f"unexpected slide count {len(ids)}")
    b_ids = ids[:n_b]
    a_ids = ids[n_b:]
    order = a_ids[:5] + b_ids + a_ids[5:]
    for el in list(sldIdLst):
        sldIdLst.remove(el)
    for el in order:
        sldIdLst.append(el)


def export_pdf(pptx_path, pdf_path):
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    app = None
    pres = None
    try:
        app = win32com.client.DispatchEx("PowerPoint.Application")
        pres = app.Presentations.Open(os.path.abspath(str(pptx_path)), ReadOnly=True, Untitled=False, WithWindow=False)
        pres.SaveAs(os.path.abspath(str(pdf_path)), 32)
        print(f"[OK] PDF -> {pdf_path} ({pres.Slides.Count} slides)")
    finally:
        if pres is not None:
            try:
                pres.Close()
            except Exception:
                pass
        if app is not None:
            try:
                app.Quit()
            except Exception:
                pass
        pythoncom.CoUninitialize()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", action="store_true")
    args = parser.parse_args()

    chart_a02, chart_a04 = make_charts()
    # Standalone A deck
    prs_a = Presentation()
    prs_a.slide_width = Inches(mb.CANVAS_W)
    prs_a.slide_height = Inches(mb.CANVAS_H)
    add_a_slides(prs_a, chart_a02, chart_a04)
    prs_a.save(str(A_PPTX))
    print(f"[OK] A deck -> {A_PPTX}")

    # Final merged deck: open B's original (never overwrite), append A, reorder
    prs_f = Presentation(str(B_PPTX))
    add_a_slides(prs_f, chart_a02, chart_a04)
    reorder_final(prs_f)
    prs_f.save(str(FINAL_PPTX))
    print(f"[OK] Final deck -> {FINAL_PPTX} ({len(prs_f.slides)} slides)")

    if args.export:
        export_pdf(A_PPTX, A_PDF)
        export_pdf(FINAL_PPTX, FINAL_PDF)


if __name__ == "__main__":
    main()
