# 成员 B（王文杰）个人贡献真实记录草稿（供最终合入 `CONTRIBUTIONS.md` 第 8 节）

> **说明**：严格遵循 `CONTRIBUTIONS.md` 第 8 节“不得预先虚构 Commit、PR 或贡献成果；以仓库实际记录为准”原则，以下全部为截至当前已在 `Evander03/C05` 仓库真实存在的提交、PR、代码与验证记录（第二周后续提交在最终合并前再追加哈希即可）。

| 记录项目 | 成员 B（王文杰）实际记录 |
|---|---|
| **代码文件** | `src/exact_svd.py`（精确秩-$k$ 截断 SVD 基准与误差函数）；`src/check_data_baseline.py`（`data.npz` 哈希与奇异值谱核查脚本）；`src/run_member_b_experiments.py`（12 次正式实验与 `compare.png` 生成脚本）；`docs/slides/build_member_b_slides.py`（实验部分 Slides 生成脚本） |
| **实验任务** | 完成官方 `data.npz`（`180×240`）完整性与 $j^{-0.65}$ 奇异值谱核查；计算精确秩-10 最优误差基准 `0.521606620621`；执行单线程 12 次正式对照实验（`v ∈ {0,1,2,3}`, `seeds ∈ {17,29,43}`）并产出 `output/results.csv`、`summary.csv`、`detail.csv`、`protocol.json`、`experiment_full_log.csv`、`compare.png`；完成选做 `p=0` 过采样消融与左主子空间主夹角诊断；主责填写 `evidence.csv` |
| **论文内容** | 起草成员 B 负责的论文章节 `paper/member_b_sections.md`（覆盖摘要实验句、1. 实验预测与依据、2. 数据与实验条件、4. 基准单元测试、5. 对照实验与结果/图 1 解读/表 1、6. 实验失败排查与局限、7. 实验结论三句话、实读参考文献与附录复现/AI 披露） |
| **Slides** | 制作实验与结论部分 6 页原生可编辑 Slides `docs/slides/C05_Member_B_Experiments.pptx`（及 PDF 备份），覆盖数据核查、精确基准、12 轮实验总览、`seed=43` 异常与自选 `v=2` 依据、深化核验与核心结论 |
| **GitHub Commit / PR** | **已合并 PR #1**（`member-b -> main`，merge `212538d`）：含 `1d6594f`（精确基准与 6 项单测）、`3f1568f`（数据核查报告与脚本）、`c165b42`（同步官方原包）；<br>**已提 PR #2**（`member-b -> main`）：含 `fb0f2e8`（12 次正式实验与 `output/` 全部产物）、`f55d181`（`evidence.csv`、4 项协议测试与第一周总结）；<br>*（第二周提交待本轮推送后由 `git log` 补齐最新哈希）* |
| **测试与审查** | 编写 `tests/test_exact_svd.py`（6 项）与 `tests/test_experiment_protocol.py`（4 项），本地 `unittest` 与 `pytest` 共 **10/10 全部通过**；完成与 `origin/member-a:src/randomized_svd.py` 及教师 `run_lab.py` 的 12 组比特级一致性交叉核验（误差差 `0.0`） |
| **答辩内容** | 准备 90 秒核心说明稿、6 页实验 Slides 逐页讲解词及 8 道 C05 专属高频问答（`docs/slides/member_b_defense_notes.md`），主讲实验设计、精确基准、误差收敛、异常点分析、失败排查与边界结论 |
