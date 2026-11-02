# Compute per game (auto: scripts/cost_stats.py; greedy runs)

| method | split | games | agent calls | memory calls | agent prompt tokens (k) | memory prompt tokens (k) | wall-clock (s) |
|---|---|---|---|---|---|---|---|
| Full history | seen | 140 | 48.0 | 0.0 | 132.2 | 0.0 | 64 |
| Full history | unseen | 134 | 45.3 | 0.0 | 121.6 | 0.0 | 57 |
| Sliding window | seen | 140 | 42.0 | 0.0 | 89.3 | 0.0 | 47 |
| Sliding window | unseen | 134 | 41.4 | 0.0 | 87.5 | 0.0 | 45 |
| Observation masking | seen | 140 | 45.8 | 0.0 | 98.5 | 0.0 | 60 |
| Observation masking | unseen | 134 | 43.2 | 0.0 | 92.2 | 0.0 | 53 |
| Recursive summary | seen | 140 | 46.5 | 32.1 | 99.7 | 5.3 | 103 |
| Reflexion | seen | 140 | 43.6 | 0.8 | 92.0 | 0.8 | 93 |
| Reflexion | unseen | 134 | 41.1 | 0.8 | 85.7 | 0.8 | 87 |
| No-memory retry | seen | 140 | 43.7 | 0.0 | 92.1 | 0.0 | 49 |
| No-memory retry | unseen | 134 | 39.6 | 0.0 | 82.6 | 0.0 | 42 |
| CTM (rule ledger) | seen | 140 | 34.3 | 0.0 | 72.9 | 0.0 | 39 |
| CTM (rule ledger) | unseen | 134 | 35.2 | 0.0 | 74.5 | 0.0 | 40 |
| CTM-CEM v0.5 | seen | 140 | 35.0 | 14.7 | 75.1 | n/l | 116 |
| CTM-CEM v0.5 | unseen | 134 | 37.6 | 15.8 | 79.6 | n/l | 119 |
| CTM attempt 1, then retry | seen | 140 | 35.1 | 0.0 | 73.2 | 0.0 | 18 |
| CTM attempt 1, then retry | unseen | 134 | 34.2 | 0.0 | 70.9 | 0.0 | 27 |
| CTM + stall guard | seen | 140 | 33.0 | 0.0 | 69.5 | 0.0 | 59 |
| CTM + stall guard | unseen | 134 | 34.9 | 0.0 | 73.6 | 0.0 | 38 |

n/l: not logged per call (CEM v0.4: about 47-51k extra prompt tokens per game, results/CEM_COST.md). CTM attempt 1, then retry: attempt 1 is reused from the CTM run, so its wall-clock covers attempts 2-3 only.
