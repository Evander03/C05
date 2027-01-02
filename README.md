# C05　只看矩阵的 15 个随机方向，能逼近前 10 层吗？

高维数据课程 C05 算法实践：随机 SVD 与幂迭代（180×240 模拟可控谱矩阵，目标秩 k=10，过采样 p=5，12 次配对实验）。

## 成员与分工

- 成员 A（组长，章泽龙，学号 302024562045，班级 大数据2401）：随机 SVD 核心实现、幂迭代/QR、乘法顺序与复杂度、单元测试、论文统稿与 Slides 整合（见 `CONTRIBUTIONS.md`）
- 成员 B（王文杰，学号 302024562021，班级 大数据2401）：精确截断 SVD 基准、数据核查、12 轮实验与统计、证据表、实验 Slides

## 主要交付物

- 论文：`paper/paper.qmd`（统稿）、`paper/paper.pdf`、`paper/paper.html`
- Notebook：`lab.ipynb`（已保存完整运行输出）
- 代码：`src/randomized_svd.py`、`src/exact_svd.py`、`src/check_data_baseline.py`、`src/run_member_b_experiments.py`、`run_lab.py`
- 测试：`tests/`（18 项 `unittest` 全部通过）
- 输出：`output/`（`results.csv`、`summary.csv`、`detail.csv`、`protocol.json`、`experiment_full_log.csv`、`compare.png`）、`evidence.csv`
- Slides：`docs/slides/C05_Final_Presentation.html`（12 页 1920×1080 HTML 源稿）、`C05_Final_Presentation.pdf` / `.pptx`（由 HTML 导出）、`C05_Member_A_Algorithm.*`（6 页）、`C05_Member_B_Experiments.*`（6 页，B 原始文件）
- 答辩：`docs/slides/defense_90s_final.md`
- 检查记录：`docs/checkpoint/`

## 复现命令（仓库根目录）

```bash
python -B -m src.check_data_baseline
python -B -m src.run_member_b_experiments
python -B -m unittest discover -s tests -p "test_*.py" -v
python -m jupyter nbconvert --to notebook --execute lab.ipynb --inplace
python run_lab.py
python docs/build_paper_preview.py        # 无 Quarto 时用 pandoc + 无头浏览器生成 HTML/PDF
python docs/slides/build_member_a_slides.py --export
python docs/slides/export_html_deck.py --pdf --pptx   # 由 HTML 源稿导出最终 PDF / PPTX
```

> 数据 `data.npz` 为课程自制模拟数据（固定随机源 1701），SHA-256 `e19f221307fc3b9e3280ca887e4b47f4e5d152bf91d0365b9c709d9be52e6e25`，全程只读未修改。
