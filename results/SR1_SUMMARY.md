# In-episode summarization baseline, attempt 1 (auto: scripts/sr1_compare.py)

140 seen games, B = 512. Greedy uses attempt 1 of the K = 3 run.

| method | runs | SR@1 (env) | strict SR@1 |
|---|---|---|---|
| In-episode summarization | greedy | 50.7 | 48.6 |
| CTM (rule ledger) | greedy, s1, s2 | 65.7 | 63.6 |
| Sliding window | greedy, s1, s2 | 54.0 | 52.1 |

| A vs B | runs | measure | strata | wins / losses | SR A / SR B | Δ pp [95% CI] | p (perm) |
|---|---|---|---|---|---|---|---|
| In-episode summarization vs CTM (rule ledger) | greedy | SR@1 (env) | 140 | 6 / 29 | 50.7 / 67.1 | -16.4 [-24.3, -8.6] | 0.0001 |
| In-episode summarization vs CTM (rule ledger) | greedy | strict SR@1 | 140 | 5 / 28 | 48.6 / 65.0 | -16.4 [-24.3, -9.3] | 0.0001 |
| In-episode summarization vs Sliding window | greedy | SR@1 (env) | 140 | 1 / 4 | 50.7 / 52.9 | -2.1 [-5.7, +0.7] | 0.3808 |
| In-episode summarization vs Sliding window | greedy | strict SR@1 | 140 | 1 / 4 | 48.6 / 50.7 | -2.1 [-5.7, +0.7] | 0.3808 |
| CTM (rule ledger) vs Sliding window | greedy, s1, s2 | SR@1 (env) | 420 | 80 / 31 | 65.7 / 54.0 | +11.7 [+6.7, +16.9] | 0.0002 |
| CTM (rule ledger) vs Sliding window | greedy, s1, s2 | strict SR@1 | 420 | 76 / 28 | 63.6 / 52.1 | +11.4 [+6.7, +16.4] | 0.0002 |

Greedy run: a summary is rendered in attempt 1 of 85 of 140 games, first at step 19 (median) of at most 30.
