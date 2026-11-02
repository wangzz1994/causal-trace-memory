# Stall-guard experiment (B5): design of the runs, selection rule, test runs

Original commit: `214f0e9` (2026-10-30 07:50:42 UTC). See PROVENANCE.md.

## English rendering

Written and committed before the code was queued and before any B5 run.
- Purpose: test whether reflective stalling limits CTM's later attempts, by intervening on it. Reported as an
  intervention experiment (paper Section 7.8); it does not change the definition of CTM; a null result is reported as
  such. (The idea of the guard came after the stalling analysis; only what follows was fixed in advance.)
- Mechanism (src/ctm/agent.py, `--stall-guard`):
  - detected online in attempts 2–3 only; trigger: ≥ T_think consecutive think steps, or one command issued ≥ T_rep
    times in the current attempt;
  - fires at most once per attempt and acts only on the rest of that attempt; the next attempt sees full CTM again;
  - G1: switch to a retry-style context — a fresh full history from the trigger on, without ledger, attempt marker or
    multi-attempt note;
  - G2: keep only the ledger's failures section and the steps since the trigger, plus the fixed line "Your recent
    steps repeat; try an unexplored location or action." (counted in the budget).
- Development (alf_dev140, greedy, 5 runs): CTM v1 baseline alf_dev140_ctm512_v1, and 4 configurations
  G1/G2 × (T_think, T_rep) ∈ {(10, 6), (6, 4)}.
- Selection rule (scripts/b5.py): the configuration with the highest development strict SR; ties go to the simpler
  one (G1 first, which adds no prompt text; then the larger thresholds, which intervene less). The selected
  configuration goes to test whether or not it beats CTM on development. The development results and the selection are
  written automatically and committed to the repository before any test run starts.
- Test: seen / unseen × greedy + s1–s5 (12 runs); every result reported, no seeds added.
- Comparisons: guard vs. ctm512 and guard vs. retry_nomem, game-clustered sign-flip permutation test (exploratory,
  outside the Holm family). Also reported: firing rate, success of the attempts in which it fired, change in the
  stall rate.

## Original text (verbatim, Chinese)

- **预先承诺：B5 停滞干预实验（stall guard）（2026-10-30 北京时间，写入并提交于代码入队和任何 B5 运行之前）**
  - 目的：检验反思停滞是不是 CTM 后续尝试受限的原因，即把相关性证据变成干预证据。论文中作为 §7.8 的干预实验，不改变主方法 CTM 的定义；若无效，如实作为负结果报告。
  - 机制（src/ctm/agent.py，`--stall-guard`）：
    - 只在第 2–3 次尝试中在线检测。触发条件：连续 think 步数 ≥ T_think，或本次尝试中同一命令出现 ≥ T_rep 次。
    - 每次尝试至多触发一次；触发后只作用于本次尝试的剩余步骤，下一次尝试恢复完整 CTM。
    - G1：切换到 retry 式上下文——从触发点起使用新的完整历史，不含账本、attempt marker 和多尝试提示。
    - G2：只保留账本的 failures 节和触发后的步骤，并加一行固定提示 "Your recent steps repeat; try an unexplored location or action."。提示计入预算。
  - dev（alf_dev140，greedy，共 5 次运行）：
    - CTM v1 基线：alf_dev140_ctm512_v1；
    - 4 个配置：G1/G2 × (T_think, T_rep) ∈ {(10, 6), (6, 4)}。
  - 选择规则（代码见 scripts/b5.py）：
    - 取 4 个配置中 dev strict SR 最高者。
    - 并列时选更简单的：先 G1（不加提示文字），再取较大阈值（干预更少）。
    - 选出的配置无论在 dev 上是否胜过 CTM，都进入 test。
    - dev 结果和选定配置由 b5.py 自动写入 docs/09，由宿主机上的 scripts/b5_commit_watch.sh 提交后，test 才开跑。
  - test：seen / unseen × greedy + s1–s5，共 12 次运行；结果无论如何全部报告，不追加种子。
  - 比较：guard vs ctm512、guard vs retry_nomem，用按 game 聚类的 sign-flip 置换检验（探索性，不进入 Holm 主族）。
  - 另外报告：触发率、触发后该次尝试的成功率、停滞率的变化。
  - [omitted: internal scheduling / coordination note]
