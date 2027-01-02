# -*- coding: utf-8 -*-
"""
Build paper/paper.html and paper/paper.pdf from paper/paper.qmd.

Primary path: use Quarto when available (`quarto render paper/paper.qmd`).
Fallback (this machine has no Quarto/LaTeX): use pandoc (HTML5 + MathML,
embedded CSS/image) followed by headless Chrome/Edge print-to-pdf. The fallback
is an equivalent preview, not a byte-identical Quarto render.
"""

import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = REPO_ROOT / "paper"
QMD = PAPER_DIR / "paper.qmd"
HTML = PAPER_DIR / "paper.html"
PDF = PAPER_DIR / "paper.pdf"

CSS = """
@page { size: A4; margin: 20mm 18mm 20mm 18mm; }
html { font-size: 10.5pt; }
body {
  font-family: "Microsoft YaHei", "Noto Sans CJK SC", "PingFang SC", sans-serif;
  line-height: 1.72; color: #1f2328; max-width: 960px; margin: 0 auto;
  padding: 24px 28px; background: #ffffff;
}
header#title-block-header { text-align: center; margin-bottom: 18px; }
h1.title { font-size: 1.7em; color: #1B365D; margin: 0 0 6px 0; }
p.subtitle { font-size: 0.94em; color: #475569; margin: 0; }
h2 { font-size: 1.28em; color: #1B365D; margin: 1.35em 0 0.45em 0;
     border-bottom: 1.5px solid #106C74; padding-bottom: 3px; page-break-after: avoid; }
h3 { font-size: 1.1em; color: #106C74; margin: 1.0em 0 0.35em 0; }
p { margin: 0.45em 0; text-align: left; }
strong { color: #0B4F55; }
code { font-family: "Cascadia Mono", Consolas, "Courier New", monospace;
       font-size: 0.92em; background: #f1f5f9; padding: 1px 4px; border-radius: 3px; }
pre { background: #f7f9fc; border: 1px solid #dce3ec; border-radius: 5px;
      padding: 10px 12px; white-space: pre-wrap; font-size: 8.6pt; line-height: 1.45; }
pre code { background: transparent; padding: 0; }
table { border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: 8px 0 10px 0; }
th, td { border-top: 1px solid #cbd5e1; border-bottom: 1px solid #cbd5e1;
         padding: 5px 6px; vertical-align: top; }
th { background: #edf2f7; color: #1B365D; text-align: left; }
img { max-width: 100%; height: auto; display: block; margin: 8px auto; }
figure { margin: 10px 0; page-break-inside: avoid; }
figcaption, .caption { font-size: 9pt; color: #475569; text-align: center; }
math { font-size: 1.02em; }
blockquote { border-left: 3px solid #106C74; margin: 6px 0; padding: 2px 10px; color: #334155; }
hr { border: none; border-top: 1px solid #dce3ec; margin: 14px 0; }
"""


def find_quarto():
    return shutil.which("quarto")


def find_browser():
    candidates = [
        shutil.which("chrome"),
        shutil.which("msedge"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    return None


def main():
    if find_quarto():
        subprocess.run(["quarto", "render", str(QMD)], cwd=str(REPO_ROOT), check=True)
        print("[OK] rendered with quarto")
        return

    pandoc = shutil.which("pandoc")
    if not pandoc:
        print("Neither quarto nor pandoc is available; cannot render paper.")
        sys.exit(1)
    browser = find_browser()
    if not browser:
        print("No Chrome/Edge found; HTML will be generated, PDF skipped.")
    css_path = PAPER_DIR / "_paper_preview.css"
    css_path.write_text(CSS, encoding="utf-8")
    cmd = [
        pandoc,
        str(QMD),
        "--from=markdown+tex_math_dollars+pipe_tables+raw_attribute",
        "--to=html5",
        "--standalone",
        "--embed-resources",
        "--mathml",
        "--metadata",
        "lang=zh-CN",
        "--css",
        str(css_path),
        "-o",
        str(HTML),
    ]
    subprocess.run(cmd, cwd=str(PAPER_DIR), check=True)
    css_path.unlink(missing_ok=True)
    print(f"[OK] HTML -> {HTML} ({HTML.stat().st_size} bytes)")
    if browser:
        url = HTML.resolve().as_uri()
        out = PDF.resolve()
        bcmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            "--virtual-time-budget=8000",
            f"--print-to-pdf={out}",
            url,
        ]
        subprocess.run(bcmd, cwd=str(REPO_ROOT), check=True)
        print(f"[OK] PDF  -> {PDF} ({PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
