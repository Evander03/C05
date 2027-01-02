# -*- coding: utf-8 -*-
"""
C05 最终答辩演示稿（HTML 版）导出脚本。

源文件（唯一事实来源）：
    docs/slides/C05_Final_Presentation.html

输出：
    docs/slides/C05_Final_Presentation.pdf   12 页 16:9 矢量导出（Chrome 打印）
    docs/slides/C05_Final_Presentation.pptx  12 页逐页快照（与 HTML 视觉一致）
    docs/slides/previews/slide-XX.png        可选逐页预览（--previews）

用法：
    python docs/slides/export_html_deck.py
    python docs/slides/export_html_deck.py --pdf --pptx
    python docs/slides/export_html_deck.py --previews

说明：
- HTML 使用 CDN 加载 Chart.js / Mermaid / KaTeX / Font Awesome，导出时需联网。
- 若本机 Chrome 不在默认路径，可通过环境变量 CHROME_PATH 指定。
- PPTX 为逐页快照，方便兼容提交格式；如需修改内容，请编辑 HTML 后重新导出。
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SLIDES_DIR = Path(__file__).resolve().parent
HTML_PATH = SLIDES_DIR / "C05_Final_Presentation.html"
PDF_OUT = SLIDES_DIR / "C05_Final_Presentation.pdf"
PPTX_OUT = SLIDES_DIR / "C05_Final_Presentation.pptx"
PREVIEW_DIR = SLIDES_DIR / "previews"

CHROME_CANDIDATES = [
    os.environ.get("CHROME_PATH", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]


def find_chrome() -> str:
    for cand in CHROME_CANDIDATES:
        if cand and Path(cand).exists():
            return cand
    found = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chrome")
    if found:
        return found
    raise SystemExit("未找到 Chrome / Edge，请设置环境变量 CHROME_PATH。")


def chrome_base(chrome: str) -> list[str]:
    return [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--allow-file-access-from-files",
        "--force-device-scale-factor=1",
    ]


def export_pdf(chrome: str) -> None:
    tmp_pdf = SLIDES_DIR / "_C05_Final_Presentation.tmp.pdf"
    cmd = chrome_base(chrome) + [
        "--no-pdf-header-footer",
        "--virtual-time-budget=20000",
        f"--print-to-pdf={tmp_pdf}",
        HTML_PATH.as_uri(),
    ]
    subprocess.run(cmd, check=True)
    tmp_pdf.replace(PDF_OUT)
    print(f"[PDF] {PDF_OUT.relative_to(SLIDES_DIR.parents[1])}")


def export_slides_png(chrome: str, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    shots: list[Path] = []
    for n in range(1, 13):
        out = out_dir / f"slide-{n:02d}.png"
        url = HTML_PATH.as_uri() + f"?slide={n}"
        cmd = chrome_base(chrome) + [
            "--window-size=1920,1080",
            "--virtual-time-budget=10000",
            f"--screenshot={out}",
            url,
        ]
        subprocess.run(cmd, check=True)
        shots.append(out)
    return shots


def export_pptx(shots: list[Path]) -> None:
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()
    prs.slide_width = Inches(13.333333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    for shot in shots:
        slide = prs.slides.add_slide(blank)
        slide.shapes.add_picture(
            str(shot), 0, 0, width=prs.slide_width, height=prs.slide_height
        )
    prs.save(PPTX_OUT)
    print(f"[PPTX] {PPTX_OUT.relative_to(SLIDES_DIR.parents[1])}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--pptx", action="store_true")
    ap.add_argument("--previews", action="store_true")
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()
    if not HTML_PATH.exists():
        print(f"缺少源文件：{HTML_PATH}", file=sys.stderr)
        return 1
    do_all = not (args.pdf or args.pptx or args.previews)
    chrome = find_chrome()

    tmp_dir = Path(tempfile.mkdtemp(prefix="c05_slides_"))
    try:
        shots = export_slides_png(chrome, tmp_dir)
        if do_all or args.pdf:
            export_pdf(chrome)
        if do_all or args.pptx:
            export_pptx(shots)
        if args.previews:
            PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
            for shot in shots:
                shutil.copy2(shot, PREVIEW_DIR / shot.name)
            print(f"[previews] {PREVIEW_DIR.relative_to(SLIDES_DIR.parents[1])}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
