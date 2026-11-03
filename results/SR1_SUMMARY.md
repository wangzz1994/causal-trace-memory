# In-episode summarization baseline, attempt 1 (auto: scripts/sr1_compare.py)

140 seen games, B = 512. Greedy uses attempt 1 of the K = 3 run.

| method | runs | SR@1 (env) | strict SR@1 |
|---|---|---|---|
| In-episode summarization | greedy, s1, s2 | 52.6 | 50.5 |
| CTM (rule ledger) | greedy, s1, s2 | 65.7 | 63.6 |
| Sliding window | greedy, s1, s2 | 54.0 | 52.1 |

| A vs B | runs | measure | strata | wins / losses | SR A / SR B | Δ pp [95% CI] | p (perm) |
|---|---|---|---|---|---|---|---|
| In-episode summarization vs CTM (rule ledger) | greedy, s1, s2 | SR@1 (env) | 420 | 28 / 83 | 52.6 / 65.7 | -13.1 [-18.6, -7.9] | 0.0001 |
| In-episode summarization vs CTM (rule ledger) | greedy, s1, s2 | strict SR@1 | 420 | 24 / 79 | 50.5 / 63.6 | -13.1 [-18.1, -8.1] | 0.0001 |
| In-episode summarization vs Sliding window | greedy, s1, s2 | SR@1 (env) | 420 | 7 / 13 | 52.6 / 54.0 | -1.4 [-3.6, +0.5] | 0.2375 |
| In-episode summarization vs Sliding window | greedy, s1, s2 | strict SR@1 | 420 | 6 / 13 | 50.5 / 52.1 | -1.7 [-3.6, +0.0] | 0.1444 |
| CTM (rule ledger) vs Sliding window | greedy, s1, s2 | SR@1 (env) | 420 | 80 / 31 | 65.7 / 54.0 | +11.7 [+6.7, +16.9] | 0.0002 |
| CTM (rule ledger) vs Sliding window | greedy, s1, s2 | strict SR@1 | 420 | 76 / 28 | 63.6 / 52.1 | +11.4 [+6.7, +16.4] | 0.0002 |

Greedy run: a summary is rendered in attempt 1 of 85 of 140 games, first at step 19 (median) of at most 30.
