# C034 — unseen cause ablation and window-with-cause then retry — results (2026-11-04)

Protocol: docs/protocols/10_c034_unseen_cause_and_swcause_retry.md, commit `97a0401` (2026-11-04 01:19:15 UTC); provenance
and pre-run checks in docs/protocols/PROVENANCE.md. Queue: data/c034_jobs.txt, 12 jobs, all DONE, none failed or re-run
(runner log results/C034_RUNS.md). First run started 2026-11-04 01:19:21 UTC; last job
ended 08:08 UTC; container stopped 08:11 UTC. Pooled tests: results/POOLED_SUMMARY.md
(2026-11-04 08:10 UTC); column "p (perm)" = game-clustered sign-flip permutation test (10 000 flips), CI = bootstrap
over games. SR = strict success over the three attempts (SR@3). Seeds greedy, s1, s2 on both sides of every pair.

## Runs (SR@3, %)

| run | greedy | s1 | s2 | mean |
|---|---|---|---|---|
| mt_ood_ctm512_maskcause | 70.1 | 73.1 | 75.4 | 72.9 |
| mt_ood_sw512_cause | 79.9 | 80.6 | 80.6 | 80.3 |
| mt140_swcause_then_retry | 75.7 | 77.1 | 75.0 | 76.0 |
| mt_ood_swcause_then_retry | 79.1 | 79.9 | 81.3 | 80.1 |

Same seeds, existing runs: mt_ood_ctm512 76.9, mt_ood_sw512 68.7, mt_ood_retry_nomem 77.1; seen mt140_sw512_cause 78.6,
mt140_retry_nomem 72.4, mt140_ctm_then_retry 76.2, mt_ood_ctm_then_retry 80.1.

B check: attempt 1 of every swcause_then_retry run is its source sw512_cause run (env SR@1 and failed@1 identical in
all six (split, seed) pairs, results/C034_ATTEMPTS.md).

## Unseen Holm family (4 rows, fixed in protocol 10)

| A vs B | A wins / B wins | SR A / SR B | Δ [95% CI] | p (perm) | p (Holm) |
|---|---|---|---|---|---|
| sw512_cause vs sw512 | 60 / 13 | 80.3 / 68.7 | +11.7 [+7.2, +16.4] | 0.0001 | 0.0004 |
| ctm512_maskcause vs ctm512 | 10 / 26 | 72.9 / 76.9 | −4.0 [−7.2, −1.0] | 0.0168 | 0.0504 |
| ctm512 vs sw512_cause | 21 / 35 | 76.9 / 80.3 | −3.5 [−7.5, +0.5] | 0.1164 | 0.2328 |
| sw512_cause vs retry_nomem | 35 / 22 | 80.3 / 77.1 | +3.2 [−0.7, +7.2] | 0.1635 | 0.2328 |

Criteria (protocol 10):

- "The cause alone helps the window" on unseen: **holds** (Δ +11.7 > 0, Holm p = 0.0004).
- "The cause contributes to CTM's gain" on unseen: **does not hold under the pre-set rule.** Δ = −4.0 < 0 with a CI
  excluding 0 and uncorrected p = 0.017, but Holm p = 0.0504 ≥ 0.05. The direction and size match seen (−4.5,
  p = 0.021); pooled seen+unseen (exploratory) −4.3 [−6.7, −1.9], p = 0.0010.
- ctm512 vs sw512_cause on unseen: not significant (Holm p = 0.23); **not distinguished**, CI [−7.5, +0.5] pp.
- sw512_cause vs retry_nomem on unseen: +3.2 [−0.7, +7.2], Holm p = 0.23 (no interpretation fixed in advance).

## Exploratory rows (uncorrected)

| A vs B | split | A wins / B wins | SR A / SR B | Δ [95% CI] | p (perm) |
|---|---|---|---|---|---|
| ctm512_maskcause vs sw512 | unseen | 54 / 37 | 72.9 / 68.7 | +4.2 [−0.7, +9.5] | 0.1306 |
| ctm512_maskcause vs ctm512 | seen+unseen | 27 / 62 | 73.1 / 77.4 | −4.3 [−6.7, −1.9] | 0.0010 |
| sw512_cause vs sw512 | seen+unseen | 112 / 21 | 79.4 / 68.4 | +11.1 [+8.0, +14.1] | 0.0001 |
| ctm512 vs sw512_cause | seen+unseen | 47 / 64 | 77.4 / 79.4 | −2.1 [−4.9, +0.5] | 0.1665 |
| ctm512_maskcause vs sw512 | seen+unseen | 107 / 68 | 73.1 / 68.4 | +4.7 [+1.3, +8.0] | 0.0082 |
| sw512_cause vs retry_nomem | seen | 46 / 20 | 78.6 / 72.4 | +6.2 [+1.4, +11.0] | 0.0136 |
| sw512_cause vs retry_nomem | seen+unseen | 81 / 42 | 79.4 / 74.7 | +4.7 [+1.7, +7.9] | 0.0032 |
| swcause_then_retry vs retry_nomem | seen | 20 / 5 | 76.0 / 72.4 | +3.6 [+1.4, +6.0] | 0.0056 |
| swcause_then_retry vs retry_nomem | unseen | 16 / 4 | 80.1 / 77.1 | +3.0 [+0.7, +5.5] | 0.0213 |
| swcause_then_retry vs retry_nomem | seen+unseen | 36 / 9 | 78.0 / 74.7 | +3.3 [+1.7, +5.0] | 0.0003 |
| swcause_then_retry vs retry_sw512 | seen | 25 / 11 | 76.0 / 72.6 | +3.3 [+0.2, +6.4] | 0.0575 |
| swcause_then_retry vs retry_sw512 | unseen | 15 / 7 | 80.1 / 78.1 | +2.0 [+0.0, +4.2] | 0.1136 |
| swcause_then_retry vs retry_sw512 | seen+unseen | 40 / 18 | 78.0 / 75.3 | +2.7 [+0.9, +4.6] | 0.0093 |
| swcause_then_retry vs ctm_then_retry | seen | 17 / 18 | 76.0 / 76.2 | −0.2 [−2.9, +2.4] | 1.0000 |
| swcause_then_retry vs ctm_then_retry | unseen | 11 / 11 | 80.1 / 80.1 | +0.0 [−2.2, +2.5] | 1.0000 |
| swcause_then_retry vs ctm_then_retry | seen+unseen | 28 / 29 | 78.0 / 78.1 | −0.1 [−1.9, +1.8] | 1.0000 |
| sw512_cause vs swcause_then_retry | seen | 30 / 19 | 78.6 / 76.0 | +2.6 [−1.7, +6.9] | 0.2759 |
| sw512_cause vs swcause_then_retry | unseen | 20 / 19 | 80.3 / 80.1 | +0.2 [−2.7, +3.2] | 1.0000 |
| sw512_cause vs swcause_then_retry | seen+unseen | 50 / 38 | 79.4 / 78.0 | +1.5 [−1.2, +4.0] | 0.3217 |

Reading (descriptive): the window-with-cause's lead over the no-memory retry is reproduced when attempts 2–3 are
replaced by no-memory retries (swcause_then_retry vs retry_nomem +3.3, p = 0.0003 pooled), and swcause_then_retry is
not distinguished from sw512_cause (+1.5 [−1.2, +4.0]) or from ctm_then_retry (−0.1 [−1.9, +1.8]), i.e. on these runs
the advantage sits in attempt 1, as previously found for CTM.

## Per configuration (paper Table A10; mean of greedy/s1/s2, full per-run table results/C034_ATTEMPTS.md)

env SR@1 = won in attempt 1; failed@1 = games failed in attempt 1; P(2–3 | 1 failed) = share of those won in attempt
2 or 3 (definitions of scripts/attempt_stats.py; seen 140 games, unseen 134).

| config | seen SR@1 | seen failed@1 | seen P(2–3 \| 1 failed) | unseen SR@1 | unseen failed@1 | unseen P(2–3 \| 1 failed) |
|---|---|---|---|---|---|---|
| sw512_cause | 68.1 | 44.7 | 41.2 | 73.4 | 35.7 | 35.5 |
| ctm512_maskcause | 56.2 | 61.3 | 45.5 | 58.7 | 55.3 | 41.7 |
| swcause_then_retry | 68.1 | 44.7 | 33.4 | 73.4 | 35.7 | 33.6 |
| ctm512 | 65.7 | 48.0 | 43.1 | 65.9 | 45.7 | 45.1 |
| sw512 | 54.0 | 64.3 | 36.2 | 59.0 | 55.0 | 28.6 |
| retry_nomem | 54.3 | 64.0 | 45.4 | 56.7 | 58.0 | 51.4 |
| retry_sw512 | 54.0 | 64.3 | 45.6 | 59.0 | 55.0 | 50.8 |
| ctm_then_retry | 65.7 | 48.0 | 39.4 | 65.9 | 45.7 | 48.9 |

All episodes of the twelve new runs are in results/<run>/episodes (134 or 140 each), so this table can be recomputed.
