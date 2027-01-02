"""
Native Editable 6-Slide Member B Experiment Deck Builder for C05.

Reads real verified outputs from data.npz, output/results.csv, output/detail.csv,
output/summary.csv, output/experiment_full_log.csv, and output/compare.png.
Generates:
- docs/slides/assets/p01_spectrum.png (300 DPI)
- docs/slides/assets/p05_diagnostics.png (300 DPI)
- docs/slides/C05_Member_B_Experiments.pptx (6 native editable slides + speaker notes)
Optional `--export`: renders PDF + 1920x1080 PNG previews via local PowerPoint COM.
"""

import argparse
import os
from pathlib import Path
from typing import Iterable, Optional, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

SLIDES_DIR = Path(__file__).resolve().parent
REPO_ROOT = SLIDES_DIR.parents[1]
ASSETS_DIR = SLIDES_DIR / "assets"
PREVIEW_DIR = SLIDES_DIR / "previews"
PPTX_OUT = SLIDES_DIR / "C05_Member_B_Experiments.pptx"
PDF_OUT = SLIDES_DIR / "C05_Member_B_Experiments.pdf"

CANVAS_W = 13.333333
CANVAS_H = 7.5
TOTAL_PAGES = 6
MARGIN_X = 0.55
GUTTER = 0.18
CONTENT_W = CANVAS_W - 2 * MARGIN_X
COL_W = (CONTENT_W - 11 * GUTTER) / 12.0

Y_BREADCRUMB = 0.20
Y_TITLE = 0.46
Y_SUBTITLE = 0.99
Y_HEADER_RULE = 1.38
Y_CONTENT_TOP = 1.54
Y_FOOTER_RULE = 6.92
Y_FOOTER_TEXT = 6.98

HEX = {
    "navy": "#1B365D",
    "teal": "#106C74",
    "teal_dark": "#0B4F55",
    "teal_light": "#EFFAF9",
    "cobalt": "#2563EB",
    "cobalt_light": "#EFF6FF",
    "vermilion": "#C8431C",
    "vermilion_light": "#FEF2F2",
    "bg_light": "#F7F9FC",
    "white": "#FFFFFF",
    "ink": "#141820",
    "body": "#334155",
    "muted": "#64748B",
    "border": "#DCE3EC",
    "surface_tint": "#EDF2F7",
}

FONTS = {
    "cn": "Microsoft YaHei UI",
    "en": "Arial",
    "math": "Cambria Math",
    "mono": "Consolas",
}


def rgb(key: str) -> RGBColor:
    h = HEX[key].lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def grid_box(col: int, span: int, y: float, h: float) -> Tuple[float, float, float, float]:
    x = MARGIN_X + (col - 1) * (COL_W + GUTTER)
    w = span * COL_W + (span - 1) * GUTTER
    return (x, y, w, h)


def _set_cell_border(cell, side: str, color_hex: Optional[str], width_pt: float = 0.75):
    tcPr = cell._tc.get_or_add_tcPr()
    tag_map = {"left": "a:lnL", "right": "a:lnR", "top": "a:lnT", "bottom": "a:lnB"}
    tag = qn(tag_map[side])
    existing = tcPr.find(tag)
    if existing is not None:
        tcPr.remove(existing)
    ln = OxmlElement(tag_map[side])
    if color_hex is None:
        ln.append(OxmlElement("a:noFill"))
    else:
        ln.set("w", str(int(width_pt * 12700)))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solid = OxmlElement("a:solidFill")
        srgb = OxmlElement("a:srgbClr")
        srgb.set("val", color_hex.lstrip("#"))
        solid.append(srgb)
        ln.append(solid)
    tcPr.append(ln)


def add_line(slide, x1, y1, x2, y2, color_key="border", width_pt=1.0, dashed=False):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    conn.line.color.rgb = rgb(color_key)
    conn.line.width = Pt(width_pt)
    conn.shadow.inherit = False
    if dashed:
        ln = conn.line._get_or_add_ln()
        prstDash = OxmlElement("a:prstDash")
        prstDash.set("val", "dash")
        ln.append(prstDash)
    return conn


def add_rect(slide, box, fill_key="white", border_key="border", border_pt=0.9):
    x, y, w, h = box
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill_key is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill_key)
    if border_key is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = rgb(border_key)
        shp.line.width = Pt(border_pt)
    shp.shadow.inherit = False
    return shp


def add_card(slide, box, accent_key="teal", bg_key="white"):
    x, y, w, h = box
    add_rect(slide, box, fill_key=bg_key, border_key="border", border_pt=0.8)
    add_rect(slide, (x, y, w, 0.055), fill_key=accent_key, border_key=None)


def add_text(
    slide,
    box,
    text: str,
    size: float = 14.5,
    color_key: str = "body",
    bold: bool = False,
    font_key: str = "cn",
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.22,
):
    x, y, w, h = box
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = line
        run.font.name = FONTS[font_key]
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(color_key)
    return tb


def add_rich(slide, box, paragraphs, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.24, space_after_pt=5.0):
    x, y, w, h = box
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, runs in enumerate(paragraphs):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after_pt)
        for item in runs:
            txt, sz, ck = item[0], item[1], item[2]
            bd = item[3] if len(item) > 3 else False
            fk = item[4] if len(item) > 4 else "cn"
            run = p.add_run()
            run.text = txt
            run.font.name = FONTS[fk]
            run.font.size = Pt(sz)
            run.font.bold = bd
            run.font.color.rgb = rgb(ck)
    return tb


def add_callout(slide, box, title: str, body: str, accent_key="teal", bg_key="teal_light", title_size=13.5, body_size=12.5):
    x, y, w, h = box
    add_rect(slide, box, fill_key=bg_key, border_key=None)
    add_rect(slide, (x, y, 0.065, h), fill_key=accent_key, border_key=None)
    add_rich(
        slide,
        (x + 0.16, y + 0.09, w - 0.24, h - 0.14),
        [
            [(title, title_size, accent_key, True, "cn")],
            [(body, body_size, "body", False, "cn")],
        ],
        line_spacing=1.22,
        space_after_pt=3.5,
    )


def add_right_arrow(slide, x, y, w=0.26, h=0.22, color_key="teal"):
    shp = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = rgb(color_key)
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_three_line_table(
    slide,
    box,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths: Optional[Sequence[float]] = None,
    col_aligns: Optional[Sequence[PP_ALIGN]] = None,
    highlight_rows: Optional[Iterable[int]] = None,
    highlight_color: str = "teal_light",
    highlight_text_key: str = "teal_dark",
    font_size: float = 12.8,
):
    x, y, w, h = box
    hi_set = set(highlight_rows or [])
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    tbl.first_row = False
    tbl.horz_banding = False
    tbl.vert_banding = False
    if col_widths is not None:
        total = sum(col_widths)
        for j, cw in enumerate(col_widths):
            tbl.columns[j].width = Inches(w * (cw / total))

    def style(cell, val, is_hdr, r_idx, c_idx):
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.04)
        cell.margin_bottom = Inches(0.04)
        is_hi = (not is_hdr) and (r_idx in hi_set)
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb("surface_tint" if is_hdr else (highlight_color if is_hi else "white"))
        _set_cell_border(cell, "left", None)
        _set_cell_border(cell, "right", None)
        if is_hdr:
            _set_cell_border(cell, "top", HEX["navy"], 1.5)
            _set_cell_border(cell, "bottom", HEX["navy"], 1.0)
        else:
            _set_cell_border(cell, "top", None)
            _set_cell_border(
                cell,
                "bottom",
                HEX["navy"] if r_idx == len(rows) - 1 else HEX["border"],
                1.5 if r_idx == len(rows) - 1 else 0.6,
            )
        p = cell.text_frame.paragraphs[0]
        cell.text_frame.word_wrap = True
        p.alignment = col_aligns[c_idx] if col_aligns else (PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.RIGHT)
        run = p.add_run()
        run.text = str(val)
        run.font.name = FONTS["cn"]
        run.font.size = Pt(font_size)
        run.font.bold = is_hdr or is_hi
        run.font.color.rgb = rgb("navy" if is_hdr else (highlight_text_key if is_hi else "body"))

    for j, hdr in enumerate(headers):
        style(tbl.cell(0, j), hdr, True, -1, j)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            style(tbl.cell(i + 1, j), val, False, i, j)
    return tbl_shape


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
    return slide.shapes.add_picture(str(image_path), Inches(left), Inches(top), width=Inches(fw), height=Inches(fh))


def init_slide(slide, page: int, section: str, title: str, subtitle: str, source: str):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb("bg_light")

    add_text(slide, (MARGIN_X, Y_BREADCRUMB, 8.5, 0.26), section, size=11.0, color_key="teal", bold=True)
    add_text(
        slide,
        (CANVAS_W - MARGIN_X - 1.6, Y_BREADCRUMB, 1.6, 0.26),
        f"B-{page:02d} / {TOTAL_PAGES:02d}",
        size=11.0,
        color_key="muted",
        bold=True,
        font_key="mono",
        align=PP_ALIGN.RIGHT,
    )
    add_text(slide, (MARGIN_X, Y_TITLE, CONTENT_W, 0.50), title, size=25.0, color_key="navy", bold=True, line_spacing=1.12)
    add_text(slide, (MARGIN_X, Y_SUBTITLE, CONTENT_W, 0.34), subtitle, size=14.8, color_key="muted", line_spacing=1.15)
    add_line(slide, MARGIN_X, Y_HEADER_RULE, CANVAS_W - MARGIN_X, Y_HEADER_RULE, "border", 1.0)
    add_line(slide, MARGIN_X, Y_HEADER_RULE, MARGIN_X + 1.25, Y_HEADER_RULE, "teal", 2.2)

    add_line(slide, MARGIN_X, Y_FOOTER_RULE, CANVAS_W - MARGIN_X, Y_FOOTER_RULE, "border", 0.75)
    add_text(slide, (MARGIN_X, Y_FOOTER_TEXT, 9.2, 0.28), source, size=10.5, color_key="muted")
    add_text(
        slide,
        (CANVAS_W - MARGIN_X - 3.0, Y_FOOTER_TEXT, 3.0, 0.28),
        "C05 实验部分 · 主讲：王文杰",
        size=10.5,
        color_key="muted",
        align=PP_ALIGN.RIGHT,
    )


def build_supporting_charts(full_df: pd.DataFrame) -> Tuple[Path, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    # Chart 1: data.npz empirical singular value spectrum (j = 1..120)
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
    ax.plot(j, sv_theo, color="#94A3B8", lw=2.2, ls="-", label="理论公式 $\\sigma_j = j^{-0.65}$", zorder=3)
    ax.scatter(j[:30], sv[:30], color="#106C74", s=22, zorder=4, label="data.npz 实测奇异值（前 120 项）")
    ax.plot(j[29:], sv[29:120], color="#106C74", lw=1.6, zorder=4)

    ax.set_yscale("log")
    ax.set_xlim(0, 122)
    ax.set_ylim(0.032, 1.35)
    ax.annotate(
        "截断边界 k = 10\n$\\sigma_{11}/\\sigma_{10} = 0.9399$",
        xy=(10.5, sv[9]),
        xytext=(24, 0.56),
        fontsize=9.5,
        fontweight="bold",
        color="#C8431C",
        arrowprops=dict(arrowstyle="->", color="#C8431C", lw=1.1),
    )
    ax.annotate(
        "前 10 层保留 72.8% 能量",
        xy=(6.0, 0.068),
        xytext=(18.0, 0.052),
        fontsize=8.8,
        fontweight="bold",
        color="#0B4F55",
        arrowprops=dict(arrowstyle="->", color="#106C74", lw=1.0),
    )
    ax.text(68, 0.20, "最大偏差 $|\\sigma_j - j^{-0.65}| = 5.58\\times 10^{-10}$\n第 121–180 项 $\\leq 4.35\\times 10^{-9}$（float32 底噪）",
            fontsize=8.6, color="#334155", bbox=dict(boxstyle="round,pad=0.35", fc="#F8FAFC", ec="#DCE3EC"))
    ax.set_title("官方 data.npz (180×240) 实测奇异值谱核查", fontsize=11.2, fontweight="bold", color="#1B365D", pad=8)
    ax.set_xlabel("奇异值序号 j（有效秩 120）", fontsize=9.8, color="#1F2937")
    ax.set_ylabel("奇异值 $\\sigma_j$（对数刻度）", fontsize=9.8, color="#1F2937")
    ax.grid(axis="y", alpha=0.25, ls=":")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="#FFFFFF", edgecolor="#DCE3EC")
    fig.subplots_adjust(left=0.13, right=0.97, top=0.89, bottom=0.14)
    p01_path = ASSETS_DIR / "p01_spectrum.png"
    fig.savefig(p01_path, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)

    # Chart 2: Two-panel diagnostics (Left: p=0 vs p=5 excess %; Right: max left principal angle)
    v_vals = np.array([0, 1, 2, 3])
    p5_excess = [float((full_df[full_df.value == v]["error_ratio"].mean() - 1.0) * 100.0) for v in v_vals]
    # Recompute exact p=0 mean excess % directly from data.npz for zero hardcoding
    ref = float(full_df["B_exact_err"].iloc[0])
    p0_excess = []
    for v in v_vals:
        errs = []
        for s in [17, 29, 43]:
            G = np.random.default_rng(s).normal(size=(X.shape[1], 10))
            Q, _ = np.linalg.qr(X @ G, mode="reduced")
            for _ in range(v):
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

    # Left panel: p=0 vs p=5 grouped bars (log y)
    w = 0.34
    b1 = ax1.bar(v_vals - w / 2, p0_excess, width=w, color="#C8431C", alpha=0.88, label="无过采样 p = 0（ℓ = 10）")
    b2 = ax1.bar(v_vals + w / 2, p5_excess, width=w, color="#106C74", alpha=0.92, label="原协议 p = 5（ℓ = 15）")
    ax1.set_yscale("log")
    ax1.set_ylim(0.015, 75)
    ax1.set_xticks(v_vals)
    ax1.set_xticklabels([f"v = {v}" for v in v_vals], fontsize=9.5)
    ax1.set_ylabel("平均超额误差 100(R_F - 1) (%)，对数", fontsize=9.2)
    ax1.set_title("选做消融：过采样 p = 5 vs. 无过采样 p = 0", fontsize=10.8, fontweight="bold", color="#1B365D", pad=7)
    ax1.grid(axis="y", alpha=0.25, ls=":")
    for rect, val in zip(b1, p0_excess):
        ax1.text(rect.get_x() + rect.get_width() / 2, val * 1.18, f"{val:.2f}%", ha="center", va="bottom", fontsize=7.8, color="#C8431C", fontweight="bold")
    for rect, val in zip(b2, p5_excess):
        ax1.text(rect.get_x() + rect.get_width() / 2, val * 1.18, f"{val:.2f}%", ha="center", va="bottom", fontsize=7.8, color="#0B4F55", fontweight="bold")
    ax1.legend(loc="upper right", fontsize=8.2, frameon=True, facecolor="#FFFFFF", edgecolor="#DCE3EC")

    # Right panel: Principal subspace max angle
    ax2.plot(v_vals, ang_max, color="#C8431C", ls="--", lw=1.8, marker="o", ms=5.5, label="3 轮最大左主夹角（最坏种子）")
    ax2.plot(v_vals, ang_mean, color="#2563EB", ls="-", lw=2.2, marker="s", ms=5.5, label="3 轮平均左主夹角")
    ax2.fill_between(v_vals, ang_mean, ang_max, color="#C8431C", alpha=0.10)
    for xv, amax in zip(v_vals, ang_max):
        ax2.text(xv + (0.08 if xv == 0 else 0.0), amax + 3.2, f"{amax:.1f}°", ha="center", fontsize=8.8, color="#C8431C", fontweight="bold")
    ax2.set_xticks(v_vals)
    ax2.set_xticklabels([f"v = {v}" for v in v_vals], fontsize=9.5)
    ax2.set_ylim(0, 88)
    ax2.set_ylabel("左主子空间最大主夹角 θ_max (°)", fontsize=9.2)
    ax2.set_title("深化排查：重构达标下的左主子空间偏转", fontsize=10.8, fontweight="bold", color="#1B365D", pad=7)
    ax2.grid(axis="y", alpha=0.25, ls=":")
    ax2.legend(loc="upper right", fontsize=8.2, frameon=True, facecolor="#FFFFFF", edgecolor="#DCE3EC")

    fig.subplots_adjust(left=0.07, right=0.98, top=0.87, bottom=0.14, wspace=0.24)
    p05_path = ASSETS_DIR / "p05_diagnostics.png"
    fig.savefig(p05_path, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)

    return p01_path, p05_path


def build_deck() -> Path:
    res = pd.read_csv(REPO_ROOT / "output" / "results.csv")
    det = pd.read_csv(REPO_ROOT / "output" / "detail.csv")
    full_df = pd.read_csv(REPO_ROOT / "output" / "experiment_full_log.csv")
    p01_chart, p05_chart = build_supporting_charts(full_df)
    compare_chart = REPO_ROOT / "output" / "compare.png"

    ref = float(res["B"].iloc[0])
    exact_ms = float(full_df["exact_time_ms"].iloc[0])
    v2_ms = float(full_df[full_df.value == 2]["rsvd_time_ms"].median())
    v2_spd = float(full_df[full_df.value == 2]["speedup_vs_exact"].median())

    prs = Presentation()
    prs.slide_width = Inches(CANVAS_W)
    prs.slide_height = Inches(CANVAS_H)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: Experimental Protocol & Official data.npz Audit
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    init_slide(
        s1, 1,
        "C05 实验设计 · 数据核查",
        "统一实验协议与官方 data.npz 完整性核查",
        "严格使用教师固定随机源 1701 生成的 180×240 模拟可控谱矩阵，确保两条路线严格配对可比",
        "数据溯源：data.npz (SHA-256: e19f2213...52e6e25) · docs/checkpoint/data_and_baseline_check.md",
    )
    add_three_line_table(
        s1,
        grid_box(1, 5, Y_CONTENT_TOP + 0.04, 2.95),
        headers=["协议项", "正式设定"],
        rows=[
            ["模拟矩阵形状", "180 × 240（float32 存 / float64 算）"],
            ["目标秩与过采样", "k = 10，p = 5（ℓ = 15 随机方向）"],
            ["幂迭代与种子", "v ∈ {0, 1, 2, 3} × seeds {17, 29, 43}"],
            ["正式运行总数", "4 × 3 = 12 次（单线程 BLAS）"],
        ],
        col_widths=[1.8, 3.2],
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT],
        highlight_rows=[2],
        highlight_color="teal_light",
        highlight_text_key="teal_dark",
        font_size=12.6,
    )
    add_callout(
        s1,
        grid_box(1, 5, 4.68, 2.04),
        "数据核查结论：100% 比特级一致，边界高度拥挤",
        "• 按 make_data.py 重建转 float32，与官方 data.npz 最大差 0.0\n"
        "• 全部 43,200 个元素有限无 NaN；前 120 奇异值匹配 j⁻⁰·⁶⁵\n"
        "• 截断边界比值 σ₁₁ / σ₁₀ = 0.9399（较慢幂律衰减），预期 v = 0 误差偏高、幂迭代收益显著。",
        accent_key="teal",
        bg_key="teal_light",
        title_size=13.5,
        body_size=12.4,
    )
    add_card(s1, grid_box(6, 7, Y_CONTENT_TOP + 0.04, 5.14), accent_key="navy", bg_key="white")
    add_picture_fit(s1, (6.05, 1.66, 6.65, 4.92), p01_chart)
    s1.notes_slide.notes_text_frame.text = (
        "【B-01 实验协议与数据核查】我们先核查了老师提供的官方模拟数据 data.npz（180×240，固定随机源 1701），"
        "确认与 make_data.py 100% 比特级一致，前 120 个奇异值按 j^-0.65 衰减（最大偏差 5.58e-10），截断边界比值达 0.9399。"
        "全实验固定 k=10, p=5, ℓ=15，在 3 个种子和 4 档幂迭代（含自选档 v=2）上做 12 次单线程配对评测。"
    )

    # =========================================================================
    # SLIDE 2: Exact Rank-10 Benchmark & X @ (X.T @ Q) Verification
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    init_slide(
        s2, 2,
        "C05 精确基准 · 核心实现核验",
        "精确秩-10 最优下界（0.521607）与免构造 XXᵀ 乘法核验",
        "以 Eckart–Young–Mirsky 定理建立统一分母基准，验证 X(XᵀQ) 将单步中间存储压缩为原来的 1/9",
        "代码与测试：src/exact_svd.py · tests/test_exact_svd.py · evidence.csv 第 1–2 条",
    )

    # Left 6 cols: Exact Benchmark Card
    lb = grid_box(1, 6, Y_CONTENT_TOP + 0.04, 5.14)
    lx, ly, lw, lh = lb
    add_card(s2, lb, accent_key="vermilion", bg_key="white")
    add_text(s2, (lx + 0.22, ly + 0.16, lw - 0.44, 0.34), "路线 B：精确秩-10 截断 SVD 理论最优下界", size=16.0, color_key="navy", bold=True)
    add_rect(s2, (lx + 0.22, ly + 0.62, lw - 0.44, 1.24), fill_key="vermilion_light", border_key="vermilion", border_pt=0.9)
    add_rich(
        s2,
        (lx + 0.30, ly + 0.70, lw - 0.60, 1.08),
        [
            [("E_opt = ‖X − X₁₀*‖_F / ‖X‖_F =", 13.5, "navy", True, "math")],
            [(f"{ref:.6f}", 34.0, "vermilion", True, "en"), ("   (能量保留 72.79%)", 13.5, "body", True, "cn")],
        ],
        align=PP_ALIGN.CENTER,
        line_spacing=1.18,
    )
    add_three_line_table(
        s2,
        (lx + 0.22, ly + 2.04, lw - 0.44, 2.05),
        headers=["核验口径", "实测结果", "状态"],
        rows=[
            ["奇异值公式 ‖σ[10:]‖₂ / ‖σ‖₂", f"{ref:.12f}", "基准口径"],
            ["矩阵重构 ‖X − U₁₀S₁₀V₁₀ᵀ‖_F / ‖X‖_F", f"{ref:.12f}", "差值 0.0"],
            ["Eckart–Young 扰动检验 (换第10/11项)", "扰动误差严格 > E_opt", "下界成立"],
            ["单线程经济 SVD 中位耗时", f"{exact_ms:.2f} ms", "速度基准"],
        ],
        col_widths=[2.55, 1.95, 0.95],
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
        highlight_rows=[1],
        highlight_color="teal_light",
        highlight_text_key="teal_dark",
        font_size=11.8,
    )
    add_text(
        s2,
        (lx + 0.22, ly + 4.24, lw - 0.44, 0.72),
        "核心判据：任何秩-10 算法必满足误差比 R_F = E_rel / E_opt ≥ 1；若出现 R_F < 1 立即排查分母或秩是否写错。",
        size=12.4,
        color_key="body",
        line_spacing=1.24,
    )

    # Right 6 cols: Multiplication Order Comparison (Paper-and-Pencil Answer)
    rb = grid_box(7, 6, Y_CONTENT_TOP + 0.04, 5.14)
    rx, ry, rw, rh = rb
    add_card(s2, rb, accent_key="teal", bg_key="white")
    add_text(s2, (rx + 0.22, ry + 0.16, rw - 0.44, 0.34), "乘法次序核验：先算 XᵀQ，绝不显式构造 XXᵀ", size=16.0, color_key="navy", bold=True)

    # Bad order box
    add_rect(s2, (rx + 0.22, ry + 0.64, rw - 0.44, 1.32), fill_key="vermilion_light", border_key="vermilion", border_pt=0.8)
    add_rich(
        s2,
        (rx + 0.34, ry + 0.74, rw - 0.68, 1.12),
        [
            [("✘ 示范回退写法：(X @ Xᵀ) @ Q", 13.8, "vermilion", True, "cn")],
            [("先算 X @ Xᵀ 产生 180 × 180 方阵 = 32,400 个中间数", 12.8, "body", False, "cn")],
            [("复杂度 O(m²n)，大矩阵极易爆内存", 12.2, "muted", False, "cn")],
        ],
        line_spacing=1.24,
        space_after_pt=3.0,
    )

    # Good order box
    add_rect(s2, (rx + 0.22, ry + 2.12, rw - 0.44, 1.44), fill_key="teal_light", border_key="teal", border_pt=1.1)
    add_rich(
        s2,
        (rx + 0.34, ry + 2.22, rw - 0.68, 1.24),
        [
            [("✔ 正式协议实现：X @ (Xᵀ @ Q) + 逐轮 QR", 13.8, "teal_dark", True, "cn")],
            [("先算 Z = XᵀQ 仅产生 240 × 15 = 3,600 个中间数（缩小 9×）", 12.8, "ink", True, "cn")],
            [("再算 P = XZ 得 180 × 15（2,700 个数），复杂度降至 O(mnℓ)", 12.4, "body", False, "cn")],
        ],
        line_spacing=1.24,
        space_after_pt=3.5,
    )

    add_callout(
        s2,
        (rx + 0.22, ry + 3.74, rw - 0.44, 1.20),
        "数值等价性与交叉复核（evidence.csv）",
        "在官方 data.npz（seed=17）上实测：两种次序输出最大绝对差 5.55×10⁻¹⁷，相对 Frobenius 差 2.91×10⁻¹⁶（< 10⁻¹⁴）；且与成员 A 的 src/randomized_svd.py 全部 12 组输出差 0.0。",
        accent_key="cobalt",
        bg_key="cobalt_light",
        title_size=13.0,
        body_size=12.0,
    )
    s2.notes_slide.notes_text_frame.text = (
        "【B-02 精确基准与乘法次序】左栏展示精确秩-10 截断基准 E_opt = 0.521607（奇异值与重构双口径差 0.0），"
        "右栏直接回答任务书纸笔练习：先算 X^T Q 只产生 240×15=3,600 个数，比先算 XX^T 的 180×180=32,400 个数小 9 倍，"
        "数值相对差仅 2.91e-16，且与成员 A 的实现 12 组全一致。"
    )

    # =========================================================================
    # SLIDE 3: 12 Formal Runs Overview (output/compare.png)
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    init_slide(
        s3, 3,
        "C05 正式对照实验 · 总览",
        "12 次正式配对结果：1 次幂迭代消除 94% 超额，v = 2 紧贴最优",
        "A（随机 SVD）在 3 个随机种子上的均值与单次散点对比 B（精确截断下界 0.5216），边际收益显著递减",
        "数据溯源：output/results.csv · output/detail.csv · output/compare.png",
    )
    add_card(s3, grid_box(1, 12, Y_CONTENT_TOP + 0.02, 4.10), accent_key="teal", bg_key="white")
    add_picture_fit(s3, (0.65, 1.62, 12.02, 3.96), compare_chart)

    # Bottom 4 progression cards (v=0, 1, 2, 3)
    prog = [
        ("v = 0 · 主乘 2 次", "R_F = 1.2381", "最坏 +32.81% · 波动大", "vermilion", "white"),
        ("v = 1 · 主乘 4 次", "R_F = 1.0144", "单轮消除 ~94% 超额误差", "navy", "white"),
        ("v = 2（自选）· 6 次", "R_F = 1.0018", "3 轮全 < 0.30% · 性价比最优", "teal", "teal_light"),
        ("v = 3 · 主乘 8 次", "R_F = 1.0003", "高度饱和 · 仅再降 0.15%", "muted", "white"),
    ]
    cw = 2.74
    gap = 0.42
    for i, (tag, kpi, sub, ac, bg) in enumerate(prog):
        px = MARGIN_X + i * (cw + gap)
        add_card(s3, (px, 5.78, cw, 1.02), accent_key=ac, bg_key=bg)
        add_rich(
            s3,
            (px + 0.12, 5.86, cw - 0.24, 0.88),
            [
                [(tag, 11.2, ac, True, "cn")],
                [(kpi, 17.5, "ink" if ac != "vermilion" else "vermilion", True, "en")],
                [(sub, 11.2, "body", False, "cn")],
            ],
            align=PP_ALIGN.CENTER,
            line_spacing=1.12,
            space_after_pt=2.0,
        )
        if i < 3:
            add_right_arrow(s3, px + cw + 0.08, 6.18, 0.26, 0.20, color_key=ac)
    s3.notes_slide.notes_text_frame.text = (
        "【B-03 12 次正式实验总览】这张图就是论文图 1（output/compare.png）。从 v=0 到 v=1 曲线断崖下降，单次幂迭代消除了约 94% 的超额误差；"
        "右上角放大图清楚显示自选档 v=2 已经紧贴红色精确最优下界，三轮超额都在 0.30% 以内，v=3 进入收益饱和区。"
    )

    # =========================================================================
    # SLIDE 4: Summary Table, Most Surprising Row (v=0, seed=43) & Extra=2 Rationale
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    init_slide(
        s4, 4,
        "C05 统计分析 · 异常点与档位选择",
        "分组统计、最出乎意料一行（seed = 43）与自选 v = 2 依据",
        f"全部 12 轮正交性误差均小于 2.0×10⁻¹⁵；单线程下 v = 2 兼顾 0.18% 平均超额与 {v2_spd:.1f}× 加速",
        "数据溯源：output/summary.csv · output/experiment_full_log.csv · docs/checkpoint/week1_experiment_summary.md",
    )

    t_rows = []
    for v in [0, 1, 2, 3]:
        sub_r = res[res.value == v]
        sub_d = det[det.value == v]
        sub_f = full_df[full_df.value == v]
        lbl = f"{v}（自选）" if v == 2 else str(v)
        t_rows.append([
            lbl,
            f"{sub_r['A'].mean():.6f} ± {sub_r['A'].std():.6f}",
            f"{sub_d['a'].mean():.4f} / {sub_d['a'].max():.4f}",
            f"≤ {sub_d['b'].max():.2e}",
            f"{int(2 + 2 * v)} 次",
            f"{sub_f['rsvd_time_ms'].median():.2f} ms ({sub_f['speedup_vs_exact'].median():.1f}×)",
        ])
    add_three_line_table(
        s4,
        grid_box(1, 12, Y_CONTENT_TOP + 0.04, 2.58),
        headers=["幂迭代 v", "A 均值 ± 3 轮标准差", "误差比 R_F（均值 / 最坏）", "正交误差上限", "主乘次数", "中位耗时（vs Exact）"],
        rows=t_rows,
        col_widths=[1.35, 2.75, 2.35, 1.55, 1.25, 2.45],
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
        highlight_rows=[2],
        highlight_color="teal_light",
        highlight_text_key="teal_dark",
        font_size=12.6,
    )

    # Bottom-left 6 cols: Most surprising row
    add_callout(
        s4,
        grid_box(1, 6, 4.34, 2.38),
        "最出乎意料的一行：v = 0, seed = 43（results.csv 第 3 行）",
        "• 同为无幂迭代，seed = 29 超额仅 +18.55%（0.6184），而 seed = 43 飙升至 +32.81%（0.6928，R_F = 1.3281），几乎是前者的 1.8 倍！\n"
        "• 且 seed = 43 在全部 4 档（v = 0,1,2,3）中始终最差，说明慢衰减谱在无幂迭代时对随机投影方向极度敏感；加 1 轮幂迭代即可将 3 轮波动标准差压缩 11.5 倍（0.0409 → 0.0035）。",
        accent_key="vermilion",
        bg_key="vermilion_light",
        title_size=14.0,
        body_size=12.4,
    )

    # Bottom-right 6 cols: Why extra = 2 instead of 4
    add_callout(
        s4,
        grid_box(7, 6, 4.34, 2.38),
        "为什么自选 extra = 2，而不是 extra = 4？",
        "• 默认档 v = 1 时仍有两轮超额 > 1%（1.30%、2.18%），而默认档 v = 3 已高度饱和（平均超额仅 0.03%）。\n"
        "• 选 v = 4 只能在饱和尾部重复微小变动；选 v = 2 精准补齐 1 → 3 过渡拐点，验证仅用 6 次主乘即可把全部三轮压进 0.30% 超额以内，性价比最高。\n"
        "• 统计口径提醒：3 个种子的标准差仅刻画同一矩阵投影波动，不能当成置信区间。",
        accent_key="teal",
        bg_key="teal_light",
        title_size=14.0,
        body_size=12.4,
    )
    s4.notes_slide.notes_text_frame.text = (
        "【B-04 统计与异常分析】上表汇总了全部 12 组实验的均值、3 轮标准差、误差比、正交误差和单线程耗时。"
        "左下突出最出乎意料的一行 v=0, seed=43（超额 32.81%），右下解释我们为什么选择 extra=2 填补过渡拐点而非去测已经饱和的 v=4。"
    )

    # =========================================================================
    # SLIDE 5: Failure Mode Analysis & Two Extended Diagnostics
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    init_slide(
        s5, 5,
        "C05 失败排查 · 深化核验",
        "替代解释排查（p = 0 消融）与主子空间偏转诊断",
        "不污染 12 行正式表的前提下完成两项补充核验：验证过采样价值，并揭示重构误差之外的子空间风险",
        "代码与讨论：src/run_member_b_experiments.py · paper/member_b_sections.md 第 6 节 · evidence.csv 第 5 条",
    )
    add_card(s5, grid_box(1, 12, Y_CONTENT_TOP + 0.02, 3.42), accent_key="navy", bg_key="white")
    add_picture_fit(s5, (0.62, 1.62, 12.10, 3.28), p05_chart)

    add_callout(
        s5,
        grid_box(1, 6, 5.14, 1.66),
        "核验 1（选做）：去掉过采样 p = 0 后精度全面恶化",
        "排除“高精度全靠幂迭代、过采样无用”的替代解释：去掉 5 个过采样方向（ℓ: 15 → 10）后，v = 2 平均超额误差从 0.18% 扩大约 8 倍至 1.44%，证明“适度过采样 + 少量幂迭代”协同最有效。",
        accent_key="teal",
        bg_key="teal_light",
        title_size=13.5,
        body_size=12.2,
    )
    add_callout(
        s5,
        grid_box(7, 6, 5.14, 1.66),
        "核验 2（误导点提醒）：+0.29% 超额下主夹角仍有 17.41°",
        "由于 σ₁₁ / σ₁₀ = 0.9399 极接近，边界方向轻微混叠几乎不增 Frobenius 误差，却导致左主子空间在 v = 2 仍偏转 17.41°（v = 3 仍有 10.44°）。若需解释主方向，应配合子空间夹角监测。",
        accent_key="vermilion",
        bg_key="vermilion_light",
        title_size=13.5,
        body_size=12.2,
    )
    s5.notes_slide.notes_text_frame.text = (
        "【B-05 失败排查与深化核验】左图是我们做的选做消融实验（不混入 12 行正式表）：去掉过采样 p=0 后，v=2 超额误差扩大了 8 倍，"
        "证明多抽 5 列的性价比极高。右图是我们补充的深化诊断：即便 v=2 重构超额只有 0.29%，左主子空间最大夹角仍有 17.41°，提醒重构达标不等价于主方向完全对齐。"
    )

    # =========================================================================
    # SLIDE 6: Final Experimental Verdict, Boundaries & Traceability
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    init_slide(
        s6, 6,
        "C05 实验结论 · 边界与可复现验收",
        "回答题目问题：观察、解释与适用边界（三句话总结）",
        "15 个随机方向配合 2 轮幂迭代即可在重构误差上逼近前 10 层最优解，但需清醒认识模拟边界与子空间偏差",
        "复现验证：python -B -m unittest discover -s tests -v (10/10 OK) · evidence.csv (6 条完整证据)",
    )

    verdicts = [
        (
            "01 · 观察（Observation）",
            "v = 2 压入 0.30% 超额内",
            "在 180×240 模拟矩阵上，v = 0 平均超额高达 +23.81%（最坏 +32.81%）；引入幂迭代后迅速收敛至理论最优下界 0.521607，自选档 v = 2 即实现三轮全部 R_F ≤ 1.0029，v = 3 边际收益明显饱和。",
            "teal",
        ),
        (
            "02 · 解释（Explanation）",
            "乘序省 9× · 衰减 + 过采样协同",
            f"采用 X(XᵀQ) 配合每轮薄 QR，将中间矩阵从 32,400 缩至 3,600（省 9 倍）；借助 ρ^(2v+1) 衰减尾部噪声并与 p = 5 过采样协同，仅 6 次主矩阵乘法（{v2_ms:.2f} ms，{v2_spd:.1f}×）即逼近最优重构。",
            "cobalt",
        ),
        (
            "03 · 边界（Limitation）",
            "仅限模拟谱 · 警惕子空间偏转",
            "结论仅对随机源 1701 的单个模拟幂律谱矩阵成立，不能外推至真实平台/市场数据；3 种子不等于 3 独立总体；且 v = 2 时左主子空间最大夹角仍有 17.41°，重构达标≠边界方向完全对齐。",
            "vermilion",
        ),
    ]
    for i, (tag, head, desc, ac) in enumerate(verdicts):
        box = grid_box(1 + i * 4, 4, Y_CONTENT_TOP + 0.06, 3.68)
        bx, by, bw, bh = box
        add_card(s6, box, accent_key=ac, bg_key="white")
        add_text(s6, (bx + 0.20, by + 0.16, bw - 0.40, 0.30), tag, size=12.0, color_key=ac, bold=True)
        add_text(s6, (bx + 0.20, by + 0.50, bw - 0.40, 0.40), head, size=16.5, color_key="navy", bold=True)
        add_line(s6, bx + 0.20, by + 0.98, bx + bw - 0.20, by + 0.98, "border", 0.8)
        add_text(s6, (bx + 0.20, by + 1.12, bw - 0.40, 2.40), desc, size=13.0, color_key="body", line_spacing=1.32)

    # Bottom Reproducibility & Evidence Banner
    banner = grid_box(1, 12, 5.46, 1.28)
    bx, by, bw, bh = banner
    add_rect(s6, banner, fill_key="navy", border_key=None)
    add_rect(s6, (bx, by, 0.10, bh), fill_key="teal", border_key=None)
    add_rich(
        s6,
        (bx + 0.26, by + 0.14, bw - 0.46, 1.02),
        [
            [("可复现与核验交付汇总（成员 B · 王文杰）", 14.5, "teal_light", True, "cn")],
            [
                ("✓ 10 / 10 自动化单元测试通过   ·   ✓ evidence.csv 6 条全溯源   ·   ✓ 与成员 A 算法 12 组输出差 0.0   ·   ✓ data.npz 原件零篡改",
                 12.8, "white", False, "cn")
            ],
            [
                ("一键复现：python -m src.check_data_baseline  →  python -m src.run_member_b_experiments  →  python -m unittest discover -s tests",
                 10.6, "border", False, "mono")
            ],
        ],
        line_spacing=1.30,
        space_after_pt=4.0,
    )
    s6.notes_slide.notes_text_frame.text = (
        "【B-06 核心结论与复现验收】用三句话完整回答开篇问题：观察上 v=2 实现全场景超额 <0.30%；解释上 X(X^T Q) 省 9 倍内存且与 p=5 过采样协同生效；"
        "边界上明确强调模拟数据属性及 17.41° 主子空间偏转警示。全部 10 项测试与 6 条证据可一键复现。"
    )

    prs.save(str(PPTX_OUT))
    print(f"[OK] Saved 6-slide Member B PPTX -> {PPTX_OUT}")
    return PPTX_OUT


def export_previews():
    import pythoncom
    import win32com.client

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for old in PREVIEW_DIR.glob("*.png"):
        old.unlink()

    pythoncom.CoInitialize()
    app = None
    pres = None
    try:
        app = win32com.client.DispatchEx("PowerPoint.Application")
        pres = app.Presentations.Open(os.path.abspath(str(PPTX_OUT)), ReadOnly=True, Untitled=False, WithWindow=False)
        for i in range(1, pres.Slides.Count + 1):
            pres.Slides(i).Export(os.path.abspath(str(PREVIEW_DIR / f"Slide{i:02d}.png")), "PNG", 1920, 1080)
        pres.SaveAs(os.path.abspath(str(PDF_OUT)), 32)
        print(f"[OK] Exported {pres.Slides.Count} PNG previews -> {PREVIEW_DIR}")
        print(f"[OK] Exported PDF -> {PDF_OUT}")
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", action="store_true", help="Export PDF and PNG previews via PowerPoint COM.")
    args = parser.parse_args()
    build_deck()
    if args.export:
        export_previews()
