# Stall guard on TextCraft and with the Qwen2.5-3B agent (B6)

Original commit: `cdd3561` (2026-11-02 00:49:31 UTC). See PROVENANCE.md.

## English rendering

Written and committed before the runs were queued and before any B6 run.
- Configuration fixed to the one selected in B5 (G2, T_think = 6, T_rep = 4); no code change, no re-tuning, no
  re-selection.
- On TextCraft the detection rule is the same as on ALFWorld (≥ 6 consecutive think steps or one command ≥ 4 times);
  TextCraft agents also emit think lines (264 of 4,690 steps in tc60_ctm512_v2), so no separate rule. G2 keeps only the
  TextCraft ledger's Failures section.
- TextCraft (tc60, rule ledger, trimming v2, guard): greedy + s1–s5; for symmetric seeds also s4–s5 of tc60 ctm512_v2
  and retry_nomem. Comparisons: guard vs. ctm512_v2 and guard vs. retry_nomem.
- 3B (Qwen2.5-3B agent, rule ledger v1, guard): seen greedy + s1–s2, then unseen greedy + s1. Comparisons: guard vs.
  3B ctm512 and guard vs. 3B retry_nomem, pairing only seeds both sides have.
- Statistics: game-clustered sign-flip permutation test (exploratory, outside the Holm family). Every result reported,
  no seeds added.

## Original text (verbatim, Chinese)

- **预先承诺：B6 stall guard 泛化实验（2026-11-02 北京时间，写入并提交于入队和任何 B6 运行之前）**
  - 配置固定为 B5 在 dev 上选出的 G2，T_think = 6，T_rep = 4。代码（src/ctm/agent.py `--stall-guard`）不做任何改动，也不重新调参或选择。
  - TextCraft 下的检测规则与 ALFWorld 完全相同：连续 think 步数 ≥ 6，或本次尝试中同一命令出现 ≥ 4 次。TextCraft 的 agent 同样输出 think 行（tc60_ctm512_v2 的 4,690 步中有 264 步是 think），因此不另定规则。G2 只保留 TCLedger 的 Failures 节（drop sightings/searched/outcomes 会去掉 Knowledge、Fetchable 和 outcomes）。
  - TextCraft（tc60，rule ledger + trimming v2 + guard）：greedy + s1–s5。为使种子对称，同时补跑 tc60 ctm512_v2 和 retry_nomem 的 s4–s5。比较 guard vs ctm512_v2、guard vs retry_nomem。
  - 3B（Qwen2.5-3B 作 agent，rule ledger v1 + guard）：seen greedy + s1–s2，然后 unseen greedy + s1。比较 guard vs q3b ctm512、guard vs q3b retry_nomem，只配对双方都有的种子。
  - 统计：按 game 聚类的 sign-flip 置换检验（探索性，不进入 Holm 族）。结果无论好坏全部报告，不追加种子。
  - [omitted: internal scheduling / coordination note]
