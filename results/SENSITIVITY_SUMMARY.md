# Sensitivity analyses (auto: scripts/sensitivity_stats.py) — 2026-11-04 08:40 UTC

Statistics as in scripts/pooled_test.py (Δ = mean paired SR difference A − B; bootstrap CI over games; game-clustered sign-flip permutation p; Holm within the three-comparison families of Section 6.5).

## T_A6 Memory render size per step

| Method | Runs (seen + unseen) | steps rendering > 512 tokens (%) | per-episode maximum render: median / max (tokens) |
|---|---|---|---|
| Full history | 10 | 67.0 | 666 / 5320 |
| No-memory retry | 12 | 31.4 | 604 / 1463 |
| CTM attempt 1, then retry | 12 | 16.3 | 507 / 1463 |
| Budget-matched retry | 12 | 0.0 | 488 / 503 |
| Sliding window | 12 | 0.0 | 490 / 503 |
| Observation masking | 9 | 0.0 | 510 / 512 |
| Reflexion | 10 | 0.0 | 507 / 512 |
| CTM (rule ledger) | 12 | 0.0 | 507 / 512 |
| CTM + stall guard | 12 | 0.0 | 507 / 512 |
| CTM, causes masked | 6 | 0.0 | 510 / 512 |
| Sliding window + inlined causes | 6 | 0.0 | 481 / 501 |
| Window + causes attempt 1, then retry | 6 | 16.5 | 481 / 1313 |

## T_A7 Mean SR per method under three scorings; environment-only look-at-in-light wins

| Method | Split | Runs | strict SR | order-free SR | env SR | env-only look-at-in-light wins | of which lamp switched on before the target was taken |
|---|---|---|---|---|---|---|---|
| Full history | seen | 5 | 56.9 | 57.0 | 59.4 | 1 | 1 |
| Full history | unseen | 5 | 59.0 | 59.0 | 60.7 | 0 | 0 |
| Sliding window | seen | 6 | 66.0 | 66.2 | 68.9 | 2 | 2 |
| Sliding window | unseen | 6 | 68.4 | 68.5 | 70.4 | 1 | 1 |
| Observation masking | seen | 5 | 64.7 | 64.9 | 67.4 | 1 | 1 |
| Observation masking | unseen | 4 | 63.6 | 64.2 | 66.0 | 3 | 3 |
| Reflexion | seen | 5 | 71.4 | 72.1 | 74.6 | 5 | 5 |
| Reflexion | unseen | 5 | 70.1 | 71.8 | 73.6 | 11 | 11 |
| No-memory retry | seen | 6 | 73.1 | 73.2 | 75.8 | 1 | 1 |
| No-memory retry | unseen | 6 | 76.7 | 76.7 | 78.7 | 0 | 0 |
| Budget-matched retry | seen | 6 | 73.3 | 73.5 | 76.0 | 1 | 1 |
| Budget-matched retry | unseen | 6 | 77.4 | 77.4 | 79.4 | 0 | 0 |
| CTM (rule ledger) | seen | 6 | 76.5 | 76.8 | 79.3 | 2 | 2 |
| CTM (rule ledger) | unseen | 6 | 77.5 | 79.4 | 81.1 | 15 | 15 |
| CTM-CEM v0.5 | seen | 3 | 76.0 | 76.2 | 78.8 | 1 | 1 |
| CTM-CEM v0.5 | unseen | 3 | 74.6 | 75.1 | 77.1 | 2 | 2 |
| CTM attempt 1, then retry | seen | 6 | 77.4 | 77.6 | 80.4 | 2 | 2 |
| CTM attempt 1, then retry | unseen | 6 | 78.6 | 79.1 | 80.8 | 4 | 4 |
| CTM + stall guard | seen | 6 | 80.1 | 81.2 | 83.9 | 9 | 9 |
| CTM + stall guard | unseen | 6 | 79.0 | 80.8 | 82.6 | 15 | 15 |
| CTM, causes masked | seen | 3 | 73.3 | 73.8 | 76.2 | 2 | 2 |
| CTM, causes masked | unseen | 3 | 72.9 | 74.4 | 75.9 | 6 | 6 |
| Sliding window + inlined causes | seen | 3 | 78.6 | 78.6 | 81.2 | 0 | 0 |
| Sliding window + inlined causes | unseen | 3 | 80.3 | 80.8 | 82.8 | 2 | 2 |
| Window + causes attempt 1, then retry | seen | 3 | 76.0 | 76.0 | 78.8 | 0 | 0 |
| Window + causes attempt 1, then retry | unseen | 3 | 80.1 | 80.3 | 82.3 | 1 | 1 |

## T_A8 Main comparisons under three scorings

| Comparison | Split | Runs | strict: Δ pp [95% CI] | p (perm) | p (Holm) | order-free: Δ pp [95% CI] | p (perm) | p (Holm) | env win: Δ pp [95% CI] | p (perm) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CTM (rule ledger) vs. No-memory retry | seen | greedy, s1–s5 | +3.5 [−0.8, +7.6] | 0.12 | 0.12 | +3.6 [−0.6, +7.5] | 0.097 | 0.097 | +3.5 [−0.7, +7.4] | 0.11 | 0.11 |
| CTM (rule ledger) vs. No-memory retry | unseen | greedy, s1–s5 | +0.7 [−3.2, +4.9] | 0.77 | 0.77 | +2.6 [−1.1, +6.6] | 0.23 | 0.23 | +2.4 [−1.4, +6.3] | 0.28 | 0.28 |
| CTM (rule ledger) vs. No-memory retry | seen+unseen | greedy, s1–s5 | +2.1 [−0.9, +5.0] | 0.17 | 0.17 | +3.1 [+0.1, +5.8] | 0.036 | 0.036 | +2.9 [−0.1, +5.7] | 0.049 | 0.049 |
| CTM (rule ledger) vs. Sliding window | seen | greedy, s1–s5 | +10.6 [+7.1, +13.9] | ≤ 0.0001 | 0.0003 | +10.6 [+7.1, +13.9] | ≤ 0.0001 | 0.0003 | +10.4 [+6.9, +13.7] | ≤ 0.0001 | 0.0003 |
| CTM (rule ledger) vs. Sliding window | unseen | greedy, s1–s5 | +9.1 [+4.9, +13.7] | 0.0002 | 0.0004 | +10.8 [+6.3, +15.4] | ≤ 0.0001 | 0.0003 | +10.7 [+6.2, +15.3] | ≤ 0.0001 | 0.0003 |
| CTM (rule ledger) vs. Sliding window | seen+unseen | greedy, s1–s5 | +9.9 [+7.0, +12.7] | ≤ 0.0001 | 0.0003 | +10.7 [+7.8, +13.6] | ≤ 0.0001 | 0.0003 | +10.5 [+7.7, +13.4] | ≤ 0.0001 | 0.0003 |
| Sliding window vs. No-memory retry | seen | greedy, s1–s5 | −7.1 [−10.6, −3.8] | ≤ 0.0001 | 0.0003 | −7.0 [−10.5, −3.7] | ≤ 0.0001 | 0.0003 | −6.9 [−10.4, −3.6] | 0.0005 | 0.0010 |
| Sliding window vs. No-memory retry | unseen | greedy, s1–s5 | −8.3 [−12.4, −4.4] | ≤ 0.0001 | 0.0003 | −8.2 [−12.3, −4.2] | ≤ 0.0001 | 0.0003 | −8.3 [−12.4, −4.5] | ≤ 0.0001 | 0.0003 |
| Sliding window vs. No-memory retry | seen+unseen | greedy, s1–s5 | −7.7 [−10.5, −5.2] | ≤ 0.0001 | 0.0003 | −7.6 [−10.3, −5.0] | ≤ 0.0001 | 0.0003 | −7.6 [−10.3, −5.0] | ≤ 0.0001 | 0.0003 |
| CTM (rule ledger) vs. Budget-matched retry | seen+unseen | greedy, s1–s5 | +1.7 [−1.2, +4.4] | 0.25 | 0.51 | +2.7 [−0.1, +5.2] | 0.059 | 0.12 | +2.6 [−0.2, +5.2] | 0.072 | 0.14 |
| Sliding window vs. Budget-matched retry | seen+unseen | greedy, s1–s5 | −8.2 [−10.6, −5.8] | ≤ 0.0001 | 0.0004 | −8.0 [−10.5, −5.7] | ≤ 0.0001 | 0.0004 | −8.0 [−10.5, −5.7] | ≤ 0.0001 | 0.0004 |
| Budget-matched retry vs. No-memory retry | seen+unseen | greedy, s1–s5 | +0.4 [−0.5, +1.5] | 0.48 | 0.51 | +0.4 [−0.5, +1.5] | 0.48 | 0.48 | +0.4 [−0.6, +1.4] | 0.57 | 0.57 |
| CTM attempt 1, then retry vs. Budget-matched retry | seen+unseen | greedy, s1–s5 | +2.7 [+1.2, +4.2] | 0.0008 | 0.0024 | +3.0 [+1.4, +4.6] | 0.0004 | 0.0012 | +3.0 [+1.5, +4.6] | 0.0003 | 0.0009 |
| CTM attempt 1, then retry vs. No-memory retry | seen+unseen | greedy, s1–s5 | +3.1 [+1.6, +4.6] | ≤ 0.0001 | — | +3.4 [+2.0, +4.9] | ≤ 0.0001 | — | +3.3 [+1.9, +4.9] | ≤ 0.0001 | — |
| CTM (rule ledger) vs. CTM attempt 1, then retry | seen+unseen | greedy, s1–s5 | −1.0 [−3.5, +1.5] | 0.45 | — | −0.3 [−2.8, +2.1] | 0.84 | — | −0.4 [−2.9, +1.9] | 0.76 | — |
| CTM + stall guard vs. CTM (rule ledger) | seen+unseen | greedy, s1–s5 | +2.6 [+1.3, +4.0] | 0.0004 | — | +3.0 [+1.6, +4.4] | ≤ 0.0001 | — | +3.1 [+1.8, +4.6] | ≤ 0.0001 | — |
| CTM + stall guard vs. CTM attempt 1, then retry | seen+unseen | greedy, s1–s5 | +1.6 [−0.7, +3.8] | 0.18 | — | +2.7 [+0.5, +4.8] | 0.013 | — | +2.7 [+0.5, +4.8] | 0.013 | — |
| Reflexion vs. No-memory retry | seen+unseen | greedy, s1–s4 | −3.9 [−6.7, −1.0] | 0.0055 | — | −2.8 [−5.5, −0.1] | 0.040 | — | −3.0 [−5.6, −0.3] | 0.030 | — |
| CTM-CEM v0.5 vs. CTM (rule ledger) | seen+unseen | greedy, s1, s2 | −2.1 [−5.1, +0.7] | 0.19 | — | −3.2 [−6.0, −0.2] | 0.041 | — | −2.9 [−5.7, −0.1] | 0.062 | — |
| CTM-CEM v0.5 vs. No-memory retry | seen+unseen | greedy, s1, s2 | +0.6 [−2.7, +4.0] | 0.78 | — | +1.0 [−2.2, +4.4] | 0.62 | — | +1.0 [−2.3, +4.3] | 0.62 | — |
| Sliding window + inlined causes vs. Sliding window | unseen | greedy, s1, s2 | +11.7 [+7.2, +16.4] | ≤ 0.0001 | 0.0004 | +11.9 [+7.5, +16.7] | ≤ 0.0001 | 0.0004 | +11.9 [+7.5, +16.7] | ≤ 0.0001 | 0.0004 |
| CTM, causes masked vs. CTM (rule ledger) | unseen | greedy, s1, s2 | −4.0 [−7.2, −1.0] | 0.017 | 0.0504 | −5.2 [−8.2, −2.5] | 0.0006 | 0.0018 | −5.5 [−8.5, −2.7] | 0.0002 | 0.0006 |
| CTM (rule ledger) vs. Sliding window + inlined causes | unseen | greedy, s1, s2 | −3.5 [−7.5, +0.5] | 0.12 | 0.2328 | −1.2 [−5.0, +2.7] | 0.62 | 0.6197 | −1.5 [−5.2, +2.5] | 0.53 | 0.5323 |
| Sliding window + inlined causes vs. No-memory retry | unseen | greedy, s1, s2 | +3.2 [−0.7, +7.2] | 0.16 | 0.2328 | +3.7 [−0.2, +7.7] | 0.095 | 0.1896 | +3.7 [−0.2, +7.7] | 0.095 | 0.1896 |

## T_A9 Memory vs. no-memory retry with and without the greedy run (strict)

| Memory vs. retry (seen+unseen) | Runs | Δ pp [95% CI] | p (perm) | Runs, seeds only | Δ pp [95% CI] | p (perm) |
|---|---|---|---|---|---|---|
| Full history | greedy, s1–s4 | −16.9 [−19.9, −14.0] | ≤ 0.0001 | s1–s4 | −16.8 [−19.9, −13.9] | ≤ 0.0001 |
| Sliding window | greedy, s1–s5 | −7.7 [−10.5, −5.2] | ≤ 0.0001 | s1–s5 | −8.4 [−11.2, −5.7] | ≤ 0.0001 |
| Observation masking | seen greedy, s1–s4; unseen greedy, s1–s3 | −10.4 [−13.5, −7.7] | ≤ 0.0001 | seen s1–s4; unseen s1–s3 | −10.5 [−13.8, −7.4] | ≤ 0.0001 |
| Reflexion | greedy, s1–s4 | −3.9 [−6.7, −1.0] | 0.0055 | s1–s4 | −3.1 [−6.2, +0.0] | 0.057 |
| CTM (rule ledger) | greedy, s1–s5 | +2.1 [−0.9, +5.0] | 0.17 | s1–s5 | +1.7 [−1.6, +4.7] | 0.31 |
| CTM-CEM v0.5 | greedy, s1, s2 | +0.6 [−2.7, +4.0] | 0.78 | s1, s2 | −0.9 [−4.9, +3.1] | 0.72 |
| CTM attempt 1, then retry | greedy, s1–s5 | +3.1 [+1.6, +4.6] | ≤ 0.0001 | s1–s5 | +3.1 [+1.5, +4.7] | 0.0004 |
| CTM + stall guard | greedy, s1–s5 | +4.7 [+1.8, +7.4] | 0.0008 | s1–s5 | +4.4 [+1.5, +7.2] | 0.0037 |
| CTM (rule ledger) vs. CTM attempt 1, then retry | greedy, s1–s5 | −1.0 [−3.5, +1.5] | 0.45 | s1–s5 | −1.4 [−4.0, +1.2] | 0.30 |
| CTM (rule ledger) vs. Budget-matched retry | greedy, s1–s5 | +1.7 [−1.2, +4.4] | 0.25 | s1–s5 | +1.1 [−2.0, +3.9] | 0.50 |
| Sliding window vs. Budget-matched retry | greedy, s1–s5 | −8.2 [−10.6, −5.8] | ≤ 0.0001 | s1–s5 | −9.0 [−11.6, −6.5] | ≤ 0.0001 |
| Budget-matched retry | greedy, s1–s5 | +0.4 [−0.5, +1.5] | 0.48 | s1–s5 | +0.6 [−0.4, +1.8] | 0.37 |
| CTM attempt 1, then retry vs. Budget-matched retry | greedy, s1–s5 | +2.7 [+1.2, +4.2] | 0.0008 | s1–s5 | +2.5 [+0.8, +4.2] | 0.0063 |
| Sliding window + inlined causes | greedy, s1, s2 | +4.7 [+1.7, +7.9] | 0.0032 | s1, s2 | +3.6 [+0.0, +7.3] | 0.071 |
| Window + causes attempt 1, then retry | greedy, s1, s2 | +3.3 [+1.7, +5.0] | 0.0003 | s1, s2 | +3.1 [+1.1, +5.1] | 0.0035 |

## T_A10 Attempt decomposition of the cause configurations (greedy, s1, s2)

| Method | Split | strict SR | SR@1 (env) | games lost in attempt 1, per run | of these, won in attempts 2-3 (%) | later attempts stalled (%), Section 7.7 definition | later attempts stalled in their first 12 steps (%) |
|---|---|---|---|---|---|---|---|
| Sliding window | seen | 68.1 | 54.0 | 64.3 | 36.2 | 37.4 | 36.5 |
| Sliding window | unseen | 68.7 | 59.0 | 55.0 | 28.6 | 39.5 | 46.2 |
| CTM, causes masked | seen | 73.3 | 56.2 | 61.3 | 45.5 | 40.4 | 42.9 |
| CTM, causes masked | unseen | 72.9 | 58.7 | 55.3 | 41.7 | 31.4 | 32.8 |
| CTM (rule ledger) | seen | 77.9 | 65.7 | 48.0 | 43.1 | 41.9 | 46.2 |
| CTM (rule ledger) | unseen | 76.9 | 65.9 | 45.7 | 45.1 | 33.8 | 37.2 |
| Sliding window + inlined causes | seen | 78.6 | 68.1 | 44.7 | 41.2 | 29.0 | 27.3 |
| Sliding window + inlined causes | unseen | 80.3 | 73.4 | 35.7 | 35.5 | 31.7 | 36.0 |
| No-memory retry | seen | 72.4 | 54.3 | 64.0 | 45.4 | 15.7 | 8.9 |
| No-memory retry | unseen | 77.1 | 56.7 | 58.0 | 51.4 | 13.5 | 9.3 |
| Budget-matched retry | seen | 72.6 | 54.0 | 64.3 | 45.6 | 15.0 | 9.8 |
| Budget-matched retry | unseen | 78.1 | 59.0 | 55.0 | 50.8 | 15.0 | 10.6 |
| CTM attempt 1, then retry | seen | 76.2 | 65.7 | 48.0 | 39.4 | 15.1 | 11.4 |
| CTM attempt 1, then retry | unseen | 80.1 | 65.9 | 45.7 | 48.9 | 10.1 | 9.2 |
| Window + causes attempt 1, then retry | seen | 76.0 | 68.1 | 44.7 | 33.4 | 13.4 | 10.5 |
| Window + causes attempt 1, then retry | unseen | 80.1 | 73.4 | 35.7 | 33.6 | 11.9 | 13.5 |

## T_A11 Budget sweep vs. the no-memory retry (strict; seen greedy, s1, s2; unseen s1, s2)

| Budget B | Comparison | Δ pp seen, p | Δ pp unseen, p | Δ pp seen+unseen [95% CI] | p (perm) |
|---|---|---|---|---|---|
| 256 | Sliding window vs. no-memory retry | +2.6, 0.35 | −8.2, 0.0057 | −1.6 [−5.3, +1.9] | 0.16 |
| 256 | CTM vs. no-memory retry | +2.9, 0.34 | −5.2, 0.11 | −0.3 [−4.2, +3.7] | 0.62 |
| 256 | CTM vs. sliding window | +0.2, 1.00 | +3.0, 0.31 | +1.3 [−1.6, +4.3] | 0.35 |
| 512 | Sliding window vs. no-memory retry | −4.3, 0.074 | −9.0, 0.0024 | −6.1 [−9.6, −2.7] | 0.0002 |
| 512 | CTM vs. no-memory retry | +5.5, 0.033 | −0.4, 1.00 | +3.2 [−0.6, +7.2] | 0.19 |
| 512 | CTM vs. sliding window | +9.8, ≤ 0.0001 | +8.6, 0.0092 | +9.3 [+5.8, +12.8] | ≤ 0.0001 |
| 1024 | Sliding window vs. no-memory retry | −10.0, ≤ 0.0001 | −18.7, ≤ 0.0001 | −13.4 [−17.1, −10.0] | ≤ 0.0001 |
| 1024 | CTM vs. no-memory retry | −1.9, 0.54 | −5.6, 0.059 | −3.3 [−7.1, +0.6] | 0.054 |
| 1024 | CTM vs. sliding window | +8.1, 0.0014 | +13.1, 0.0003 | +10.0 [+6.3, +13.8] | ≤ 0.0001 |
| no limit | Full history vs. no-memory retry | −15.5, ≤ 0.0001 | −19.4, ≤ 0.0001 | −17.0 [−20.5, −13.6] | ≤ 0.0001 |

## T_A12 The failed-before probe of Causal Recall

| Memory | seen, failed before: correct / probes (%) | seen, did not fail: correct / probes | unseen, failed before: correct / probes (%) | unseen, did not fail: correct / probes |
|---|---|---|---|---|
| Empty (negative control) | 0 / 24 (0.0) | 0 / 13 | 0 / 15 (0.0) | 0 / 6 |
| Full history | 12 / 24 (50.0) | 6 / 13 | 6 / 15 (40.0) | 3 / 6 |
| Sliding window | 10 / 24 (41.7) | 1 / 13 | 4 / 15 (26.7) | 2 / 6 |
| Observation masking | 3 / 24 (12.5) | 4 / 13 | 2 / 15 (13.3) | 1 / 6 |
| Recursive summary | 11 / 24 (45.8) | 0 / 13 | 6 / 15 (40.0) | 3 / 6 |
| Reflexion | 2 / 24 (8.3) | 0 / 13 | 0 / 15 (0.0) | 0 / 6 |
| CTM (rule ledger) | 21 / 24 (87.5) | 0 / 13 | 10 / 15 (66.7) | 2 / 6 |
| CTM-CEM v0.4 | 20 / 24 (83.3) | 1 / 13 | 3 / 15 (20.0) | 1 / 6 |
| CTM, causes masked | 10 / 24 (41.7) | 0 / 13 | 2 / 15 (13.3) | 2 / 6 |
| Sliding window + inlined causes | 13 / 24 (54.2) | 1 / 13 | 12 / 15 (80.0) | 2 / 6 |

## T_A13 Stalling in the first 12 steps of a later attempt (≥ 6 think steps or one command repeated ≥ 4 times)

| Method | won later attempts: median length (steps) | won later attempts with ≥ 20 steps (%) | later attempts reaching step 12, seen / unseen | stalled in the first 12 steps (%), seen / unseen | success if stalled (%), seen / unseen | success if not stalled (%), seen / unseen |
|---|---|---|---|---|---|---|
| Full history | 12 | 21.3 | 603 / 534 | 69.0 / 71.9 | 0.5 / 0.3 | 10.2 / 4.0 |
| Sliding window | 16 | 34.9 | 636 / 583 | 44.2 / 46.5 | 6.8 / 5.2 | 17.5 / 16.0 |
| Observation masking | 14 | 34.4 | 550 / 402 | 39.6 / 44.0 | 2.8 / 5.1 | 16.9 / 8.0 |
| Reflexion | 12 | 22.0 | 469 / 446 | 11.9 / 12.1 | 3.6 / 5.6 | 16.0 / 14.0 |
| No-memory retry | 14 | 28.4 | 582 / 498 | 9.3 / 13.1 | 9.3 / 9.2 | 22.5 / 22.4 |
| Budget-matched retry | 13 | 27.7 | 592 / 489 | 10.1 / 13.5 | 8.3 / 12.1 | 23.7 / 22.2 |
| CTM (rule ledger) | 13 | 26.6 | 465 / 427 | 48.8 / 39.6 | 9.7 / 14.8 | 18.9 / 22.9 |
| CTM-CEM v0.5 | 14 | 25.0 | 253 / 248 | 38.3 / 46.0 | 17.5 / 10.5 | 18.6 / 22.4 |
| CTM attempt 1, then retry | 14 | 29.3 | 460 / 445 | 10.2 / 11.0 | 4.3 / 12.2 | 22.0 / 23.2 |
| CTM + stall guard | 14 | 25.8 | 428 / 420 | 40.2 / 33.6 | 26.7 / 22.7 | 19.9 / 21.5 |

## Three shared runs: window with causes and masked CTM against the retries and the control

| Comparison (greedy, s1, s2) | Split | Δ pp [95% CI] | p (perm) | order-free Δ pp | p (perm) |
|---|---|---|---|---|---|
| Sliding window + inlined causes vs. No-memory retry | seen | +6.2 [+1.4, +11.0] | 0.014 | +6.2 [+1.4, +11.0] | 0.014 |
| Sliding window + inlined causes vs. No-memory retry | unseen | +3.2 [−0.7, +7.2] | 0.16 | +3.7 [−0.2, +7.7] | 0.095 |
| Sliding window + inlined causes vs. No-memory retry | seen+unseen | +4.7 [+1.7, +7.9] | 0.0032 | +5.0 [+1.9, +8.0] | 0.0021 |
| Sliding window + inlined causes vs. Budget-matched retry | seen | +6.0 [+1.4, +11.0] | 0.018 | +6.0 [+1.4, +11.0] | 0.018 |
| Sliding window + inlined causes vs. Budget-matched retry | unseen | +2.2 [−1.0, +5.7] | 0.27 | +2.7 [−0.7, +6.2] | 0.17 |
| Sliding window + inlined causes vs. Budget-matched retry | seen+unseen | +4.1 [+1.1, +7.1] | 0.0075 | +4.4 [+1.5, +7.2] | 0.0056 |
| Sliding window + inlined causes vs. CTM attempt 1, then retry | seen | +2.4 [−1.2, +6.2] | 0.26 | +2.1 [−1.9, +6.0] | 0.33 |
| Sliding window + inlined causes vs. CTM attempt 1, then retry | unseen | +0.2 [−3.5, +4.0] | 1.00 | +0.0 [−3.7, +4.0] | 1.00 |
| Sliding window + inlined causes vs. CTM attempt 1, then retry | seen+unseen | +1.3 [−1.2, +3.9] | 0.37 | +1.1 [−1.6, +3.8] | 0.49 |
| CTM, causes masked vs. No-memory retry | seen | +1.0 [−4.0, +5.7] | 0.79 | +1.4 [−3.6, +6.2] | 0.64 |
| CTM, causes masked vs. No-memory retry | unseen | −4.2 [−9.0, +1.0] | 0.14 | −2.7 [−7.5, +2.2] | 0.34 |
| CTM, causes masked vs. No-memory retry | seen+unseen | −1.6 [−5.2, +2.1] | 0.43 | −0.6 [−4.1, +2.8] | 0.79 |
| Window + causes attempt 1, then retry vs. No-memory retry | seen | +3.6 [+1.4, +6.0] | 0.0056 | +3.6 [+1.4, +6.0] | 0.0056 |
| Window + causes attempt 1, then retry vs. No-memory retry | unseen | +3.0 [+0.7, +5.5] | 0.021 | +3.2 [+1.2, +5.7] | 0.0085 |
| Window + causes attempt 1, then retry vs. No-memory retry | seen+unseen | +3.3 [+1.7, +5.0] | 0.0003 | +3.4 [+1.8, +5.1] | 0.0002 |
| Window + causes attempt 1, then retry vs. CTM attempt 1, then retry | seen | −0.2 [−2.9, +2.4] | 1.00 | −0.5 [−3.1, +2.1] | 0.87 |
| Window + causes attempt 1, then retry vs. CTM attempt 1, then retry | unseen | +0.0 [−2.2, +2.5] | 1.00 | −0.5 [−2.7, +2.0] | 0.85 |
| Window + causes attempt 1, then retry vs. CTM attempt 1, then retry | seen+unseen | −0.1 [−1.9, +1.8] | 1.00 | −0.5 [−2.2, +1.5] | 0.69 |

## Unseen cause family (docs/protocols/10): pre-set test and exact enumeration

| Comparison (unseen; greedy, s1, s2) | games with a difference | p, pre-set test | p (Holm), pre-set test | p, exact | p (Holm), exact |
|---|---|---|---|---|---|
| Sliding window + inlined causes vs. Sliding window | 44 | 0.0001 | 0.0004 | 0.00000 | 0.0000 |
| CTM, causes masked vs. CTM (rule ledger) | 28 | 0.0168 | 0.0504 | 0.01573 | 0.0472 |
| CTM (rule ledger) vs. Sliding window + inlined causes | 36 | 0.1164 | 0.2328 | 0.11481 | 0.2296 |
| Sliding window + inlined causes vs. No-memory retry | 35 | 0.1635 | 0.2328 | 0.16107 | 0.2296 |

## Desklamp recovery (games of results/DESKLAMP_DIAG.md) under the strict and the order-free rule

| method | games | strict win in attempts 2-3 (%) | order-free win in attempts 2-3 (%) |
|---|---|---|---|
| CTM (rule ledger) | 42 | 15 (35.7) | 23 (54.8) |
| No-memory retry | 45 | 36 (80.0) | 36 (80.0) |

## Failure causes in the rule ledger (greedy CTM runs, seen + unseen; 340 distinct failed commands)

| derived cause | entries | share (%) |
|---|---|---|
| cause unknown | 149 | 43.8 |
| at X, not at X | 136 | 40.0 |
| already at X | 25 | 7.4 |
| not holding X | 16 | 4.7 |
| at X, X is on X | 14 | 4.1 |
| (of 'cause unknown': failed 'go to' commands, which the replay cannot classify as 'no such location' because the room header is not logged) | 71 | 20.9 |
