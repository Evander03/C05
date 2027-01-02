# C05 成员 B 最终交叉审查与基线复核报告

> **审查基线**：`origin/main` 最新提交 `598f3be`（Merge PR #6 from `Evander03/member-a`）  
> **审查分支**：`member-b`（由 `origin/main` `598f3be` 快进同步，未直接修改 `main`）  
> **审查人**：成员 B（王文杰）  
> **审查环境**：Windows 10 (`10.0.26300`) · Python `3.10.10` · NumPy `2.2.6` · SciPy `1.15.3` · Pandas `2.3.3` · Matplotlib `3.10.8` · scikit-learn `1.7.2`

---

## 1. 基线同步、数据完整性与 18 项测试复核

| 核验项目 | 实测结果 | 结论 |
|---|---|---|
| 分支同步 | `member-b` 已从 `c914ba0` 快进同步至 `598f3be`（PR #2–#6 全部就位） | ✅ 通过 |
| `data.npz` SHA-256 | `e19f221307fc3b9e3280ca887e4b47f4e5d152bf91d0365b9c709d9be52e6e25`（未改） | ✅ 通过 |
| 全量 `unittest` | `python -B -m unittest discover -s tests -p "test_*.py" -v` → **Ran 18 tests in 0.389s, OK**（A 8 项 + B 10 项） | ✅ 通过 |
| 合并后自动调用 A 实现（非破坏性内存校验） | `src.run_member_b_experiments._resolve_rsvd_impl()` 自动解析为 **`src.randomized_svd.randomized_svd`**；`power_iteration_step` 与 B 版最大差 **`0.0`**；12 组在线断言全部通过，实测与 `output/results.csv` A 列最大差 **`0.0`**，与 `output/detail.csv` 误差比最大差 **`2.22e-16`** | ✅ 通过 |
| 保护文件状态 | 未改动 `output/`、`data.npz`、`CONTRIBUTIONS.md`、`src/randomized_svd.py`、`tests/test_randomized_svd.py`、`paper/paper.qmd`；未生成最终提交 ZIP | ✅ 合规 |

---

## 2. 对成员 A 统稿成果的全面交叉核对

### 2.1 算法与测试（`src/randomized_svd.py`、`tests/test_randomized_svd.py`）
- ✅ `power_iteration_step(X, Q)` 接口清晰，校验 2D 形状与行维匹配，严格执行 `Z = X.T @ Q`（`240×15`）→ `X @ Z`（`180×15`），并在 `randomized_svd` 循环中逐轮调用。
- ✅ 新增 3 项测试设计非常扎实：用子类拦截 `__matmul__` 断言不含 `(180,240)@(240,180)`，用 mock 断言调用次数为 `n_iter`，与 B 侧 10 项测试无缝互补构成 **18 项完整套件**。

### 2.2 Notebook 与 `run_lab.py`
- ✅ `lab.ipynb` 共 25 个单元（11 个代码格），`execution_count` 严格为 `1..11`，**0 个报错输出**，末尾正常打印 `仍需处理 基本字段已齐，请人工检查本题专属证据、引用及论文`。
- ✅ `run_lab.py` 与 `lab.ipynb` 保持一致，已填入 `student(X, Q) = X @ (X.T @ Q)`、`extra = 2`、预测/依据/观察/边界与额外核验断言。

### 2.3 `evidence.csv` 与 `output/` 口径
- ✅ 复核 `evidence.csv` 全部 6 行：函数名已更新为 `src.randomized_svd.power_iteration_step(X, Q)`，测试数更新为 18 项（A 8 + B 10），耗时（`3.83 ms`；`0.30/0.40/0.49/0.61 ms`；`12.8×/9.6×/7.8×/6.3×`）与仓库当前 `output/experiment_full_log.csv` 精确吻合，全部 6 列格式无缺损。
- ✅ 复核 `output/results.csv`（12 行）、`detail.csv`（12 行）、`summary.csv`、`protocol.json`、`compare.png` 完整且数值与论文表 1、正文完全一致。

### 2.4 最终合并 Slides（`docs/slides/C05_Final_Presentation.pptx` / `.pdf`）与 90 秒稿
- ✅ 合并稿共 12 页（A-01..A-05 → B-01..B-06 → A-06），每页均带完整演讲者备注（131–221 字），B 原文件 `C05_Member_B_Experiments.pptx/.pdf` 完整保留未被覆盖；`defense_90s_final.md` 串讲分工清晰，且已注明 A-06 “18/18”与 B-06 “10/10”的口径差异。

---

## 3. 发现的细节问题与给成员 A 的修订建议（供 A 最终微调）

| 优先级 | 涉及文件与位置 | 核对发现 | 建议修改方式 |
|---|---|---|---|
| **P0（强烈建议修）** | `paper/paper.qmd` 第 37 行 | YAML PDF 头部字体兜底逻辑中写为 `\setmonofont{FandolFang-Regular.otf]`，末尾误用了**方括号 `]`** 而非花括号 `}` | 改回 `\setmonofont{FandolFang-Regular.otf}`，避免在无 Noto/YaHei/PingFang 字体的 Linux/XeLaTeX 环境编译报错 |
| **P1（提交前确认）** | `paper/paper.qmd` 第 3 行（及封面 Slides） | 副标题目前为 `成员 A（组长）：Evander Zhang · 学号：302024562045 · 班级：大数据2401 · 成员 B：王文杰`，尚缺成员 B 的学号/班级，且 A 侧使用了英文名 | 请确认老师是否要求双人中文姓名与双方学号/班级；成员 B 将在确认后提供本人学号与班级由 A 统一补入并重渲染 PDF |
| **P1（细节完善）** | `paper/paper.qmd` 第 170 行（AI 工具使用披露） | 当前附录 AI 披露仅列出了 A 侧的 Cherry Studio Agent，未合并列出 B 侧使用 AI 助手的核验/否决记录 | 建议增补一句成员 B 侧记录：在单元测试边界与图表排版中使用 AI 辅助，并亲自否决“将选做 `p=0` 混入 12 行正式 `results.csv`”的建议，实现双人完整披露 |
| **P2（打包提醒）** | `lab.ipynb` / `run_lab.py` 与 `output/compare.png` | `lab.ipynb` 末格输出含本机绝对路径 `C:\Users\MI\Desktop\C05-A\output`，且直接运行 `run_lab.py` / `lab.ipynb` 会用模板简化图覆盖 B 绘制的带放大插图版 `output/compare.png` | 最终打包 ZIP 前确认 `output/` 保留最终统稿口径（`compare.png`、`protocol.json`、`experiment_full_log.csv` 与 `paper/paper.pdf` 一致）；无需重跑覆盖已验证好的正式图 |

> 注：经逐条核查，`paper/paper.qmd` 正文中的参考文献引用 `[1]`（Eckart–Young 1936）、`[2]`（HMT 2011）、`[3]`（Martinsson–Tropp 2020）与文末编号 **100% 全部对应正确**，无占位符残留，正文约 3,452 汉字，符合教师 2,000–3,500 字正文要求。

---

## 4. 对 `CONTRIBUTIONS.md` 第 8 节（成员 B 列）的复核意见

> 按约定，本次**未直接修改 `CONTRIBUTIONS.md`**，以下复核意见供成员 A 在下一次统稿 PR 中统一更新：

1. **B 列整体准确性**：核心代码文件、实验任务、论文草稿、Slides、PR #1（`212538d`）与 PR #2（`2fc6453`）及所有提交哈希均与仓库 `git log` 100% 吻合，非常准确，予以确认。
2. **建议补齐的 3 处小修订**：
   - **B 列 `Slides` 栏错别字**：`（6 页原生成实验与结论 Slides，未被覆盖）` 中的 `原生成` 建议改为 **`原生可编辑`**。
   - **B 列 `测试与审查` 栏与 `GitHub Commit / PR` 栏**：建议补充本次成员 B 最终交叉审查 PR（同步 `598f3be`、复核 18/18 测试通过、验证合并后 B 机自动调用 `src.randomized_svd.randomized_svd` 12 组差 `0.0`、对齐 `week1_experiment_summary.md` 耗时口径、提交 `docs/checkpoint/b_final_cross_review.md`）。
   - **A 列 `GitHub Commit / PR` 栏顺带提醒**：目前记录到 PR #4，建议顺手补上已合并的 **PR #5**（`64e8813` / merge `e93f55c`）和 **PR #6**（`3365ab4` / merge `598f3be`），使整张表与 `main` 历史完全对齐。

---

## 5. 本次成员 B 在 `member-b` 分支直接完成的 B 侧修订

为消除文档间的旧耗时残留，本次在 `member-b` 分支仅修订了 B 负责的检查点文档（不触碰 A 的文件与 `CONTRIBUTIONS.md`）：
1. `docs/checkpoint/week1_experiment_summary.md`：将文中旧耗时（`4.01 ms`、`0.33/0.40/0.65/0.64 ms`、`6.1×`）统一对齐为仓库当前正式归档 `output/experiment_full_log.csv` 与 `evidence.csv`、`paper.qmd` 的精确口径（`3.83 ms`、`0.30/0.40/0.49/0.61 ms`、`12.8×/9.6×/7.8×/6.3×`），完整保留了成员 A 在第 15 行追加的合并补记。
2. `docs/checkpoint/member_b_contributions_draft.md`：将 PR #2 状态更新为“已合并（`2fc6453`）”并补齐全部真实 Commit 哈希及本次最终复核记录。
3. 新增本报告 `docs/checkpoint/b_final_cross_review.md`，供成员 A 统稿微调与最终打包前核查。
