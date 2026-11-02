# In-episode LLM summarisation baseline (review comment C006)

Original commit: `47bc807` (2026-11-02 05:44:54 UTC). See PROVENANCE.md.

## English rendering

Written and committed before the runs were queued.
- Method: the existing recursive-summary memory (src/ctm/memory/summary.py, `--memory summary`, B = 512): when over
  budget, the oldest steps are folded one by one into an LLM summary (same model as the agent, at most 200 new tokens
  per update); recent steps are kept. No code change; called "in-episode summarization baseline" in the paper.
- Attempt 1 only: new flag `--stop-after-trial 1` (src/ctm/run.py, agent.py) keeps the `--trials 3` prompt
  (multi-attempt note) and the per-step seeds but plays only attempt 1, so its attempt 1 is step-comparable with
  attempt 1 of the K = 3 CTM and SW runs.
- Runs: seen (mt140) s1, s2 (T = 0.7), named mt140_rs512_a1_t07_s1/s2; greedy uses attempt 1 of the existing
  mt140_rs512 run.
- Measures: SR@1 (environment win in attempt 1) and strict SR@1, paired with attempt 1 of mt140_ctm512 and
  mt140_sw512 (greedy, s1, s2); game-clustered sign-flip permutation test (exploratory, outside the Holm family).
- Every result reported, no seeds added.

## Original text (verbatim, Chinese)

- **预先承诺：episode 内 LLM 摘要基线（v5 评审 C006，2026-11-02 北京时间，写入并提交于入队和任何运行之前）**
  - 方法：现有的 recursive summary 记忆（src/ctm/memory/summary.py，`--memory summary`，B = 512）。超出预算时，把最旧的步骤逐步折叠进一段 LLM 摘要（与 agent 同一模型，每次至多 200 新 token），保留最近步骤。代码不做改动；论文中称 "in-episode summarization baseline"，不称 ACON。
  - 只跑 attempt 1：新增 `--stop-after-trial 1`（src/ctm/run.py / agent.py），保持 `--trials 3` 的 prompt（含多尝试提示）和逐步采样种子，只玩第 1 次尝试。因此它的 attempt 1 与 CTM、SW 的 K = 3 运行的 attempt 1 逐步可比。
  - 运行：seen（mt140）s1、s2（T = 0.7），名为 mt140_rs512_a1_t07_s1/s2。greedy 用已有的 mt140_rs512 的 attempt 1（K = 3 运行的 attempt 1 与 stop-after-trial 1 的运行逐步相同）。
  - 指标：SR@1（第 1 次尝试的环境胜利率）和 strict SR@1，与 mt140_ctm512、mt140_sw512 的 greedy / s1 / s2 的 attempt 1 配对。用按 game 聚类的 sign-flip 置换检验（探索性，不进入 Holm 族）。
  - 结果无论好坏全部报告，不追加种子。
  - [omitted: internal scheduling / coordination note]
