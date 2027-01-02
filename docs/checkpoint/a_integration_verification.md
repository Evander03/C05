# C05 成员 A 合并接入与最终统稿核验记录

> 分支：`member-a`（基于 `main` `2fad113`）  
> 负责人：成员 A（组长，章泽龙）  
> 对应分工：A1 项目管理/审查/最终统稿、A2 随机 SVD 核心、A3 算法测试与代价、A4 论文与 Slides

---

## 1. 基线同步与保护文件检查

| 检查项 | 结果 |
|---|---|
| 基线 `main` 最新提交 | `2fad113`（Merge PR #3 from Evander03/member-a） |
| 工作分支 | `member-a`（由 `origin/main` 创建，本地独立目录 `C05-A`） |
| 基线测试（合并前） | `python -B -m unittest discover -s tests -p "test_*.py" -v` → **15 tests OK** |
| `data.npz` SHA-256（全程只读） | `e19f221307fc3b9e3280ca887e4b47f4e5d152bf91d0365b9c709d9be52e6e25`（未改变） |
| 未改动教师原始文件 | `task/*`、`make_data.py`、`data.npz` 均未修改 |

---

## 2. 接口补充与单元测试（A2/A3）

### 2.1 `src/randomized_svd.py`

- 新增 `power_iteration_step(X, Q)`：`Z = X.T @ Q`（240×15，3,600 个数）→ `return X @ Z`（180×15，2,700 个数），不显式构造 180×180 的 `X @ X.T`（32,400 个数，为中间存储的 9 倍）；并校验 2D 形状与行维匹配。
- `randomized_svd` 的幂迭代循环改为调用 `power_iteration_step(X, Q)`，使其可追溯到 `evidence.csv` 的函数名。

### 2.2 `tests/test_randomized_svd.py` 新增 3 项（共 8 项）

1. `test_power_iteration_step_shape_and_equivalence`：核对 `X.T @ Q` 为 (240, 15)/3,600 个元素、`(X @ X.T)` 为 (180, 180)/32,400 个元素；`power_iteration_step` 输出 (180, 15)，与 `(X @ X.T) @ Q` 相对 Frobenius 差 `< 1e-14`（实测 2.91e-16）。
2. `test_power_iteration_step_does_not_form_xtx`：用记录 `__matmul__` 操作数形状的 `ndarray` 子类断言仅出现 `((240,180),(180,15))` 与 `((180,240),(240,15))`，不出现 `((180,240),(240,180))`。
3. `test_randomized_svd_calls_power_iteration_step`：mock 计数验证 `n_iter=2` 调用 2 次、`n_iter=0` 调用 0 次；`test_invalid_inputs` 同时覆盖非 2D 与行维不匹配。

### 2.3 全量测试结果

```text
python -B -m unittest discover -s tests -p "test_*.py" -v
Ran 18 tests in 0.537s
OK
```

合计 **18 项**（A 8 项 + B `test_exact_svd.py` 6 项 + B `test_experiment_protocol.py` 4 项），全部通过。

---

## 3. Notebook 与 `run_lab.py` 接入教师协议

- `lab.ipynb`：
  - `student(X,Q)` 实现为 `return X @ (X.T @ Q)`（两次矩阵乘，不生成 180×180 的 $XX^\top$）；
  - `extra = 2`，`values = [0, 1, 2, 3]`，`seeds = [17, 29, 43]`，共 12 行正式结果；
  - 填写 `prediction`、`why`、`observation`、`limit_of_claim`，数值与 `output/results.csv`、`summary.csv`、`detail.csv` 一致；
  - 补充行/列理解、v/s 变化量、均值与波动解读、纸笔练习作答等 Markdown 说明；
  - 新增 student 自测格（期望 (180,15)、相对差 < 1e-14）与第 6 节额外核验格（同时核对 `src.randomized_svd.power_iteration_step`）；
  - 重启内核后从头完整执行：`python -m jupyter nbconvert --to notebook --execute lab.ipynb --inplace --ExecutePreprocessor.timeout=600`，**11 个代码格按 1–11 顺序执行、0 个错误输出**，输出已保存。
- `run_lab.py`：同步 `student`、`extra`、`prediction`、`why`、`observation`、`limit_of_claim` 与额外核验代码，运行结果与 Notebook 一致（`仍要处理：基本字段已齐...`）。
- Notebook 关键输出摘录：
  - `student 输出形状 (180, 15) | 先算 X.T @ Q 的中间形状 (240, 15) 元素数 3600`
  - `显式 X @ X.T 形状 (180, 180) 元素数 32400 → 中间存储比 9.0`
  - `两种次序最大绝对差 5.551115123125783e-17 相对 Frobenius 差 2.9107401063510564e-16`
  - `src.randomized_svd.power_iteration_step 与 student 结果一致`

---

## 4. 合并后 B 实验脚本自动调用 A 实现

执行 `python -B -m src.run_member_b_experiments`（本机 Python 3.13.9）：

- 输出报告 `rsvd_source` 为 `src.randomized_svd.randomized_svd`（`output/experiment_full_log.csv` 的 `rsvd_source` 列全部为该值），12 组均通过「本地协议实现 vs `src.randomized_svd.randomized_svd` 重构差 ≤ 1e-12」在线断言；
- `power_step_max_abs_diff = 5.551115123125783e-17`、`power_step_rel_fro_diff = 2.9107401063510564e-16`；
- 复核：`results.csv`、`summary.csv`、`detail.csv` 与提交版本**逐字节一致**（`git diff` 为空），12 行 A/B 数值不变；
- 因本机 Python/SciPy/scikit-learn 版本与耗时（如精确 SVD 9.86 ms、随机 SVD 1.1–2.3 ms）不同于成员 B 原记录（Python 3.10.10，精确 3.83 ms、随机 0.29–0.61 ms），为保持论文附录与 `evidence.csv` 的版本/耗时口径一致，已 `git checkout -- output/` 还原 `output/protocol.json`、`output/experiment_full_log.csv`、`output/compare.png`、`results.csv`、`summary.csv`、`detail.csv` 为非数值变动前的正式版本；论文附录已说明“合并后重跑自动调用 A 实现且数值一致”。
- `evidence.csv` 已由 A 复核更新：函数名追溯为 `src.randomized_svd.power_iteration_step(X, Q)`，补充调用次数与 matmul 记录结论，耗时口径对齐 `output/experiment_full_log.csv`（3.83 ms；0.30/0.40/0.49/0.61 ms；12.8×/9.6×/7.8×/6.3×），测试数更新为 18 项（A 8 + B 10）。

---

## 5. 论文统稿（A4）

- `paper/paper.qmd`：整合 `paper/member_b_sections.md` 的实验内容（未修改 B 原始草稿），补写 A 负责的题名/身份、摘要与关键词统稿、1 算法侧预测、2 输入输出与目标、3 伪代码与关键实现（含乘法顺序/形状/复杂度/读入代价）、4 算法单元测试、5 计算代价、6 算法失败排查、7 结论统稿、参考文献与附录复现/AI 披露。
- 统计（只计正文 qmd）：正文（摘要至结论，含图表说明）约 **3452 个汉字**；全文含参考文献与附录约 **3991 个汉字**；无“［在这里填写］”模板占位符；1 张图（`../output/compare.png`，相对路径存在）、1 张表（4 档 12 轮 + 核验记录）、3 项 DOI 可定位参考文献；明确说明数据为模拟数据、3 种子非 3 个独立总体。
- 渲染：本机无 quarto / xelatex；使用 `docs/build_paper_preview.py`（pandoc 3.8 + Edge/Chrome 无头打印）生成 `paper/paper.html`（图片内嵌 base64、MathML）与 `paper/paper.pdf`（8 页、含 1 张内嵌图），并逐页检查图 1 与表 1 正常显示。论文 qmd 中图片路径 `../output/compare.png` 相对 `paper/` 目录校验存在。

---

## 6. Slides（A4）

- `docs/slides/build_member_a_slides.py`：生成 A 部分 6 页原生可编辑 Slides 与图表 `assets/a02_power_decay.png`、`assets/a04_shape_compare.png`。
- `docs/slides/C05_Member_A_Algorithm.pptx` / `.pdf`（6 页）：A-1 问题背景与研究目标；A-2 随机 SVD 原理与幂迭代；A-3 伪代码与关键实现；A-4 乘法顺序/形状/复杂度；A-5 单元测试与数值核验；A-6 统稿、复现与提交清单。
- `docs/slides/C05_Final_Presentation.pptx` / `.pdf`（12 页）：A-1…A-5 → B-1…B-6 → A-6；B 原始 `C05_Member_B_Experiments.pptx/.pdf` 未被覆盖。
- `docs/slides/defense_90s_final.md`：90 秒最终说明稿、12 页串讲分工与 A 侧 6 道高频问答。

---

## 7. 最终复现与遗留事项

- 干净复现命令：`python -B -m src.check_data_baseline` → `python -B -m src.run_member_b_experiments` → `python -B -m unittest discover -s tests -p "test_*.py" -v` → `python -m jupyter nbconvert --to notebook --execute lab.ipynb --inplace` → `python run_lab.py`。
- 未改动：`data.npz`（SHA-256 未变）、`task/*`、`make_data.py`。
- 身份信息：成员 A（组长）章泽龙，学号 `302024562045`，班级 `大数据2401`；成员 B 王文杰，学号 `302024562021`，班级 `大数据2401`；已写入 `paper/paper.qmd` 副标题并重新生成 `paper/paper.html`、`paper/paper.pdf`。
- 待办：最终提交 ZIP 按“题号+学号”命名为 `C05_302024562045.zip`；按学生要求暂未生成，待最终提交前按 README 复现清单与本节内容打包。
- 提醒成员 B：`docs/checkpoint/week1_experiment_summary.md` 中“待 `member-a` 合并”已由 A 补记合并完成；B 的个人贡献草稿中“第二周提交待补齐”可在最终提交前按 git log 复核。
- PR #7（成员 B 最终交叉审查，merge `bf39501`）已由 A 审阅合并；其报告 `docs/checkpoint/b_final_cross_review.md` 中 P0（`paper/paper.qmd` 第 37 行 XeLaTeX 笔误 `FandolFang-Regular.otf]` → `}`）已修复，`paper/paper.html`/`paper.pdf` 已重渲染；B 列的贡献记录已按 PR #7 复核更新，AI 披露已补充成员 B 侧记录；成员 B 学号/班级已按 B 提供的信息补入论文副标题与 README。
