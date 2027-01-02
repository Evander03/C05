# -*- coding: utf-8 -*-
"""
C05 最终答辩 Slides 统一生成脚本（12 页，上一版原生 PPTX 生成器，保留作历史参考）。

注意：当前最终答辩稿已改为 HTML 版本，源文件为
    docs/slides/C05_Final_Presentation.html
请使用
    python docs/slides/export_html_deck.py --pdf --pptx
重新导出 PDF / PPTX；在最终提交前请勿运行本脚本覆盖已导出文件。

输出：
- docs/slides/assets/a02_power_decay.png   （楷体 / Times New Roman 重绘）
- docs/slides/assets/a04_shape_compare.png （楷体 / Times New Roman 重绘）
- docs/slides/assets/p01_spectrum.png      （楷体 / Times New Roman 重绘）
- docs/slides/assets/p05_diagnostics.png   （楷体 / Times New Roman 重绘）
- docs/slides/C05_Final_Presentation.pptx
- docs/slides/C05_Final_Presentation.pdf   （--export，PowerPoint COM）

用法：
    python docs/slides/build_final_presentation.py --export
    python docs/slides/build_final_presentation.py --export --preview-dir docs/slides/previews

约束：
- 所有文本 run 同时写入 Latin = Times New Roman、East Asian = 楷体。
- 页面底部、右上角不放任何文字；不出现页脚、页码、题目/来源/主讲标识与 Evander。
- 数值全部来自 output/*.csv、data.npz、evidence.csv 与 paper/paper.qmd。
"""

import argparse
import os
from pathlib import Path
from typing import Optional, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

SLIDES_DIR = Path(__file__).resolve().parent
REPO_ROOT = SLIDES_DIR.parents[1]
ASSETS = SLIDES_DIR / "assets"
PPTX_OUT = SLIDES_DIR / "C05_Final_Presentation.pptx"
PDF_OUT = SLIDES_DIR / "C05_Final_Presentation.pdf"
COMPARE_PNG = REPO_ROOT / "output" / "compare.png"

CANVAS_W = 13.333333
CANVAS_H = 7.5
MARGIN_X = 0.62
CONTENT_W = CANVAS_W - 2 * MARGIN_X
CONTENT_TOP = 1.45
CONTENT_BOTTOM = 6.80

LATIN_FONT = "Times New Roman"
EA_FONT = "楷体"

HEX = {
    "navy": "#1B365D",
    "teal": "#106C74",
    "teal_dark": "#0B4F55",
    "teal_light": "#EFFAF9",
    "vermilion": "#C8431C",
    "vermilion_light": "#FEF2F2",
    "bg": "#F7F9FC",
    "white": "#FFFFFF",
    "ink": "#141820",
    "body": "#334155",
    "muted": "#64748B",
    "border": "#DCE3EC",
    "surface": "#EDF2F7",
}


def rgb(key_or_hex: str) -> RGBColor:
    h = key_or_hex if key_or_hex.startswith("#") else HEX[key_or_hex]
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# --------------------------------------------------------------------------- text/font helpers
def style_run(run, size: float, color: str = "body", bold: bool = False, italic: bool = False):
    """Set Latin = Times New Roman, East Asian = 楷体 on every run."""
    run.font.name = LATIN_FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color)
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        for el in rPr.findall(qn(tag)):
            rPr.remove(el)
    ea = OxmlElement("a:ea")
    ea.set("typeface", EA_FONT)
    cs = OxmlElement("a:cs")
    cs.set("typeface", LATIN_FONT)
    latin = rPr.find(qn("a:latin"))
    if latin is not None:
        latin.addnext(ea)
    else:
        rPr.append(ea)
    ea.addnext(cs)
    return run


def add_text(
    slide,
    box,
    text: str,
    size: float = 18,
    color: str = "body",
    bold: bool = False,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    line_spacing: float = 1.16,
    space_after: float = 0.0,
):
    x, y, w, h = box
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.01)
    tf.margin_right = Inches(0.01)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        if space_after:
            p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = line
        style_run(r, size, color, bold)
    return tb


def add_rich(
    slide,
    box,
    paragraphs,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    line_spacing: float = 1.16,
    space_after: float = 0.0,
):
    """paragraphs: list of paragraphs; each paragraph is list of (text, size, color, bold)."""
    x, y, w, h = box
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.01)
    tf.margin_right = Inches(0.01)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    for idx, runs in enumerate(paragraphs):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        if space_after:
            p.space_after = Pt(space_after)
        for item in runs:
            txt, sz, ck = item[0], item[1], item[2]
            bd = item[3] if len(item) > 3 else False
            r = p.add_run()
            r.text = txt
            style_run(r, sz, ck, bd)
    return tb


# --------------------------------------------------------------------------- shape helpers
def add_line(slide, x1, y1, x2, y2, color: str = "border", width_pt: float = 1.0):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    conn.line.color.rgb = rgb(color)
    conn.line.width = Pt(width_pt)
    conn.shadow.inherit = False
    return conn


def add_rect(slide, box, fill: Optional[str] = "white", border: Optional[str] = "border", border_pt: float = 0.75):
    x, y, w, h = box
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill)
    if border is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = rgb(border)
        shp.line.width = Pt(border_pt)
    shp.shadow.inherit = False
    return shp


def add_card(slide, box, accent: Optional[str] = None, bg: str = "white", border: str = "border"):
    x, y, w, h = box
    add_rect(slide, box, fill=bg, border=border, border_pt=0.75)
    if accent:
        add_rect(slide, (x, y, w, 0.06), fill=accent, border=None)


def add_picture_fit(slide, box, image_path: Path):
    x, y, max_w, max_h = box
    with Image.open(image_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    if ratio >= max_w / max_h:
        fw, fh = max_w, max_w / ratio
    else:
        fh, fw = max_h, max_h * ratio
    left = x + (max_w - fw) / 2.0
    top = y + (max_h - fh) / 2.0
    return slide.shapes.add_picture(
        str(image_path), Inches(left), Inches(top), width=Inches(fw), height=Inches(fh)
    )


def set_bg(slide, color: str = "bg"):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(color)


def new_content_slide(prs, title: str):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s, "bg")
    add_rect(s, (MARGIN_X, 0.44, 0.10, 0.64), fill="teal", border=None)
    add_text(
        s,
        (MARGIN_X + 0.28, 0.36, CONTENT_W - 0.28, 0.80),
        title,
        size=30,
        color="navy",
        bold=True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    add_line(s, MARGIN_X, 1.24, CANVAS_W - MARGIN_X, 1.24, "border", 0.9)
    add_line(s, MARGIN_X, 1.24, MARGIN_X + 1.35, 1.24, "teal", 2.4)
    return s


def add_metric_tile(slide, box, value: str, label: str, accent: str = "teal", value_size: float = 30, label_size: float = 15):
    x, y, w, h = box
    add_card(slide, box, accent=accent, bg="white")
    add_text(slide, (x + 0.24, y + 0.18, w - 0.48, 0.58), value, size=value_size, color="navy", bold=True, anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, (x + 0.24, y + 0.80, w - 0.48, min(0.42, h - 0.84)), label, size=label_size, color="muted")


def add_bullets(slide, box, items: Sequence[str], size: float = 18, color: str = "body", space_after: float = 9, line_spacing: float = 1.18):
    paragraphs = [[(item, size, color, False)] for item in items]
    return add_rich(slide, box, paragraphs, line_spacing=line_spacing, space_after=space_after)


def add_callout(slide, box, title: str, title_size: float = 17, body: Optional[str] = None, body_size: float = 17, accent: str = "teal", bg: str = "teal_light"):
    x, y, w, h = box
    add_rect(slide, box, fill=bg, border=None)
    add_rect(slide, (x, y, 0.07, h), fill=accent, border=None)
    paragraphs = [[(title, title_size, accent, True)]]
    if body:
        paragraphs.append([(body, body_size, "body", False)])
    return add_rich(slide, (x + 0.18, y + 0.09, w - 0.28, h - 0.14), paragraphs, line_spacing=1.16, space_after=4)


# --------------------------------------------------------------------------- charts
def configure_matplotlib():
    plt.rcParams["font.family"] = ["Times New Roman", "KaiTi"]
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.unicode_minus"] = False


def build_charts():
    ASSETS.mkdir(parents=True, exist_ok=True)
    configure_matplotlib()

    # ---- a02: tail weight suppression rho^(2v+1)
    rho = (11.0 / 10.0) ** (-0.65)
    v = np.array([0, 1, 2, 3])
    w = rho ** (2 * v + 1)
    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=300)
    fig.patch.set_facecolor("#F7F9FC")
    ax.set_facecolor("#FFFFFF")
    colors = ["#C8431C", "#D97706", "#106C74", "#0B4F55"]
    bars = ax.bar([f"v={x}" for x in v], w, color=colors, width=0.54, alpha=0.94)
    for b, val in zip(bars, w):
        ax.text(
            b.get_x() + b.get_width() / 2,
            val + 0.015,
            f"{val:.3f}",
            ha="center",
            va="bottom",
            fontsize=12.0,
            fontweight="bold",
            color="#1B365D",
        )
    ax.set_ylim(0, 1.10)
    ax.set_ylabel("截断边界尾部相对权重  ρ^(2v+1)", fontsize=11.5, color="#1F2937")
    ax.set_title(
        "幂迭代压低尾部权重（ρ = σ11/σ10 = 0.9399）",
        fontsize=13.0,
        fontweight="bold",
        color="#1B365D",
        pad=9,
    )
    ax.tick_params(axis="both", labelsize=11.0, colors="#334155")
    ax.grid(axis="y", alpha=0.25, ls=":")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.subplots_adjust(left=0.15, right=0.97, top=0.88, bottom=0.13)
    fig.savefig(ASSETS / "a02_power_decay.png", dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)

    # ---- a04: intermediate matrix element counts
    labels = ["显式 XXᵀ\n(180×180)", "先算 XᵀQ\n(240×15)", "再左乘 X\n(180×15)"]
    vals = [180 * 180, 240 * 15, 180 * 15]
    cols = ["#C8431C", "#106C74", "#2563EB"]
    fig, ax = plt.subplots(figsize=(6.4, 3.5), dpi=300)
    fig.patch.set_facecolor("#F7F9FC")
    ax.set_facecolor("#FFFFFF")
    y = np.arange(len(labels))
    bars = ax.barh(y, vals, color=cols, height=0.50, alpha=0.94)
    ax.set_xscale("log")
    ax.set_xlim(1000, 120000)
    for b, val in zip(bars, vals):
        ax.text(
            val * 1.12,
            b.get_y() + b.get_height() / 2,
            f"{val:,} 个数",
            va="center",
            fontsize=12.0,
            fontweight="bold",
            color="#1B365D",
        )
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=11.2)
    ax.tick_params(axis="x", labelsize=10.5, colors="#334155")
    ax.set_xlabel("中间矩阵元素数（对数刻度）", fontsize=11.2, color="#1F2937")
    ax.set_title(
        "XᵀQ 中间存储仅为显式 XXᵀ 的 1/9（3,600 vs 32,400）",
        fontsize=12.5,
        fontweight="bold",
        color="#1B365D",
        pad=9,
    )
    ax.grid(axis="x", alpha=0.25, ls=":")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.subplots_adjust(left=0.25, right=0.95, top=0.87, bottom=0.17)
    fig.savefig(ASSETS / "a04_shape_compare.png", dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)

    # ---- p01: singular value spectrum of data.npz
    with np.load(REPO_ROOT / "data.npz", allow_pickle=False) as f:
        X = f["X"].astype(np.float64)
    sv = np.linalg.svd(X, compute_uv=False)
    j = np.arange(1, 121)
    sv_theo = j ** (-0.65)

    fig, ax = plt.subplots(figsize=(6.8, 4.1), dpi=300)
    fig.patch.set_facecolor("#F7F9FC")
    ax.set_facecolor("#FFFFFF")
    ax.axvspan(1, 10.5, color="#EFFAF9", alpha=0.95, zorder=1)
    ax.axvline(10.5, color="#C8431C", ls="--", lw=1.4, zorder=2)
    ax.plot(j, sv_theo, color="#94A3B8", lw=2.2, ls="-", label="理论公式 σ_j = j^-0.65", zorder=3)
    ax.scatter(j[:30], sv[:30], color="#106C74", s=22, zorder=4, label="实测奇异值（前 120 项）")
    ax.plot(j[29:], sv[29:120], color="#106C74", lw=1.6, zorder=4)
    ax.set_yscale("log")
    ax.set_xlim(0, 122)
    ax.set_ylim(0.032, 1.35)
    ax.annotate(
        "截断边界 k = 10\nσ11/σ10 = 0.9399",
        xy=(10.5, sv[9]),
        xytext=(24, 0.56),
        fontsize=10.2,
        fontweight="bold",
        color="#C8431C",
        arrowprops=dict(arrowstyle="->", color="#C8431C", lw=1.1),
    )
    ax.annotate(
        "前 10 层保留 72.8% 能量",
        xy=(6.0, 0.068),
        xytext=(18.0, 0.052),
        fontsize=9.8,
        fontweight="bold",
        color="#0B4F55",
        arrowprops=dict(arrowstyle="->", color="#106C74", lw=1.0),
    )
    ax.text(
        68,
        0.20,
        "最大偏差 |σ_j − j^-0.65| = 5.58×10^-10\n第 121–180 项 ≤ 4.35×10^-9（float32 底噪）",
        fontsize=9.3,
        color="#334155",
        bbox=dict(boxstyle="round,pad=0.35", fc="#F8FAFC", ec="#DCE3EC"),
    )
    ax.set_title("180×240 模拟矩阵奇异值谱核查", fontsize=12.6, fontweight="bold", color="#1B365D", pad=8)
    ax.set_xlabel("奇异值序号 j（有效秩 120）", fontsize=10.8, color="#1F2937")
    ax.set_ylabel("奇异值 σ_j（对数刻度）", fontsize=10.8, color="#1F2937")
    ax.tick_params(axis="both", labelsize=9.6, colors="#334155")
    ax.grid(axis="y", alpha=0.25, ls=":")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.legend(loc="upper right", fontsize=9.0, frameon=True, facecolor="#FFFFFF", edgecolor="#DCE3EC")
    fig.subplots_adjust(left=0.13, right=0.97, top=0.89, bottom=0.14)
    fig.savefig(ASSETS / "p01_spectrum.png", dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)

    # ---- p05: diagnostics (p=0 ablation + left principal angles)
    full_df = pd.read_csv(REPO_ROOT / "output" / "experiment_full_log.csv")
    v_vals = np.array([0, 1, 2, 3])
    p5_excess = [float((full_df[full_df.value == v]["error_ratio"].mean() - 1.0) * 100.0) for v in v_vals]
    ref = float(full_df["B_exact_err"].iloc[0])
    p0_excess = []
    for vv in v_vals:
        errs = []
        for s in [17, 29, 43]:
            G = np.random.default_rng(s).normal(size=(X.shape[1], 10))
            Q, _ = np.linalg.qr(X @ G, mode="reduced")
            for _ in range(vv):
                Q, _ = np.linalg.qr(X @ (X.T @ Q), mode="reduced")
            Ub, Sb, Vtb = np.linalg.svd(Q.T @ X, full_matrices=False)
            rec = (Q @ Ub[:, :10] * Sb[:10]) @ Vtb[:10, :]
            errs.append(float(np.linalg.norm(X - rec) / np.linalg.norm(X)))
        p0_excess.append((float(np.mean(errs)) / ref - 1.0) * 100.0)

    ang_mean = [float(full_df[full_df.value == v]["left_max_angle_deg"].mean()) for v in v_vals]
    ang_max = [float(full_df[full_df.value == v]["left_max_angle_deg"].max()) for v in v_vals]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 3.25), dpi=300)
    fig.patch.set_facecolor("#F7F9FC")
    for ax in (ax1, ax2):
        ax.set_facecolor("#FFFFFF")
        for sp in ["top", "right"]:
            ax.spines[sp].set_visible(False)

    wbar = 0.34
    b1 = ax1.bar(v_vals - wbar / 2, p0_excess, width=wbar, color="#C8431C", alpha=0.90, label="无过采样 p = 0（ℓ = 10）")
    b2 = ax1.bar(v_vals + wbar / 2, p5_excess, width=wbar, color="#106C74", alpha=0.94, label="原协议 p = 5（ℓ = 15）")
    ax1.set_yscale("log")
    ax1.set_ylim(0.015, 85)
    ax1.set_xticks(v_vals)
    ax1.set_xticklabels([f"v = {v}" for v in v_vals], fontsize=11.0)
    ax1.tick_params(axis="y", labelsize=9.8, colors="#334155")
    ax1.set_ylabel("平均超额误差 100(R_F − 1) (%)，对数", fontsize=10.5, color="#1F2937")
    ax1.set_title("选做消融：过采样 p = 5 vs 无过采样 p = 0", fontsize=12.0, fontweight="bold", color="#1B365D", pad=8)
    ax1.grid(axis="y", alpha=0.25, ls=":")
    for rect, val in zip(b1, p0_excess):
        ax1.text(rect.get_x() + rect.get_width() / 2, val * 1.18, f"{val:.2f}%", ha="center", va="bottom", fontsize=9.2, color="#C8431C", fontweight="bold")
    for rect, val in zip(b2, p5_excess):
        ax1.text(rect.get_x() + rect.get_width() / 2, val * 1.18, f"{val:.2f}%", ha="center", va="bottom", fontsize=9.2, color="#0B4F55", fontweight="bold")
    ax1.legend(loc="upper right", fontsize=9.4, frameon=True, facecolor="#FFFFFF", edgecolor="#DCE3EC")

    ax2.plot(v_vals, ang_max, color="#C8431C", ls="--", lw=1.9, marker="o", ms=5.5, label="3 轮最大左主夹角（最坏种子）")
    ax2.plot(v_vals, ang_mean, color="#2563EB", ls="-", lw=2.2, marker="s", ms=5.5, label="3 轮平均左主夹角")
    ax2.fill_between(v_vals, ang_mean, ang_max, color="#C8431C", alpha=0.10)
    for xv, amax in zip(v_vals, ang_max):
        ax2.text(xv + (0.08 if xv == 0 else 0.0), amax + 3.2, f"{amax:.1f}°", ha="center", fontsize=10.2, color="#C8431C", fontweight="bold")
    ax2.set_xticks(v_vals)
    ax2.set_xticklabels([f"v = {v}" for v in v_vals], fontsize=11.0)
    ax2.tick_params(axis="y", labelsize=9.8, colors="#334155")
    ax2.set_ylim(0, 90)
    ax2.set_ylabel("左主子空间最大主夹角 θ_max (°)", fontsize=10.5, color="#1F2937")
    ax2.set_title("深化排查：重构达标下的左主子空间偏转", fontsize=12.0, fontweight="bold", color="#1B365D", pad=8)
    ax2.grid(axis="y", alpha=0.25, ls=":")
    ax2.legend(loc="upper right", fontsize=9.4, frameon=True, facecolor="#FFFFFF", edgecolor="#DCE3EC")

    fig.subplots_adjust(left=0.065, right=0.985, top=0.87, bottom=0.14, wspace=0.22)
    fig.savefig(ASSETS / "p05_diagnostics.png", dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)

    return {
        "a02": ASSETS / "a02_power_decay.png",
        "a04": ASSETS / "a04_shape_compare.png",
        "p01": ASSETS / "p01_spectrum.png",
        "p05": ASSETS / "p05_diagnostics.png",
    }


# --------------------------------------------------------------------------- slides
def slide_title(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s, "bg")
    # thin navy side strip
    add_rect(s, (0, 0, 0.18, CANVAS_H), fill="navy", border=None)
    # decorative matrix blocks (no text)
    grid_x, grid_y = 10.25, 1.55
    cell, gap = 0.42, 0.13
    palette = [["#1B365D", "#2C5A88", "#106C74", "#9FD6D8"],
               ["#2C5A88", "#106C74", "#C8431C", "#106C74"],
               ["#106C74", "#9FD6D8", "#106C74", "#1B365D"],
               ["#9FD6D8", "#106C74", "#1B365D", "#2C5A88"],
               ["#106C74", "#1B365D", "#2C5A88", "#9FD6D8"]]
    for r, row in enumerate(palette):
        for c, col in enumerate(row):
            if (r, c) in {(0, 3), (2, 2), (4, 0)}:
                continue
            add_rect(s, (grid_x + c * (cell + gap), grid_y + r * (cell + gap), cell, cell), fill=col, border=None)

    add_text(s, (0.95, 1.95, 8.9, 0.55), "只看矩阵的 15 个随机方向，", size=38, color="navy", bold=True, anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, (0.95, 2.62, 8.9, 0.62), "能逼近前 10 层吗？", size=38, color="navy", bold=True, anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, (0.98, 3.55, 8.9, 0.48), "C05 · 随机 SVD 与幂迭代算法实践", size=22, color="teal", bold=True)
    add_line(s, 0.98, 4.30, 3.85, 4.30, "teal", 2.4)
    add_text(s, (0.98, 4.58, 8.9, 0.44), "组长：章泽龙　组员：王文杰", size=22, color="ink")
    add_text(s, (0.98, 5.20, 8.9, 0.36), "学号：302024562045 / 302024562021　班级：大数据2401", size=15, color="muted")
    return s


def slide_agenda(prs):
    s = new_content_slide(prs, "目录")
    items = [
        ("01", "问题与目标", "模拟矩阵、实验协议、实验前预测与可证伪判据。", "teal"),
        ("02", "算法原理与实现", "随机 SVD、幂迭代与 QR、伪代码、乘法顺序与复杂度。", "navy"),
        ("03", "实验设计与结果", "数据核查、精确基准、12 轮实验、异常与深化核验。", "teal"),
        ("04", "结论与边界", "核心结论、适用边界、模拟数据声明与复现清单。", "vermilion"),
    ]
    card_w = (CONTENT_W - 0.26) / 2
    card_h = 1.72
    gap_y = 0.30
    y0 = 1.62
    for i, (num, title, desc, accent) in enumerate(items):
        col = i % 2
        row = i // 2
        x = MARGIN_X + col * (card_w + 0.26)
        y = y0 + row * (card_h + gap_y)
        add_card(s, (x, y, card_w, card_h), accent=accent, bg="white")
        add_text(s, (x + 0.22, y + 0.24, 0.86, 0.62), num, size=30, color=accent, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, (x + 1.12, y + 0.24, card_w - 1.35, 0.48), title, size=22, color="navy", bold=True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, (x + 1.12, y + 0.80, card_w - 1.35, 0.76), desc, size=18, color="body", line_spacing=1.16)
    return s


def slide_problem(prs):
    s = new_content_slide(prs, "问题与目标")
    # three metric tiles
    tile_w = (CONTENT_W - 2 * 0.22) / 3
    tiles = [
        ("180×240", "模拟可控谱矩阵", "teal"),
        ("ℓ = 15", "随机方向：k=10, p=5", "navy"),
        ("0.521607", "精确秩 10 下界 E_opt", "vermilion"),
    ]
    for i, (val, lab, ac) in enumerate(tiles):
        box = (MARGIN_X + i * (tile_w + 0.22), CONTENT_TOP, tile_w, 1.28)
        add_metric_tile(s, box, val, lab, accent=ac, value_size=30, label_size=15)

    y = 2.98
    left_w = 6.35
    right_x = MARGIN_X + left_w + 0.22
    right_w = CONTENT_W - left_w - 0.22
    add_card(s, (MARGIN_X, y, left_w, 3.62), accent="teal", bg="white")
    add_text(s, (MARGIN_X + 0.26, y + 0.20, left_w - 0.5, 0.42), "数据与协议", size=20, color="navy", bold=True)
    add_bullets(
        s,
        (MARGIN_X + 0.26, y + 0.76, left_w - 0.5, 2.72),
        [
            "• 有效秩 120，σ_j = j^-0.65，随机源 1701",
            "• A：随机 SVD　　B：精确秩 10 截断",
            "• v ∈ {0,1,2,3}（自选 2），种子 17/29/43",
            "• 12 次配对模拟；全部为模拟数据",
        ],
        size=18,
        space_after=8,
    )

    add_card(s, (right_x, y, right_w, 3.62), accent="vermilion", bg="white")
    add_text(s, (right_x + 0.26, y + 0.20, right_w - 0.5, 0.42), "实验前预测", size=20, color="navy", bold=True)
    add_callout(
        s,
        (right_x + 0.24, y + 0.72, right_w - 0.48, 1.02),
        "0→1 改善最大，之后边际递减；A 始终 ≥ B",
        title_size=17.5,
        accent="teal",
        bg="teal_light",
    )
    add_text(s, (right_x + 0.26, y + 1.94, right_w - 0.5, 0.34), "可证伪判据", size=17, color="vermilion", bold=True)
    add_bullets(
        s,
        (right_x + 0.26, y + 2.36, right_w - 0.5, 1.10),
        [
            "• 任一 R_F < 1 − 1e-12，判为异常",
            "• 增大 v 均值不降反升，即停机排查",
        ],
        size=17.5,
        space_after=6,
    )
    return s


def slide_principle(prs, chart_a02):
    s = new_content_slide(prs, "随机 SVD 原理与幂迭代")
    left_w = 5.60
    right_x = MARGIN_X + left_w + 0.22
    right_w = CONTENT_W - left_w - 0.22
    y = CONTENT_TOP
    h = 5.15
    add_card(s, (MARGIN_X, y, left_w, h), accent="teal", bg="white")
    add_text(s, (MARGIN_X + 0.26, y + 0.18, left_w - 0.5, 0.40), "两阶段流程", size=20, color="navy", bold=True)
    add_bullets(
        s,
        (MARGIN_X + 0.26, y + 0.72, left_w - 0.5, 2.35),
        [
            "① 随机投影　Y = XΩ → 180×15",
            "② 薄 QR　Q ← qr(Y) → 180×15",
            "③ 幂迭代 v 次　Q ← qr(X(XᵀQ))",
            "④ 小矩阵 SVD　B = QᵀX → 15×240",
        ],
        size=18.5,
        space_after=9,
    )
    add_callout(
        s,
        (MARGIN_X + 0.24, y + 3.18, left_w - 0.48, 0.82),
        "(XXᵀ)^v XΩ = U Σ^(2v+1) VᵀΩ",
        title_size=18, accent="navy", bg="surface",
    )
    add_text(
        s,
        (MARGIN_X + 0.26, y + 4.14, left_w - 0.5, 0.42),
        "ρ = σ11/σ10 = 0.9399",
        size=20, color="vermilion", bold=True,
    )

    add_card(s, (right_x, y, right_w, h), accent="navy", bg="white")
    add_text(s, (right_x + 0.26, y + 0.18, right_w - 0.5, 0.40), "幂迭代压低尾部权重", size=20, color="navy", bold=True)
    add_picture_fit(s, (right_x + 0.24, y + 0.66, right_w - 0.48, 3.55), chart_a02)
    add_text(
        s,
        (right_x + 0.26, y + 4.38, right_w - 0.5, 0.46),
        "尾部相对权重：0.940 → 0.830 → 0.734 → 0.648",
        size=18, color="navy", bold=True, align=PP_ALIGN.CENTER,
    )
    return s


def slide_pseudocode(prs):
    s = new_content_slide(prs, "伪代码与关键实现")
    left_w = 7.35
    right_x = MARGIN_X + left_w + 0.22
    right_w = CONTENT_W - left_w - 0.22
    y = CONTENT_TOP
    h = 5.15
    add_card(s, (MARGIN_X, y, left_w, h), accent="navy", bg="white")
    add_text(s, (MARGIN_X + 0.26, y + 0.18, left_w - 0.5, 0.40), "算法 1　带幂迭代的随机 SVD", size=20, color="navy", bold=True)
    code = (
        "输入：X (180×240)，k=10，p=5，幂迭代次数 v，seed s\n"
        "输出：U_k (180×10)，S_k，Vt_k (10×240)\n"
        "1  ℓ ← k + p = 15；Ω ← N(0,1)^(240×15)\n"
        "2  Y ← X @ Ω；Q ← qr(Y, reduced)\n"
        "3  for t = 1..v do           # 固定循环，无阈值\n"
        "4      Z ← X.T @ Q           # 240×15 = 3,600\n"
        "5      P ← X @ Z             # 180×15 = 2,700\n"
        "6      Q ← qr(P, reduced)    # 每轮重新正交化\n"
        "7  B ← Q.T @ X               # 15×240\n"
        "8  Ub, S, Vt ← svd(B)；return Q@Ub[:, :k], S[:k], Vt[:k, :]"
    )
    add_text(s, (MARGIN_X + 0.28, y + 0.72, left_w - 0.52, 4.18), code, size=15.5, color="ink", line_spacing=1.18, space_after=2.0)

    add_card(s, (right_x, y, right_w, h), accent="teal", bg="white")
    add_text(s, (right_x + 0.24, y + 0.18, right_w - 0.44, 0.40), "关键实现", size=20, color="navy", bold=True)
    cards = [
        ("power_iteration_step(X, Q)", "独立封装，每轮调用一次", "teal"),
        ("student(X, Q) = X @ (X.T @ Q)", "Notebook 与函数实现一致", "navy"),
        ("每轮 QR，固定循环 v 次", "无收敛阈值；不显式构造 XXᵀ", "vermilion"),
    ]
    cy = y + 0.74
    for title, body, ac in cards:
        add_rect(s, (right_x + 0.20, cy, right_w - 0.40, 1.26), fill="white", border="border", border_pt=0.75)
        add_rect(s, (right_x + 0.20, cy, 0.065, 1.26), fill=ac, border=None)
        add_text(s, (right_x + 0.38, cy + 0.16, right_w - 0.66, 0.42), title, size=16.5, color=ac, bold=True)
        add_text(s, (right_x + 0.38, cy + 0.68, right_w - 0.66, 0.40), body, size=18, color="body")
        cy += 1.46
    return s


def slide_cost(prs, chart_a04):
    s = new_content_slide(prs, "乘法顺序、形状与复杂度")
    left_w = 5.45
    right_x = MARGIN_X + left_w + 0.22
    right_w = CONTENT_W - left_w - 0.22
    y = CONTENT_TOP
    h = 5.15
    add_card(s, (MARGIN_X, y, left_w, h), accent="teal", bg="white")
    add_text(s, (MARGIN_X + 0.26, y + 0.18, left_w - 0.5, 0.40), "两种乘法次序", size=20, color="navy", bold=True)
    rows = [
        ("先算 XᵀQ", "240×15", "3,600", "teal_light", "teal"),
        ("再左乘 X(XᵀQ)", "180×15", "2,700", "teal_light", "teal"),
        ("显式 XXᵀ", "180×180", "32,400", "vermilion_light", "vermilion"),
    ]
    ry = y + 0.74
    for name, shape, count, bg, ac in rows:
        add_rect(s, (MARGIN_X + 0.22, ry, left_w - 0.44, 1.02), fill=bg, border=None)
        add_rect(s, (MARGIN_X + 0.22, ry, 0.065, 1.02), fill=ac, border=None)
        add_text(s, (MARGIN_X + 0.40, ry + 0.12, 2.95, 0.34), name, size=17.5, color="ink", bold=True)
        add_text(s, (MARGIN_X + 0.40, ry + 0.58, 2.95, 0.32), shape, size=16.5, color="muted")
        add_text(s, (MARGIN_X + 3.10, ry + 0.14, 1.75, 0.72), count, size=25, color=ac, bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
        ry += 1.14
    add_text(s, (MARGIN_X + 0.26, y + 4.30, left_w - 0.5, 0.56), "中间存储 1/9", size=30, color="vermilion", bold=True, align=PP_ALIGN.CENTER)

    add_card(s, (right_x, y, right_w, h), accent="navy", bg="white")
    add_text(s, (right_x + 0.26, y + 0.18, right_w - 0.5, 0.40), "元素数对比与复杂度", size=20, color="navy", bold=True)
    add_picture_fit(s, (right_x + 0.22, y + 0.66, right_w - 0.44, 3.05), chart_a04)
    add_bullets(
        s,
        (right_x + 0.26, y + 3.82, right_w - 0.5, 1.20),
        [
            "• 主乘 2+2v 次 · 读入 X 2+2v 遍",
            "• O((2+2v)mnℓ) · 薄 QR O(mℓ²)",
            "• 小 SVD O(nℓ²) · 精确 SVD O(m²n)",
        ],
        size=17,
        space_after=4,
    )
    return s


def slide_tests(prs):
    s = new_content_slide(prs, "单元测试与数值核验")
    tile_w = (CONTENT_W - 2 * 0.22) / 3
    tiles = [
        ("18/18", "unittest 全部通过（A 8 + B 10）", "teal"),
        ("2.91e-16", "与 (X@X.T)@Q 的相对差", "navy"),
        ("≤ 1.98e-15", "12 轮正交误差上限", "vermilion"),
    ]
    for i, (val, lab, ac) in enumerate(tiles):
        box = (MARGIN_X + i * (tile_w + 0.22), CONTENT_TOP, tile_w, 1.45)
        add_metric_tile(s, box, val, lab, accent=ac, value_size=32, label_size=15)

    y = 3.22
    add_card(s, (MARGIN_X, y, CONTENT_W, 3.35), accent="teal", bg="white")
    add_text(s, (MARGIN_X + 0.30, y + 0.22, CONTENT_W - 0.6, 0.42), "关键核验点", size=20, color="navy", bold=True)
    add_bullets(
        s,
        (MARGIN_X + 0.30, y + 0.82, CONTENT_W - 0.6, 2.25),
        [
            "• student / power_iteration_step 与 (X@X.T)@Q 相对差 2.91e-16",
            "• matmul 记录不出现 (180,240)@(240,180)",
            "• data.npz SHA-256 未变；E_opt 双口径差 0.0",
        ],
        size=19,
        space_after=12,
    )
    return s


def slide_data_baseline(prs, chart_p01):
    s = new_content_slide(prs, "数据核查与精确基准")
    left_w = 5.55
    right_x = MARGIN_X + left_w + 0.22
    right_w = CONTENT_W - left_w - 0.22
    y = CONTENT_TOP
    h = 5.15
    add_card(s, (MARGIN_X, y, left_w, h), accent="teal", bg="white")
    add_text(s, (MARGIN_X + 0.26, y + 0.18, left_w - 0.5, 0.40), "数据核查", size=20, color="navy", bold=True)
    add_bullets(
        s,
        (MARGIN_X + 0.26, y + 0.72, left_w - 0.5, 2.05),
        [
            "• 180×240 模拟矩阵，随机源 1701",
            "• SHA-256 未变（e19f2213…52e6e25）",
            "• 前 120 奇异值匹配 j^-0.65，有效秩 120",
            "• 边界 σ11/σ10 = 0.9399",
        ],
        size=18,
        space_after=6,
    )
    add_rect(s, (MARGIN_X + 0.24, y + 3.10, left_w - 0.48, 1.78), fill="vermilion_light", border=None)
    add_rect(s, (MARGIN_X + 0.24, y + 3.10, 0.07, 1.78), fill="vermilion", border=None)
    add_text(s, (MARGIN_X + 0.42, y + 3.22, left_w - 0.76, 0.44), "精确秩 10 下界", size=17, color="vermilion", bold=True)
    add_text(s, (MARGIN_X + 0.42, y + 3.70, left_w - 0.76, 0.58), "E_opt = 0.521607", size=30, color="navy", bold=True)
    add_text(s, (MARGIN_X + 0.42, y + 4.38, left_w - 0.76, 0.36), "双口径差 0.0　·　12 轮 R_F ≥ 1", size=17, color="body")

    add_card(s, (right_x, y, right_w, h), accent="navy", bg="white")
    add_picture_fit(s, (right_x + 0.20, y + 0.28, right_w - 0.40, 4.55), chart_p01)
    return s


def slide_results(prs):
    s = new_content_slide(prs, "12 轮实验结果与异常点")
    # main chart
    chart_w = 8.12
    chart_x = 0.55
    chart_y = CONTENT_TOP - 0.05
    with Image.open(COMPARE_PNG) as im:
        cw, ch = im.size
    chart_h = chart_w * ch / cw
    s.shapes.add_picture(str(COMPARE_PNG), Inches(chart_x), Inches(chart_y), width=Inches(chart_w), height=Inches(chart_h))

    # right column
    px = chart_x + chart_w + 0.20
    pw = CANVAS_W - 0.55 - px
    y = CONTENT_TOP
    # mean table card
    add_card(s, (px, y, pw, 1.72), accent="teal", bg="white")
    add_text(s, (px + 0.18, y + 0.12, pw - 0.36, 0.30), "三轮均值误差", size=14.5, color="muted")
    means = [("v=0", "0.645805"), ("v=1", "0.529144"), ("v=2", "0.522551"), ("v=3", "0.521785")]
    my = y + 0.44
    for vv, val in means:
        add_text(s, (px + 0.20, my, 0.62, 0.27), vv, size=14.5, color="teal" if vv in ("v=2", "v=3") else "body", bold=vv == "v=2")
        add_text(s, (px + 0.86, my, pw - 1.06, 0.27), val, size=15.5, color="navy" if vv == "v=2" else "ink", bold=vv == "v=2", align=PP_ALIGN.RIGHT)
        my += 0.30

    y2 = y + 1.86
    add_card(s, (px, y2, pw, 1.12), accent="vermilion", bg="white")
    add_text(s, (px + 0.18, y2 + 0.10, pw - 0.36, 0.26), "最坏一轮：v=0, seed=43", size=13.5, color="muted")
    add_text(s, (px + 0.18, y2 + 0.34, pw - 0.36, 0.40), "R_F = 1.328128", size=22, color="vermilion", bold=True)
    add_text(s, (px + 0.18, y2 + 0.76, pw - 0.36, 0.26), "A = 0.692761", size=14.5, color="body")

    y3 = y2 + 1.24
    add_card(s, (px, y3, pw, 0.72), accent="navy", bg="white")
    add_text(s, (px + 0.18, y3 + 0.14, pw - 0.36, 0.42), "v=2 最大 R_F = 1.002947", size=16.5, color="navy", bold=True)

    y4 = y3 + 0.84
    add_card(s, (px, y4, pw, 1.02), accent="teal", bg="white")
    add_text(s, (px + 0.18, y4 + 0.10, pw - 0.36, 0.26), "单线程耗时（v=0/1/2/3）", size=13.5, color="muted")
    add_text(s, (px + 0.18, y4 + 0.36, pw - 0.36, 0.30), "0.30 / 0.40 / 0.49 / 0.61 ms", size=14.5, color="ink", bold=True)
    add_text(s, (px + 0.18, y4 + 0.68, pw - 0.36, 0.26), "精确 SVD 3.83 ms", size=14.5, color="body")
    return s


def slide_diagnostics(prs, chart_p05):
    s = new_content_slide(prs, "失败排查与深化核验")
    add_card(s, (MARGIN_X, CONTENT_TOP, CONTENT_W, 3.30), accent="teal", bg="white")
    add_picture_fit(s, (MARGIN_X + 0.18, CONTENT_TOP + 0.14, CONTENT_W - 0.36, 2.98), chart_p05)

    y = 4.92
    card_w = (CONTENT_W - 0.24) / 2
    add_card(s, (MARGIN_X, y, card_w, 1.72), accent="vermilion", bg="white")
    add_text(s, (MARGIN_X + 0.22, y + 0.14, card_w - 0.44, 0.30), "p = 0 消融：v=2 平均误差比", size=15, color="muted")
    add_text(s, (MARGIN_X + 0.22, y + 0.46, card_w - 0.44, 0.52), "1.0144 vs 1.0018", size=26, color="vermilion", bold=True)
    add_text(s, (MARGIN_X + 0.22, y + 1.10, card_w - 0.44, 0.36), "超额差约 8 倍（1.44% vs 0.18%）", size=17, color="body")

    rx = MARGIN_X + card_w + 0.24
    add_card(s, (rx, y, card_w, 1.72), accent="teal", bg="white")
    add_text(s, (rx + 0.22, y + 0.14, card_w - 0.44, 0.30), "v=2, seed=43：全局超额仅 +0.29%", size=15, color="muted")
    add_text(s, (rx + 0.22, y + 0.44, card_w - 0.44, 0.62), "17.41°", size=32, color="navy", bold=True)
    add_text(s, (rx + 0.22, y + 1.16, card_w - 0.44, 0.34), "左主子空间最大夹角", size=17, color="body")
    return s


def slide_conclusion(prs):
    s = new_content_slide(prs, "结论与边界")
    rows = [
        ("观察", "v=0 均值 0.645805 → v=2 降至 0.522551，逼近下界 0.521607", "teal"),
        ("解释", "X(XᵀQ) 中间存储仅 1/9；ρ^(2v+1) 与 p=5 共同抑制尾部", "navy"),
        ("边界", "仅限本模拟矩阵，不外推真实数据；3 种子非独立总体；重构达标 ≠ 方向对齐", "vermilion"),
    ]
    y = CONTENT_TOP
    h = 1.28
    for title, body, ac in rows:
        add_card(s, (MARGIN_X, y, CONTENT_W, h), accent=ac, bg="white")
        add_text(s, (MARGIN_X + 0.28, y + 0.26, 1.10, 0.66), title, size=22, color=ac, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, (MARGIN_X + 1.42, y + 0.20, CONTENT_W - 1.72, 0.86), body, size=19, color="ink", anchor=MSO_ANCHOR.MIDDLE)
        y += h + 0.16
    # reproduction strip
    sy = y + 0.04
    add_rect(s, (MARGIN_X, sy, CONTENT_W, 0.66), fill="navy", border=None)
    add_text(
        s,
        (MARGIN_X + 0.26, sy + 0.10, CONTENT_W - 0.52, 0.46),
        "复现：18/18 测试 · 11 个 Notebook 代码格 · data.npz 未改",
        size=18,
        color="white",
        bold=True,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    return s


def slide_thanks(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s, "bg")
    add_rect(s, (0, 0, 0.18, CANVAS_H), fill="navy", border=None)
    # subtle decorative blocks
    for i, col in enumerate(["#106C74", "#2C5A88", "#1B365D", "#C8431C", "#106C74"]):
        add_rect(s, (1.15 + i * 0.62, 5.42, 0.42, 0.42), fill=col, border=None)
    add_text(s, (0.95, 2.35, 10.5, 1.00), "感谢聆听", size=46, color="navy", bold=True, anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, (0.98, 3.52, 10.5, 0.64), "敬请批评指正", size=28, color="teal", bold=True)
    add_line(s, 0.98, 4.40, 3.60, 4.40, "teal", 2.4)
    return s


def build_deck():
    charts = build_charts()
    prs = Presentation()
    prs.slide_width = Inches(CANVAS_W)
    prs.slide_height = Inches(CANVAS_H)

    slide_title(prs)
    slide_agenda(prs)
    slide_problem(prs)
    slide_principle(prs, charts["a02"])
    slide_pseudocode(prs)
    slide_cost(prs, charts["a04"])
    slide_tests(prs)
    slide_data_baseline(prs, charts["p01"])
    slide_results(prs)
    slide_diagnostics(prs, charts["p05"])
    slide_conclusion(prs)
    slide_thanks(prs)

    prs.save(str(PPTX_OUT))
    print(f"[OK] Final deck -> {PPTX_OUT} ({len(prs.slides)} slides)")
    return PPTX_OUT


def export_pdf(pptx_path: Path, pdf_path: Path):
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


def render_previews(pdf_path: Path, out_dir: Path, dpi: int = 120):
    import pymupdf

    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(pdf_path))
    for i, page in enumerate(doc, 1):
        pix = page.get_pixmap(dpi=dpi)
        pix.save(str(out_dir / f"page_{i:02d}.png"))
    print(f"[OK] previews -> {out_dir} ({doc.page_count} pages)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", action="store_true", help="export PDF via PowerPoint COM")
    parser.add_argument("--preview-dir", type=str, default=None, help="render PDF pages to PNGs in this directory")
    args = parser.parse_args()

    build_deck()
    if args.export:
        export_pdf(PPTX_OUT, PDF_OUT)
        if args.preview_dir:
            render_previews(PDF_OUT, Path(args.preview_dir))


if __name__ == "__main__":
    main()
