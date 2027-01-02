# 成员 B（王文杰）个人贡献真实记录草稿（供最终合入 `CONTRIBUTIONS.md` 第 8 节）

> **说明**：严格遵循 `CONTRIBUTIONS.md` 第 8 节“不得预先虚构 Commit、PR 或贡献成果；以仓库实际记录为准”原则，以下全部为截至当前已在 `Evander03/C05` 仓库真实存在的提交、PR、代码与验证记录（已对照最新 `main` `598f3be` 复核完毕）。

| 记录项目 | 成员 B（王文杰）实际记录 |
|---|---|
| **代码文件** | `src/exact_svd.py`（精确秩-$k$ 截断 SVD 基准与误差函数）；`src/check_data_baseline.py`（`data.npz` 哈希与奇异值谱核查脚本）；`src/run_member_b_experiments.py`（12 次正式实验与 `compare.png` 生成脚本）；`docs/slides/build_member_b_slides.py`（实验部分 6 页原生可编辑 Slides 生成脚本） |
| **实验任务** | 完成官方 `data.npz`（`180×240`）完整性与 $j^{-0.65}$ 奇异值谱核查；计算精确秩-10 最优误差基准 `0.521606620621`；执行单线程 12 次正式对照实验（`v ∈ {0,1,2,3}`, `seeds ∈ {17,29,43}`）并产出 `output/results.csv`、`summary.csv`、`detail.csv`、`protocol.json`、`experiment_full_log.csv`、`compare.png`；完成选做 `p=0` 过采样消融与左主子空间主夹角诊断；主责编写 `evidence.csv` 初稿并复核最终版 |
| **论文内容** | 起草成员 B 负责的论文章节 `paper/member_b_sections.md`（覆盖摘要实验句、1. 实验预测与依据、2. 数据与实验条件、4. 基准单元测试、5. 对照实验与结果/图 1 解读/表 1、6. 实验失败排查与局限、7. 实验结论三句话、实读参考文献与附录复现/AI 披露），已完成与统稿版 `paper/paper.qmd` 的交叉数值核对 |
| **Slides** | 制作实验与结论部分 6 页原生可编辑 Slides `docs/slides/C05_Member_B_Experiments.pptx`（及 PDF 备份），已并入 12 页合并稿 `docs/slides/C05_Final_Presentation.pptx`（保留 B 原件未覆盖） |
| **GitHub Commit / PR** | **已合并 PR #1**（`member-b -> main`，merge `212538d`）：含 `1d6594f`（精确基准与 6 项单测）、`3f1568f`（数据核查报告与脚本）、`c165b42`（同步官方原包）；<br>**已合并 PR #2**（`member-b -> main`，merge `2fc6453`）：含 `fb0f2e8`（12 次正式实验与 `output/` 全部产物）、`f55d181`（`evidence.csv`、4 项协议测试与第一周总结）、`853c093`（论文实验章节与贡献草稿）、`c914ba0`（6 页实验 Slides、PDF 与 90 秒答辩材料）；<br>**最终交叉审查与收尾 PR**：基于 `main` `598f3be` 对齐 `week1_experiment_summary.md` 耗时口径并提交 `docs/checkpoint/b_final_cross_review.md`（具体哈希以合并后 `git log` 为准） |
| **测试与审查** | 编写 `tests/test_exact_svd.py`（6 项）与 `tests/test_experiment_protocol.py`（4 项）；基于最新 `main` `598f3be` 在 B 侧环境复核全部 **18/18** `unittest`（A 8 + B 10）通过、验证合并后 `src.run_member_b_experiments` 自动调用 `src.randomized_svd.randomized_svd` 且 12 组在线断言差 `0.0`，并撰写对 `paper.qmd`、`lab.ipynb`、`evidence.csv`、`CONTRIBUTIONS.md` 及最终 Slides 的交叉审查报告 `docs/checkpoint/b_final_cross_review.md` |
| **答辩内容** | 准备 90 秒核心说明稿、6 页实验 Slides 逐页讲解词及 8 道 C05 专属高频问答（`docs/slides/member_b_defense_notes.md`），主讲实验设计、精确基准、12 轮误差收敛、`seed=43` 异常与自选 `v=2` 依据、失败排查与边界结论 |
