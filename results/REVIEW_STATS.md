# Statistics added after the v12 review (auto: scripts/review_stats.py)

All exploratory and defined after the results.

## A. Attempt-1 environment wins (greedy, s1, s2 per split)

| comparison | split | Δ pp [95% CI] | p (perm) | games |
|---|---|---|---|---|
| sw512_cause vs sw512 | seen | +14.0 [+10.0, +18.3] | ≤ 0.0001 | 140 |
| sw512_cause vs sw512 | unseen | +14.4 [+10.0, +18.9] | ≤ 0.0001 | 134 |
| sw512_cause vs sw512 | both | +14.2 [+11.2, +17.3] | ≤ 0.0001 | 274 |
| ctm512 vs ctm512_maskcause | seen | +9.5 [+6.2, +13.3] | ≤ 0.0001 | 140 |
| ctm512 vs ctm512_maskcause | unseen | +7.2 [+3.2, +11.7] | 0.0010 | 134 |
| ctm512 vs ctm512_maskcause | both | +8.4 [+5.8, +11.2] | ≤ 0.0001 | 274 |
| ctm512 vs sw512_cause | seen | -2.4 [-7.4, +2.9] | 0.40 | 140 |
| ctm512 vs sw512_cause | unseen | -7.5 [-12.9, -1.7] | 0.011 | 134 |
| ctm512 vs sw512_cause | both | -4.9 [-8.6, -1.2] | 0.013 | 274 |
| ctm512_maskcause vs sw512 | seen | +2.1 [-2.9, +7.6] | 0.48 | 140 |
| ctm512_maskcause vs sw512 | unseen | -0.2 [-5.7, +5.5] | 1.00 | 134 |
| ctm512_maskcause vs sw512 | both | +1.0 [-2.8, +4.9] | 0.66 | 274 |
| ctm512 vs sw512 | seen | +11.7 [+6.7, +16.9] | 0.0002 | 140 |
| ctm512 vs sw512 | unseen | +7.0 [+1.2, +13.2] | 0.033 | 134 |
| ctm512 vs sw512 | both | +9.4 [+5.5, +13.1] | ≤ 0.0001 | 274 |

## B. Without the development games (30 pilot games within 50 single-attempt games, all on the seen split)

| comparison | all games | p | without the 30 | p | without the 50 | p | seen without the 50 | p |
|---|---|---|---|---|---|---|---|---|
| ctm512 vs retry_nomem | +2.1 [-0.9, +5.0] | 0.17 | +2.5 [-0.5, +5.7] | 0.11 | +2.5 [-0.6, +5.7] | 0.13 | +5.2 [+0.6, +9.8] | 0.034 |
| ctm512 vs retry_sw512 | +1.7 [-1.2, +4.4] | 0.25 | +2.0 [-1.0, +5.0] | 0.20 | +1.9 [-1.0, +4.8] | 0.22 | +4.6 [+0.0, +9.3] | 0.056 |
| ctm512 vs sw512 | +9.9 [+7.0, +12.7] | ≤ 0.0001 | +9.9 [+6.9, +12.9] | ≤ 0.0001 | +10.0 [+7.1, +13.1] | ≤ 0.0001 | +11.5 [+7.2, +15.7] | ≤ 0.0001 |
| sw512 vs retry_nomem | -7.7 [-10.5, -5.2] | ≤ 0.0001 | -7.4 [-10.1, -4.6] | ≤ 0.0001 | -7.5 [-10.5, -4.7] | ≤ 0.0001 | -6.3 [-10.6, -2.2] | 0.0041 |
| sw512 vs retry_sw512 | -8.2 [-10.6, -5.8] | ≤ 0.0001 | -7.9 [-10.6, -5.4] | ≤ 0.0001 | -8.1 [-10.9, -5.6] | ≤ 0.0001 | -6.9 [-10.7, -3.1] | 0.0007 |
| ctm_then_retry vs retry_nomem | +3.1 [+1.6, +4.6] | ≤ 0.0001 | +3.0 [+1.4, +4.6] | 0.0006 | +2.8 [+1.1, +4.6] | 0.0013 | +4.3 [+1.5, +7.2] | 0.0063 |
| ctm_then_retry vs retry_sw512 | +2.7 [+1.2, +4.2] | 0.0008 | +2.5 [+0.8, +4.2] | 0.0053 | +2.2 [+0.7, +4.0] | 0.012 | +3.7 [+0.9, +6.5] | 0.016 |
| ctm512 vs ctm_then_retry | -1.0 [-3.5, +1.5] | 0.45 | -0.5 [-2.9, +1.9] | 0.75 | -0.3 [-2.8, +2.2] | 0.87 | +0.9 [-2.6, +4.3] | 0.67 |
| sw512_cause vs sw512 | +11.1 [+8.0, +14.1] | ≤ 0.0001 | +11.2 [+8.1, +14.8] | ≤ 0.0001 | +11.3 [+8.0, +14.7] | ≤ 0.0001 | +10.7 [+5.6, +15.9] | ≤ 0.0001 |
| ctm512_maskcause vs ctm512 | -4.3 [-6.7, -1.9] | 0.0010 | -3.8 [-6.3, -1.4] | 0.0032 | -3.6 [-6.1, -1.0] | 0.0075 | -3.0 [-7.0, +1.1] | 0.23 |
| ctm512 vs sw512_cause | -2.1 [-4.9, +0.5] | 0.17 | -1.9 [-4.9, +1.0] | 0.24 | -2.1 [-5.1, +1.0] | 0.21 | +0.0 [-4.8, +4.4] | 1.00 |
| ctm512_cem5 vs ctm512 | -2.1 [-5.1, +0.7] | 0.19 | -2.2 [-5.2, +1.0] | 0.22 | -2.2 [-5.5, +1.0] | 0.22 | -2.2 [-7.0, +3.0] | 0.45 |

## C. CEM v0.5 per split

| comparison | split | Δ pp [95% CI] | p (perm) | games |
|---|---|---|---|---|
| ctm512_cem5 vs ctm512 | seen | -1.9 [-6.0, +1.7] | 0.38 | 140 |
| ctm512_cem5 vs ctm512 | unseen | -2.2 [-7.0, +2.2] | 0.39 | 134 |
| ctm512_cem5 vs ctm512_cem4 | seen | +3.3 [-0.2, +6.7] | 0.080 | 140 |
| ctm512_cem5 vs ctm512_cem4 | unseen | +1.5 [-2.2, +5.2] | 0.52 | 134 |

## D. Later attempts on a common pool (same game and run, attempt 1 lost by both; greedy and s1-s5)

| comparison | split | game-runs | stalled % A / B | success if not stalled % A / B |
|---|---|---|---|---|
| ctm512 vs retry_nomem | seen | 221 | 38.8 / 13.5 | 28.0 / 19.4 |
| ctm512 vs retry_nomem | unseen | 208 | 34.2 / 11.7 | 33.9 / 21.8 |
| ctm512 vs retry_sw512 | seen | 221 | 38.8 / 13.6 | 28.0 / 20.5 |
| ctm512 vs retry_sw512 | unseen | 206 | 34.6 / 11.2 | 32.6 / 21.6 |
| sw512 vs retry_sw512 | seen | 383 | 38.4 / 14.2 | 27.8 / 32.8 |
| sw512 vs retry_sw512 | unseen | 328 | 41.5 / 15.8 | 22.8 / 35.1 |

## E. Strict SR by task type (greedy, s1, s2)

| method | split | pick | look | clean | heat | cool | pick two |
|---|---|---|---|---|---|---|---|
| sw512 | seen | 86.7 | 71.8 | 71.6 | 70.8 | 54.7 | 47.2 |
| sw512 | unseen | 94.4 | 51.9 | 77.4 | 69.6 | 60.3 | 43.1 |
| sw512_cause | seen | 93.3 | 76.9 | 85.2 | 85.4 | 73.3 | 51.4 |
| sw512_cause | unseen | 97.2 | 64.8 | 86.0 | 82.6 | 85.7 | 52.9 |
| ctm512_maskcause | seen | 90.5 | 66.7 | 81.5 | 64.6 | 58.7 | 63.9 |
| ctm512_maskcause | unseen | 87.5 | 63.0 | 77.4 | 69.6 | 76.2 | 54.9 |
| ctm512 | seen | 90.5 | 66.7 | 88.9 | 85.4 | 64.0 | 62.5 |
| ctm512 | unseen | 88.9 | 59.3 | 81.7 | 79.7 | 85.7 | 54.9 |
