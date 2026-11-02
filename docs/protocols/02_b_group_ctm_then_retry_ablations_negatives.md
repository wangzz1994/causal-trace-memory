# CTM-then-retry control, ablation seeds and Causal Recall negative probes (B1–B3)

Original commit: `b9fdf1e` (2026-10-30 07:20:47 UTC). See PROVENANCE.md.

## English rendering

Written and committed before any of these runs started (prompted by review comments C002 / C003 / C005).
- B1 CTM-then-retry control (`--memory full --retry-nomem --first-trial-from <CTM run>`):
  - attempt 1 is taken from the CTM run with the same seed (game by game, not re-run); only games lost in attempt 1 get
    attempts 2–3;
  - attempts 2–3 are treated exactly as in retry_nomem: memory cleared, no attempt marker, no multi-attempt note,
    temperature 0.7, per-step seed hashed from (seed, game, attempt, step);
  - seeds fixed to greedy + s1–s5 on seen and unseen (12 runs);
  - pre-specified comparisons: ctm_then_retry vs. retry_nomem and ctm512 vs. ctm_then_retry, per split and pooled;
  - every result reported, no seeds added;
  - consistency check: for games lost in attempt 1 by both, attempts 2–3 of ctm_then_retry must equal those of
    retry_nomem step by step (same seeds); the agreement rate is reported.
- B2 ablation seeds (seen): s1 and s2 for each of the four single-section ablations (no_sightings / no_searched /
  no_failures / no_outcomes); a new failures-only variant (`--ledger-drop sightings,searched,outcomes`) with greedy,
  s1, s2. Seeds fixed, every result reported, none added.
- B3 Causal Recall negative control: add probes whose correct answer is "not mentioned" to CR60 (seen / unseen), as
  many as the positive probes, and report the false-recall rate; add a CEM v0.5 row. The probe design is fixed in code
  before the runs (src/ctm/eval/causal_recall.py, build_negative_probe; commit 720e9e7).

## Original text (verbatim, Chinese)

- **预先承诺：B 组新实验（2026-10-30 北京时间，写入并提交于任何一项开跑之前；起因是 CCFA 审稿意见 C002 / C003 / C005）**
  - B1 CTM-then-retry 对照（`--memory full --retry-nomem --first-trial-from <CTM 运行>`）：
    - 第 1 次尝试直接取同种子 CTM 运行的第 1 次尝试（逐局一致，不重跑）；只有第 1 次失败的局才跑第 2–3 次。
    - 第 2–3 次与 retry_nomem 的处理完全相同：清空记忆、无 attempt marker、无 MT 提示，采样温度 0.7，种子哈希为 (seed, game, attempt, step)。
    - 种子固定为 greedy + s1–s5，seen 与 unseen 对称，共 12 次运行。
    - 预先指定的比较：ctm_then_retry vs retry_nomem，ctm512 vs ctm_then_retry，各自分 seen / unseen / 合并。
    - 结果无论如何全部报告，不追加种子。
    - 一致性检查：两边第 1 次都失败的局，ctm_then_retry 的第 2–3 次应与 retry_nomem 的第 2–3 次逐步相同（种子相同），报告一致率。
  - B2 消融补种子（seen）：四个单节删除变体（no_sightings / no_searched / no_failures / no_outcomes）各补 s1、s2；新增"仅 failures 节"变体（`--ledger-drop sightings,searched,outcomes`），跑 greedy、s1、s2。
    - 种子固定，结果全部报告，不追加。
  - B3 CR 负对照：为 CR60（seen / unseen）加入正确答案为 "not mentioned" 的题，数量与正题相当，报告 false-recall rate；补 CEM v0.5 行。题目设计在开跑前固定于代码。
  - [omitted: internal scheduling / coordination note]
